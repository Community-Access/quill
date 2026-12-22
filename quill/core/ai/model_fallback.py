"""When a provider retires the model a request named, use one the account still has.

Issue #4156: Google stopped offering ``gemini-2.5-flash`` to new accounts, and
the model QUILL named by default answered every request with HTTP 404 -- so a
good key looked broken, in every app of the family at once, until a release
changed one string. A default written into the code will always be retired
eventually; the account's own model list is the only thing that knows what is
still offered. So:

* :func:`replacement_after` decides whether a failure means "this model is
  gone" (and not "this account cannot do that"), asks the provider for the
  models this key can use, and picks the closest one: the same family (a Flash
  for a Flash, a Mini for a Mini), in the order the model chooser offers them.
* The swap is remembered in one shared file, so every app on this computer
  uses the replacement from then on without asking again (:func:`remembered`).
* A model that is itself a replacement is never replaced again: if that one
  fails too, the person hears the provider's own error rather than QUILL
  walking the whole list on their quota.
* **A model the provider has shut down but still answers for** cannot be caught
  by a 404: Google shut ``gemini-2.5-pro`` and ``gemini-2.5-flash`` down on
  2026-12-01 and now silently reroutes their requests to another model. Those
  are written in :data:`RETIRED`, from the provider's own deprecations page, and
  a saved choice of one is asked for as its successor (:func:`successor`,
  applied first by :func:`remembered`). Model lists leave them out.

:func:`account_problem` is the other half of the issue: a refusal that no
choice of model can fix (OpenRouter's "restricted to BYOK capacity") gets one
sentence saying what to change, instead of the provider's text cut off
mid-sentence.

No new network call: the list is the same ``list_assistant_models`` request the
model chooser already makes. wx-free.
"""

from __future__ import annotations

import logging
import re
import threading
from pathlib import Path

__all__ = [
    "REPLACEMENTS_FILE",
    "RETIRED",
    "account_problem",
    "explain",
    "model_gone",
    "remembered",
    "replacement_after",
    "saved_model",
    "successor",
]

_LOG = logging.getLogger(__name__)

REPLACEMENTS_FILE = "ai_model_replacements.json"
_SCHEMA_VERSION = 1

#: Models a provider has shut down, and what QUILL asks for instead. From the
#: provider's own page, read when the row was added -- never on a hunch:
#: Google's https://aistudio.google.com/docs/deprecations (2026-12-15) lists
#: gemini-2.5-pro and gemini-2.5-flash as shut down on 2026-12-01, rerouted.
#: Both move to the Gemini chat default (providers.default_model_for_provider),
#: gemini-3.8-flash, which that page names as gemini-2.5-pro's replacement.
#:
#: OpenAI's https://developers.openai.com/api/docs/deprecations (2026-12-15)
#: shuts gpt-4o, gpt-4o-mini, gpt-4.1 and gpt-4.1-mini (with their dated
#: snapshots) down on 2027-01-14 and names gpt-6-luna for all four; it is the
#: OpenAI chat default too. OpenRouter serves those same OpenAI models under
#: an "openai/" prefix, so they move with them. The "custom" provider is left
#: alone: another OpenAI-compatible host keeps its own models and its own dates.
#:
#: The same page (read again 2026-12-22, #2566) shut the GPT-5 family down on
#: 2026-12-11, each with a named replacement of the same tier: gpt-5 and
#: gpt-5-pro go to gpt-6.2-sol, gpt-5-mini to gpt-6.1-terra and gpt-5-nano to
#: gpt-6-luna. gpt-5-chat-latest and gpt-5-codex shut down on 2026-07-23 and
#: go to gpt-5.6-sol. None of them is on OpenAI's price page any more.
_GPT6_LUNA = "gpt-6-luna"
_OPENAI_RETIRED: dict[str, str] = {
    "gpt-4o": _GPT6_LUNA,
    "gpt-4o-mini": _GPT6_LUNA,
    "gpt-4.1": _GPT6_LUNA,
    "gpt-4.1-mini": _GPT6_LUNA,
    "gpt-5": "gpt-6.2-sol",
    "gpt-5-pro": "gpt-6.2-sol",
    "gpt-5-mini": "gpt-6.1-terra",
    "gpt-5-nano": _GPT6_LUNA,
    "gpt-5-chat-latest": "gpt-5.6-sol",
    "gpt-5-codex": "gpt-5.6-sol",
}
RETIRED: dict[str, dict[str, str]] = {
    "gemini": {
        "gemini-2.5-pro": "gemini-3.8-flash",
        "gemini-2.5-flash": "gemini-3.8-flash",
    },
    "openai": dict(_OPENAI_RETIRED),
    "openrouter": {f"openai/{old}": f"openai/{new}" for old, new in _OPENAI_RETIRED.items()},
}

