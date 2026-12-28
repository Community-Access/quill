"""Keys inside an expansion: ``${key:Tab}``, ``${key:Enter}``, ``${wait:500}``.

One entry can fill a whole form or an email header: a name, Tab, an address,
Tab, a subject. That is powerful and it is dangerous, because a key is not text:
Tab moves focus and Enter can send a form. So an entry with keys is held to
rules ordinary text is not (parity 4.6, IW-TPL-15):

* **It never fires on its own.** Typing its trigger does nothing; it is reached
  from Quick Insert only (:func:`fires_on_its_own`).
* **Backspace does not undo it** (:func:`backspace_undo_allowed`), because the
  text it typed is spread over several fields.
* **Typing only where you started** becomes: the same window throughout, focus
  may move only because of the expansion's own keys, and any window change
  stops it with a reason that is said (:class:`KeyTypingGuard`).
* **Only safe keys.** Tab, Enter, Escape, Space, Backspace, Delete, the arrows,
  Home, End, Page Up and Page Down, each with Shift or Ctrl if wanted. No Alt and
  no Windows key: Alt opens menus and Alt+F4 closes the window, which is not a
  thing a snippet should ever be able to do.
* Waits are capped at :data:`MAX_WAIT_MS` each and :data:`MAX_TOTAL_WAIT_MS`
  in all.

Where keys cannot be pressed -- inside QUILL's or QUILL Lite's own document --
:func:`keys_as_text` turns them into the characters they would have typed (Tab
is a tab, Enter a new line) and drops the rest.

Pure and wx-free. The Windows injector reads :func:`split_segments`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from quill.core.error_codes import CodedError

KEY_TOKEN = re.compile(r"\$\{key:([^{}]*)\}")
WAIT_TOKEN = re.compile(r"\$\{wait:([^{}]*)\}")
_ANY_TOKEN = re.compile(r"\$\{(key|wait):([^{}]*)\}")

#: The longest single ``${wait}``, and all of them together, in milliseconds.
MAX_WAIT_MS = 5000
MAX_TOTAL_WAIT_MS = 30000

#: Key names as written, folded, to the name the injector presses.
KEY_NAMES: dict[str, str] = {
    "tab": "Tab",
    "enter": "Enter",
    "return": "Enter",
    "escape": "Escape",
    "esc": "Escape",
    "space": "Space",
    "backspace": "Backspace",
    "delete": "Delete",
    "del": "Delete",
    "up": "Up",
    "down": "Down",
    "left": "Left",
    "right": "Right",
    "home": "Home",
    "end": "End",
    "page up": "PageUp",
    "pageup": "PageUp",
    "page down": "PageDown",
    "pagedown": "PageDown",
}

#: The modifiers a key may carry, folded, to their written name.
MODIFIERS: dict[str, str] = {"shift": "Shift", "ctrl": "Ctrl", "control": "Ctrl"}

#: What a key types where it cannot be pressed (QUILL's own document).
_AS_TEXT: dict[str, str] = {"Tab": "\t", "Enter": "\n", "Space": " "}


class KeySyntaxError(CodedError, ValueError):
    """A ``${key}`` or ``${wait}`` that cannot be used; ``args[0]`` is said."""

    code = "QUILL-CORE-EXPANSION-KEY-SYNTAX"
    user_hint = "Use one of the keys the user guide lists, with Shift or Ctrl if needed."


@dataclass(frozen=True, slots=True)
class KeyPress:
    """One key, with any modifiers, in the order they are held."""

    key: str
    modifiers: tuple[str, ...] = ()

    @property
    def spoken(self) -> str:
        return "+".join((*self.modifiers, _spoken_key(self.key)))


def _spoken_key(key: str) -> str:
    return {"PageUp": "Page Up", "PageDown": "Page Down"}.get(key, key)


@dataclass(frozen=True, slots=True)
class TextSegment:
    text: str


@dataclass(frozen=True, slots=True)
class KeySegment:
    press: KeyPress


@dataclass(frozen=True, slots=True)
class WaitSegment:
    milliseconds: int


Segment = TextSegment | KeySegment | WaitSegment


def parse_key(spec: str) -> KeyPress:
    """``Shift+Tab`` as a :class:`KeyPress`; :class:`KeySyntaxError` if unsafe."""
    parts = [" ".join(part.split()) for part in spec.split("+")]
    if not parts or not parts[-1]:
        raise KeySyntaxError("a key needs a name, for example ${key:Tab}")
    modifiers: list[str] = []
    for raw in parts[:-1]:
        modifier = MODIFIERS.get(raw.casefold())
        if modifier is None:
            raise KeySyntaxError(f"'{raw}' cannot be held with a key; only Shift and Ctrl can")
        if modifier not in modifiers:
            modifiers.append(modifier)
    name = KEY_NAMES.get(parts[-1].casefold())
    if name is None:
        raise KeySyntaxError(f"'{parts[-1]}' is not a key Inkwell presses")
    return KeyPress(name, tuple(m for m in ("Ctrl", "Shift") if m in modifiers))


def parse_wait(spec: str) -> int:
    text = spec.strip().lower().removesuffix("ms").strip()
    if not text.isdigit():
        raise KeySyntaxError(f"'{spec.strip()}' is not a number of milliseconds")
    value = int(text)
    if value > MAX_WAIT_MS:
        raise KeySyntaxError(f"a wait can be at most {MAX_WAIT_MS} milliseconds")
    return value


def has_keys(text: str) -> bool:
    """Whether *text* presses a key or waits."""
    return _ANY_TOKEN.search(text) is not None


def fires_on_its_own(template: str) -> bool:
    """Whether typing the entry's trigger may expand it (no keys inside)."""
    return not has_keys(template)


