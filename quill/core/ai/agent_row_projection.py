"""Incremental accessible list updates for the agent looks (#5205/#2611).

A native widget must not replace its contents or move focus merely because a
record was appended. These are presentation rows, not conversation records:
the model remains authoritative. The adapter applies removals, appends and
in-place replacements by stable ID, and reorders only when explicitly safe.
It never needs to infer identity from an editable title or list position.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol


class Row(Protocol):
    @property
    def id(self) -> str: ...


@dataclass(frozen=True, slots=True)
class RowChanges[R: Row]:
    """The minimal row changes since the last native list presentation.

    Apply remove, append, replace (by identity) in that order. Reorder is None
    when the natural survivor/append order already matches. Never reset the
    whole list, select another row, or overwrite a review field from this
    delta. The focused row's display label may be frozen until it loses focus.
    """

    rows: tuple[R, ...]
    remove_ids: tuple[str, ...] = ()
    append: tuple[R, ...] = ()
    replace: tuple[R, ...] = ()
    reorder: tuple[str, ...] | None = None


def reconcile_rows[R: Row](
    previous: Sequence[R], desired: Sequence[R], *, focused_id: str = ""
) -> RowChanges[R]:
    """Compare display snapshots; keep the focused row's label unchanged.

    The caller decides the desired order (a focused sessions list defers
    sorting before building these rows). This deliberately does not retain a
    stale record as authority: an action resolves the current model by ID.
    """

    old = {row.id: row for row in previous}
    new = {row.id: row for row in desired}
    if len(old) != len(previous) or len(new) != len(desired):
        raise ValueError("Every agent list row requires a unique identity.")
    rows = tuple(old[row.id] if row.id == focused_id and row.id in old else row for row in desired)
    remove_ids = tuple(row.id for row in previous if row.id not in new)
    appended = tuple(row for row in rows if row.id not in old)
    updated = tuple(row for row in rows if row.id in old and row != old[row.id])
    natural = tuple(row.id for row in previous if row.id in new) + tuple(row.id for row in appended)
    order = tuple(row.id for row in rows)
    return RowChanges(rows, remove_ids, appended, updated, order if natural != order else None)
