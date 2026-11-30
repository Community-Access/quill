"""ReviewSession: orchestrates the F7 spelling review workflow.

Owns all mutable review state. Never imports wx. The dialog passes callbacks
for editor reads/writes and dictionary persistence.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from quill.core.spell_dictionaries import remove_word_from_scope
from quill.core.spellcheck import (
    Misspelling,
    add_word_to_scope,
    rank_misspellings_by_frequency,
    suggest_words,
)
from quill.core.spelling.context_builder import build_context
from quill.core.spelling.models import (
    ActionKind,
    ReviewCounters,
    SpellingIssue,
)
from quill.core.spelling.paragraph_context import normalize_context_mode, paragraph_context


@dataclass
class _UndoRecord:
    kind: ActionKind
    word: str
    replacement: str = ""
    doc_start: int = 0
    doc_end_before: int = 0
    doc_end_after: int = 0
    all_ranges: list[tuple[int, int, int, str]] = field(default_factory=list)
    scope: str = ""
    document_path: Path | None = None
    project_root: Path | None = None
    personal_dir: Path | None = None
    # ignored_once: position that was skipped
    ignored_pos: int = -1
    # ignored_all: the word added to session ignore set
    ignored_word: str = ""


class ReviewSession:
    """Stateful controller for a single F7 spelling review pass.

    All position arithmetic is relative to the current live text, which the
    session maintains as a private copy. The dialog is responsible for keeping
    the editor in sync by calling ``apply_change`` and friends and using the
    returned (start, old_end, replacement) tuples to drive ``editor.Replace``.
    """

    def __init__(
        self,
        text: str,
        dictionary: set[str],
        scope_start: int = 0,
        scope_end: int | None = None,
        ranked: bool = False,
        ignores: object | None = None,
        start_at: int | None = None,
        wrap: bool = False,
        context_mode: str = "sentence",
        filename: str | Path | None = None,
    ) -> None:
        self._text = text
        #: The document's file name: it decides what is read at all -- web
        #: addresses never, and in code only the strings and comments
        #: (quill.core.spellcheck_spans).
        self._filename = filename
        #: ``spell_review_context_mode``: the Context field shows the sentence
        #: and its neighbours, or the whole paragraph.
        self._context_mode = normalize_context_mode(context_mode)
        self._dictionary = dictionary
        self._scope_start = scope_start
        self._scope_end = scope_end if scope_end is not None else len(text)
        # Kurzweil-1000-style ranked spelling (community feature request):
        # the guided review walks issues most-frequent-word-first instead of
        # document order. Re-applied on every _rescan(), which runs after
        # every action -- so as Change All clears the current top offender,
        # the next most-frequent word naturally rises to the front instead of
        # the ranking going stale mid-session.
        self._ranked = ranked
        #: The words this window has already been told to skip, from outside
        #: this session. Every other route honours them -- the live check,
        #: Ctrl+F7, the word-at-cursor menu -- and F7 did not, so a word
        #: somebody had deliberately ignored was the first thing the review
        #: stopped on (bad.md S6). Duck-typed on ``skips(text, item)`` so the
        #: session stays wx-free and either editor's list fits.
        self._ignores = ignores
        #: Where the review begins, which is the caret rather than the top of
        #: the document when the caller passes one. Word has started F7 at the
        #: insertion point since it had an F7, and for somebody working in the
        #: middle of a long document the alternative is being walked back
        #: through everything they already checked (bad.md S7, rule 1).
        self._start_at = None if start_at is None else max(scope_start, int(start_at))
        #: Whether reaching the end comes back round to the beginning. The
        #: setting ``spell_review_wrap_to_beginning`` has been documented, and
        #: shipped, and read by nothing at all -- there was no "end" for it to
        #: happen at, because the review always started from the top. Giving it
        #: a start gave it a meaning.
        self._wrap = bool(wrap)
        #: True once the wrap has happened, so it happens once and the prompt
        #: is said once.
        self._wrapped = False
        self._session_ignores: set[str] = set()
        self._ignored_once_positions: set[int] = set()
        self._counters = ReviewCounters()
        self._undo_stack: list[_UndoRecord] = []
        self._issues: list[Misspelling] = []
        self._current_idx: int = 0
        self._rescan(advance_past=None)

    def set_ranked(self, ranked: bool) -> None:
        """Re-order the remaining issues, mid-review, without losing progress.

        Ranked and document order were two commands opening the same dialog
        until 2026-09-16 -- ``_open_spelling_review(ranked=False/True)`` --
        which is one verb registered twice, the shape that already let
        ``keep_unique_lines`` and ``blockquote`` drift from their twins
        (bad.md 7.1). It is now a checkbox, and a checkbox has to work while
        the dialog is open.

        Cheap because ``_rescan`` already re-applies the ordering after every
        action, so the ranking cannot go stale mid-session; flipping the flag
        and re-scanning is the whole change. Counters, session ignores and the
        undo stack are untouched: what was corrected stays corrected.
        """
        if bool(ranked) == self._ranked:
            return
        self._ranked = bool(ranked)
        self._rescan(advance_past=None)

    def is_ranked(self) -> bool:
        return self._ranked

    # ------------------------------------------------------------------
    # Public read API
    # ------------------------------------------------------------------

    def current(self) -> SpellingIssue | None:
        if self._current_idx >= len(self._issues):
            return None
        m = self._issues[self._current_idx]
        if self._context_mode == "paragraph":
            ctx, ws, we = paragraph_context(self._text, m.start, m.end)
        else:
            ctx, ws, we = build_context(self._text, m.start, m.end)
        suggs = tuple(suggest_words(m.word, self._dictionary))
        return SpellingIssue(
            word=m.word,
            doc_start=m.start,
            doc_end=m.end,
            context_text=ctx,
            context_word_start=ws,
            context_word_end=we,
            suggestions=suggs,
        )

    def total(self) -> int:
        return len(self._issues)

    def position(self) -> int:
        """1-based index of the current issue."""
        return self._current_idx + 1

    def can_undo(self) -> bool:
        return bool(self._undo_stack)

    def should_wrap(self) -> bool:
        """True when the review has run out *after* the caret but not before it.

        Asked by the dialog between issues. Answering yes means: say the wrap
        prompt, call :meth:`wrap_to_beginning`, and carry on. The session does
        not announce anything itself -- it has no voice, and a wx-free core
        earning one is how a core stops being wx-free.
        """
        if not self._wrap or self._wrapped or self._start_at is None:
            return False
        if self._current_idx < len(self._issues):
            return False
        return any(m.start < self._start_at for m in self._issues_before_start())

    def wrap_to_beginning(self) -> None:
        """Come back round to the top and carry on. Once per review."""
        if self._wrapped:
            return
        self._wrapped = True
        self._start_at = None
        self._rescan(advance_past=None)
        self._current_idx = 0

    def _issues_before_start(self) -> list[Misspelling]:
        """Every issue in scope, including the ones the caret start held back.

        Annotated ``list[object]`` until 2026-09-18, which made ``should_wrap``
        the one mypy error in quill/core: it reads ``m.start`` off each item,
        and ``object`` has no such attribute. The list was always Misspellings;
        only the annotation said otherwise.
        """
        from quill.core.spellcheck import list_misspellings as _lm

        return [
            m
            for m in _lm(self._text, self._dictionary, filename=self._filename)
            if self._scope_start <= m.start < self._scope_end
            and m.word.lower() not in self._session_ignores
            and m.start not in self._ignored_once_positions
            and not self._externally_ignored(m)
        ]

    def is_complete(self) -> bool:
        return self._current_idx >= len(self._issues)

    def get_counters(self) -> ReviewCounters:
        c = self._counters
        return ReviewCounters(
            reviewed=c.reviewed,
            changed=c.changed,
            changed_all=c.changed_all,
            ignored_once=c.ignored_once,
            ignored_all=c.ignored_all,
            added_to_dict=c.added_to_dict,
        )

    # ------------------------------------------------------------------
    # Actions — each returns a list of (start, old_end, replacement)
    # tuples the dialog must apply to the editor, in order.
    # ------------------------------------------------------------------

    def apply_change(self, replacement: str) -> list[tuple[int, int, str]]:
        """Replace the current occurrence with *replacement*."""
        m = self._issues[self._current_idx]
        old_start, old_end, old_word = m.start, m.end, m.word
        new_end = old_start + len(replacement)
        delta = len(replacement) - (old_end - old_start)

        self._text = self._text[:old_start] + replacement + self._text[old_end:]
        self._scope_end += delta
        self._shift_ignored_positions(old_start, delta)

        self._undo_stack.append(
            _UndoRecord(
                kind=ActionKind.CHANGE,
                word=old_word,
                replacement=replacement,
                doc_start=old_start,
                doc_end_before=old_end,
                doc_end_after=new_end,
            )
        )
        self._counters.changed += 1
        self._counters.reviewed += 1

        self._rescan(advance_past=old_start)
        return [(old_start, old_end, replacement)]

    def apply_change_all(self, replacement: str) -> list[tuple[int, int, str]]:
        """Replace every remaining in-scope occurrence of the current word."""
        m = self._issues[self._current_idx]
        target_word = m.word
        target_lower = target_word.lower()

        # Collect all in-scope positions matching this word (forward order).
        from quill.core.spellcheck import list_misspellings as _lm

        all_ms = [
            x
            for x in _lm(self._text, self._dictionary, filename=self._filename)
            if self._scope_start <= x.start < self._scope_end and x.word.lower() == target_lower
        ]

        ranges_applied: list[tuple[int, int, str]] = []
        undo_ranges: list[tuple[int, int, int, str]] = []

        # Apply in reverse to preserve earlier positions.
        cumulative_delta = 0
        for x in reversed(all_ms):
            repl = _case_match(x.word, replacement)
            new_end = x.start + len(repl)
            delta = len(repl) - (x.end - x.start)
            self._text = self._text[: x.start] + repl + self._text[x.end :]
            self._scope_end += delta
            self._shift_ignored_positions(x.start, delta)
            undo_ranges.append((x.start, x.end, new_end, x.word))
            ranges_applied.append((x.start, x.end, repl))
            cumulative_delta += delta

        self._undo_stack.append(
            _UndoRecord(
                kind=ActionKind.CHANGE_ALL,
                word=target_word,
                replacement=replacement,
                all_ranges=undo_ranges,
            )
        )
        self._counters.changed_all += len(all_ms)
        self._counters.reviewed += 1

        self._rescan(advance_past=None)
        return list(reversed(ranges_applied))  # forward order for editor

    def apply_ignore_once(self) -> None:
        """Skip the current occurrence without adding the word to any ignore set."""
        m = self._issues[self._current_idx]
        self._ignored_once_positions.add(m.start)
        self._undo_stack.append(
            _UndoRecord(
                kind=ActionKind.IGNORE_ONCE,
                word=m.word,
                ignored_pos=m.start,
            )
        )
        self._counters.ignored_once += 1
        self._counters.reviewed += 1
        self._current_idx += 1

    def apply_ignore_all(self) -> None:
        """Ignore all occurrences of the current word for the rest of the session."""
        m = self._issues[self._current_idx]
        word_lower = m.word.lower()
        self._session_ignores.add(word_lower)
        self._undo_stack.append(
            _UndoRecord(
                kind=ActionKind.IGNORE_ALL,
                word=m.word,
                ignored_word=word_lower,
            )
        )
        self._counters.ignored_all += 1
        self._counters.reviewed += 1
        self._rescan(advance_past=None)

    def add_to_dict(
        self,
        scope: str,
        document_path: Path | None,
        project_root: Path | None,
        personal_dir: Path | None = None,
    ) -> None:
        """Add the current word to the named dictionary scope.

        *personal_dir* because this is shared by two editors that keep separate
        data folders. Without it ``add_word_to_scope`` falls back to QUILL's,
        so F7's "Add to Dictionary" in QUILL Lite grew a Quill folder under
        ``%APPDATA%`` on a machine that had never had QUILL installed -- and the word
        was flagged again next session, because QUILL Lite reads its own
        (bad.md S1). QUILL Lite's other two add routes passed the right folder
        all along; only the review dialog did not.
        """
        m = self._issues[self._current_idx]
        add_word_to_scope(m.word, scope, document_path, project_root, personal_dir)
        # Also add to the in-memory dictionary so the session respects it.
        self._dictionary.add(m.word.lower())
        self._undo_stack.append(
            _UndoRecord(
                kind=ActionKind.ADD_TO_DICT,
                word=m.word,
                scope=scope,
                document_path=document_path,
                project_root=project_root,
                personal_dir=personal_dir,
            )
        )
        self._counters.added_to_dict += 1
        self._counters.reviewed += 1
        self._rescan(advance_past=None)

    def undo_last(self) -> list[tuple[int, int, str]]:
        """Undo the most recent action. Returns editor replace tuples (forward order)."""
        if not self._undo_stack:
            return []
        rec = self._undo_stack.pop()

        if rec.kind == ActionKind.CHANGE:
            # Restore original at replacement position.
            start, old_end_after, old_word = rec.doc_start, rec.doc_end_after, rec.word
            self._text = self._text[:start] + old_word + self._text[old_end_after:]
            delta = len(old_word) - (old_end_after - start)
            self._scope_end += delta
            self._shift_ignored_positions(start, delta)
            self._counters.changed -= 1
            self._counters.reviewed -= 1
            self._rescan(advance_past=None)
            return [(start, old_end_after, old_word)]

        if rec.kind == ActionKind.CHANGE_ALL:
            ops: list[tuple[int, int, str]] = []
            # undo_ranges stored as (start, original_end, new_end, original_word)
            for start, orig_end, new_end, orig_word in reversed(rec.all_ranges):
                self._text = self._text[:start] + orig_word + self._text[new_end:]
                delta = orig_end - start - (new_end - start)
                self._scope_end += delta
                self._shift_ignored_positions(start, delta)
                ops.append((start, new_end, orig_word))
            self._counters.changed_all -= len(rec.all_ranges)
            self._counters.reviewed -= 1
            self._rescan(advance_past=None)
            return list(reversed(ops))

        if rec.kind == ActionKind.IGNORE_ONCE:
            self._ignored_once_positions.discard(rec.ignored_pos)
            self._counters.ignored_once -= 1
            self._counters.reviewed -= 1
            self._current_idx = max(0, self._current_idx - 1)
            return []

        if rec.kind == ActionKind.IGNORE_ALL:
            self._session_ignores.discard(rec.ignored_word)
            self._counters.ignored_all -= 1
            self._counters.reviewed -= 1
            self._rescan(advance_past=None)
            return []

        if rec.kind == ActionKind.ADD_TO_DICT:
            self._dictionary.discard(rec.word.lower())
            # Remove from file-based dictionary too.
            try:
                remove_word_from_scope(
                    rec.word, rec.scope, rec.document_path, rec.project_root, rec.personal_dir
                )
            except OSError:
                pass  # the word stays taught on disk; the session already forgot it
            self._counters.added_to_dict -= 1
            self._counters.reviewed -= 1
            self._rescan(advance_past=None)
            return []

        return []

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _externally_ignored(self, item: object) -> bool:
        """Whether the host's own ignore list says to skip *item*. Never raises.

        A list that raises must cost the filtering, not the review: the worst
        outcome of answering False is a word offered that somebody had skipped,
        and the worst outcome of raising is F7 not opening at all.
        """
        skips = getattr(self._ignores, "skips", None)
        if skips is None:
            return False
        try:
            return bool(skips(self._text, item))
        except Exception:  # noqa: BLE001 - an ignore list must not break F7
            return False

    def _rescan(self, advance_past: int | None) -> None:
        """Re-scan _text and set _current_idx to the first unhandled issue.

        If *advance_past* is given, the first issue must start strictly after
        that position (used after Change to skip the replacement location).
        In ranked mode, "next" has no positional meaning -- the freshly
        re-ranked list's top entry is always shown next, which naturally
        surfaces the next-most-frequent word once the current one is cleared.
        """
        from quill.core.spellcheck import list_misspellings as _lm

        self._issues = [
            m
            for m in _lm(self._text, self._dictionary, filename=self._filename)
            if self._scope_start <= m.start < self._scope_end
            and m.word.lower() not in self._session_ignores
            and m.start not in self._ignored_once_positions
            and not self._externally_ignored(m)
            # Held back until the wrap, when there is one. Filtered here rather
            # than skipped at the cursor so the counts, the ranking and "no
            # misspellings found" all agree about what this pass covers.
            and (self._start_at is None or m.start >= self._start_at)
        ]
        if self._ranked:
            self._issues = rank_misspellings_by_frequency(self._issues)
        if advance_past is not None:
            if self._ranked:
                self._current_idx = 0 if self._issues else len(self._issues)
                return
            # Find the index of the first issue strictly after advance_past.
            for i, m in enumerate(self._issues):
                if m.start > advance_past:
                    self._current_idx = i
                    return
            self._current_idx = len(self._issues)
        else:
            # Stay at or before the current position; find the issue that was
            # here before the rescan (for undo / ignore_all / add_to_dict).
            self._current_idx = min(self._current_idx, len(self._issues))

    def _shift_ignored_positions(self, after: int, delta: int) -> None:
        if not self._ignored_once_positions or delta == 0:
            return
        self._ignored_once_positions = {
            pos + delta if pos > after else pos for pos in self._ignored_once_positions
        }


def _case_match(original: str, replacement: str) -> str:
    """Preserve capitalisation pattern of *original* in *replacement*."""
    if original.isupper():
        return replacement.upper()
    if original.istitle():
        return replacement.capitalize()
    return replacement
