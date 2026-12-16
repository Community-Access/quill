"""Lightweight AI chat client for the Ask AI dialog (Phase 2).

Supports OpenRouter (native and OpenAI-compatible mode), OpenAI, and Ollama
(local or cloud). All network calls are synchronous; the caller is responsible
for threading (use QuillTaskManager).
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass

from quill.core.ai.response_read import dict_items as _items
from quill.core.ai.response_read import field as _field
from quill.core.ai.response_read import read_json
from quill.core.ai_chat_policy import check_keyed_endpoint as _check_keyed_endpoint
from quill.core.assistant_ai import provider_credential_target
from quill.core.error_codes import CodedError
from quill.core.net import verified_ssl_context
from quill.core.safe_redirect import keep_credentials_here, no_downgrade_urlopen

TIMEOUT_CHAT_S = 60
TIMEOUT_MODELS_S = 10

_VERIFIED_CTX = verified_ssl_context()


class AIChatError(CodedError):
    code = "QUILL-AI-CHAT-FAILED"


class AIChatCredentialError(AIChatError):
    pass


class AIChatTimeoutError(AIChatError):
    pass


class AIChatProviderError(AIChatError):
    pass


@dataclass
class AIModel:
    id: str
    display_name: str
    provider: str


def _post_json(url: str, payload: dict, headers: dict, timeout: int) -> dict:  # type: ignore[type-arg]
    _check_keyed_endpoint(url, headers)
    data = json.dumps(payload).encode()
    request = urllib.request.Request(url, data=data, headers=headers)
    return _send(request, timeout, "Request timed out")


def _get_json(url: str, headers: dict, timeout: int) -> dict:  # type: ignore[type-arg]
    _check_keyed_endpoint(url, headers)
    return _send(
        urllib.request.Request(url, headers=headers), timeout, "Model list fetch timed out"
    )


def _send(request: urllib.request.Request, timeout: int, timed_out: str) -> dict:  # type: ignore[type-arg]
    """One guarded request: bounded read, and a JSON object or a provider error (#3033)."""
    try:
        with no_downgrade_urlopen(
            keep_credentials_here(request), timeout=timeout, context=_VERIFIED_CTX
        ) as r:
            parsed = read_json(r)
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode(errors="replace")[:300]
        except Exception:
            pass
        raise AIChatProviderError(f"HTTP {exc.code}: {body}") from exc
    except TimeoutError as exc:
        raise AIChatTimeoutError(timed_out) from exc
    except Exception as exc:
        raise AIChatError(str(exc)) from exc
    if not isinstance(parsed, dict):
        raise AIChatProviderError("The AI service sent back something QUILL could not read.")
    return parsed


# ---------------------------------------------------------------------------
# Provider definitions
# ---------------------------------------------------------------------------

# One provider truth (§7): the ``credential_name`` for each keyed provider is the
# *canonical* per-provider credential target used by ``assistant_ai`` and the AI
# Hub, so this lightweight client and the main AI stack read/write the SAME key.
# A reversible startup migration (assistant_ai.consolidate_provider_keys) copies
# any key from the old ``quill-<provider>-api-key`` slot into the canonical one.
PROVIDERS: dict[str, dict] = {
    "openrouter": {
        "label": "OpenRouter",
        "base_url": "https://openrouter.ai/api/v1",
        "needs_key": True,
        "credential_name": provider_credential_target("openrouter"),
        "mode": "openai_compat",
    },
    "openai": {
        "label": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "needs_key": True,
        "credential_name": provider_credential_target("openai"),
        "mode": "openai_compat",
    },
    "ollama_local": {
        "label": "Ollama (local)",
        "base_url": "http://localhost:11434",
        "needs_key": False,
        "credential_name": None,
        "mode": "ollama",
    },
    "ollama_cloud": {
        "label": "Ollama Cloud",
        "base_url": "https://api.ollama.com",
        "needs_key": True,
        "credential_name": provider_credential_target("ollama_cloud"),
        "mode": "openai_compat",
    },
}


def list_models(provider_id: str, api_key: str = "", base_url: str = "") -> list[AIModel]:
    """Fetch model list for the given provider."""
    pdef = PROVIDERS.get(provider_id)
    if pdef is None:
        raise AIChatProviderError(f"Unknown provider: {provider_id}")
    url = base_url or pdef["base_url"]
    mode = pdef["mode"]

    if mode == "ollama":
        data = _get_json(f"{url}/api/tags", {}, TIMEOUT_MODELS_S)
        return [
            AIModel(id=m["name"], display_name=m["name"], provider=provider_id)
            for m in _items(data, "models")
            if isinstance(m.get("name"), str) and m["name"]
        ]
    else:
        # OpenAI-compatible
        if not api_key and pdef["needs_key"]:
            raise AIChatCredentialError(f"No API key configured for {pdef['label']}")
        headers: dict[str, str] = {}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        data = _get_json(f"{url}/models", headers, TIMEOUT_MODELS_S)
        models = []
        for m in _items(data, "data"):
            mid = m.get("id")
            if not isinstance(mid, str) or not mid or mid.startswith("~"):
                continue
            models.append(AIModel(id=mid, display_name=mid, provider=provider_id))
        models.sort(key=lambda m: m.id)
        return models


def list_models_raw(provider_id: str, api_key: str = "", base_url: str = "") -> list[dict]:  # type: ignore[type-arg]
    """Fetch the raw model dicts for a provider, preserving pricing metadata.

    Unlike :func:`list_models` (which projects to :class:`AIModel`), this keeps
    the full provider payload so callers can read fields like OpenRouter's
    ``pricing``. Reuses the audited ``_get_json`` egress site — no new network
    call site is introduced. OpenAI-compatible providers only; Ollama's
    ``/api/tags`` has no pricing and returns bare name entries.
    """
    pdef = PROVIDERS.get(provider_id)
    if pdef is None:
        raise AIChatProviderError(f"Unknown provider: {provider_id}")
    url = base_url or pdef["base_url"]
    if pdef["mode"] == "ollama":
        data = _get_json(f"{url}/api/tags", {}, TIMEOUT_MODELS_S)
        return [dict(m) for m in _items(data, "models")]
    if not api_key and pdef["needs_key"]:
        raise AIChatCredentialError(f"No API key configured for {pdef['label']}")
    headers: dict[str, str] = {}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    data = _get_json(f"{url}/models", headers, TIMEOUT_MODELS_S)
    return [
        dict(m)
        for m in _items(data, "data")
        if m.get("id") and not str(m.get("id", "")).startswith("~")
    ]


def send_prompt(
    provider_id: str,
    model_id: str,
    prompt: str,
    api_key: str = "",
    base_url: str = "",
    system_prompt: str = "",
) -> str:
    """Send a chat prompt and return the response text."""
    pdef = PROVIDERS.get(provider_id)
    if pdef is None:
        raise AIChatProviderError(f"Unknown provider: {provider_id}")
    url = base_url or pdef["base_url"]
    mode = pdef["mode"]

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    if mode == "ollama":
        payload = {"model": model_id, "messages": messages, "stream": False}
        data = _post_json(f"{url}/api/chat", payload, {}, TIMEOUT_CHAT_S)
        return str(_field(data.get("message"), "content") or "")
    else:
        # OpenAI-compatible
        if not api_key and pdef["needs_key"]:
            raise AIChatCredentialError(f"No API key configured for {pdef['label']}")
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        payload = {
            "model": model_id,
            "messages": messages,
            ("max_completion_tokens" if provider_id == "openai" else "max_tokens"): 4096,  # GPT-6
        }
        data = _post_json(f"{url}/chat/completions", payload, headers, TIMEOUT_CHAT_S)
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise AIChatProviderError("No choices in response")
        message = _field(choices[0], "message")
        content = str(_field(message, "content") or "")
        if content.strip():
            return content
        # Reasoning models (e.g. gpt-oss on Ollama Cloud) leave `content` empty
        # and put the answer on a reasoning channel; surface it rather than
        # returning an empty string the caller cannot use.
        for key in ("reasoning_content", "reasoning"):
            reasoning = _field(message, key)
            if isinstance(reasoning, str) and reasoning.strip():
                return reasoning
        return content
