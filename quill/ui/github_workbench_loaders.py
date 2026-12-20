"""The Workbench nodes the spike left unloaded, through the calls that already exist.

GitHub PRD section 11, Phase 3: Pinned, Favorites, Saved Searches, Files,
Milestones, Projects, Organizations and the repository admin pages now fill
their lists. Every one reuses an existing store or fetch, so there is no new
network call and no new egress row:

- ``local:`` reads :class:`quill.core.github.saved_items.GitHubSavedItems`, the
  same per-account file GitHub Items keeps its pins, favorites and searches in;
- ``files:`` is :meth:`GitHubRepoFilesMixin.fetch_repo_folder` (Browse
  Repository Files' call), one folder at a time, with an "Up one folder" row;
- ``milestones:`` is :meth:`GitHubMilestonesMixin.fetch_milestones`;
- ``projects:repository`` is :func:`quill.core.github.projects.list_projects`;
- ``admin:organizations`` and ``admin:org_repositories`` are
  :class:`quill.core.github.repo_admin.GitHubRepoAdminProvider`'s listings;
- ``discussions:pinned`` is the spotlight
  (:func:`quill.core.github.discussions.list_pinned_discussions`) and
  ``discussions:categories`` the categories New Discussion already reads,
  by section where GitHub gives sections
  (:func:`quill.core.github.discussion_categories.category_rows`); its
  "folder" is the open section, kept apart from Files' (:func:`place_key`);
- ``admin:general`` and ``admin:branch_protection`` list the settings commands
  the editor already has, as rows Enter runs (the change itself stays in the
  dialog it always used, so nothing is changed without that dialog's
  confirmation).

Rows are :class:`~quill.core.github.explore_models.ExploreRow`, so the list,
the details pane and the action table treat them like Explore's own. Every
loader runs off the UI thread.
"""

from __future__ import annotations

from typing import Any

from quill.core.github.explore_models import ExploreRow
from quill.core.github.navigation_state import account_key_for_token
from quill.core.workbench.tree import NodeSpec

__all__ = ["ADMIN_ACTIONS", "LOCAL_PREFIXES", "load_local", "place_key", "saved_items_for"]

LOCAL_PREFIXES = (
    "local:",
    "files:",
    "milestones:",
    "projects:",
    "admin:",
    "templates:",
    "discussions:",
)

#: The rows of the two admin pages: (editor command id, label, what it does).
ADMIN_ACTIONS: dict[str, tuple[tuple[str, str, str], ...]] = {
    "general": (
        ("github.rename_repository", "Rename Repository...", "Give the repository a new name."),
        (
            "github.change_repository_visibility",
            "Change Visibility...",
            "Make it public or private.",
        ),
        (
            "github.change_default_branch",
            "Change Default Branch...",
            "The branch pull requests target and the repository opens on.",
        ),
    ),
    "branch_protection": (
        (
            "github.configure_branch_protection",
            "Configure Branch Protection...",
            "Who may change a branch, and what a change needs first.",
        ),
        ("github.delete_branch", "Delete Branch...", "Delete a branch on GitHub. Asks first."),
    ),
}

#: A favorite's item type -> Explore's row kind.
_FAVORITE_KINDS = {"issue": "issue", "pr": "pr"}


def saved_items_for(items: Any) -> Any:
    """GitHub Items' pins, favorites and searches for this account."""
    from quill.core.github.saved_items import GitHubSavedItems

    return GitHubSavedItems.load(account_key=account_key_for_token(getattr(items, "token", None)))


def _tracked_rows(items: Any) -> list[ExploreRow]:
    """People > Tracked Accounts: kept accounts (favorites first), then favorite repositories."""
    from quill.core.github.tracked_accounts import TrackedAccounts

    store = TrackedAccounts.load(account_key_for_token(getattr(items, "token", None)))
    rows = [
        ExploreRow(
            account.label,
            f"{account.label}\nKept on this computer only; GitHub is not told. Enter opens it.",
            account.page,
            "",
            "org" if account.kind == "organization" else "person",
            account.login,
        )
        for account in store.listed()
    ]
    rows += [
        ExploreRow(
            f"Favorite repository: {repo}",
            f"{repo}\nA favorite on this computer only. It is not a GitHub star.",
            f"https://github.com/{repo}",
            repo,
            "repo",
            repo,
        )
        for repo in store.favorite_repositories
    ]
    return rows


def _local_rows(items: Any, view: str) -> list[ExploreRow]:
    if view == "tracked_accounts":
        return _tracked_rows(items)
    saved = saved_items_for(items)
    if view == "pinned":
        return [
            ExploreRow(repo, "Pinned repository.", f"https://github.com/{repo}", repo, "repo", repo)
            for repo in saved.pinned
        ]
    if view == "favorites":
        return [
            ExploreRow(
                f"{entry.title} ({entry.repo})" if entry.title else entry.url,
                "\n".join(part for part in (entry.subtitle, entry.url) if part),
                entry.url,
                entry.repo,
                _FAVORITE_KINDS.get(entry.item_type, "favorite"),
                entry.key,
                title=entry.title,
            )
            for entry in saved.favorites
        ]
    return [
        ExploreRow(query, "A saved search. Enter runs it.", "", "", "saved_search", query)
        for query in saved.searches or []
    ]


