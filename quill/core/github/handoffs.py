"""Private Workbench views, read-only checkout information and handoff text."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlsplit

from quill.core import local_git
from quill.core.git_worktree import list_worktrees
from quill.core.github.explore_models import ExploreRow
from quill.core.github.local_repo import named_github_remotes
from quill.core.paths import app_data_dir
from quill.core.storage import read_json, write_json_atomic


def handoff(repository: str, url: str, revision: str) -> str:
    parsed = urlsplit(url)
    if (
        not re.fullmatch(r"[\w.-]+/[\w.-]+", repository)
        or parsed.scheme != "https"
        or parsed.netloc != "github.com"
        or not (parsed.path + "/").casefold().startswith("/" + repository.casefold() + "/")
        or any(c.isspace() for c in url)
        or parsed.query
    ):
        raise ValueError("Choose an item with a GitHub link in this repository.")
    parts = [repository, url]
    if revision:
        parts.append(f"Revision: {revision}")
    if any(word in parsed.path for word in ("/blob/", "/pull/", "/tree/")):
        parts.append(url.replace("https://github.com/", "https://github.dev/", 1))
    return "\n".join(parts)


def _views(key: str) -> dict[str, Any]:
    if not re.fullmatch(r"[\w-]+", key):
        raise ValueError("Invalid account")
    path = app_data_dir() / f"github_views_{key}.json"
    raw = read_json(path, default=None) if path.exists() else {}
    if not isinstance(raw, dict):
        raise ValueError("Unreadable view file")
    return raw


def views(key: str, loader: str) -> dict[str, Any]:
    raw = _views(key).get(loader, {})
    if not isinstance(raw, dict) or any(not isinstance(v, dict) for v in raw.values()):
        raise ValueError("Unreadable views")
    return raw


def store_view(key: str, loader: str, name: str, settings: dict[str, Any]) -> None:
    data = _views(key)
    group = data.setdefault(loader, {})
    if not isinstance(group, dict) or name in group:
        raise ValueError("Choose a different name")
    group[name] = settings
    write_json_atomic(app_data_dir() / f"github_views_{key}.json", data)


def distance(root: str, runner: Any) -> str:
    try:
        counts = local_git._run_ok(
            root, runner, "rev-list", "--left-right", "--count", "HEAD...@{upstream}"
        )
        ahead, behind = map(int, counts.split())
    except Exception:  # noqa: BLE001 - no tracking branch or an unavailable Git command
        return "Ahead and behind are unknown. Check the tracking branch."
    return f"{ahead} ahead, {behind} behind the local tracking reference."


def checkout(root: str, repo: str, runner: Any) -> list[ExploreRow]:
    remotes = named_github_remotes(root)
    if repo.casefold() not in {r.casefold() for _, r in remotes}:
        raise ValueError("Choose a checkout with a matching remote.")
    status = local_git.get_status(root, runner=runner)
    branches = local_git.list_local_branches(root, runner=runner)
    trees = list_worktrees(runner, root)
    rows = [
        ExploreRow(f"Branch {status.branch}", distance(root, runner)),
        ExploreRow("GitHub remotes", ", ".join(f"{name}: {slug}" for name, slug in remotes)),
    ]
    rows.extend(
        ExploreRow("Changed: " + change.path, change.staged_label + ", " + change.unstaged_label)
        for change in status.changes
    )
    rows.extend(
        ExploreRow("Local branch: " + entry.name, "Current" if entry.is_current else "")
        for entry in branches
    )
    rows.extend(
        ExploreRow("Worktree: " + tree.path, tree.branch or tree.head) for tree in trees.worktrees
    )
    if not trees.ok:
        rows.append(ExploreRow("Check worktrees", trees.message))
    return rows
