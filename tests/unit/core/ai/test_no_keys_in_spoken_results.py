"""GATE-NOKEY: spoken AI result text never tells a key to press (#2591).

Keys can be rebound, and QUILL and QUILL Lite bind some commands differently,
so a spoken sentence that names a key goes stale the moment either is true --
and it makes every result longer. A result or detail sentence describes what
happened and what the thing is called ("Choose one in Choose Your AI"); the
menus, F1 and the keyboard reference are where keys are taught, because those
follow the keymap.

Two halves, over the agent and task windows and their sentences (shared by
both editors and every app's task):

- **Static.** Every string in the sentence modules and the task windows is
  read from the source. A string that names a key fails unless it is help text
  (``SetHelpText``: F1 is where keys are taught), a control label, a docstring,
  or listed in :data:`ALLOWED` with its reason.
- **Dynamic.** The formatters are run on samples -- every failure row, a pause
  at a limit, every closing summary, every status and notice -- and what they
  return is scanned the same way.

Idea from Kelly Ford's GHManage (``tests/test_no_instructions_in_content.py``,
MIT). Re-implemented; no code copied.
"""

from __future__ import annotations

import ast
import importlib
import inspect
import re
from datetime import UTC, datetime
from typing import Any

import pytest

#: Modules whose strings are sentences a task window writes or speaks.
SENTENCE_MODULES = (
    "quill.core.ai.agent_task_words",
    "quill.core.ai.project_task_words",
    "quill.core.ai.task_failures",
    "quill.core.ai.task_notify",
    "quill.core.ai.event_bridge",
    "quill.core.ai.document_task",
    "quill.core.ai.app_task",
    "quill.core.ai.stale_guard",
    "quill.core.ai.project_transcript",
    "quill.core.ai.harness.codex_errors",
    "quill.core.ai.harness.codex_requests",
)
#: The windows themselves: their literal strings, other than help and labels.
WINDOW_MODULES = (
    "quill.ui.agent_window",
    "quill.ui.agent_window_notices",
    "quill.ui.agent_window_queue",
    "quill.ui.agent_approval",
    "quill.ui.project_task_window",
    "quill.ui.project_review_dialog",
    "quill.ui.project_command_dialog",
)

#: What "tells a key to press" means: the verb, a chord, or a key by name.
KEY = re.compile(
    r"\b(?:[Pp]ress(?:es|ed|ing)?|[Hh]it)\b"
    r"|\b(?:Ctrl|Control|Alt|Shift|Win)\s*\+"
    r"|\bControl [A-Z]\b"
    r"|\bF(?:[1-9]|1[0-2])\b"
    r"|\b(?:Enter|Escape|Esc|Tab|Backspace|Spacebar)\b"
    r"|\b(?:arrow|Arrow) keys?\b"
)

#: The few exceptions: the exact string, and why it may name a key.
ALLOWED: dict[str, str] = {
    "Tab to Allow once or Don't allow. Escape answers later.": (
        "The approval contract's own hint (#2541): said only when Enter was pressed "
        "in a read-only field, and Tab and Escape in a dialog cannot be rebound."
    ),
    "Tab to Accept or Reject, or on to Apply Accepted Changes. Escape answers later.": (
        "Review Changes' form of the same hint (#2541); Tab and Escape in a dialog "
        "cannot be rebound."
    ),
}

#: Calls whose string arguments are not spoken results. ``_field`` is the command
#: dialog's helper: it takes a label, a value and the field's F1 help.
_NOT_SPOKEN_CALLS = {
    "SetHelpText",
    "_field",
    "getLogger",
    "warning",
    "info",
    "debug",
    "error",
    "compile",
}


def _strings(module_name: str) -> list[tuple[int, str]]:
    """Every string literal in a module that is not a docstring, help text or a label."""
    tree = ast.parse(inspect.getsource(importlib.import_module(module_name)))
    skip: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            first = node.body[0] if node.body else None
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                skip.add(id(first.value))
        if isinstance(node, ast.Call):
            name = getattr(node.func, "attr", getattr(node.func, "id", ""))
            if name in _NOT_SPOKEN_CALLS:
                skip.update(id(n) for n in ast.walk(node))
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Constant, ast.JoinedStr)) or id(node) in skip:
            continue
        if isinstance(node, ast.Constant):
            if isinstance(node.value, str):
                found.append((node.lineno, node.value))
        else:  # an f-string: its literal pieces, joined, with a mark where values go
            skip.update(id(part) for part in ast.walk(node) if part is not node)
            text = "".join(
                part.value if isinstance(part, ast.Constant) else "{}" for part in node.values
            )
            found.append((node.lineno, text))
    # Constants inside an f-string were added before the f-string marked them.
    return [(line, text) for line, text in found if text.strip()]


def _is_label(text: str) -> bool:
    """A control's label ("&Send", "Allow &once"): its access key is not a spoken result."""
    return "&" in text and len(text) < 40


def _names_a_key(text: str) -> bool:
    return bool(KEY.search(text)) and text not in ALLOWED


@pytest.mark.parametrize("module_name", SENTENCE_MODULES + WINDOW_MODULES)
def test_no_sentence_in_the_source_names_a_key(module_name: str) -> None:
    bad = [
        f"{module_name}:{line}: {text!r}"
        for line, text in _strings(module_name)
        if not _is_label(text) and _names_a_key(text) and not _is_model_prompt(text)
    ]
    assert not bad, "spoken text names a key (describe the thing instead):\n" + "\n".join(bad)


