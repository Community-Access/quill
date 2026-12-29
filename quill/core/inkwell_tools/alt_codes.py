"""A character from its Alt code, for a laptop with no number pad (IW-SPELL-5).

Windows' own rules, so a code somebody already knows types what they expect:

* **a leading zero** (``0233``) is the Windows code page: ``0233`` is é,
  ``0128`` is the euro sign;
* **no leading zero, 1 to 255** (``130``) is the old DOS code page, where 130 is
  é too and 1 is a smiling face;
* **above 255** (``8364``) is the character's Unicode number, which Windows'
  number pad cannot do and people have asked for.

Your own codes (``InkwellToolSettings.alt_codes``) come first, so ``999`` can be
whatever you want it to be, and your favourites lead the list. wx-free.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

__all__ = ["AltCodeRow", "alt_code_problem", "character_for", "code_rows", "spoken_name"]

_MAX_CODE = 0x10FFFF


@dataclass(frozen=True, slots=True)
class AltCodeRow:
    code: str
    char: str
    name: str
    favourite: bool = False
    yours: bool = False

    def spoken(self) -> str:
        tags = [t for t, on in (("favourite", self.favourite), ("yours", self.yours)) if on]
        tail = f" ({', '.join(tags)})" if tags else ""
        return f"{self.code}: {self.char} {self.name}{tail}"


def _usable(char: str) -> bool:
    return bool(char) and unicodedata.category(char[0]) not in {"Cc", "Cs", "Cn"}


def character_for(code: str, own: Mapping[str, str] | None = None) -> str | None:
    """The character *code* types, or ``None`` when it types nothing."""
    text = code.strip()
    if own and text in own:
        return own[text]
    if not text.isdigit() or len(text) > 7:
        return None
    value = int(text)
    if value <= 0:
        return None
    if value > 255:
        if value > _MAX_CODE:
            return None
        char = chr(value)
    elif text.startswith("0"):
        try:
            char = bytes([value]).decode("cp1252")
        except UnicodeDecodeError:
            char = chr(value)  # the five gaps in the code page are Latin-1 there
    else:
        char = _dos(value)
    return char if _usable(char) else None


#: The DOS code page's pictures for 1 to 31, which bytes.decode gives as controls.
_DOS_LOW = "☺☻♥♦♣♠•◘○◙♂♀♪♫☼►◄↕‼¶§▬↨↑↓→←∟↔▲▼"


def _dos(value: int) -> str:
    if value < 32:
        return _DOS_LOW[value - 1]
    if value == 127:
        return "⌂"
    return bytes([value]).decode("cp437")


def spoken_name(char: str) -> str:
    """What *char* is called, in plain words: "Latin small letter e with acute"."""
    try:
        name = unicodedata.name(char[0])
    except (ValueError, IndexError):
        return "no name"
    return name[:1] + name[1:].lower()


def alt_code_problem(code: str, char: str) -> str:
    """Why *code* cannot be saved as one of yours for *char*, or ""."""
    text = code.strip()
    if not text.isdigit() or not 1 <= len(text) <= 7:
        return "An Alt code is digits only, such as 999."
    if not char or len(char) > 8:
        return "Type the character, or up to eight characters, the code should give."
    return ""


def code_rows(
    own: Mapping[str, str] | None = None, favourites: Iterable[str] = ()
) -> list[AltCodeRow]:
    """Every code the picker lists: favourites first, then yours, then the rest.

    The rest are the Windows code page (0128 to 0255) and the DOS pictures
    (1 to 31), the codes people look these up for.
    """
    own = dict(own or {})
    loved = [c for c in favourites if c]
    rows: dict[str, AltCodeRow] = {}
    for code, char in own.items():
        rows[code] = AltCodeRow(code, char, spoken_name(char), yours=True)
    codes = [f"0{value}" for value in range(128, 256)] + [str(v) for v in range(1, 32)]
    for code in [*codes, *loved]:
        found = character_for(code, own)
        if found and code not in rows:
            rows[code] = AltCodeRow(code, found, spoken_name(found))
    first = [rows[c] for c in loved if c in rows]
    rest = [row for code, row in rows.items() if code not in loved]
    marked = [AltCodeRow(r.code, r.char, r.name, favourite=True, yours=r.yours) for r in first]
    return marked + rest
