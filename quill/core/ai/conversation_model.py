"""One provider-neutral conversation store for all agent looks (#5209).

Only the UI thread owns a window's model; worker callbacks reach it through
the existing UI bridges. Immutable snapshots and stable identities keep a
reader's position independent of appends. The model does not render, announce,
call the engine, or authorize an action.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from quill.core.ai.diff_review import DiffHunk
from quill.core.ai.events import RefusalReason
from quill.core.ai.spoken_answer import speakable_line, spoken_delivery


class SessionState(StrEnum):
    NEEDS_YOU = "Needs you"
    WORKING = "Working"
    IDLE = "Idle"
    DONE = "Done"
    STOPPED = "Stopped"
    AT_LIMIT = "At a limit"


class RecordKind(StrEnum):
    PLAN = "Plan"
    STEP = "Step"
    TOOL_CALL = "ToolCall"
    COMMAND = "Command"
    FILE_CHANGE = "FileChange"
    QUESTION = "Question"
    APPROVAL = "Approval"
    ANSWER = "Answer"
    ERROR = "Error"
    LIMIT = "Limit"
    NOTE = "Note"


class RecordState(StrEnum):
    PENDING = "pending"
    DONE = "done"
    DECLINED = "declined"


class EventKind(StrEnum):
    APPENDED = "appended"
    UPDATED = "updated"
    STATE_CHANGED = "state_changed"


@dataclass(frozen=True, slots=True)
class Session:
    id: str = field(default_factory=lambda: uuid4().hex)
    title: str = ""
    folder_or_document: str = ""
    engine: str = ""
    state: SessionState = SessionState.IDLE
    last_active: datetime = field(default_factory=lambda: datetime.now(UTC))
    unread_count: int = 0


@dataclass(frozen=True, slots=True)
class Record:
    id: str
    turn: int
    kind: RecordKind
    summary: str
    full_text: str
    speech_text: str
    braille_text: str
    state: RecordState
    speaker: str = ""
    # Classic has intentionally different rendering from speech and the full
    # answer. None denotes an event not displayed in today's transcript.
    classic_text: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    refusal_reason: RefusalReason | None = None


@dataclass(frozen=True, slots=True)
class Turn:
    number: int
    instruction: str
    attachments: tuple[str, ...] = ()
    mentions: tuple[str, ...] = ()
    records: tuple[Record, ...] = ()


@dataclass(frozen=True, slots=True)
class CodeBlock:
    language: str
    line_count: int
    text: str
    turn: int
    record_id: str


@dataclass(frozen=True, slots=True)
class Change:
    path: str
    kind: str
    hunks: tuple[DiffHunk, ...]
    accepted: bool | None = None
    accepted_hunks: tuple[bool, ...] = ()


@dataclass(frozen=True, slots=True)
class ModelEvent:
    kind: EventKind
    record_ids: tuple[str, ...] = ()


Subscriber = Callable[[ModelEvent], None]
_FENCE = re.compile(r"^\s*(`{3,}|~{3,})\s*([\w+#.-]*)\s*$")


class ConversationModel:
    """Mutable owner of immutable records, with fine-grained subscriptions."""

    def __init__(self, session: Session | None = None) -> None:
        self.session = session or Session()
        self._turns: list[Turn] = []
        self._locations: dict[str, tuple[int, int]] = {}
        self._subscribers: list[Subscriber] = []
        self._changes: dict[str, Change] = {}

    @property
    def turns(self) -> tuple[Turn, ...]:
        return tuple(self._turns)

    @property
    def records(self) -> tuple[Record, ...]:
        return tuple(record for turn in self._turns for record in turn.records)

    @property
    def changes(self) -> tuple[Change, ...]:
        return tuple(self._changes.values())

    def change_for(self, record_id: str) -> Change | None:
        return self._changes.get(record_id)

    def set_changes(self, record_id: str, change: Change) -> None:
        self.record(record_id)  # reject a foreign identity
        self._changes[record_id] = change
        self._notify(ModelEvent(EventKind.UPDATED, (record_id,)))

    def record(self, record_id: str) -> Record:
        turn, index = self._locations[record_id]
        return self._turns[turn].records[index]

    def subscribe(self, subscriber: Subscriber) -> Callable[[], None]:
        self._subscribers.append(subscriber)

        def unsubscribe() -> None:
            if subscriber in self._subscribers:
                self._subscribers.remove(subscriber)

        return unsubscribe

    def _notify(self, event: ModelEvent) -> None:
        for subscriber in tuple(self._subscribers):
            subscriber(event)

    def set_state(self, state: SessionState) -> None:
        if state != self.session.state:
            self.session = replace(self.session, state=state, last_active=datetime.now(UTC))
            self._notify(ModelEvent(EventKind.STATE_CHANGED))

    def start_turn(
        self,
        instruction: str,
        *,
        attachments: tuple[str, ...] = (),
        mentions: tuple[str, ...] = (),
        classic_text: str | None = None,
    ) -> Record:
        self._turns.append(
            Turn(
                (self._turns[-1].number + 1 if self._turns else 1),
                instruction,
                attachments,
                mentions,
            )
        )
        return self.append(RecordKind.NOTE, instruction, speaker="You", classic_text=classic_text)

    def append(
        self,
        kind: RecordKind,
        text: str,
        *,
        speaker: str = "",
        classic_text: str | None = None,
        state: RecordState = RecordState.DONE,
        change: Change | None = None,
        refusal_reason: RefusalReason | None = None,
    ) -> Record:
        if not self._turns:
            self._turns.append(Turn(0, ""))  # welcome or other pre-turn events
        turn = self._turns[-1]
        # A preliminary turn is numbered zero; first instruction is always one.
        record = self._make_record(
            f"{self.session.id}:{len(self._locations) + 1}",
            turn.number,
            kind,
            text,
            speaker,
            classic_text,
            state,
            refusal_reason=refusal_reason
            if kind is RecordKind.TOOL_CALL
            and state is RecordState.DECLINED
            and isinstance(refusal_reason, RefusalReason)
            else None,
        )
        self._locations[record.id] = (len(self._turns) - 1, len(turn.records))
        self._turns[-1] = replace(turn, records=(*turn.records, record))
        if change is not None:
            self._changes[record.id] = change
        self.session = replace(self.session, last_active=datetime.now(UTC))
        self._notify(ModelEvent(EventKind.APPENDED, (record.id,)))
        return record

    @staticmethod
    def _make_record(
        record_id: str,
        turn: int,
        kind: RecordKind,
        text: str,
        speaker: str,
        classic_text: str | None,
        state: RecordState,
        refusal_reason: RefusalReason | None = None,
    ) -> Record:
        summary = " ".join(text.split())
        speech = spoken_delivery(text)
        braille = speakable_line(text)
        if len(braille) > 120:
            braille = braille[:117] + "..."
        return Record(
            record_id,
            turn,
            kind,
            summary,
            text,
            speech,
            braille,
            state,
            speaker,
            classic_text,
            refusal_reason=refusal_reason,
        )

    def update(self, record_id: str, *, state: RecordState) -> None:
        record = self.record(record_id)
        if state == record.state:
            return
        turn, index = self._locations[record_id]
        rows = list(self._turns[turn].records)
        rows[index] = replace(record, state=state)
        self._turns[turn] = replace(self._turns[turn], records=tuple(rows))
        self._notify(ModelEvent(EventKind.UPDATED, (record_id,)))

    def open_request(self, kind: RecordKind, text: str) -> Record:
        """The actual UI/broker request, not a guessed match on event text."""
        if kind not in (RecordKind.QUESTION, RecordKind.APPROVAL):
            raise ValueError("A waiting request must be a question or approval.")
        record = self.append(kind, text, state=RecordState.PENDING)
        self.set_state(SessionState.NEEDS_YOU)
        return record

    def resolve_request(self, record_id: str, *, accepted: bool) -> None:
        if self.record(record_id).state != RecordState.PENDING:
            return  # Stop or another response already settled this identity.
        if not accepted:
            change = self.change_for(record_id)
            if change is not None and change.accepted is None:
                self.set_changes(
                    record_id,
                    replace(
                        change, accepted=False, accepted_hunks=tuple(False for _ in change.hunks)
                    ),
                )
        self.update(record_id, state=RecordState.DONE if accepted else RecordState.DECLINED)
        if self.session.state == SessionState.NEEDS_YOU and not any(
            row.state == RecordState.PENDING for row in self.records
        ):
            self.set_state(SessionState.WORKING)

    def withdraw_pending(self) -> None:
        for row in self.records:
            if row.state == RecordState.PENDING:
                self.resolve_request(row.id, accepted=False)

    def finish(self, status: str, *, error: bool = False) -> None:
        self.withdraw_pending()
        if status == "paused":
            state = SessionState.AT_LIMIT
        elif error or status in ("cancelled", "stopped", "incomplete", "error"):
            state = SessionState.STOPPED
        else:
            state = SessionState.DONE
        self.set_state(state)

    def messages(self) -> list[tuple[str, str]]:
        return [(record.speaker, record.full_text) for record in self.records if record.speaker]

    def code_blocks(self) -> tuple[CodeBlock, ...]:
        blocks: list[CodeBlock] = []
        for record in self.records:
            lines: list[str] | None = None
            marker = language = ""
            for line in record.full_text.splitlines():
                fence = _FENCE.match(line)
                if lines is None:
                    if fence:
                        marker, language = fence.groups()
                        lines = []
                elif (
                    fence
                    and fence[1][0] == marker[0]
                    and len(fence[1]) >= len(marker)
                    and not fence[2]
                ):
                    blocks.append(
                        CodeBlock(language, len(lines), "\n".join(lines), record.turn, record.id)
                    )
                    lines = None
                else:
                    lines.append(line)
            if lines is not None:
                blocks.append(
                    CodeBlock(language, len(lines), "\n".join(lines), record.turn, record.id)
                )
        return tuple(blocks)
