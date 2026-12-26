"""Stable turn/category/record tree over the shared model (#5205 5.5)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from quill.core.ai.agent_row_projection import RowChanges, reconcile_rows
from quill.core.ai.answer_list import next_waiting
from quill.core.ai.conversation_changes_view import accepted_review_paths, change_file_row
from quill.core.ai.conversation_model import ConversationModel, Record, RecordKind, RecordState
from quill.core.ai.spoken_answer import spoken_delivery


class OutlineCategory(StrEnum):
    INSTRUCTION = "Instruction"
    PLAN = "Plan"
    STEPS = "Steps"
    COMMANDS = "Commands"
    QUESTIONS = "Questions and approvals"
    CHANGES = "Changes"
    ANSWER = "Answer"
    PROBLEMS = "Problems"
    NOTES = "Notes"


_KIND_CATEGORY = {
    RecordKind.PLAN: OutlineCategory.PLAN,
    RecordKind.STEP: OutlineCategory.STEPS,
    RecordKind.TOOL_CALL: OutlineCategory.STEPS,
    RecordKind.COMMAND: OutlineCategory.COMMANDS,
    RecordKind.FILE_CHANGE: OutlineCategory.CHANGES,
    RecordKind.QUESTION: OutlineCategory.QUESTIONS,
    RecordKind.APPROVAL: OutlineCategory.QUESTIONS,
    RecordKind.ANSWER: OutlineCategory.ANSWER,
    RecordKind.ERROR: OutlineCategory.PROBLEMS,
    RecordKind.LIMIT: OutlineCategory.PROBLEMS,
    RecordKind.NOTE: OutlineCategory.NOTES,
}


def category_for(record: Record) -> OutlineCategory:
    return OutlineCategory.INSTRUCTION if record.speaker == "You" else _KIND_CATEGORY[record.kind]


@dataclass(frozen=True, slots=True)
class OutlineNode:
    id: str
    parent_id: str | None
    turn: int
    label: str
    record_id: str | None = None


def turn_node_id(model: ConversationModel, number: int) -> str:
    return f"turn:{model.session.id}:{number}"


def _record_label(model: ConversationModel, record: Record) -> str:
    change = change_file_row(model, record.id)
    if change is not None:
        return change.label
    status = ""
    if record.kind in (RecordKind.QUESTION, RecordKind.APPROVAL):
        status = {
            RecordState.PENDING: " waiting",
            RecordState.DONE: " settled",
            RecordState.DECLINED: " declined",
        }[record.state]
    return f"{record.speaker or record.kind.value}{status}: {record.speech_text or '(empty)'}"


def outline_nodes(model: ConversationModel) -> tuple[OutlineNode, ...]:
    nodes: list[OutlineNode] = []
    newest = model.turns[-1].number if model.turns else None
    for turn in model.turns:
        tid = turn_node_id(model, turn.number)
        title = (
            "Before first turn"
            if turn.number == 0
            else (f"Turn {turn.number}: {spoken_delivery(turn.instruction) or '(no instruction)'}")
        )
        if any(
            row.state is RecordState.PENDING
            for row in turn.records
            if row.kind in (RecordKind.QUESTION, RecordKind.APPROVAL)
        ):
            title += ", Needs you"
        elif turn.number == newest:
            title += f", {model.session.state}"
        if accepted := len(accepted_review_paths(model, turn)):
            title += f", {accepted} file change{'s' if accepted != 1 else ''} approved"
        nodes.append(OutlineNode(tid, None, turn.number, title))
        grouped: dict[OutlineCategory, list[Record]] = {}
        for record in turn.records:
            grouped.setdefault(category_for(record), []).append(record)
        for category, records in grouped.items():
            gid = f"{tid}:category:{category.name.lower()}"
            nodes.append(OutlineNode(gid, tid, turn.number, str(category)))
            nodes.extend(
                OutlineNode(record.id, gid, turn.number, _record_label(model, record), record.id)
                for record in records
            )
    return tuple(nodes)


def initially_expanded_turn(model: ConversationModel) -> str | None:
    return turn_node_id(model, model.turns[-1].number) if model.turns else None


class OutlineProjection:
    def __init__(self, model: ConversationModel) -> None:
        self.model = model
        self.rows: tuple[OutlineNode, ...] = ()

    def refresh(self, *, focused_id: str = "") -> RowChanges[OutlineNode]:
        delta = reconcile_rows(self.rows, outline_nodes(self.model), focused_id=focused_id)
        self.rows = delta.rows
        return delta

    def waiting_record_id(self, after_id: str = "") -> str | None:
        return next_waiting(self.model, after_id)
