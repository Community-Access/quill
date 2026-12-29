"""The expansion hook's word-end extras: immediate entries, learn mode, near
misses, AutoCorrect everywhere and the live spelling alert.

A mixin on :class:`quill.platform.windows.expansion_hook.ExpansionHook`, split
out under GATE-11 so the hook module keeps only the hook plumbing. Everything
here runs inside the keyboard hook, so it only *decides*: the rules are pure
(:mod:`quill.core.expansion.word_watch`), the dictionary is asked on the worker,
and the caller hears about each event there, never on the hook thread.

Each extra reads its switch from ``get_options`` (Inkwell's settings) on every
word, so turning one on or off takes effect at the next word without restarting
the hook. Every one is off until somebody turns it on.

The Expand Word key (:meth:`HookWordsMixin.expand_now`) lives here too, since
it is how a near miss is taken up.

Windows-only by home, wx-free.
"""

from __future__ import annotations

import queue
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from quill.core.abbreviations import AbbreviationLibrary
from quill.core.expansion.matcher import TRIGGER_CHARS, GlobalMatch, match_abbreviation, match_entry
from quill.core.expansion.ring_buffer import RingBuffer
from quill.core.expansion.suggestions.learner import TypedWord
from quill.core.expansion.triggers import TriggerHit
from quill.core.expansion.word_watch import NearMiss, correction, finished_word, near_miss

__all__ = ["HookWordsMixin", "Notice"]

#: The kinds of :class:`Notice` the caller is told about, on the worker.
LEARN = "learn"
NEAR_MISS = "near_miss"
SPELLING = "spelling"
#: A finished word for the suggestions learner (IW-SUG-7): handed over, never
#: learned from here.
TYPED = "typed"


@dataclass(frozen=True, slots=True)
class Notice:
    """Something to tell the caller that is not an expansion to type."""

    kind: str
    payload: object


