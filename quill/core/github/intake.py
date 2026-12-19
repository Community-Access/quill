"""New issue checks and account-local reusable replies."""

from __future__ import annotations

import re
from typing import Any

from quill.core.paths import app_data_dir
from quill.core.storage import read_json, write_json_atomic


def check_title(host: Any, repo: str, title: str, preview: str, finish: Any) -> None:
    search = getattr(host.items, "search_items", None)
    words = " ".join(re.findall(r"\w+", title)[:8])[:160]
    if (
        not search
        or not words
        or not host._confirm(
            "Check for Possible Duplicates",
            f"Search GitHub in {repo} for title words '{words}' before the preview? "
            "No skips the search. Nothing will be created without a separate confirmation.",
        )
    ):
        finish(preview)
        return

    def work() -> str:
        try:
            found = search(repo, "is:issue in:title " + words, limit=5)
        except Exception:  # noqa: BLE001 - a failed check must not imply there were no matches
            return "Search failed, so check Issues before creating this issue."
        if not found:
            return "No matching titles returned."
        return "Possible Duplicate Issues\n" + "\n".join(
            f"#{item.number} {item.title}" for item in found
        )

    host._background("check issue titles", work, lambda result: finish(result + "\n\n" + preview))


def replies(key: str, *, save: tuple[str, str] | None = None) -> dict[str, str]:
    if not key or not re.fullmatch("[a-zA-Z0-9-]+", key):
        raise ValueError("No local account")
    path = app_data_dir() / f"github_replies_{key}.json"
    data = read_json(path, default=None) if path.exists() else {}
    if not isinstance(data, dict) or any(not isinstance(v, str) for v in data.values()):
        raise ValueError("Unreadable replies")
    if save:
        name, body = save
        if name in data:
            raise ValueError("Already saved")
        data[name] = body
        write_json_atomic(path, data)
    return data
