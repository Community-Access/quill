"""What "Allow for this task" has granted, in words a person can audit (#2540).

A sighted person might remember what they allowed an hour ago; nobody can
glance at it, and a screen-reader user least of all. The approval gate
(:class:`quill.core.ai.approvals.ApprovalGate`) keeps each grant with the
sentence it was asked in and the time it was given; this module turns those
into rows, and holds every word the viewer says, so QUILL and QUILL Lite say
the same thing.

Three facts the wording never blurs:

* a grant covers **steps like** the one that was asked about (the same tool),
  not only that one step;
* removing a grant counts **from the next step**: a step already running is
  not stopped, and that is said in the window rather than left to be found;
* a grant **ends with the task**. Nothing here is saved anywhere.

The idea of a permissions viewer with Remove and Remove All comes from Kelly
Ford's The Chat Place (MIT); this is a re-implementation, not a copy.
"""

from __future__ import annotations

import time
from collections.abc import Iterable, Sequence

from quill.core.ai.approvals import TaskGrant
from quill.core.ai.permission_rules import Rule, rule_sentence

__all__ = [
    "NOTHING_ALLOWED",
    "NOTHING_TO_REMOVE",
    "NO_PROJECT_RULES",
    "REMOVAL_NOTE",
    "TITLE",
    "about",
    "ago",
    "clock_time",
    "grant_row",
    "grant_rows",
    "removed",
    "removed_all",
    "removed_note",
    "rule_rows",
]

TITLE = "Allowed for This Task"
NOTHING_ALLOWED = "Nothing is allowed for this task. Every step that changes something asks first."
NOTHING_TO_REMOVE = "Nothing is allowed for this task, so there is nothing to remove."
REMOVAL_NOTE = (
    "Removing one counts from the next step: a step that is already running is "
    "not stopped. Everything here ends when the task ends."
)
NO_PROJECT_RULES = "This project has no permission rules. Every command asks."


def clock_time(when: float) -> str:
    """*when* as a spoken clock time: ``2:05 PM``."""
    at = time.localtime(when)
    hour = at.tm_hour % 12 or 12
    return f"{hour}:{at.tm_min:02d} {'AM' if at.tm_hour < 12 else 'PM'}"


def ago(seconds: float) -> str:
    """How long since, in the coarsest unit that is still true."""
    minutes = int(max(0.0, seconds) // 60)
    if minutes < 1:
        return "just now"
    if minutes < 60:
        return "1 minute ago" if minutes == 1 else f"{minutes} minutes ago"
    hours = minutes // 60
    return "1 hour ago" if hours == 1 else f"{hours} hours ago"


def grant_row(grant: TaskGrant, now: float) -> str:
    """One grant as one sentence: what, then when."""
    what = grant.summary.strip().rstrip(".") or grant.tool_name
    return (
        f"Steps like: {what}. Allowed at {clock_time(grant.granted_at)}, "
        f"{ago(now - grant.granted_at)}."
    )


def grant_rows(grants: Iterable[TaskGrant], now: float) -> list[str]:
    return [grant_row(grant, now) for grant in grants]


def about(count: int) -> str:
    """The window's opening sentence: how much is allowed, and what removal does."""
    if count <= 0:
        return NOTHING_ALLOWED
    lead = (
        "1 kind of step runs without asking until this task ends."
        if count == 1
        else f"{count} kinds of step run without asking until this task ends."
    )
    return f"{lead} {REMOVAL_NOTE}"


def removed(left: int) -> str:
    """Said after Remove: the outcome, and what is still allowed."""
    rest = (
        "Nothing is allowed for this task now."
        if left <= 0
        else ("1 is still allowed." if left == 1 else f"{left} are still allowed.")
    )
    return f"Removed. It asks again from the next step. {rest}"


def removed_all(count: int) -> str:
    """Said after Remove All."""
    what = "Removed it." if count == 1 else f"Removed all {count}."
    return f"{what} Every step that changes something asks first, from the next step."


def removed_note(summary: str) -> str:
    """The conversation's record that a grant was taken back."""
    what = summary.strip().rstrip(".")
    return f"No longer allowed for this task: {what}. Steps like it ask again from the next step."


def rule_rows(rules: Sequence[Rule], policy: Sequence[Rule] = ()) -> list[str]:
    """The project's rules that apply, one sentence each, the organization's marked."""
    rows = [rule_sentence(rule) for rule in rules]
    rows.extend(f"Your organization: {rule_sentence(rule)}" for rule in policy)
    return rows
