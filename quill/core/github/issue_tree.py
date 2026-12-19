"""Read-only issue plan. A displayed occurrence has a path, not just an issue id."""

from __future__ import annotations

from dataclasses import dataclass, replace

from quill.core.github.items_provider import GitHubItem

MAX_ROWS = 5000
MAX_DEPTH = 8


@dataclass(frozen=True, slots=True)
class IssueNode(GitHubItem):
    node_id: str = ""
    database_id: int = 0
    repo: str = ""
    parent_id: str = ""
    parent_number: int = 0
    depth: int = 0
    total: int = 0
    done: int = 0
    blocked: bool = False
    linked: int = 0
    locked: bool = False
    archived: bool = False
    state_reason: str = ""
    permission: str = ""
    can_close: bool = False
    can_reopen: bool = False
    ancestors: tuple[str, ...] = ()
    leaf_reason: str = ""
    placeholder: str = ""
    anonymous: bool = False

    @property
    def path(self) -> tuple[str, ...]:
        return (*self.ancestors, self.node_id)

    @property
    def has_children(self) -> bool:
        return (
            (self.total > 0 or self.anonymous)
            and self.depth < MAX_DEPTH
            and not (self.is_pr or self.leaf_reason or self.placeholder)
        )

    def label(self, here: str) -> str:
        if self.placeholder or self.leaf_reason:
            return self.leaf_reason or self.title
        words = (
            f"{self.title} #{self.number}"
            if self.repo == here
            else f"{self.repo}#{self.number} {self.title}"
        )
        if self.state == "closed":
            words += ", closed"
        if self.blocked:
            words += ", blocked"
        if self.total:
            words += f", {self.done} of {self.total} done"
        return words


@dataclass(frozen=True, slots=True)
class Page:
    nodes: tuple[IssueNode, ...]
    cursor: str = ""
    remaining: int | None = None
    reset_at: str = ""


@dataclass(frozen=True)
class Ticket:
    path: tuple[str, ...]
    generation: int


def notice(parent: IssueNode, kind: str, text: str) -> IssueNode:
    return IssueNode(
        0,
        text,
        "",
        "",
        False,
        node_id="@" + kind,
        depth=parent.depth + 1,
        ancestors=parent.path,
        parent_id=parent.node_id,
        placeholder=kind,
        repo=parent.repo,
    )


class IssueTree:
    def __init__(self, rows: list[IssueNode], *, matches: bool = False, open_only: bool = False):
        self.roots = [r for r in rows if matches or r.is_pr or not r.parent_id][:MAX_ROWS]
        self.pages: dict[str, Page] = {}
        self.expanded: set[tuple[str, ...]] = set()
        self.pending: dict[tuple[str, ...], Ticket] = {}
        self.errors: set[tuple[str, ...]] = set()
        self.retry_more: set[tuple[str, ...]] = set()
        self.open_only = open_only
        self.generation = 0
        self.truncated = len(rows) > MAX_ROWS
        self.rate_low = False

    def begin(self, parent: IssueNode) -> Ticket:
        self.generation += 1
        ticket = Ticket(parent.path, self.generation)
        self.expanded.add(parent.path)
        self.pending[parent.path] = ticket
        self.errors.discard(parent.path)
        self.retry_more.discard(parent.path)
        return ticket

    def collapse(self, parent: IssueNode) -> None:
        prefix = parent.path
        self.expanded = {path for path in self.expanded if path[: len(prefix)] != prefix}
        self.pending = {
            path: t for path, t in self.pending.items() if path[: len(prefix)] != prefix
        }

    def fail(self, ticket: Ticket, *, append: bool = False) -> bool:
        if self.pending.get(ticket.path) != ticket:
            return False
        del self.pending[ticket.path]
        self.errors.add(ticket.path)
        if append:
            self.retry_more.add(ticket.path)
        return True

    def finish(self, ticket: Ticket, page: Page, *, append: bool = False) -> bool:
        if self.pending.get(ticket.path) != ticket:
            return False
        del self.pending[ticket.path]
        key = ticket.path[-1]
        old = self.pages.get(key, Page(()))
        previous = old.nodes if append else ()
        merged = {row.node_id: row for row in (*previous, *page.nodes)}
        available = (
            MAX_ROWS
            - len(self.roots)
            - sum(len(v.nodes) for k, v in self.pages.items() if k != key)
        )
        if len(merged) > available:
            self.truncated = True
        self.pages[key] = replace(page, nodes=tuple(merged.values())[: max(0, available)])
        if page.remaining is not None:
            self.rate_low = page.remaining < 50
        for path in list(self.pending):
            if (
                len(path) > len(ticket.path)
                and path[: len(ticket.path)] == ticket.path
                and path[len(ticket.path)] not in merged
            ):
                del self.pending[path]
        return True

    def visible(self) -> list[IssueNode]:
        result: list[IssueNode] = []

        def visit(row: IssueNode) -> None:
            page = self.pages.get(row.node_id)
            if page is not None and not page.nodes and not page.cursor:
                row = replace(row, total=0, done=0, anonymous=False)
            result.append(row)
            if row.path not in self.expanded or row.leaf_reason or row.depth >= MAX_DEPTH:
                return
            if page:
                for child in page.nodes:
                    if len(result) >= MAX_ROWS:
                        self.truncated = True
                        return
                    if self.open_only and child.state == "closed":
                        continue
                    reason = child.leaf_reason
                    if child.node_id in row.path:
                        reason = f"#{child.number} (also an ancestor, not expanded)"
                    visit(
                        replace(
                            child,
                            depth=row.depth + 1,
                            ancestors=row.path,
                            parent_id=row.node_id,
                            parent_number=row.number,
                            leaf_reason=reason,
                        )
                    )
            if len(result) >= MAX_ROWS:
                return
            if row.path in self.errors:
                result.append(
                    notice(row, "error", "Could not load sub-issues. Press Enter to retry.")
                )
            elif row.path in self.pending:
                result.append(notice(row, "loading", "Loading sub-issues..."))
            elif page and page.cursor:
                result.append(
                    notice(row, "more", f"Load more sub-issues ({len(page.nodes)} of {row.total})")
                )
            elif page and not page.nodes:
                result.append(notice(row, "empty", "No sub-issues."))

        for row in self.roots:
            if len(result) >= MAX_ROWS:
                self.truncated = True
                break
            visit(row)
        return result
