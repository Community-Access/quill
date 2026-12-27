"""Bounded, ephemeral search of one already-open task's recorded conversation."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.conversation_model import ConversationModel, Record
from quill.core.ai.spoken_answer import speakable_answer

MAX_RECORDS = 1500
MAX_PER_TASK = 300
MAX_TASKS = 30
MAX_RESULTS = 80
MAX_TEXT = 6000
MAX_FINGERPRINT_TEXT = 65536
MAX_QUERY = 128


def query_text(query: str) -> str:
    return " ".join(query.split()).casefold()


def record_fingerprint(record: Record) -> str:
    """No content is written to disk; discriminate exact current immutable record."""
    digest = hashlib.sha256()
    for value in (
        record.id,
        str(record.turn),
        str(record.kind),
        str(record.state),
        record.full_text,
    ):
        raw = value.encode("utf-8", errors="surrogatepass")
        digest.update(len(raw).to_bytes(8, "big"))
        digest.update(raw)
    return digest.hexdigest()


def _safe(text: str) -> tuple[str, bool]:
    # Bound work before redaction. Never display a cut-off final token.
    truncated = len(text) > MAX_TEXT
    if truncated:
        prefix = text[:MAX_TEXT]
        words = prefix.rsplit(None, 1)
        text = words[0] if len(words) > 1 else ""
    text = Presenting(enabled=True).text(text)
    return " ".join(speakable_answer(text).split()), truncated


def _snippet(text: str, needle: str) -> str:
    index = max(0, text.casefold().find(needle))
    start = max(0, min(index, len(text)) - 55)
    end = min(len(text), start + 180)
    return ("... " if start else "") + text[start:end] + (" ..." if end < len(text) else "")


@dataclass(frozen=True, slots=True)
class RecordMatch:
    session_id: str
    record_id: str
    turn: int
    fingerprint: str
    label: str


@dataclass(frozen=True, slots=True)
class ModelMatches:
    matches: tuple[RecordMatch, ...]
    scanned: int
    limited: bool


def search_model(
    model: ConversationModel,
    query: str,
    *,
    task_number: int,
    record_limit: int = MAX_PER_TASK,
    result_limit: int = MAX_RESULTS,
) -> ModelMatches:
    """Read actual records in newest-first order; never invent branch or PR metadata."""
    needle = query_text(query)
    if not 2 <= len(needle) <= MAX_QUERY or record_limit <= 0 or result_limit <= 0:
        return ModelMatches((), 0, True)
    title, title_cut = _safe(model.session.title)
    project, project_cut = _safe(model.session.folder_or_document)
    metadata_text = title if needle in title.casefold() else project
    metadata_hit = needle in metadata_text.casefold()
    task_label = f"Task {task_number}, {title[:120] or 'Open task'}"
    hits: list[RecordMatch] = []
    metadata: RecordMatch | None = None
    scanned = 0
    limited = title_cut or project_cut
    for turn in reversed(model.turns):
        for row in reversed(turn.records):
            if scanned >= record_limit or len(hits) >= result_limit:
                return ModelMatches(tuple(hits or ([metadata] if metadata else [])), scanned, True)
            scanned += 1
            if len(row.full_text) > MAX_FINGERPRINT_TEXT:
                limited = True
                continue
            body, cut = _safe(row.full_text)
            limited = limited or cut
            if not body:
                continue
            prefix = f"{task_label}, turn {row.turn}"
            if needle in body.casefold():
                hits.append(
                    RecordMatch(
                        model.session.id,
                        row.id,
                        row.turn,
                        record_fingerprint(row),
                        f"{prefix}: {_snippet(body, needle)}",
                    )
                )
            elif metadata_hit and metadata is None:
                metadata = RecordMatch(
                    model.session.id,
                    row.id,
                    row.turn,
                    record_fingerprint(row),
                    f"{prefix}, task or project match: {_snippet(metadata_text, needle)}. "
                    f"Recorded message: {_snippet(body, '')}",
                )
    return ModelMatches(tuple(hits or ([metadata] if metadata else [])), scanned, limited)
