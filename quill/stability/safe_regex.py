"""Bounded-time regex helpers built on the third-party ``regex`` package.

Implements: ROADMAP STAB-9 (ReDoS-safe regex: ``safe_finditer`` and
``safe_subn`` wrap user-supplied patterns with a per-call wall-clock
budget via :class:`RegexTimeoutError`; callers catch the timeout and
surface a clear error rather than hanging the worker).
"""

from __future__ import annotations

import functools
import logging
import time
from collections.abc import Callable
from typing import Any

try:
    import regex

    _HAVE_REGEX = True
except ImportError:  # the app must still start without it (PR #1618, qc.md X-08)
    import re as regex  # type: ignore[no-redef]

    _HAVE_REGEX = False

from quill.core.error_codes import CodedError

logger = logging.getLogger(__name__)


class RegexTimeoutError(CodedError):
    code = "QUILL-STABILITY-REGEX-TIMEOUT"


class RegexRefusedError(RegexTimeoutError):
    """A pattern refused up front because nothing could stop it (#2497).

    Only raised when the ``regex`` package is missing (a broken install): the
    standard library's ``re`` has no timeout and holds the GIL, so no thread
    can bound it. A subclass of :class:`RegexTimeoutError` so every caller that
    already reports a timeout reports this too.
    """

    code = "QUILL-STABILITY-REGEX-REFUSED"


_REFUSED_MESSAGE = (
    "This regular expression repeats a group that itself repeats, which can "
    "take forever to search. Simplify the pattern and try again."
)


def _has_nested_repeat(pattern: str, flags: int) -> bool:
    """True when a repeat that can run more than once contains another one.

    ``(a+)+``, ``(a*)*`` and ``(?:x|y+)*`` are the shapes behind catastrophic
    backtracking. A parse failure is left to ``compile`` to report.
    """
    import importlib  # noqa: PLC0415 -- only on the fallback path

    # private stdlib modules with no stubs; stable since 3.11
    const: Any = importlib.import_module("re._constants")
    parser: Any = importlib.import_module("re._parser")

    repeats = {const.MAX_REPEAT, const.MIN_REPEAT, const.POSSESSIVE_REPEAT}

    def walk(items: Any, inside_repeat: bool) -> bool:
        for op, av in items:
            if op in repeats:
                _lo, hi, sub = av
                many = hi is const.MAXREPEAT or hi > 1
                if many and inside_repeat:
                    return True
                if walk(sub, inside_repeat or many):
                    return True
            elif op is const.BRANCH:
                if any(walk(alt, inside_repeat) for alt in av[1]):
                    return True
            elif op in (const.SUBPATTERN,):
                if walk(av[-1], inside_repeat):
                    return True
            elif op in (const.ATOMIC_GROUP,):
                if walk(av, inside_repeat):
                    return True
            elif op in (const.ASSERT, const.ASSERT_NOT):
                if walk(av[1], inside_repeat):
                    return True
            elif op is const.GROUPREF_EXISTS:
                if walk(av[1], inside_repeat) or (av[2] is not None and walk(av[2], inside_repeat)):
                    return True
        return False

    try:
        parsed = parser.parse(pattern, flags)
    except Exception:  # noqa: BLE001 -- compile reports the real error
        return False
    return walk(parsed, False)


def _refuse_unbounded(pattern: str, flags: int) -> None:
    if not _HAVE_REGEX and _has_nested_repeat(pattern, flags):
        logger.warning("Regex refused without the regex package pattern_length=%d", len(pattern))
        raise RegexRefusedError(_REFUSED_MESSAGE)


@functools.lru_cache(maxsize=128)
def _compile_cached(pattern: str, flags: int) -> regex.Pattern[str]:
    return regex.compile(pattern, flags)


def safe_finditer(
    pattern: str,
    text: str,
    *,
    timeout_seconds: float = 1.0,
    flags: int = 0,
) -> list[regex.Match[str]]:
    _refuse_unbounded(pattern, flags)
    started = time.monotonic()
    try:
        compiled = _compile_cached(pattern, flags)
        matches = list(
            compiled.finditer(text, timeout=timeout_seconds)
            if _HAVE_REGEX
            else compiled.finditer(text)  # no timeout; _refuse_unbounded ran first
        )
        duration_ms = (time.monotonic() - started) * 1000
        logger.info(
            "Regex search completed pattern_length=%d text_length=%d matches=%d duration_ms=%.1f",
            len(pattern),
            len(text),
            len(matches),
            duration_ms,
        )
        return matches
    except TimeoutError as exc:
        duration_ms = (time.monotonic() - started) * 1000
        logger.warning(
            "Regex search timed out pattern_length=%d text_length=%d timeout=%s duration_ms=%.1f",
            len(pattern),
            len(text),
            timeout_seconds,
            duration_ms,
        )
        raise RegexTimeoutError(
            "This regular expression search took too long and was stopped."
        ) from exc


def safe_subn(
    pattern: str,
    replacement: str | Callable[[Any], str],
    text: str,
    *,
    timeout_seconds: float = 1.0,
    flags: int = 0,
) -> tuple[str, int]:
    _refuse_unbounded(pattern, flags)
    started = time.monotonic()
    try:
        compiled = _compile_cached(pattern, flags)
        updated, count = (
            compiled.subn(replacement, text, timeout=timeout_seconds)
            if _HAVE_REGEX
            else compiled.subn(replacement, text)
        )
        duration_ms = (time.monotonic() - started) * 1000
        logger.info(
            (
                "Regex replace completed pattern_length=%d text_length=%d "
                "replacements=%d duration_ms=%.1f"
            ),
            len(pattern),
            len(text),
            count,
            duration_ms,
        )
        return updated, count
    except TimeoutError as exc:
        duration_ms = (time.monotonic() - started) * 1000
        logger.warning(
            "Regex replace timed out pattern_length=%d text_length=%d timeout=%s duration_ms=%.1f",
            len(pattern),
            len(text),
            timeout_seconds,
            duration_ms,
        )
        raise RegexTimeoutError(
            "This regular expression search took too long and was stopped."
        ) from exc