def _is_model_prompt(text: str) -> bool:
    """Instructions sent to the model, never spoken or shown to the person."""
    from quill.core.ai import project_task_words as project

    prompts = (
        project.PROJECT_TASK_INSTRUCTIONS,
        project.COACH_INSTRUCTIONS,
        project.EXPLAIN_INSTRUCTION,
    )
    return any(text and text in prompt for prompt in prompts)


def test_the_gate_catches_what_it_is_for() -> None:
    for text in (
        "Press Enter to open it.",
        "Changes applied. Press Control Z to undo.",
        "The task is waiting. Press Ctrl+3 to answer.",
        "Each can be undone with Control Z.",
        "Use F6 to move to the list.",
        "Hit Escape to close.",
        "Use the arrow keys to read it.",
        "Alt+Q asks again.",
    ):
        assert _names_a_key(text), text
    for text in (
        "Choose one in Choose Your AI.",
        "Each is one Undo.",
        "There is space on the drive.",
        "Go back to its window to answer.",
        "You stopped the request; nothing more will arrive from it.",
        "The AI declined this request.",
        "Enter a shorter instruction.".replace("Enter", "Type"),
    ):
        assert not _names_a_key(text), text


def test_every_allowed_exception_is_still_in_the_source_and_has_a_reason() -> None:
    present = {text for name in SENTENCE_MODULES + WINDOW_MODULES for _l, text in _strings(name)}
    for text, reason in ALLOWED.items():
        assert text in present, f"no longer in the source, so drop it from ALLOWED: {text!r}"
        assert len(reason) > 40


# -- the dynamic half: what the formatters actually return --------------------------- #


def _samples() -> list[str]:
    from quill.core.ai import agent_task_words as task
    from quill.core.ai import project_task_words as project
    from quill.core.ai import task_failures as failures
    from quill.core.ai import task_notify
    from quill.core.ai.document_task import summarize_outcome
    from quill.core.ai.event_bridge import TaskAnnouncementBudget
    from quill.core.ai.events import AgentEvent, AgentEventKind
    from quill.core.ai.harness import HarnessResult

    out: list[str] = []
    # Every failure row, as it is spoken, and its pause form when it is a limit.
    reset = datetime(2026, 12, 19, 15, 40, tzinfo=UTC).isoformat()
    for code in failures.EXPLANATIONS:
        found = failures.explain("The provider's own words.", code)
        out.append(found.spoken)
        if found.is_limit:
            out += [failures.paused_sentence(found, reset), failures.paused_status(found, reset)]
            out += [failures.paused_sentence(found), failures.paused_status(found)]
    out.append(f"{failures.DECLINED_SENTENCE} {failures.DECLINED_REMEDY}")
    for status in ("completed", "cancelled", "error"):
        settled = failures.settle(status, "Quota exceeded.", "", "", acted=False)
        out += [settled.said, settled.status_text]

    # A document task's closing summary, however it ended.
    class _Calls:
        def __init__(self, calls: list[Any]) -> None:
            self.calls = calls

    class _Call:
        def __init__(self, name: str, ok: bool) -> None:
            self.name, self.ok, self.mutating = name, ok, True

    calls = _Calls([_Call("doc.apply_patch", True), _Call("doc.insert", False)])
    for status in ("completed", "cancelled", "error"):
        outcome = summarize_outcome(HarnessResult(status, "Done.", "It broke."), calls)  # type: ignore[arg-type]
        out += [outcome.summary, outcome.error]

    # The task window's own words.
    out += [
        value for name, value in vars(task).items() if name.isupper() and isinstance(value, str)
    ]
    out += [task.no_engine(), task.task_grant_note("Run the tests"), task.details_line("raw")]
    out += [task.form_declined("Codex"), task.form_declined("")]  # #2546
    for connection in ("copilot", "codex", "own_key", "none"):
        out += [task.status_line(connection, task.WORKING), task.engine_name(connection)]
        out.append(project.status_line(connection, "proj", "Working"))

    # A project turn.
    out += [
        value
        for name, value in vars(project).items()
        if name.isupper() and isinstance(value, str) and not name.endswith("INSTRUCTIONS")
        if name != "EXPLAIN_INSTRUCTION"
    ]
    for status in ("completed", "cancelled", "error", "declined", "paused"):
        out.append(
            project.turn_summary(
                3,
                status=status,
                written=["cli.py"],
                created=["tests/test_cli.py"],
                deleted=["old.py"],
                rejected=1,
                commands=project.commands_sentence(["pytest -q: Tests: 3 passed."]),
            )
        )
    out += [project.plan_ready(3), project.turn_started(2, True), project.turn_started(1, False)]
    out += [project.change_marked(2, True), project.file_marked("cli.py", False)]
    out += [project.why_sentence("cli.py", "It was wrong."), project.why_sentence("cli.py", "")]
    out.append(project.keep_waiting_question(300.0))

    # Notices, and every event the window may speak.
    for event in task_notify.EVENTS:
        for is_project in (False, True):
            out.append(task_notify.notice(event, "proj", project=is_project).sentence)
    for kind in AgentEventKind:
        budget = TaskAnnouncementBudget()
        out.append(budget.message(AgentEvent(kind, "A step.", {"announce": "true"})) or "")
        out.append(budget.problem("The command failed.") or "")
    return [text for text in out if text]


def test_no_formatter_returns_a_sentence_that_names_a_key() -> None:
    samples = _samples()
    assert len(samples) > 150  # the sweep really ran
    bad = sorted({text for text in samples if _names_a_key(text)})
    assert not bad, "a spoken result names a key:\n" + "\n".join(bad)
