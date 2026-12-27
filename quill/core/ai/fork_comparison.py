"""Compare actual related source/fork answers, never a same-task benchmark."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256

from quill.core.ai.agent_fork import ForkContext, fork_is_current, prepare_fork, stable_turn
from quill.core.ai.conversation_model import (
    ConversationModel,
    RecordKind,
    RecordState,
    SessionState,
)
from quill.core.ai.fork_text_draft import fork_draft_text
from quill.core.ai.project import scrub
from quill.stability.redaction import redact_presenting_text, redact_text_for_bundle_with_stats

_MAX_ANSWER = 48_000
_MAX_TEXT = 6_000
_SETTLED = frozenset({SessionState.IDLE, SessionState.DONE})


def _hash(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def _settled(model: ConversationModel) -> bool:
    return model.session.state in _SETTLED and not any(
        record.state is RecordState.PENDING for record in model.records
    )


@dataclass(frozen=True, slots=True)
class ReviewedForkSource:
    """Only immutable identities and digests, never a stored raw answer or draft."""

    session_id: str
    turn: int
    record_id: str
    answer_digest: str
    instruction_digest: str
    context_digest: str
    context_records: tuple[str, ...]
    omitted_turns: int
    redacted: bool
    draft_digest: str
    draft_length: int


def capture_reviewed_source(
    model: ConversationModel, record_id: str, preview: ForkContext, draft: str
) -> ReviewedForkSource | None:
    """Called only after the actual owner approved the exact reviewed fork draft."""
    if not _settled(model) or not fork_is_current(model, preview):
        return None
    if draft != fork_draft_text(preview):
        return None
    try:
        row = model.record(record_id)
        turn = stable_turn(model, preview.turn)
        if (
            row.turn != turn.number
            or row.id not in preview.record_ids
            or row.kind is not RecordKind.ANSWER
            or row.state is not RecordState.DONE
            or not row.full_text.strip()
        ):
            return None
        return ReviewedForkSource(
            model.session.id,
            turn.number,
            row.id,
            _hash(row.full_text),
            _hash(turn.instruction),
            _hash(preview.text),
            preview.record_ids,
            preview.omitted_turns,
            preview.redacted,
            _hash(draft),
            len(draft),
        )
    except (KeyError, ValueError, UnicodeError):
        return None


@dataclass(frozen=True, slots=True)
class ForkLineage:
    source: ReviewedForkSource
    fork_session_id: str
    fork_engine: str

    @classmethod
    def bind_fresh(
        cls, reviewed: ReviewedForkSource, fork: ConversationModel
    ) -> ForkLineage | None:
        if (
            fork.session.id == reviewed.session_id
            or fork.session.state is not SessionState.IDLE
            or fork.turns
            or not fork.session.engine.strip()
        ):
            return None
        return cls(reviewed, fork.session.id, fork.session.engine)


@dataclass(frozen=True, slots=True)
class AnswerExcerpt:
    words: int
    text: str  # always sanitized, never the raw model text
    truncated: bool
    masked: bool


def _excerpt(text: str) -> AnswerExcerpt:
    if len(text) > _MAX_ANSWER or len(text.encode("utf-8")) > 192 * 1024:
        raise ValueError("An answer is too large for a bounded comparison.")
    safe, stats = redact_text_for_bundle_with_stats(
        scrub(redact_presenting_text(text)), line_cap=512
    )
    # Bound only after masking, so a long credential is never split before redaction.
    shortened = len(safe) > _MAX_TEXT or stats.lines_truncated > 0
    return AnswerExcerpt(
        len(text.split()), safe[:_MAX_TEXT] or "[Excerpt withheld]", shortened, safe != text
    )


@dataclass(frozen=True, slots=True)
class ForkComparison:
    source: AnswerExcerpt
    fork: AnswerExcerpt
    same_requested_words: bool

    @property
    def independent_benchmark(self) -> bool:
        return False

    def text(self) -> str:
        def section(label: str, value: AnswerExcerpt) -> str:
            notes = (
                " The redaction or display filter changed this excerpt." if value.masked else ""
            ) + (" Excerpt shortened." if value.truncated else "")
            return f"{label}: {value.words} words.{notes}\n{value.text}"

        return (
            "Related source and fork answers. The fork received the reviewed source context. "
            "This is not an independent same-task benchmark or comparable test evidence. "
            "No winner is chosen and nothing can be applied.\n\n"
            + (
                "The new request uses the same words as the source instruction. "
                if self.same_requested_words
                else "The fork uses different request wording. "
            )
            + "Both excerpts pass through local sensitive-text redaction. "
            "Review them privately; arbitrary personal prose may remain.\n\n"
            + section("Original selected answer", self.source)
            + "\n\n"
            + section("First actual fork answer", self.fork)
        )


def compare_related_fork(
    source: ConversationModel, fork: ConversationModel, lineage: ForkLineage
) -> ForkComparison:
    """Exact reviewed prefix and actual completed replies, no inferred baseline."""
    reviewed = lineage.source
    if (
        source is fork
        or source.session.id != reviewed.session_id
        or fork.session.id != lineage.fork_session_id
        or fork.session.engine != lineage.fork_engine
        or not _settled(source)
        or not _settled(fork)
    ):
        raise ValueError("Both exact source and fork conversations must still be settled.")
    preview = prepare_fork(source, reviewed.turn)
    try:
        selected = source.record(reviewed.record_id)
    except KeyError:
        raise ValueError("The selected source answer is no longer available.") from None
    if (
        selected.turn != reviewed.turn
        or selected.kind is not RecordKind.ANSWER
        or selected.state is not RecordState.DONE
        or _hash(selected.full_text) != reviewed.answer_digest
        or _hash(preview.text) != reviewed.context_digest
        or preview.record_ids != reviewed.context_records
        or preview.omitted_turns != reviewed.omitted_turns
        or preview.redacted != reviewed.redacted
        or _hash(fork_draft_text(preview)) != reviewed.draft_digest
    ):
        raise ValueError("The exact reviewed source context changed.")
    turn = stable_turn(fork, 1)
    if (
        len(turn.instruction) <= reviewed.draft_length
        or _hash(turn.instruction[: reviewed.draft_length]) != reviewed.draft_digest
    ):
        raise ValueError("The first sent fork message did not retain the exact reviewed context.")
    request = turn.instruction[reviewed.draft_length :].strip()
    if not request:
        raise ValueError("The first fork message needs its own explicit request.")
    answers = [
        row
        for row in turn.records
        if row.kind is RecordKind.ANSWER and row.state is RecordState.DONE and row.full_text.strip()
    ]
    if len(answers) != 1:
        raise ValueError("The first fork turn does not have one complete answer.")
    return ForkComparison(
        _excerpt(selected.full_text),
        _excerpt(answers[0].full_text),
        _hash(request) == reviewed.instruction_digest,
    )


@dataclass(frozen=True, slots=True)
class IndependentForkReply:
    """A first reply's bounded local excerpt and exact provenance."""

    reviewed: ReviewedForkSource
    session_id: str
    record_id: str
    prompt_digest: str
    answer_digest: str
    engine: str
    excerpt: AnswerExcerpt


