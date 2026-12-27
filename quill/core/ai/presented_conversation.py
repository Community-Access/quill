"""Read-only view boundary for Presenting; the sole authoritative model is unchanged."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import replace
from typing import Protocol

from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.conversation_model import (
    Change,
    CodeBlock,
    ConversationModel,
    ModelEvent,
    Record,
    Session,
    Turn,
)
from quill.core.ai.diff_review import DiffHunk

_HIDDEN = "a key, hidden"
_DIFF_HIDDEN = "Change text hidden while presenting."
_BEGIN = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----", re.I)
_END = re.compile(r"-----END [A-Z ]*PRIVATE KEY-----", re.I)


class ConversationReader(Protocol):
    """Shared formatter input: no mutation, resolution, store or provider authority."""

    @property
    def session(self) -> Session: ...
    @property
    def turns(self) -> tuple[Turn, ...]: ...
    @property
    def records(self) -> tuple[Record, ...]: ...
    @property
    def changes(self) -> tuple[Change, ...]: ...
    def change_for(self, record_id: str) -> Change | None: ...
    def record(self, record_id: str) -> Record: ...
    def messages(self) -> list[tuple[str, str]]: ...
    def code_blocks(self) -> tuple[CodeBlock, ...]: ...
    def subscribe(self, subscriber: Callable[[ModelEvent], None]) -> Callable[[], None]: ...


class PresentedConversation:
    """One non-authoritative read interface, projected directly from the current model.

    Create only after the owning host has cleared every raw visible/hidden
    view cache, clipboard/export and speech/history route. The read boundary
    cannot make an unregistered surface safe. Never use its data for edits,
    permission decisions, tool paths, persisted sessions, or source context.
    """

    def __init__(self, model: ConversationModel, *, enabled: bool) -> None:
        self._source = model
        self.policy = Presenting(enabled)
        self._raw_cache: tuple[Record, ...] = ()
        self._safe_cache: tuple[Record, ...] = ()
        self._by_id: dict[str, tuple[Record, Record]] = {}

    @property
    def session(self) -> Session:
        session = self._source.session
        if not self.policy.enabled:
            return session
        return replace(
            session,
            # Session titles can be shortened derivatives of a secret-bearing
            # first instruction. Do not display the derivative in this mode.
            title="Session title hidden while presenting" if session.title else "",
            folder_or_document="Location hidden while presenting"
            if session.folder_or_document
            else "",
            engine=self.policy.text(session.engine),
        )

    @property
    def records(self) -> tuple[Record, ...]:
        if not self.policy.enabled:
            return self._source.records
        raw_records = self._source.records
        if raw_records == self._raw_cache:
            return self._safe_cache
        result: list[Record] = []
        inside_key = False
        for record in raw_records:
            # PEM output can arrive in multiple records. Mask the whole
            # overlapping record, not just the line where a marker occurred.
            # Every derivative is rebuilt or removed, never a secret fragment.
            text = record.full_text
            markers = sorted(
                [(match.start(), True) for match in _BEGIN.finditer(text)]
                + [(match.start(), False) for match in _END.finditer(text)]
            )
            if inside_key or markers:
                hidden = self.policy.record(replace(record, full_text=_HIDDEN))
                result.append(
                    replace(
                        hidden,
                        summary=_HIDDEN,
                        speech_text=_HIDDEN,
                        braille_text=_HIDDEN,
                        classic_text=_HIDDEN if record.classic_text is not None else None,
                    )
                )
            else:
                result.append(self.policy.record(record))
            if markers:
                inside_key = markers[-1][1]
        self._raw_cache = raw_records
        self._safe_cache = tuple(result)
        self._by_id = {raw.id: (raw, safe) for raw, safe in zip(raw_records, result, strict=True)}
        return self._safe_cache

    def record(self, record_id: str) -> Record:
        raw = self._source.record(record_id)
        if not self.policy.enabled:
            return raw
        # ConversationModel only appends or updates record state, never rewrites
        # earlier text. A deliberately reset model needs a new reader instance.
        pair = self._by_id.get(record_id)
        if pair is not None and pair[0] is raw:
            return pair[1]
        _ = self.records
        return self._by_id[record_id][1]

    @property
    def turns(self) -> tuple[Turn, ...]:
        if not self.policy.enabled:
            return self._source.turns
        projected = {record.id: record for record in self.records}
        return tuple(
            replace(
                turn,
                instruction=next(
                    (
                        projected[record.id].full_text
                        for record in turn.records
                        if record.speaker == "You"
                    ),
                    self.policy.text(turn.instruction),
                ),
                attachments=tuple("Attachment hidden while presenting" for _ in turn.attachments),
                mentions=tuple("Mention hidden while presenting" for _ in turn.mentions),
                records=tuple(projected[record.id] for record in turn.records),
            )
            for turn in self._source.turns
        )

    @staticmethod
    def _hidden_hunk(hunk: DiffHunk) -> DiffHunk:
        # Separate word and spacing fragments can contain pieces of a key
        # even if no single fragment matches a redaction regex. Preserve
        # geometry and acceptance indices, but no actionable patch text.
        return replace(
            hunk,
            old_lines=tuple(_DIFF_HIDDEN for _ in hunk.old_lines),
            new_lines=tuple(_DIFF_HIDDEN for _ in hunk.new_lines),
            word_changes=(),
            spacing_edits=(),
        )

    def _change(self, change: Change) -> Change:
        if not self.policy.enabled:
            return change
        return replace(
            change,
            path=self.policy.text(change.path),
            hunks=tuple(self._hidden_hunk(hunk) for hunk in change.hunks),
        )

    @property
    def changes(self) -> tuple[Change, ...]:
        return tuple(self._change(change) for change in self._source.changes)

    def change_for(self, record_id: str) -> Change | None:
        change = self._source.change_for(record_id)
        return self._change(change) if change is not None else None

    def messages(self) -> list[tuple[str, str]]:
        return [(record.speaker, record.full_text) for record in self.records if record.speaker]

    def code_blocks(self) -> tuple[CodeBlock, ...]:
        if not self.policy.enabled:
            return self._source.code_blocks()
        source_records = {record.id: record for record in self._source.records}
        safe_records = {record.id: record for record in self.records}
        # Original code may contain an isolated fragment from a larger masked
        # record; never re-extract or display that fragment independently.
        return tuple(
            replace(
                block,
                language=self.policy.text(block.language),
                text=_HIDDEN
                if (
                    safe_records[block.record_id].full_text
                    != source_records[block.record_id].full_text
                )
                else self.policy.text(block.text),
            )
            for block in self._source.code_blocks()
        )

    def subscribe(self, subscriber: Callable[[ModelEvent], None]) -> Callable[[], None]:
        # Model events carry only stable IDs and enum state, never raw text.
        return self._source.subscribe(subscriber)


def presented_reader(model: ConversationModel, *, enabled: bool) -> ConversationReader:
    """Return actual original model when off, non-authoritative reader when on."""
    return PresentedConversation(model, enabled=True) if enabled else model