#: A dated snapshot ("gpt-4o-2024-08-06") goes where the model it pins goes.
_SNAPSHOT = re.compile(r"-\d{4}-\d{2}-\d{2}$")

#: Providers whose models are not retired under the person: Ollama's are the
#: ones pulled on this computer, and a missing one means "not pulled yet".
_NEVER_REPLACED = frozenset({"", "off", "ollama"})

#: How providers say a model is gone or was never offered to this key.
_GONE = re.compile(
    r"no longer available|not found|not_found|does not exist|decommission|deprecat"
    r"|retired|unknown model|invalid model|not a valid model|no endpoints found"
    r"|model .{0,80}not supported|not supported .{0,40}model",
    re.IGNORECASE,
)

#: A refusal about the account or the key, which another model would not fix.
_ACCOUNT = re.compile(
    r"byok|api[ _]key|quota|credit|billing|permission|unauthori[sz]ed|forbidden",
    re.IGNORECASE,
)

#: OpenRouter's refusal, or this module's own sentence for it (a caller may see
#: either, depending on whether the error already passed through :func:`explain`).
_OPENROUTER_BYOK = re.compile(r"restricted to BYOK|\(bring your own key\)", re.IGNORECASE)

#: Words that name a model's size or tier, compared to keep a replacement close.
_FAMILY_WORDS = ("lite", "flash", "pro", "nano", "mini", "haiku", "sonnet", "opus", "free")

_lock = threading.Lock()


def account_problem(provider: str, message: str) -> str:
    """One sentence for a refusal no model choice can fix, or "" when it is not one."""
    if provider.strip().lower() == "openrouter" and _OPENROUTER_BYOK.search(message or ""):
        return (
            "OpenRouter says this account only sends requests through provider keys "
            "added to OpenRouter itself (bring your own key), and none is added. In "
            "OpenRouter's settings, turn that restriction off, or add a provider key "
            "at openrouter.ai/settings/integrations, then try again."
        )
    return ""


def explain(provider: str, message: str) -> str:
    """*message*, or the plain sentence :func:`account_problem` has for it."""
    return account_problem(provider, message) or message


def model_gone(provider: str, status: int | None, message: str) -> bool:
    """Whether a failure says the requested model is retired or not offered to this key."""
    provider = provider.strip().lower()
    if provider in _NEVER_REPLACED or status not in (400, 404):
        return False
    text = message or ""
    if _ACCOUNT.search(text):
        return False
    if _GONE.search(text):
        return True
    # Gemini names the model in the address, so a bare 404 is the model.
    return status == 404 and provider == "gemini"


def _path() -> Path:
    from quill.core.paths import app_data_dir

    return app_data_dir() / REPLACEMENTS_FILE


def _load() -> dict[str, dict[str, str]]:
    from quill.core.storage import read_json

    raw = read_json(_path(), {})
    table = raw.get("replacements") if isinstance(raw, dict) else None
    if not isinstance(table, dict):
        return {}
    loaded: dict[str, dict[str, str]] = {}
    for provider, pairs in table.items():
        if isinstance(pairs, dict):
            loaded[str(provider)] = {
                str(old): str(new) for old, new in pairs.items() if str(old) and str(new)
            }
    return loaded


