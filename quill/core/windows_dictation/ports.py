"""The states dictation is in, and the three ports it drives.

Moved out of :mod:`~quill.core.windows_dictation.controller` (GATE-11) when
the 2026-10-05 gap plan gave the controller its voice commands, live
transcripts and language switch. The controller re-exports every name, so
nothing that imported them from there changes.

The ports are what an editor supplies -- the recogniser, the document and the
feedback channels -- so the whole machine runs in a unit test against fakes.
Optional extras a port may also offer (looked up with ``getattr``, so a fake
need not have them): the document's ``anchor`` family (live.py), the
feedback's ``preview``, ``say_quietly``, ``phrase_written``, ``library``,
``set_speech_language`` and ``use_context`` (voice_commands.py), and
``call_later(seconds, callback)`` (working_tick.py), which runs *callback* on
the UI thread later and returns something with ``Stop()``.

wx-free.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Protocol

__all__ = [
    "DictationState",
    "DocumentPort",
    "FeedbackPort",
    "Moment",
    "RecognizerPort",
    "char_index",
    "position_length",
]


class DictationState(StrEnum):
    OFF = "off"
    STARTING = "starting"
    STANDBY = "standby"
    LISTENING = "listening"
    RECOGNIZING = "recognizing"
    PROCESSING = "processing"
    PAUSED = "paused"  # the microphone went away, or the field (target_hold.py); writing nothing
    STOPPING = "stopping"


class Moment(StrEnum):
    """The moments dictation has a sound for. WORKING is the soft tick while a
    heard phrase takes more than a second to recognise (working_tick.py);
    COMMAND_ON and COMMAND_OFF are the command word heard and command mode
    ended (command_mode_mixin.py)."""

    ON = "on"
    PHRASE = "phrase"
    OFF = "off"
    ERROR = "error"
    WORKING = "working"
    COMMAND_ON = "command_on"
    COMMAND_OFF = "command_off"


class RecognizerPort(Protocol):
    """A running recogniser. :meth:`start` raises :class:`DictationStartError`."""

    def start(self, microphone: str) -> None: ...

    def stop(self) -> None: ...


class DocumentPort(Protocol):
    """The document a session writes into."""

    def unavailable_reason(self, *, writing: bool) -> str:
        """Why nothing can be written, or ``""`` when it can.

        *writing* is ``False`` when a session is starting and ``True`` when a
        phrase is about to go in. The difference is focus: the key that starts
        dictation may arrive while a menu or the Command Palette still holds
        it, but a phrase must only ever land in the document the user is in.
        """
        ...

    def context(self) -> tuple[str, str]:
        """The text just before the selection, and just after it."""
        ...

    def selection(self) -> tuple[int, int]: ...

    def select(self, start: int, end: int) -> None: ...

    def insert(self, text: str) -> tuple[int, int]:
        """Replace the selection with *text*; return the range it now occupies."""
        ...

    def text_between(self, start: int, end: int) -> str: ...

    def remove(self, start: int, end: int) -> None: ...

    def replace(self, start: int, end: int, text: str) -> tuple[int, int]:
        """Put *text* where ``start..end`` was; return the range it occupies."""
        ...

    def line_bounds(self) -> tuple[int, int]:
        """Where the caret's line starts and ends."""
        ...

    def last_position(self) -> int: ...

    def undo(self) -> bool:
        """Undo the last edit; ``False`` when there was nothing to undo."""
        ...


def position_length(document: object, text: str) -> int:
    """*text*'s length in the units *document*'s positions count.

    A text control on Windows counts UTF-16 units (an emoji is two positions),
    so an editor document says so through an optional ``position_length``; one
    that does not is counted in characters.
    """
    counter = getattr(document, "position_length", None)
    return int(counter(text)) if callable(counter) else len(text)


def char_index(document: object, text: str, position: int) -> int:
    """The index in *text* of *document*'s *position*: the reverse of
    :func:`position_length` (#3557).

    *text* is the document's text from its first position, as ``text_between``
    gives it, so a caret after an emoji on Windows is one character less than
    its position. A position inside a character (half of an emoji) counts as
    before it. Clamped to ``0..len(text)``.
    """
    position = max(0, position)
    counter = getattr(document, "position_length", None)
    if not callable(counter):
        return min(position, len(text))
    low, high = 0, min(position, len(text))  # every character takes one position or more
    while low < high:
        middle = (low + high + 1) // 2
        if int(counter(text[:middle])) <= position:
            low = middle
        else:
            high = middle - 1
    return low


class FeedbackPort(Protocol):
    """Sounds, speech, the status line, and the commands list."""

    def has_cue(self, moment: Moment) -> bool: ...

    def cue(self, moment: Moment) -> None: ...

    def say(self, text: str) -> None: ...

    def read_back(self, text: str) -> None:
        """Speak the words a phrase wrote. Separate from :meth:`say` because the
        host has to time it against the editor's own reaction to the edit."""
        ...

    def show(self, text: str) -> None: ...

    def state_changed(self, state: DictationState) -> None: ...

    def show_commands(self) -> None:
        """Open the list of everything dictation understands."""
        ...
