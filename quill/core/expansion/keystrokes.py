"""What one keystroke means to system-wide expansion, decided without Windows.

The keyboard hook (:mod:`quill.platform.windows.expansion_hook`) sees every
key, but not every key it sees is the user typing. Two kinds are not, and both
were found in a key trace a JAWS user made in Outlook (2026-12):

* **A screen reader's own copy of a key.** JAWS swallows the physical
  Backspace, Tab and Escape and injects its own copy some 20 to 30 ms later.
  Counted twice, every Backspace removed two characters from what Inkwell
  thought was under the caret, and could take back an expansion twice. So a
  key injected by somebody else, with the same virtual key as a physical one a
  moment before, is the same keystroke (:class:`EchoFilter`). Generic on
  purpose -- nothing here knows JAWS's extra-info value -- and harmless when no
  screen reader runs (nothing is injected) or when a reader injects a key with
  no physical one before it (that is a keystroke in its own right).

* **A screen-reader reading command.** Insert+Up Arrow is "say the current
  line", not a move up a line. While the reader key (Insert, or Caps Lock when
  it is used as one) is held, every key is the reader's -- the arrows read,
  letters run commands -- and the caret stays put, so none of them may forget
  what was typed or cancel the undo
  (:func:`classify_key`, :class:`ReaderKeyState`). Insert and Caps Lock on
  their own move nothing either.

A third thing ends the undo without being a key at all: **a mouse click**.
Clicking inside the same field moves the caret without changing the window or
the focused control, so the window and focus checks cannot see it. The hook
watches the mouse only while an undo is armed, and only a button going down
counts (:func:`is_mouse_click`): moving the pointer or turning the wheel moves
no caret.

Pure and wx-free: the caller supplies the clock.
"""

from __future__ import annotations

from collections import deque
from enum import Enum

__all__ = [
    "ECHO_WINDOW_SECONDS",
    "NAVIGATION_VKS",
    "READER_KEY_VKS",
    "EchoFilter",
    "KeyKind",
    "ReaderKeyState",
    "classify_key",
    "is_mouse_click",
]

VK_CAPITAL = 0x14
VK_ESCAPE = 0x1B
VK_INSERT = 0x2D

#: The keys screen readers use as their modifier: Insert (JAWS, NVDA and
#: Narrator by default) and Caps Lock (each of them can be set to use it).
READER_KEY_VKS: frozenset[int] = frozenset({VK_INSERT, VK_CAPITAL})

#: Keys that move the caret, so the word being typed is no longer under it.
NAVIGATION_VKS: frozenset[int] = frozenset({
    0x21,  # Page Up
    0x22,  # Page Down
    0x23,  # End
    0x24,  # Home
    0x25,  # Left
    0x26,  # Up
    0x27,  # Right
    0x28,  # Down
    0x2E,  # Delete
    *range(0x70, 0x88),  # F1-F24
})

#: How soon after a physical key another program's injected copy of it counts
#: as the same keystroke. JAWS's copy arrives 20 to 30 ms later; a person
#: cannot press the same key twice this fast.
ECHO_WINDOW_SECONDS = 0.1

#: How long the reader key counts as held after its last key-down when no
#: key-up was seen. A missed key-up (the hook being re-installed at that very
#: moment) must not leave every arrow key "reading" for the rest of the day.
READER_KEY_STALE_SECONDS = 15.0


class KeyKind(Enum):
    """What a key-down means for the word buffer and the undo."""

    #: The reader key itself, or a key pressed with it held: nothing moved.
    READING = "reading"
    #: The caret moved (an arrow, Home, End, the page keys, Delete, Escape).
    CARET_MOVE = "caret_move"
    #: Anything else: typing, Backspace, modifiers and commands.
    OTHER = "other"


def classify_key(vk: int, *, reader_key_held: bool) -> KeyKind:
    """What *vk* means, given whether the screen-reader key is held."""
    if vk in READER_KEY_VKS or reader_key_held:
        # Insert+Up Arrow, Insert+T, Caps Lock+L: the reader takes every key
        # pressed with its own, so none of them moves the caret or types.
        return KeyKind.READING
    if vk in NAVIGATION_VKS or vk == VK_ESCAPE:
        return KeyKind.CARET_MOVE
    return KeyKind.OTHER


class ReaderKeyState:
    """Whether Insert or Caps Lock is physically held, from the hook's own view.

    The hook sees the physical key before a screen reader swallows it, so its
    own record is the reliable one; the caller may also pass what Windows says
    (``GetAsyncKeyState``) to :meth:`held`, which is enough when the hook
    missed the key-down.
    """

    __slots__ = ("_down",)

    def __init__(self) -> None:
        #: vk -> when its latest key-down was seen.
        self._down: dict[int, float] = {}

    def key_down(self, vk: int, *, now: float) -> None:
        if vk in READER_KEY_VKS:
            self._down[vk] = now

    def key_up(self, vk: int) -> None:
        self._down.pop(vk, None)

    def held(self, *, now: float, windows_says: bool = False) -> bool:
        if windows_says:
            return True
        return any(now - at <= READER_KEY_STALE_SECONDS for at in self._down.values())


class EchoFilter:
    """Recognises another program's injected copy of a physical keystroke."""

    __slots__ = ("_recent", "_window")

    def __init__(self, window_seconds: float = ECHO_WINDOW_SECONDS) -> None:
        self._window = window_seconds
        #: Physical key-downs not yet matched by a copy: (vk, when).
        self._recent: deque[tuple[int, float]] = deque(maxlen=16)

    def is_echo(self, vk: int, *, injected: bool, now: float) -> bool:
        """True when this key-down is a copy of a physical one just seen.

        Call it for every key-down that is not Inkwell's own typing. A
        physical key is remembered and is never an echo; an injected one is an
        echo only when a physical key with the same *vk* came within the
        window and has not been matched already -- so each physical key
        excuses exactly one copy.
        """
        while self._recent and now - self._recent[0][1] > self._window:
            self._recent.popleft()
        if not injected:
            self._recent.append((vk, now))
            return False
        for index, (seen, _at) in enumerate(self._recent):
            if seen == vk:
                del self._recent[index]
                return True
        return False

    def forget(self, vk: int) -> None:
        """Drop the latest physical *vk*: the hook swallowed it, so no reader
        saw it and no copy will follow."""
        for index in range(len(self._recent) - 1, -1, -1):
            if self._recent[index][0] == vk:
                del self._recent[index]
                return


#: Low-level mouse messages for a button going down: left, right, middle and
#: the side buttons. Their double-click forms never reach a low-level hook.
MOUSE_BUTTON_DOWN_MESSAGES: frozenset[int] = frozenset({
    0x0201,  # WM_LBUTTONDOWN
    0x0204,  # WM_RBUTTONDOWN
    0x0207,  # WM_MBUTTONDOWN
    0x020B,  # WM_XBUTTONDOWN
})


def is_mouse_click(message: int) -> bool:
    """Whether a low-level mouse *message* is a button pressed (so the caret may move).

    Moving the pointer, turning the wheel and letting a button go are not.
    """
    return message in MOUSE_BUTTON_DOWN_MESSAGES
