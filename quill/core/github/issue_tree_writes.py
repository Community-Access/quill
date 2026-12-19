"""Guard hierarchy edits with fresh membership and record only confirmed inverses."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace

from quill.core.github.dry_run import stop_if_dry
from quill.core.github.issue_housekeeping import GitHubIssueHousekeeping, SubIssue
from quill.core.github.issue_relations import GitHubIssueRelations, IssueRef
from quill.core.github.items_errors import GitHubItemsError

_CHANGED = "The hierarchy changed on GitHub, so refresh it before moving the issue."


@dataclass(frozen=True)
class Level:
    parent: IssueRef
    children: tuple[IssueRef, ...]
    ancestors: tuple[int, ...]


@dataclass(frozen=True)
class Move:
    child: IssueRef
    source: Level | None
    target: Level | None
    position: int
    height: int

    def check(self) -> int:
        source, target = self.source, self.target
        old = 0
        if not self.child.id or not self.child.number or not (source or target):
            raise GitHubItemsError(_CHANGED)
        if source:
            if source.children.count(self.child) != 1:
                raise GitHubItemsError(_CHANGED)
            old = source.children.index(self.child)
        if target:
            if self.child.id in (*target.ancestors, target.parent.id):
                raise GitHubItemsError("Choose a parent outside this issue's subtree.")
            if self.height < 1 or len(target.ancestors) + self.height > 8:
                raise GitHubItemsError("Choose a shallower parent within eight levels.")
            if source and source.parent.id == target.parent.id and source != target:
                raise GitHubItemsError(_CHANGED)
            if source != target:
                if any(c.id == self.child.id for c in target.children):
                    raise GitHubItemsError(_CHANGED)
                if len(target.children) >= 100:
                    raise GitHubItemsError("This parent has 100 children, so choose another one.")
            if not 0 <= self.position <= len(target.children) - int(source == target):
                raise GitHubItemsError(_CHANGED)
            if source == target and old == self.position:
                raise GitHubItemsError("This issue is already there, so choose another position.")
        return old


@dataclass(frozen=True)
class Result:
    inverse: Move
    partial: bool = False


def apply_move(
    move: Move,
    recheck: Callable[[Move], Move],
    relations: GitHubIssueRelations,
    reorder: Callable[[Level, int, int], None],
) -> Result:
    """The caller rechecks permissions, ancestry and full sibling lists before sending."""
    old = move.check()
    if recheck(move) != move:
        raise GitHubItemsError(_CHANGED)
    stop_if_dry(f"change the placement of #{move.child.number}")
    child, source, target = move.child, move.source, move.target
    if source == target:
        assert source is not None
        reorder(source, old, move.position)
        items = list(source.children)
        items.insert(move.position, items.pop(old))
        updated = replace(source, children=tuple(items))
        return Result(Move(child, updated, updated, old, move.height))
    before = None
    if source:
        before = replace(source, children=tuple(c for c in source.children if c.id != child.id))
    if target is None:
        assert source is not None
        relations.remove_sub_issue(source.parent.repo, source.parent.number, child)
        return Result(Move(child, None, before, old, move.height))
    relations.add_sub_issue(
        target.parent.repo, target.parent.number, child, move=source is not None
    )
    appended = replace(target, children=(*target.children, child))
    if move.position == len(target.children):
        return Result(Move(child, appended, before, old, move.height))
    try:
        reorder(appended, len(target.children), move.position)
    except Exception:  # noqa: BLE001 - the link was confirmed, placement must be reread
        return Result(Move(child, appended, before, old, move.height), partial=True)
    items = list(target.children)
    items.insert(move.position, child)
    return Result(Move(child, replace(target, children=tuple(items)), before, old, move.height))


def outline(rows: Iterable[tuple[int, IssueRef]]) -> str:
    lines = []
    for depth, issue in rows:
        mark = "x" if issue.state == "closed" else " "
        title = " ".join(issue.title.splitlines())
        lines.append(f"{'  ' * depth}- [{mark}] #{issue.number} {title}")
    return "\n".join(lines)


def reorder_level(client: GitHubIssueHousekeeping, level: Level, old: int, position: int) -> None:
    order = [SubIssue(c.id, c.number, c.title, c.state) for c in level.children]
    expected = [c.id for c in order]
    expected.insert(position, expected.pop(old))
    stop_if_dry(f"move #{order[old].number} to position {position + 1}")
    actual = client.move_sub_issue(
        level.parent.repo, level.parent.number, order, old, position - old
    )
    if [c.id for c in actual] != expected:
        raise GitHubItemsError("GitHub did not confirm the new order, so refresh before retrying.")
