"""Read-only model-backed file review projections; approval is not proof of a write."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from quill.core.ai.conversation_model import Change, ConversationModel, Turn
from quill.core.ai.diff_review import DiffHunk


class DiffStyle(StrEnum):
    WORDS = "In words"
    SYMBOLS = "In symbols"
    BEFORE_AFTER = "Before and after"


@dataclass(frozen=True, slots=True)
class ChangeFileRow:
    id: str
    label: str


@dataclass(frozen=True, slots=True)
class ChangeHunkRow:
    id: str
    record_id: str
    hunk_index: int
    label: str


def _decision(change: Change, index: int | None = None) -> str:
    if index is not None and index < len(change.accepted_hunks):
        return "Accepted for application" if change.accepted_hunks[index] else "Declined"
    if change.accepted is True:
        return "Accepted for application"
    if change.accepted is False:
        return "Declined"
    if change.accepted_hunks and any(change.accepted_hunks):
        return "Partially accepted for application"
    return "Proposed"


def change_file_row(model: ConversationModel, identity: str) -> ChangeFileRow | None:
    change = model.change_for(identity)
    if change is None:
        return None
    return ChangeFileRow(
        identity,
        f"{change.path}: {change.kind}, {_decision(change)}. {len(change.hunks)} review hunks.",
    )


def change_file_rows(
    model: ConversationModel, *, turn: int | None = None
) -> tuple[ChangeFileRow, ...]:
    if turn is None:
        if not model.turns:
            return ()
        turn = model.turns[-1].number
    return tuple(
        row
        for record in model.records
        if record.turn == turn
        if (row := change_file_row(model, record.id)) is not None
    )


def change_hunk_rows(model: ConversationModel, identity: str) -> tuple[ChangeHunkRow, ...]:
    change = model.change_for(identity)
    if change is None:
        return ()
    return tuple(
        ChangeHunkRow(
            f"{identity}:hunk:{n}", identity, n, f"{hunk.describe()} {_decision(change, n)}."
        )
        for n, hunk in enumerate(change.hunks)
    )


def accepted_review_paths(model: ConversationModel, turn: Turn) -> set[str]:
    return {
        change.path
        for record in turn.records
        if (change := model.change_for(record.id)) is not None
        and (change.accepted is True or any(change.accepted_hunks))
    }


def _hunk_text(hunk: DiffHunk, style: DiffStyle) -> str:
    if style is DiffStyle.WORDS:
        return "\n".join(hunk.detail_lines())
    if style is DiffStyle.SYMBOLS:
        return "\n".join([
            hunk.describe(),
            *("- " + line for line in hunk.old_lines),
            *("+ " + line for line in hunk.new_lines),
        ])
    return (
        "Before:\n"
        + ("\n".join(hunk.old_lines) if hunk.old_lines else "(none)")
        + "\n\nAfter:\n"
        + ("\n".join(hunk.new_lines) if hunk.new_lines else "(none)")
    )


def review_hunk(
    model: ConversationModel, identity: str, hunk_index: int, style: DiffStyle = DiffStyle.WORDS
) -> str:
    change = model.change_for(identity)
    if change is None or not 0 <= hunk_index < len(change.hunks):
        raise KeyError((identity, hunk_index))
    return (
        f"{change.path}. {_decision(change, hunk_index)}.\n"
        f"{_hunk_text(change.hunks[hunk_index], style)}"
    )
