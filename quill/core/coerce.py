"""Read numbers and shapes from data nobody can vouch for (family #3857).

A loader that promises "never raises" and then calls ``int(value)`` is one
hand-edited file away from a crash at startup: ``nan``, ``inf``, ``1e999``,
a superscript digit, a list where a dict was expected. These helpers turn all
of that into the caller's default, so a damaged file loses one field instead of
the whole program.

Every function returns *default* (never raises) when the value is the wrong
type, not finite, out of range or too large. ``bool`` is not a number here:
``True`` in a count field is a damaged file, not 1.

wx-free, strict-typed.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from typing import Any

__all__ = [
    "MAX_DIGITS",
    "as_dict",
    "as_float",
    "as_int",
    "as_list",
    "as_str",
    "bounded_depth",
    "safe_int_text",
]

#: The longest run of digits :func:`safe_int_text` will turn into an int.
MAX_DIGITS = 18

_ASCII_DIGITS = frozenset("0123456789")


def as_float(
    value: object,
    default: float,
    lo: float | None = None,
    hi: float | None = None,
) -> float:
    """*value* as a finite float within ``[lo, hi]``, else *default*.

    Text is accepted (``"1.5"``); ``nan``, ``inf``, ``1e999``, a bool, a list
    and None are not. An out-of-range number gives *default*, not a clamp: a
    clamped hostile value is still a value the user never chose.
    """
    if isinstance(value, bool) or (isinstance(value, str) and not value.isascii()):
        return default
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError, OverflowError):
        return default
    if not math.isfinite(number):
        return default
    if lo is not None and number < lo:
        return default
    if hi is not None and number > hi:
        return default
    return number


def as_int(
    value: object,
    default: int,
    lo: int | None = None,
    hi: int | None = None,
) -> int:
    """*value* as an int within ``[lo, hi]``, else *default*.

    Floats are accepted when they are whole and finite (``3.0``); text is
    accepted when it is ASCII digits with an optional sign. Superscript and
    other non-ASCII digits, ``nan``, ``inf``, bools and anything that would
    overflow are refused.
    """
    if isinstance(value, bool):
        return default
    number: int
    if isinstance(value, int):
        number = value
    elif isinstance(value, float):
        if not math.isfinite(value) or value != math.floor(value):
            return default
        number = int(value)
    elif isinstance(value, str):
        parsed = safe_int_text(value)
        if parsed is None:
            return default
        number = parsed
    else:
        return default
    if lo is not None and number < lo:
        return default
    if hi is not None and number > hi:
        return default
    return number


def safe_int_text(text: str, *, max_digits: int = MAX_DIGITS) -> int | None:
    """An int from *text* when it is plain ASCII digits (optional sign), else None.

    ``str.isdigit`` is true for ``"²"`` and ``int("²")`` raises; a megabyte of
    digits makes ``int`` slow. This accepts only ``0-9`` and at most
    *max_digits* of them.
    """
    stripped = text.strip()
    body = stripped[1:] if stripped[:1] in ("+", "-") else stripped
    if not body or len(body) > max_digits or not _ASCII_DIGITS.issuperset(body):
        return None
    return int(stripped)


def as_str(value: object, default: str = "", *, max_chars: int | None = None) -> str:
    """*value* when it is a string (cut to *max_chars*), else *default*."""
    if not isinstance(value, str):
        return default
    if max_chars is not None and len(value) > max_chars:
        return value[:max_chars]
    return value


def as_list(value: object, default: list[Any] | None = None) -> list[Any]:
    """*value* when it is a list, else a new list (a copy of *default*, or empty)."""
    if isinstance(value, list):
        return value
    return list(default) if default else []


def as_dict(value: object, default: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """*value* when it is a dict, else a new dict (a copy of *default*, or empty)."""
    if isinstance(value, dict):
        return value
    return dict(default) if default else {}


def bounded_depth(
    root: object,
    children: Callable[[Any], list[Any]],
    *,
    limit: int = 200,
) -> bool:
    """True when the tree under *root* is no deeper than *limit* levels.

    Walks with an explicit stack, so asking the question can never itself hit
    the recursion limit. Check this before handing untrusted nested data to a
    recursive reader, and refuse the file when it is False.
    """
    stack: list[tuple[Any, int]] = [(root, 1)]
    while stack:
        node, depth = stack.pop()
        if depth > limit:
            return False
        for child in children(node):
            stack.append((child, depth + 1))
    return True