class HookWordsMixin:
    """The word-end extras. The hook supplies the buffer, queue and callbacks."""

    _buffer: RingBuffer
    _work: queue.Queue[Any]
    _get_options: Callable[[], object] | None
    _get_clipboard_text: Callable[[], str]
    _get_library: Callable[[], AbbreviationLibrary]
    _get_snippet_library: Callable[[], object] | None
    _undo: Any
    _on_notice: Callable[[Notice], None] | None
    #: The last near miss, kept until the next key that types or moves: the
    #: Expand Word key expands its entry ("Did you mean sig?").
    _near: tuple[NearMiss, str, int] | None = None
    #: Lower-case words somebody took a correction back from this session.
    _declined: set[str]
    #: What the buffer held when a Ctrl or Alt chord emptied it, so the
    #: Expand Word key -- itself a chord -- still sees the word before it.
    _chord_text: str = ""

    def _option(self, name: str) -> bool:
        if self._get_options is None:
            return False
        try:
            return bool(getattr(self._get_options(), name, False))
        except Exception:  # noqa: BLE001 - settings that cannot be read are off
            return False

    def _immediate_match(
        self, char: str, library: AbbreviationLibrary, process_name: str
    ) -> GlobalMatch | None:
        """An entry set to expand on its last letter, just completed (IW-TPL-19)."""
        if char in TRIGGER_CHARS or not any(a.immediate for a in library.abbreviations):
            return None
        return match_abbreviation(
            self._buffer.text(), library, "", process_name=process_name, immediate=True
        )

    def _after_word(
        self, char: str, library: AbbreviationLibrary, process_name: str, hwnd: int
    ) -> GlobalMatch | None:
        """No abbreviation ended here: a correction to type, or notices to send."""
        if char not in TRIGGER_CHARS or self._get_options is None:
            return None
        text = self._buffer.text()
        word = finished_word(text)
        if not word:
            self._hand_to_learner(char, text, process_name, hwnd)  # "help." then a space
            return None
        learning = self._option("learn_mode")
        if self._option("autocorrect_everywhere") and not learning:
            fix = correction(text, library, declined=self._declined)
            if fix is not None:
                return fix
        self._hand_to_learner(char, text, process_name, hwnd)  # not a typo just fixed
        if self._option("near_miss_alert"):
            miss = near_miss(word, library, process_name=process_name, trigger_char=char)
            if miss is not None:
                self._near = (miss, char, hwnd)
                self._notify(Notice(NEAR_MISS, miss))
                return None
        if self._option("spelling_alert"):
            self._notify(Notice(SPELLING, word))
        return None

    def _hand_to_learner(self, char: str, text: str, process_name: str, hwnd: int) -> None:
        """Suggestions from your typing (IW-SUG-7): one queue.put at a space, no more.

        The learner's own thread does the rest
        (:mod:`quill.core.expansion.suggestions.learner`).
        """
        if char.isspace() and text.strip() and self._option("typing_suggestions"):
            self._notify(Notice(TYPED, TypedWord(text, process_name, hwnd)))

    def _notify(self, notice: Notice) -> None:
        if self._on_notice is not None:
            self._work.put(notice)

    def _dispatch_notice(self, notice: Notice) -> None:
        """On the worker: hand *notice* to the caller."""
        if self._on_notice is not None:
            self._on_notice(notice)

    def _learn_instead(self, match: GlobalMatch) -> bool:
        """In learn mode, describe *match* rather than type it (IW-SR-5).

        True when learn mode took it: the key is then let through, so nothing
        is typed, erased or swallowed.
        """
        if not self._option("learn_mode") or match.kind == "correction":
            return False
        self._notify(Notice(LEARN, match))
        return True

    def decline_correction(self, word: str) -> None:
        """Never correct *word* again this session: it was taken back."""
        self._declined.add(word.strip().lower().replace("’", "'"))

    def _near_miss_match(self, library: AbbreviationLibrary, foreground: int) -> GlobalMatch | None:
        """The entry the last near miss pointed at, for the Expand Word key.

        The word and the key that ended it are both in the program by now, so
        both are erased and the ending key typed back after the entry.
        """
        near, self._near = self._near, None
        if near is None:
            return None
        miss, char, hwnd = near
        if hwnd and foreground and hwnd != foreground:
            return None
        hit = TriggerHit(miss.entry, 0, miss.typed)
        match = match_entry(miss.entry, hit, library, self._get_clipboard_text, trigger_char=char)
        if match is None:
            return None
        match.backspace_count = len(miss.typed) + 1
        return match

    # -- manual expansion: the Expand Word key ---------------------------------

    def expand_now(self) -> bool:
        """Expand the word just typed, without waiting for a trigger character.

        The global counterpart of QUILL's "Expand Abbreviation" command: it
        works mid-word, at the end of a line, and for entries whose trigger mode
        is ``manual``. Returns False when the buffer's last word matches nothing.
        """
        from quill.platform.windows import expansion_hook as hook  # its seams, at call time

        try:
            library = self._get_library()
        except Exception:  # noqa: BLE001
            return False
        front = int(hook._user32.GetForegroundWindow() or 0)
        near = self._near_miss_match(library, front)  # "Did you mean sig?" (IW-SR-6)
        if near is not None:
            near.target_window = front
            self._undo.expecting()
            self._work.put(near)
            return True
        # The whole buffer, not the word cut at punctuation: the matcher finds
        # the trigger at its end, so ":sig" and "e.g" expand here as typed.
        text = self._buffer.text() or self._chord_text
        if not text.strip() or text[-1].isspace():
            return False
        snippets = None
        if self._get_snippet_library is not None:
            try:
                snippets = self._get_snippet_library()
            except Exception:  # noqa: BLE001 - a snippet source must not break typing
                snippets = None
        # A typed trigger's matching (apps, typed case, fields), minus only the
        # trigger-character test, so entries set to "manual" still expand here.
        window = hook.foreground_window_info()
        match = match_abbreviation(
            text,
            library,
            self._get_clipboard_text,
            process_name=window.process_name,
            trigger_char=None,
            snippet_library=snippets,  # type: ignore[arg-type]
        )
        if match is None:
            return False
        self._buffer.clear()
        match.target_window = int(window.hwnd or hook._user32.GetForegroundWindow() or 0)
        self._undo.expecting()
        self._work.put(match)
        return True
