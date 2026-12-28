"""The system-wide keys of the clipboard tools, and whether any of them clash.

Paste recent takes Alt+Shift+1 to Alt+Shift+0 by default (parity.md section 14,
answer 3: the same keys as the habit people bring, changeable, with a check).
The check is :func:`find_key_clashes`. It finds three things:

* a key given to two clipboard commands at once -- one of the pair would never
  fire, and nothing would say so;
* a key some other part of the same app already uses (*reserved*);
* a key **another program** already holds system-wide. Windows does not say
  which program, so neither does this: the sentence is always "another program
  is already using that key", never a guess at a name.

The last answer comes from *taken_elsewhere*, a probe the caller supplies
(on Windows, :func:`quill.platform.windows.hotkey_owner.chord_owner` through
:func:`chord_to_win32`). A key the app itself currently holds must not be
probed -- the probe would find the app's own claim -- so *held_by_us* skips it.

Pure and wx-free.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum

__all__ = [
    "ANOTHER_PROGRAM",
    "ClashKind",
    "KeyClash",
    "chord_to_win32",
    "find_key_clashes",
    "normalise_chord",
]

#: The one sentence for a key another program holds. Generic on purpose.
ANOTHER_PROGRAM = "another program is already using that key"

#: ``RegisterHotKey`` modifier flags.
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008

_MODIFIERS: dict[str, tuple[str, int]] = {
    "ctrl": ("Ctrl", MOD_CONTROL),
    "control": ("Ctrl", MOD_CONTROL),
    "alt": ("Alt", MOD_ALT),
    "shift": ("Shift", MOD_SHIFT),
    "win": ("Win", MOD_WIN),
    "windows": ("Win", MOD_WIN),
}
_MODIFIER_ORDER = ("Ctrl", "Alt", "Shift", "Win")

#: Named keys a clipboard chord may use, with their virtual-key codes.
_NAMED_KEYS: dict[str, tuple[str, int]] = {
    "space": ("Space", 0x20),
    "insert": ("Insert", 0x2D),
    "ins": ("Insert", 0x2D),
    "delete": ("Delete", 0x2E),
    "del": ("Delete", 0x2E),
    "home": ("Home", 0x24),
    "end": ("End", 0x23),
    "pageup": ("PageUp", 0x21),
    "pagedown": ("PageDown", 0x22),
    "pause": ("Pause", 0x13),
    "comma": ("Comma", 0xBC),
    ",": ("Comma", 0xBC),
    "period": ("Period", 0xBE),
    ".": ("Period", 0xBE),
    "slash": ("Slash", 0xBF),
    "/": ("Slash", 0xBF),
    "grave": ("Grave", 0xC0),
    "`": ("Grave", 0xC0),
}


def _key_part(token: str) -> tuple[str, int] | None:
    lowered = token.strip().lower()
    if not lowered:
        return None
    if lowered in _NAMED_KEYS:
        return _NAMED_KEYS[lowered]
    if len(lowered) == 1 and ("a" <= lowered <= "z" or "0" <= lowered <= "9"):
        return lowered.upper(), ord(lowered.upper())
    if lowered.startswith("f") and lowered[1:].isdigit():
        number = int(lowered[1:])
        if 1 <= number <= 24:
            return f"F{number}", 0x70 + number - 1
    return None


def _parse(chord: str) -> tuple[tuple[str, ...], int, str, int] | None:
    tokens = str(chord or "").replace(" ", "").split("+")
    if any(token == "" for token in tokens):
        return None
    names: list[str] = []
    flags = 0
    for token in tokens[:-1]:
        modifier = _MODIFIERS.get(token.lower())
        if modifier is None or modifier[0] in names:
            return None
        names.append(modifier[0])
        flags |= modifier[1]
    key = _key_part(tokens[-1])
    if key is None:
        return None
    function_key = key[0].startswith("F") and key[0][1:].isdigit()
    if names in ([], ["Shift"]) and not function_key:
        # A bare or shifted character would take that character from every program.
        return None
    ordered = tuple(name for name in _MODIFIER_ORDER if name in names)
    return ordered, flags, key[0], key[1]


def normalise_chord(chord: str) -> str:
    """*chord* written one way -- ``Ctrl+Alt+Shift+Win+Key`` -- or ``""`` if unusable.

    ``alt+shift+1`` and ``Shift+Alt+1`` are the same key, so they compare
    equal once normalised. A chord of a bare letter or digit is unusable: a
    system-wide claim on it would take that character from every program.
    A function key on its own is allowed.
    """
    parsed = _parse(chord)
    if parsed is None:
        return ""
    modifiers, _flags, key, _vk = parsed
    return "+".join((*modifiers, key))


def chord_to_win32(chord: str) -> tuple[int, int] | None:
    """``(modifier flags, virtual-key code)`` for ``RegisterHotKey``, or None."""
    parsed = _parse(chord)
    if parsed is None:
        return None
    _modifiers, flags, _key, vk = parsed
    return flags, vk


class ClashKind(StrEnum):
    """Why a key cannot be used as chosen."""

    UNUSABLE = "unusable"
    DUPLICATE = "duplicate"
    RESERVED = "reserved"
    ANOTHER_PROGRAM = "another_program"


@dataclass(frozen=True, slots=True)
class KeyClash:
    """One key that cannot be used as chosen, and the sentence that says why."""

    command: str
    chord: str
    kind: ClashKind
    sentence: str


def find_key_clashes(
    bindings: Mapping[str, str],
    *,
    labels: Mapping[str, str] | None = None,
    reserved: Mapping[str, str] | None = None,
    taken_elsewhere: Callable[[str], bool | None] | None = None,
    held_by_us: Iterable[str] = (),
) -> list[KeyClash]:
    """Every problem with *bindings* (command id -> chord), in the order given.

    An empty chord is "no key" and never a clash. *labels* names commands in
    the sentences (a command id is said as itself otherwise). *reserved* maps
    a chord to what else in the app uses it. *taken_elsewhere(chord)* answers
    True when another program holds the chord, False when it is free and None
    when it cannot tell (an unknown answer is not a clash). Chords in
    *held_by_us* are the app's own live claims and are not probed.
    """
    names = labels or {}
    reserved_by = {normalise_chord(chord): owner for chord, owner in (reserved or {}).items()}
    held = {normalise_chord(chord) for chord in held_by_us}
    first_owner: dict[str, str] = {}
    clashes: list[KeyClash] = []
    for command, raw in bindings.items():
        if not str(raw or "").strip():
            continue
        label = names.get(command, command)
        chord = normalise_chord(raw)
        if not chord:
            clashes.append(
                KeyClash(command, str(raw), ClashKind.UNUSABLE, f"{raw} cannot be used as a key.")
            )
            continue
        if chord in first_owner:
            other = names.get(first_owner[chord], first_owner[chord])
            clashes.append(
                KeyClash(
                    command,
                    chord,
                    ClashKind.DUPLICATE,
                    f"{chord} is already the key for {other}.",
                )
            )
            continue
        first_owner[chord] = command
        if chord in reserved_by:
            clashes.append(
                KeyClash(
                    command,
                    chord,
                    ClashKind.RESERVED,
                    f"{chord} is already the key for {reserved_by[chord]}.",
                )
            )
            continue
        if taken_elsewhere is not None and chord not in held:
            try:
                taken = taken_elsewhere(chord)
            except Exception:  # noqa: BLE001 - a probe that fails cannot tell
                taken = None
            if taken is True:
                clashes.append(
                    KeyClash(
                        command,
                        chord,
                        ClashKind.ANOTHER_PROGRAM,
                        f"{chord} for {label}: {ANOTHER_PROGRAM}.",
                    )
                )
    return clashes