def _record(provider: str, failed: str, replacement: str) -> None:
    from quill.core.storage import write_json_atomic

    with _lock:
        table = _load()
        table.setdefault(provider, {})[failed] = replacement
        try:
            write_json_atomic(_path(), {"schema_version": _SCHEMA_VERSION, "replacements": table})
        except OSError:  # remembered or not, this request still uses the replacement
            _LOG.warning("Could not save the AI model replacement %s -> %s", failed, replacement)


def successor(provider: str, model: str) -> str:
    """What to ask for in place of *model* when :data:`RETIRED` lists it; else "".

    An empty *provider* checks every provider: a model-list row does not say whose
    it is, and these ids are each one provider's own.
    """
    name = model.strip().lower().removeprefix("models/")
    provider = provider.strip().lower()
    tables = [RETIRED.get(provider, {})] if provider else list(RETIRED.values())
    for key in (name, _SNAPSHOT.sub("", name)):
        found = next((table[key] for table in tables if key in table), "")
        if found:
            return found
    return ""


def saved_model(provider: str, model: object) -> str:
    """A saved *model* as settings load it: its successor when *provider* shut it
    down (:data:`RETIRED`, #2566), else exactly as saved."""
    text = str(model or "")
    return successor(provider, text) or text


def remembered(provider: str, model: str) -> str:
    """The model to ask for instead of *model*, when *model* was replaced; else *model*."""
    provider = provider.strip().lower()
    if not model or provider in _NEVER_REPLACED:
        return model
    model = successor(provider, model) or model  # shut down, though it still answers
    try:
        pairs = _load().get(provider, {})
    except Exception:  # noqa: BLE001 - an unreadable file is "nothing replaced"
        return model
    seen = {model}
    current = model
    while current in pairs and pairs[current] not in seen:  # follows a chain, never a loop
        current = pairs[current]
        seen.add(current)
    return current


def _family(name: str) -> frozenset[str]:
    tokens = set(re.split(r"[-_.:/ ]+", name.lower()))
    return frozenset(word for word in _FAMILY_WORDS if word in tokens)


def _closest(failed: str, candidates: list[str]) -> str:
    wanted = _family(failed)
    for name in candidates:
        if _family(name) == wanted:
            return name
    for name in candidates:
        if wanted and wanted <= _family(name):
            return name
    return candidates[0]


def _candidates(provider: str, host: str, key: str, failed: str) -> list[str]:
    from quill.core.ai.own_key_models import ordered, usable
    from quill.core.assistant_ai import AssistantConnectionSettings, list_assistant_models

    connection = AssistantConnectionSettings(provider=provider, host=host, model=failed)
    models, error = list_assistant_models(connection, key, max_models=1_000)
    if error or not models:
        return []
    # Gemini and OpenAI have a deliberate order (own_key_models); everyone
    # else's list already comes newest first, and sorting by name would put
    # the oldest model of a family first.
    if provider in ("gemini", "openai"):
        offered = ordered(models, provider)
    else:
        offered = usable(models, provider)
    return [name for name in offered if name != failed]


def replacement_after(
    provider: str, host: str, key: str, model: str, status: int | None, message: str
) -> str:
    """The model to ask instead, when *model* has just failed as gone; else "".

    Blocking (one model-list request). Never raises. The choice is remembered
    for every app on this computer before it is returned.
    """
    provider = provider.strip().lower()
    if not model or not model_gone(provider, status, message):
        return ""
    try:
        if model in _load().get(provider, {}).values():
            return ""  # already a replacement: say what failed rather than walk the list
        candidates = _candidates(provider, host, key, model)
    except Exception:  # noqa: BLE001 - no replacement is the safe answer
        _LOG.warning("Could not list models to replace %s on %s", model, provider, exc_info=True)
        return ""
    if not candidates:
        return ""
    choice = _closest(model, candidates)
    _LOG.info("AI model %s on %s is no longer offered; using %s", model, provider, choice)
    _record(provider, model, choice)
    return choice
