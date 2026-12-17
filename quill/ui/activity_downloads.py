"""Show recent model transfers from the same history Progress keeps.

Opening Activity must not replay speech, create another record, or import
someone else's log into this session. Lite uses the active profile's root.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from quill.core import activity
from quill.core.work_progress import DONE, FAILED, KIND_MODEL_DOWNLOAD, STOPPED, WorkItem


def download_key(item_id: str) -> str:
    """A retry has a new id even if it installs the very same voice."""
    return f"download:{item_id}"


def _result(item: WorkItem) -> activity.ActionResult | None:
    if item.kind != KIND_MODEL_DOWNLOAD or item.state not in {DONE, FAILED, STOPPED}:
        return None
    stamp = item.finished_at or item.progress.updated_at or item.started_at
    try:
        if not stamp or stamp <= 0:
            return None
        when = datetime.fromtimestamp(stamp)
    except (OSError, ValueError, TypeError, OverflowError):
        return None
    outcome, description = {
        DONE: (activity.COMPLETED, "is ready to use"),
        FAILED: (activity.FAILED, "could not be downloaded"),
        STOPPED: (activity.CANCELLED, "download stopped"),
    }[item.state]
    name = item.title or "Speech model"
    # Never repeat raw server messages, paths or credentials from a history file.
    return activity.ActionResult(
        action="Download",
        object_name=name,
        outcome=outcome,
        summary=f"{name} {description}.",
        reason="Open Progress to review the problem and try again." if item.state == FAILED else "",
        details="To remove this download from history, select it in Progress and choose Forget.",
        operation_id=download_key(item.id),
        importance=activity.REVIEW,
        when=when,
    )


def recent_activity(host: Any) -> list[activity.ActionResult]:
    """Combine in-memory results and bounded saved downloads, newest first."""
    from quill.ui.work_progress_sources import source_for

    live = activity.LOG.recent()
    try:
        stored = source_for(host).store.items()
    except (OSError, TypeError, ValueError, AttributeError):
        return live
    retained = {download_key(item.id) for item in stored}
    live = [
        r for r in live if not r.operation_id.startswith("download:") or r.operation_id in retained
    ]
    seen = {r.operation_id for r in live}
    for item in stored:
        result = _result(item)
        if result is not None and result.operation_id not in seen:
            live.append(result)
            seen.add(result.operation_id)
    return sorted(live, key=lambda r: r.when, reverse=True)[: activity.LOG_LIMIT]
