"""Reading what the Codex app-server asks of QUILL: approvals and form questions.

Split from :mod:`quill.core.ai.harness.codex` (GATE-11). Two jobs, both about
the words the person ends up reading:

- **A question with a form (#2546).** Codex can ask the person something in
  two shapes QUILL has no accessible window for yet: an MCP-style form
  (:data:`ELICITATION_METHOD`) and a list of questions with options. Neither
  is ever shown. :func:`refusal_words` gives the raw record for the activity
  log and, for these two, the plain sentence the person reads and hears.
- **What an approval is about (#2570).** A command approval carries its
  command. A file-change approval carries neither a command nor, as a rule, a
  reason: the files are on the ``fileChange`` item the engine announced just
  before it (``item/started``). :func:`remember_item` keeps that, and
  :func:`approval_detail` finds it, so the question names the files. The
  recorded protocol in ``tests/unit/core/ai/fixtures/codex_protocol.json``
  is where this was seen.

wx-free, strict-typed.
"""

from __future__ import annotations

from typing import Any

from quill.core.ai.agent_task_words import form_declined

__all__ = [
    "ELICITATION_METHOD",
    "FORM_QUESTION_METHODS",
    "approval_detail",
    "refusal_words",
    "remember_item",
]

ELICITATION_METHOD = "mcpServer/elicitation/request"
FORM_QUESTION_METHODS: frozenset[str] = frozenset({
    ELICITATION_METHOD,
    "item/tool/requestUserInput",
})

_DETAIL_LIMIT = 300
#: How many open items to remember; an approval follows its item at once.
_ITEMS_KEPT = 32
_CHANGE_WORDS = {"add": "new file", "delete": "delete", "update": "change"}


def refusal_words(method: str) -> tuple[str, str]:
    """``(raw, said)`` for a request QUILL refuses; ``said`` is "" when nothing is spoken.

    A form question is worth knowing, at most once a turn: the task window's
    budget says a sentence once however many forms the engine tries.
    """
    raw = f"Codex sent {method}, which QUILL never allows; declined."
    return raw, form_declined("Codex") if method in FORM_QUESTION_METHODS else ""


def remember_item(items: dict[str, str], params: dict[str, Any]) -> None:
    """Keep what a ``fileChange`` item will change, by item id, for its approval."""
    item = params.get("item")
    if not isinstance(item, dict) or item.get("type") != "fileChange":
        return
    parts: list[str] = []
    changes = item.get("changes")
    for change in changes if isinstance(changes, list) else []:
        if not isinstance(change, dict) or not change.get("path"):
            continue
        kind = change.get("kind")
        name = str(kind.get("type", "")) if isinstance(kind, dict) else str(kind or "")
        parts.append(f"{_CHANGE_WORDS.get(name, 'change')} {change['path']}")
    if parts:
        while len(items) >= _ITEMS_KEPT:
            items.pop(next(iter(items)))
        items[str(item.get("id", ""))] = "; ".join(parts)


def approval_detail(params: dict[str, Any], items: dict[str, str]) -> str:
    """What a built-in approval is about: its command, its reason, or its files."""
    said = params.get("command") or params.get("reason") or items.get(str(params.get("itemId")))
    return str(said or "")[:_DETAIL_LIMIT]
