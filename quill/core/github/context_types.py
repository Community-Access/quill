"""Immutable facts captured before opening a GitHub tree menu."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from quill.core.github.permissions import ViewerContext
from quill.core.workbench.actions import ActionRow


class NodeKind(StrEnum):
    ORGANIZATION = "tree_organization"
    REPOSITORY = "tree_repository"
    ISSUES_CATEGORY = "tree_category"
    ISSUE = "tree_issue"
    PULL_REQUEST = "tree_pull_request"
    LOAD_MORE = "tree_load_more"
    PLACEHOLDER = "tree_placeholder"


class Confirm(StrEnum):
    NONE = "none"
    ASK = "ask"
    PREVIEW = "preview"
    TYPED = "typed"


@dataclass(frozen=True)
class TreeFacts:
    max_depth: int = 8
    max_children: int = 100
    filtered: bool = False
    sorted: bool = False
    mode: str = "tree"


@dataclass(frozen=True)
class MoveSet:
    ids: tuple[str, ...]
    height: int = 1
    parents: tuple[str, ...] = ()
    stale: bool = False


@dataclass(frozen=True)
class Context:
    kind: NodeKind
    repo: str = ""
    number: int = 0
    node_id: str = ""
    depth: int = 0
    parent_id: str | None = None
    parent_closed: bool = False
    parent_number: int = 0
    subtree_height: int = 1
    above_children: int = 0
    expanded: bool = False
    linked_number: int = 0
    ancestors: tuple[str, ...] = ()
    children_total: int = 0
    children_open: int = 0
    children_loaded: bool = False
    siblings: int = 1
    position: int = 1
    state: str = "open"
    closed_reason: str = ""
    locked: bool = False
    open_blockers: int = 0
    blocking: int = 0
    linked_prs: int = 0
    is_plan_root: bool = False
    cross_repo: bool = False
    repo_archived: bool = False
    viewer: ViewerContext = field(default_factory=lambda: ViewerContext(signed_in=False))
    other_viewer: ViewerContext | None = None
    safe_mode: bool = False
    busy: bool = False
    loading: bool = False
    stale: bool = False
    has_tasks: bool | None = None
    marks: tuple[Context, ...] = ()
    cut: MoveSet | None = None
    tree: TreeFacts = TreeFacts()


@dataclass(frozen=True)
class Verdict:
    shown: bool
    enabled: bool
    reason: str
    confirm: Confirm
    label: str
    scope: str = "one"


@dataclass(frozen=True)
class Entry:
    action: ActionRow
    verdict: Verdict


@dataclass(frozen=True)
class ResolvedMenu:
    rows: tuple[Entry, ...]

    def by_id(self, command_id: str) -> Verdict:
        for entry in self.rows:
            if entry.action.command_id == command_id:
                return entry.verdict
        return Verdict(False, False, "This command is not available on this row.", Confirm.NONE, "")