def _file_rows(items: Any, repository: str, folder: str) -> list[ExploreRow]:
    branch = items.fetch_default_branch(repository)
    rows: list[ExploreRow] = []
    if folder:
        parent = folder.rsplit("/", 1)[0] if "/" in folder else ""
        rows.append(
            ExploreRow("Up one folder", f"Back to /{parent}", "", repository, "folder", parent)
        )
    for entry in items.fetch_repo_folder(repository, branch, folder):
        url = entry.url or f"https://github.com/{repository}/blob/{branch}/{entry.path}"
        rows.append(
            ExploreRow(
                entry.label,
                f"{entry.path}\n{url}",
                url,
                repository,
                "folder" if entry.is_folder else "file",
                entry.path,
            )
        )
    return rows


def _organizations(items: Any) -> Any:
    from quill.core.github.repo_admin import GitHubRepoAdminProvider

    return GitHubRepoAdminProvider(getattr(items, "token", "") or "")


def _template_rows(items: Any, repository: str) -> list[ExploreRow]:
    """Repository > Templates (GitHub PRD 21.3): quill.core.github.template_catalog."""
    from quill.core.github.template_catalog import list_templates
    from quill.ui.github_workbench_templates import template_row_key

    return [
        ExploreRow(
            entry.label(),
            entry.detail(),
            entry.url,
            repository,
            "template",
            template_row_key(entry.kind, entry.source, entry.path, missing=entry.missing),
            title=entry.name,
        )
        for entry in list_templates(items.template_repository, repository)
    ]


#: Nodes whose open "folder" is their own, not the repository's Files folder.
_OWN_FOLDERS = frozenset({"discussion_categories"})


def place_key(node_key: str, instance: str) -> str:
    """Where a node's open folder is kept: Files' by repository, a section by its node too."""
    return f"{node_key}@{instance}" if node_key in _OWN_FOLDERS else instance


def _discussion_rows(items: Any, view: str, repository: str, section: str) -> tuple[Any, str]:
    """The spotlight, or the categories by section; ``(rows, the list's note)``."""
    if view == "pinned":
        from quill.core.github.discussions import list_pinned_discussions

        rows = list_pinned_discussions(getattr(items, "token", None), repository)
        return rows, "" if rows else "Nothing is pinned in this repository's Discussions."
    from quill.core.github.discussion_categories import category_rows

    _repository_id, categories = items.fetch_discussion_categories(repository)
    return category_rows(categories, repository, section)


def load_local(
    items: Any, node: NodeSpec, *, instance: str, folder: str = "", host: Any = None
) -> list[ExploreRow]:
    """Fetch the rows of a ``local:``, ``files:``, ``milestones:``, ``projects:``,
    ``discussions:`` or ``admin:`` node; *host* gets the list's note. Runs off the UI thread."""
    prefix, _, view = node.loader.partition(":")
    if prefix == "discussions":
        rows, note = _discussion_rows(items, view, instance, folder)
        if host is not None:
            host.local_note = note
        return list(rows)
    if node.loader == "local:checkout":
        from quill.core.github.handoffs import checkout
        from quill.stability.safe_subprocess import run_subprocess_safely

        root = getattr(host, "_checkout_roots", {}).get(instance)
        if not root:
            return [
                ExploreRow(
                    "Choose Local Checkout",
                    "Use Edit, Navigation Tools to choose a checkout for this repository.",
                )
            ]
        try:
            return checkout(root, instance, run_subprocess_safely)
        except Exception:  # noqa: BLE001 - keep local Git output private
            return [
                ExploreRow(
                    "Could not read this checkout",
                    "Check Git and choose a matching folder in Navigation Tools.",
                )
            ]
    if prefix == "local":
        return _local_rows(items, view)
    if prefix == "files":
        return _file_rows(items, instance, folder)
    if prefix == "templates":
        # An organization's defaults live in its .github repository (PRD 21.3).
        repository = f"{instance}/.github" if view == "organization" else instance
        return _template_rows(items, repository)
    if prefix == "milestones":
        return [
            ExploreRow(
                milestone.label(),
                milestone.summary(),
                getattr(milestone, "url", "") or f"https://github.com/{instance}/milestones",
                instance,
                "milestone",
                milestone.title,
            )
            for milestone in items.fetch_milestones(instance, state="all")
        ]
    if prefix == "projects":
        from quill.core.github.projects import list_projects

        result = list_projects(getattr(items, "token", "") or "", instance)
        return [
            ExploreRow(
                f"{project.title} (#{project.number})" + (", closed" if project.closed else ""),
                project.description or "A Project board.",
                project.url,
                instance,
                "project",
                project.node_id,
            )
            for project in result.items
        ]
    if view == "organizations":
        return [
            ExploreRow(
                login,
                "An organization you belong to.",
                f"https://github.com/{login}",
                "",
                "org",
                login,
            )
            for login in _organizations(items).list_organizations()
        ]
    if view == "org_repositories":
        return [
            ExploreRow(
                repo.full_name + (", private" if repo.is_private else ""),
                repo.description or "No description.",
                repo.html_url or f"https://github.com/{repo.full_name}",
                repo.full_name,
                "repo",
                repo.full_name,
            )
            for repo in _organizations(items).list_org_repositories(instance)
        ]
    return [
        ExploreRow(label, f"{what} Enter opens it.", "", instance, "admin_action", command)
        for command, label, what in ADMIN_ACTIONS.get(view, ())
    ]