def independent_fork_reply(
    source: ConversationModel, fork: ConversationModel, lineage: ForkLineage
) -> IndependentForkReply:
    """Require the same reviewed source plus precisely one text-only exchange."""
    result = compare_related_fork(source, fork, lineage)
    if len(fork.turns) != 1 or fork.changes:
        raise ValueError("Use a fresh fork with exactly one completed text reply.")
    turn = fork.turns[0]
    if turn.attachments or turn.mentions or len(turn.records) != 2:
        raise ValueError("The fork has more than one ordinary text exchange.")
    instruction, answer = turn.records
    if (
        instruction.kind is not RecordKind.NOTE
        or instruction.speaker != "You"
        or instruction.full_text != turn.instruction
        or instruction.state is not RecordState.DONE
        or answer.kind is not RecordKind.ANSWER
        or answer.state is not RecordState.DONE
    ):
        raise ValueError("The fork does not have the exact first text exchange.")
    return IndependentForkReply(
        lineage.source,
        fork.session.id,
        answer.id,
        _hash(turn.instruction),
        _hash(answer.full_text),
        fork.session.engine,
        result.fork,
    )


def independent_fork_text(first: IndependentForkReply, second: IndependentForkReply) -> str:
    """Read-only description: not a test or equality of hidden provider context."""
    if (
        first.session_id == second.session_id
        or first.reviewed != second.reviewed
        or first.prompt_digest != second.prompt_digest
    ):
        raise ValueError("Choose separate forks with the exact same first message.")

    def section(number: int, reply: IndependentForkReply) -> str:
        item = reply.excerpt
        notes = (" Recognized sensitive text masked." if item.masked else "") + (
            " Excerpt shortened." if item.truncated else ""
        )
        label = scrub(redact_presenting_text(reply.engine))
        return f"Reply {number}, {label}: {item.words} words.{notes}\n{item.text}"

    return (
        "Two independent named text replies to the same reviewed source context and "
        "first message. The provider system instructions can differ; this is not a "
        "test result, worktree comparison or benchmark. No winner is chosen and "
        "nothing is sent or applied. Review privately: personal prose may remain.\n\n"
        + section(1, first)
        + "\n\n"
        + section(2, second)
    )