def backspace_undo_allowed(template: str) -> bool:
    """Whether Backspace straight after may take the expansion back."""
    return not has_keys(template)


def split_segments(text: str) -> list[Segment]:
    """*text* as typed text, key presses and waits, in order.

    A key or wait that cannot be used raises :class:`KeySyntaxError` -- the
    injector must refuse the whole entry rather than type part of it.
    """
    segments: list[Segment] = []
    position = 0
    total_wait = 0
    for match in _ANY_TOKEN.finditer(text):
        if match.start() > position:
            segments.append(TextSegment(text[position : match.start()]))
        position = match.end()
        if match.group(1) == "key":
            segments.append(KeySegment(parse_key(match.group(2))))
        else:
            wait = parse_wait(match.group(2))
            total_wait += wait
            if total_wait > MAX_TOTAL_WAIT_MS:
                raise KeySyntaxError(
                    f"the waits add up to more than {MAX_TOTAL_WAIT_MS // 1000} seconds"
                )
            segments.append(WaitSegment(wait))
    if position < len(text):
        segments.append(TextSegment(text[position:]))
    return segments


def keys_as_text(text: str) -> str:
    """*text* with keys as the characters they type, for a document.

    Tab becomes a tab, Enter a new line and Space a space; every other key and
    every wait is dropped, because in a document there is no next field to move
    to and nothing to wait for.
    """

    def _one(match: re.Match[str]) -> str:
        if match.group(1) == "wait":
            return ""
        try:
            press = parse_key(match.group(2))
        except KeySyntaxError:
            return match.group(0)
        if press.modifiers and press.modifiers != ("Shift",):
            return ""
        return _AS_TEXT.get(press.key, "")

    return _ANY_TOKEN.sub(_one, text)


def key_problems(text: str) -> list[str]:
    """Every key or wait in *text* that cannot be used, said in words."""
    problems: list[str] = []
    try:
        split_segments(text)
    except KeySyntaxError as error:
        problems.append(str(error.args[0]))
    return problems


class KeyTypingGuard:
    """ "Typing only where you started", for an entry that presses keys.

    The usual check -- is focus still in the field we started in? -- fails by
    design the moment the entry presses Tab. So the guard tracks two things:
    the window, which must never change, and the focused control, which may
    change only straight after one of the entry's own keys.

    The injector calls :meth:`check` before every segment and
    :meth:`after_key` after pressing a key; a non-empty answer from
    :meth:`check` means stop, and say that sentence.
    """

    def __init__(self, window: int, focus: int) -> None:
        self._window = window
        self._focus = focus
        self._focus_may_move = False

    def after_key(self) -> None:
        """One of the entry's own keys was just pressed: focus may have moved."""
        self._focus_may_move = True

    def check(self, window: int, focus: int) -> str:
        if window != self._window:
            return "Stopped typing: a different window came to the front."
        if focus != self._focus:
            if not self._focus_may_move:
                return "Stopped typing: the focus moved to another place."
            self._focus = focus
        self._focus_may_move = False
        return ""
