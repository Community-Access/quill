"""What a change across repositories did: results, history entries, partial steps.

Split from :mod:`quill.core.github.across_changes` (GATE-11), which re-exports
:class:`LogEntry`, :class:`Result` and :func:`results_summary`.

#4689 row 9: a step that changed some items and then stopped.

Label Merge Into and Move Open Items write once per issue. When GitHub refuses
one of them, or the item cap is reached, the items already moved are real
changes on GitHub: the outcome must say how many, and Change History must keep
them, rather than the whole repository being reported as "not changed".
:func:`each_item` runs the per-item writes and stops at the first refusal;
:class:`PartialChange` carries the sentence and the history entry for what
was done to :func:`quill.core.github.across_changes.apply`.

wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from quill.core.error_codes import CodedError
from quill.core.github.across import why_failed

__all__ = ["LogEntry", "PartialChange", "Result", "each_item", "results_summary"]


@dataclass(frozen=True, slots=True)
class LogEntry:
    """What Change History keeps for one repository's write (PRD 16.5, 18.5).

    *kind* and *ident* name a Properties sheet (``label``, ``milestone``,
    ``repository``) and *changes* its fields, so the history's Undo reverses
    the write through the sheet engine where *can_undo*; a write no sheet can
    reverse (a delete, a merge, a new ruleset) is logged with can_undo False.
    """

    kind: str
    ident: tuple[tuple[str, str], ...]
    target: str
    summary: str
    changes: tuple[tuple[str, str, object, object], ...] = ()
    can_undo: bool = False
    confirmed: bool = False


@dataclass(frozen=True, slots=True)
class Result:
    repository: str
    ok: bool
    said: str
    log: LogEntry | None = None
    #: Further history entries, when one repository's step changed several things
    #: (each dismissed alert is undone on its own).
    more: tuple[LogEntry, ...] = ()


def results_summary(results: Sequence[Result]) -> str:
    same = sum(1 for r in results if r.ok and r.said.startswith("no change"))
    done = sum(1 for r in results if r.ok) - same
    head = f"{done} of {len(results)} repositories changed."
    if same:
        head += f" {same} needed no change."
    failed = [f"{r.repository}: {r.said}" for r in results if not r.ok]
    return head + (" Not changed: " + "; ".join(failed) + "." if failed else "")


class PartialChange(CodedError):
    """Some of a repository's items changed, then it stopped; *log* records those."""

    code = "QUILL-GITHUB-ACROSS-PARTIAL"

    def __init__(self, said: str, log: LogEntry | None = None) -> None:
        super().__init__(said)
        self.said = said
        self.log = log


def each_item(numbers: Sequence[int], write: Callable[[int], None]) -> tuple[int, str]:
    """Run *write* on each number in turn: (how many were done, why it stopped, or "")."""
    done = 0
    for number in numbers:
        try:
            write(number)
        except Exception as exc:  # noqa: BLE001 - what was done is reported, not lost
            return done, f"#{number}: {why_failed(exc)}"
        done += 1
    return done, ""
