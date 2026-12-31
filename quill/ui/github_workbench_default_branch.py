"""Ask for a branch, starting from the repository's own default branch.

Upload SARIF and New Codespace used to offer "main", which is wrong for a
repository whose default is "trunk", "master" or "develop" (#4689 row 72).
The default is read off the UI thread through the items provider's existing
repository read, and "main" stays only as the fallback when it cannot be read.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

__all__ = ["ask_branch_from_default"]


def _default_branch(items: Any, repository: str) -> str:
    fetch = getattr(items, "fetch_default_branch", None)
    if fetch is None:
        return "main"
    try:
        return str(fetch(repository) or "main")
    except Exception:  # noqa: BLE001 - the question still gets asked, with "main"
        return "main"


def ask_branch_from_default(
    host: Any, repository: str, title: str, prompt: str, then: Callable[[str], None]
) -> None:
    """Read the default branch, ask *prompt* starting from it, and hand on the answer."""
    items = getattr(host, "items", None)

    def asked(default: str) -> None:
        branch = host._ask_text(title, prompt, value=default)
        if branch:
            then(branch)

    host._background(
        f"read {repository}'s default branch",
        lambda: _default_branch(items, repository),
        asked,
    )
