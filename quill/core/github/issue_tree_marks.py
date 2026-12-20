"""Tree marking is independent of focus. A preview never authorizes its own send."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace

from quill.core.github.context_menu import Context, resolve
from quill.core.github.issue_tree import IssueNode


def markable(row: IssueNode) -> bool:
    return bool(row.node_id and not (row.placeholder or row.leaf_reason))


@dataclass
class Marks:
    ids: set[str] = field(default_factory=set)
    last_group: tuple[str, ...] | None = None

    def toggle(self, row: IssueNode) -> str:
        if not markable(row):
            return "Select an issue or a pull request to mark it."
        self.last_group = None
        self.ids.symmetric_difference_update({row.node_id})
        verb = "Marked" if row.node_id in self.ids else "Unmarked"
        return f"{verb}. {len(self.ids)} marked."

    def select(self, rows: Sequence[IssueNode], row: IssueNode) -> str:
        if self.last_group == row.ancestors:
            self.ids = {r.node_id for r in rows if markable(r)}
            self.last_group = None
            return f"Marked all {len(self.ids)} loaded."
        self.ids = {r.node_id for r in rows if r.ancestors == row.ancestors and markable(r)}
        self.last_group = row.ancestors
        return f"Marked {len(self.ids)} siblings."

    def visible(self, rows: Sequence[IssueNode]) -> list[IssueNode]:
        seen: set[str] = set()
        found = []
        for row in rows:
            if row.node_id in self.ids and row.node_id not in seen and markable(row):
                found.append(row)
                seen.add(row.node_id)
        return found

    def reconcile(self, loaded: Sequence[IssueNode]) -> int:
        before = len(self.ids)
        self.ids.intersection_update(r.node_id for r in loaded if markable(r))
        return before - len(self.ids)

    def clear(self) -> str:
        self.ids.clear()
        self.last_group = None
        return "Marks cleared."


@dataclass(frozen=True)
class PreviewRow:
    ctx: Context
    reason: str = ""


@dataclass(frozen=True)
class Outcome:
    confirmed: tuple[Context, ...]
    failed: tuple[PreviewRow, ...]
    untouched: tuple[Context, ...]


def preview(items: Sequence[Context], command: str) -> tuple[PreviewRow, ...]:
    result = []
    seen = set()
    for item in items:
        ctx = replace(item, marks=())
        if not ctx.node_id or ctx.node_id in seen:
            continue
        seen.add(ctx.node_id)
        verdict = resolve(ctx).by_id(command)
        reason = verdict.reason
        if items and ctx.kind != items[0].kind:
            reason = "Select just one kind of item."
        if command.endswith(".close_reopen") and ctx.state != items[0].state:
            reason = f"This issue is already {ctx.state}."
        result.append(PreviewRow(ctx, reason))
    return tuple(result)


def apply_preview(
    plan: Sequence[PreviewRow], send: Callable[[Context], bool], *, approved: bool = False
) -> Outcome:
    """A refusal returns False. An uncertain result stops the batch for reconciliation."""
    confirmed = []
    failed = []
    untouched = []
    stopped = not approved
    for row in plan:
        if row.reason:
            failed.append(row)
        elif stopped:
            untouched.append(row.ctx)
        else:
            try:
                result = send(row.ctx)
            except Exception:  # noqa: BLE001 - preserve earlier confirmations and stop
                result = None
            if result is True:
                confirmed.append(row.ctx)
            elif result is False:
                failed.append(PreviewRow(row.ctx, "GitHub refused the change."))
            else:
                stopped = True
                failed.append(PreviewRow(row.ctx, "Check this issue on GitHub before retrying."))
    return Outcome(tuple(confirmed), tuple(failed), tuple(untouched))
