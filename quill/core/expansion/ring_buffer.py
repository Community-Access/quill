"""The bounded memory of recently typed characters.

This is the one piece of Quill Inkwell that people are right to ask hard
questions about, so its limits are deliberate and small:

- It holds at most :data:`MAX_LENGTH` characters, in memory only. Nothing is
  ever written to disk, logged, or sent anywhere.
- It is cleared on every event that means "the previous word is finished or
  gone": a successful expansion, Escape, any navigation or editing key, a
  change of foreground window, and pausing expansion.
- It forgets itself after :data:`PAUSE_CLEAR_SECONDS` with no typing. Before
  this rule a password typed into a sign-in page whose title did not look like
  one stayed in memory until focus moved; now it is gone a few seconds after
  the typing stops, whatever window it was typed in (IW-PRE-3).
- When a *sensitive probe* is supplied, it is asked at the end of **every
  word**, not only when an abbreviation matches, and a yes empties the buffer
  before anything reads it. The probe looks at the focused control (is it a
  password box?), never at what was typed.
- It only ever receives characters the user typed into a normal editable
  surface. Nothing decides what to keep based on *content*, so no rule about
  passwords can be got wrong here -- the window-level check in
  :mod:`quill.core.expansion.targets` refuses first.

Pure, wx-free, and platform-free so it can be tested directly: the clock and
the probe are both passed in.
"""

from __future__ import annotations

import collections
import time
from collections.abc import Callable

#: Longer than any sensible abbreviation plus the word it sits in, short enough
#: that the buffer can never accumulate a sentence, let alone a password.
MAX_LENGTH = 64

#: Seconds without a keystroke after which the buffer forgets what it holds.
#: Long enough that somebody hunting for the next key of an abbreviation still
#: gets it; short enough that nothing typed sits in memory once the typing has
#: stopped.
PAUSE_CLEAR_SECONDS = 5.0

#: Asked at the end of every word: is the focused control somewhere typed text
#: must not be remembered (a password box)? ``True`` empties the buffer.
SensitiveProbe = Callable[[], bool]


def ends_word(char: str) -> bool:
    """Whether *char* finishes a word, which is when the probe is asked.

    Broader than the trigger characters on purpose: for privacy, anything that
    is not a letter or a digit is a boundary.
    """
    return len(char) == 1 and not char.isalnum()


class RingBuffer:
    """A fixed-size FIFO of recently typed characters that forgets on a pause."""

    __slots__ = ("_buf", "_clock", "_last", "_pause", "_probe")

    def __init__(
        self,
        maxlen: int = MAX_LENGTH,
        *,
        pause_seconds: float = PAUSE_CLEAR_SECONDS,
        clock: Callable[[], float] = time.monotonic,
        sensitive_probe: SensitiveProbe | None = None,
    ) -> None:
        self._buf: collections.deque[str] = collections.deque(maxlen=maxlen)
        self._clock = clock
        self._pause = float(pause_seconds)
        self._last = 0.0
        self._probe = sensitive_probe

    def _forget_if_idle(self) -> None:
        if self._buf and self._pause > 0 and self._clock() - self._last > self._pause:
            self._buf.clear()

    def push(self, char: str) -> None:
        """Append one typed character (extra characters are ignored).

        A character that ends a word asks the sensitive probe, and a yes empties
        the buffer at once -- so nothing typed into a password box is ever held
        past the next word boundary, whether or not anything matched.
        """
        self._forget_if_idle()
        if len(char) != 1:
            return
        self._buf.append(char)
        self._last = self._clock()
        if self._probe is not None and ends_word(char) and self._probe_says_sensitive():
            self._buf.clear()

    def _probe_says_sensitive(self) -> bool:
        try:
            return bool(self._probe()) if self._probe is not None else False
        except Exception:  # noqa: BLE001 - a probe that cannot tell has no opinion
            return False

    def backspace(self) -> None:
        """Forget the most recent character, as Backspace just removed it."""
        self._forget_if_idle()
        if self._buf:
            self._buf.pop()
            self._last = self._clock()

    def clear(self) -> None:
        self._buf.clear()

    def text(self) -> str:
        self._forget_if_idle()
        return "".join(self._buf)

    def __len__(self) -> int:
        self._forget_if_idle()
        return len(self._buf)
