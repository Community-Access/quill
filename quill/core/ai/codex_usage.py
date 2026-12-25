"""What Codex says is left on the ChatGPT plan, as a sentence (#2564).

Codex reports rate limits through ``account/rateLimits/read`` and the
``account/rateLimits/updated`` notification: a primary and a secondary window,
each with ``usedPercent`` and ``resetsAt``, and the plan type. Whether an
account signed in for plan sharing reports them at all is not known from here
(the decision of record leaves it to a real account), so this module is
written for both answers:

* a reading arrives: the row says what is left in each window, **by OpenAI's
  count**;
* Codex has worked this session and sent none: the row says
  :data:`NOT_REPORTED`, never a zero and never a guess;
* Codex has not worked yet this session: the row says :data:`NOT_READ`, because
  "does not report" would be a claim nobody has checked.

The reading is kept in memory for this session only, from an answer or a
notification the running Codex session already received. Nothing here makes a
request of its own, and nothing is money.

wx-free and strict-typed.
"""

from __future__ import annotations

import threading
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

__all__ = [
    "NOT_READ",
    "NOT_REPORTED",
    "CodexLimits",
    "CodexWindow",
    "clear_codex_limits",
    "codex_clause",
    "last_codex_limits",
    "limits_from_result",
    "note_codex_worked",
    "remember_codex_limits",
]

#: The row's words when the account reports nothing for plan sharing.
NOT_REPORTED = "Codex does not report usage for plan sharing."
#: Its words before Codex has worked in this session.
NOT_READ = "no count yet; Codex sends one while it works, if your plan reports one."

_MONTHS = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


@dataclass(frozen=True, slots=True)
class CodexWindow:
    """One rate-limit window: how much is used, how long it is, when it resets."""

    used_percent: float
    #: The window's length in minutes; 0 when Codex did not say.
    minutes: int = 0
    #: When it resets, as seconds since the epoch; 0 when Codex did not say.
    resets_at: int = 0

    @property
    def left_percent(self) -> int:
        return max(0, min(100, round(100 - self.used_percent)))


@dataclass(frozen=True, slots=True)
class CodexLimits:
    """Codex's last answer about the plan's limits."""

    primary: CodexWindow | None = None
    secondary: CodexWindow | None = None
    plan: str = ""

    @property
    def reported(self) -> bool:
        return self.primary is not None or self.secondary is not None


def _field(holder: Any, *names: str) -> Any:
    if not isinstance(holder, Mapping):
        return None
    for name in names:
        if name in holder and holder[name] is not None:
            return holder[name]
    return None


def _window(raw: Any) -> CodexWindow | None:
    used = _field(raw, "usedPercent", "used_percent")
    if used is None:
        return None
    try:
        percent = float(used)
    except (TypeError, ValueError):
        return None
    minutes = _field(raw, "windowDurationMins", "windowMinutes", "window_minutes") or 0
    resets = _field(raw, "resetsAt", "resets_at") or 0
    try:
        return CodexWindow(percent, int(minutes), int(resets))
    except (TypeError, ValueError):
        return CodexWindow(percent)


def limits_from_result(result: Any) -> CodexLimits:
    """Read an ``account/rateLimits/read`` answer or an ``updated`` notification.

    Both shapes are accepted: the limits at the top level, or under
    ``rateLimits``. Anything unreadable is "not reported".
    """
    inner = _field(result, "rateLimits", "rate_limits")
    holder = inner if isinstance(inner, Mapping) else result
    return CodexLimits(
        primary=_window(_field(holder, "primary")),
        secondary=_window(_field(holder, "secondary")),
        plan=str(_field(holder, "planType", "plan_type") or _field(result, "planType") or ""),
    )


def _window_name(minutes: int, fallback: str) -> str:
    if minutes <= 0:
        return fallback
    if minutes % (60 * 24 * 7) == 0:
        weeks = minutes // (60 * 24 * 7)
        return "this week's limit" if weeks == 1 else f"the {weeks}-week limit"
    if minutes % (60 * 24) == 0:
        days = minutes // (60 * 24)
        return "today's limit" if days == 1 else f"the {days}-day limit"
    if minutes % 60 == 0:
        return f"the {minutes // 60}-hour limit"
    return f"the {minutes}-minute limit"


def _reset_words(resets_at: int) -> str:
    if resets_at <= 0:
        return ""
    try:
        when = datetime.fromtimestamp(resets_at, UTC)
    except (OverflowError, OSError, ValueError):
        return ""
    return f"{_MONTHS[when.month - 1]} {when.day}, {when:%H:%M} UTC"


def _window_clause(window: CodexWindow, fallback: str) -> str:
    said = f"{window.left_percent} percent of {_window_name(window.minutes, fallback)} left"
    reset = _reset_words(window.resets_at)
    return f"{said}, resets {reset}" if reset else said


def codex_clause(limits: CodexLimits | None) -> str:
    """The clause after "Codex: " in the Usage view, and in Which AI Am I Using."""
    if limits is None:
        return NOT_READ
    if not limits.reported:
        return NOT_REPORTED
    parts = []
    if limits.primary is not None:
        parts.append(_window_clause(limits.primary, "the shorter limit"))
    if limits.secondary is not None:
        parts.append(_window_clause(limits.secondary, "the longer limit"))
    clause = "; ".join(parts)
    clause = clause[:1].upper() + clause[1:] + ", by OpenAI's count."
    if limits.plan:
        clause += f" Plan: {limits.plan}."
    return clause


# -- this session's last reading -------------------------------------------------------- #

_lock = threading.Lock()
_last: CodexLimits | None = None
_worked = False


def remember_codex_limits(result: Any) -> None:
    """Keep what a Codex session was just told. A reading with no window is ignored."""
    global _last
    limits = limits_from_result(result)
    if not limits.reported:
        return
    with _lock:
        _last = limits


def note_codex_worked() -> None:
    """Codex ran a turn: from now on, no reading means it does not report one."""
    global _worked
    with _lock:
        _worked = True


def last_codex_limits() -> CodexLimits | None:
    """The reading; an empty one when Codex worked and sent none; ``None`` before that."""
    with _lock:
        if _last is not None:
            return _last
        return CodexLimits() if _worked else None


def clear_codex_limits() -> None:
    global _last, _worked
    with _lock:
        _last = None
        _worked = False
