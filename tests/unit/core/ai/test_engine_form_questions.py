"""An engine's form question QUILL cannot show: declined, and said plainly (#2546).

Codex can ask the person something in two shapes QUILL has no accessible
window for: an MCP-style form (``mcpServer/elicitation/request``) and a list
of questions with options (``item/tool/requestUserInput``). Neither is ever
shown. These tests name both methods, so a renamed one fails here, and check
the three things the person depends on:

- the engine is told no (a decline, or "not offered"), never a guessed answer;
- the transcript and speech carry one plain sentence, with no protocol name
  and no key in it, at most once a turn;
- the engine's own name for the request is kept in the activity log.

The findings are in ``docs/design/spikes/engine-question-forms-spike.md``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.ai.activity_log import ActivityLog
from quill.core.ai.agent_narration import OUTCOMES, QUIET, STEPS, NarrationBudget
from quill.core.ai.agent_task_words import form_declined
from quill.core.ai.event_bridge import TASK_EVENT_TIERS, TaskAnnouncementBudget
from quill.core.ai.events import AgentEvent, AgentEventKind
from quill.core.ai.harness import codex as codex_harness
from quill.core.ai.harness.codex_requests import ELICITATION_METHOD, FORM_QUESTION_METHODS
from tests.unit.core.ai import test_codex_engine as kit
from tests.unit.core.ai.test_no_keys_in_spoken_results import KEY

#: The two request methods, spelled out: a rename upstream must fail a test.
ELICITATION = "mcpServer/elicitation/request"
QUESTION_LIST = "item/tool/requestUserInput"


def test_the_two_form_methods_are_the_ones_named_here() -> None:
    assert ELICITATION_METHOD == ELICITATION
    assert frozenset({ELICITATION, QUESTION_LIST}) == FORM_QUESTION_METHODS
    assert codex_harness._DECLINE_ANSWERS[ELICITATION] == {"action": "decline"}
    # The question list has no decline answer in the protocol QUILL knows, so
    # it is answered "not offered" rather than with a made-up shape.
    assert QUESTION_LIST not in codex_harness._DECLINE_ANSWERS


def _run(tmp_path: Path, scenario: str) -> tuple[kit.Child, kit.Approver, list[AgentEvent]]:
    events: list[AgentEvent] = []
    approver = kit.Approver()
    child = kit.Child(tmp_path, scenario)
    session, _folders = kit._session(tmp_path, child, events=events, approver=approver)
    assert session.run().status == "completed"  # the task goes on
    return child, approver, events


def _defects(tmp_path: Path) -> list[str]:
    log = ActivityLog(tmp_path / "activity.json").all()
    return [e.summary for e in log if e.kind == "engine_defect"]


def test_an_elicitation_form_is_declined_and_never_shown(tmp_path: Path) -> None:
    child, approver, events = _run(tmp_path, "elicitation")
    sent = [e["in"] for e in child.entries() if "in" in e]
    answer = next(a for a in child.answers() if a.get("id") == "srv-form")
    assert answer["result"] == {"action": "decline"}
    assert "content" not in answer["result"]  # no field was filled in for the person
    assert approver.asked == []  # nothing was put to the person as an approval
    assert not any("ticket" in str(message.get("result", "")) for message in sent)

    warnings = [e for e in events if e.kind is AgentEventKind.WARNING]
    assert [e.summary for e in warnings] == [form_declined("Codex")]
    assert warnings[0].detail.get("announce") == "true"
    assert _defects(tmp_path) == [f"Codex sent {ELICITATION}, which QUILL never allows; declined."]


def test_a_question_list_is_refused_and_said_the_same_way(tmp_path: Path) -> None:
    child, approver, events = _run(tmp_path, "user_input")
    answer = next(a for a in child.answers() if a.get("id") == "srv-form")
    assert "result" not in answer and answer["error"]["code"] == -32601
    assert approver.asked == []
    warnings = [e for e in events if e.kind is AgentEventKind.WARNING]
    assert [e.summary for e in warnings] == [form_declined("Codex")]
    assert _defects(tmp_path) == [
        f"Codex sent {QUESTION_LIST}, which QUILL never allows; declined."
    ]


@pytest.mark.parametrize("engine", ["Codex", "GitHub Copilot", ""])
def test_the_sentence_is_plain_names_no_key_and_no_protocol_word(engine: str) -> None:
    said = form_declined(engine)
    assert said.startswith(f"{engine or 'The engine'} asked a question with a form")
    assert "QUILL cannot show yet" in said and "declined" in said
    assert not KEY.search(said), said
    low = said.lower()
    for word in ("mcp", "elicitation", "requestuserinput", "/", "defect", "never allows"):
        assert word not in low, word
    assert len(said.split()) <= 25  # one breath, not a paragraph


def test_it_is_spoken_once_a_turn_in_every_narration_mode() -> None:
    """Tier: worth knowing. Two forms in one turn are two log lines and one sentence."""
    assert TASK_EVENT_TIERS[AgentEventKind.WARNING] == "worth knowing"
    event = AgentEvent(AgentEventKind.WARNING, form_declined("Codex"), {"announce": "true"})
    plain = TaskAnnouncementBudget()
    assert plain.message(event) == form_declined("Codex")
    assert plain.message(event) is None
    for mode in (OUTCOMES, STEPS, QUIET):  # a refused question is said even in Quiet
        budget = NarrationBudget(mode)
        assert budget.message(event) == form_declined("Codex")
        assert budget.message(event) is None


def test_a_built_in_approval_keeps_its_defect_record_and_is_not_spoken(tmp_path: Path) -> None:
    """Only a question the person was meant to see gets the plain sentence."""
    _child, _approver, events = _run(tmp_path, "approval")
    warnings = [e for e in events if e.kind is AgentEventKind.WARNING]
    assert len(warnings) == 1 and "requestApproval" in warnings[0].summary
    assert warnings[0].detail.get("announce") != "true"
    assert TaskAnnouncementBudget().message(warnings[0]) is None
