"""The last few AI failures and declines, raw words and all, for a bug report (#2612) -- wx-free.

An agent task or an Ask conversation that fails says one plain sentence and
keeps the engine's own words a line below (:mod:`quill.core.ai.task_failures`).
Those raw words are what a maintainer needs, and a person filing a bug from
the Help menu should not have to copy them out of a transcript. So each
failure, decline and limit pause is remembered here, newest first, and
:func:`bundle_text` puts them into the diagnostic bundle
(:mod:`quill.stability.crash_report`).

What is kept, and what is not:

* **Kept:** when, where (Ask, a document task, a project task, an app's
  task), how it ended, the layer, the error code, the plain sentence, and
  the raw detail.
* **Never kept:** the request, the document, or the answer. A failure record
  is about the fault, and a request is the person's own writing.
* **Never a secret.** The detail is redacted with the bundle's own rules
  (:func:`quill.stability.redaction.redact_text_for_bundle`) *before* it is
  written to disk, and the bundle redacts it again on the way out.

The file is ``diagnostics/ai-recent-failures.json`` under QUILL's data
folder, written atomically and capped at :data:`KEEP` entries. Recording never
raises: a disk that will not write costs the record, never the task.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

__all__ = [
    "FILE_NAME",
    "KEEP",
    "bundle_text",
    "load",
    "record_path",
    "remember",
    "remember_settled",
]

logger = logging.getLogger(__name__)

FILE_NAME = "ai-recent-failures.json"
#: How many are kept: enough for one bad afternoon, small enough to read.
KEEP = 20
#: A raw detail longer than this is cut: it is a clue, not a log.
_LONGEST_DETAIL = 2000


def record_path(data_dir: Path | None = None) -> Path:
    """Where the records are kept: ``diagnostics`` under QUILL's data folder."""
    if data_dir is None:
        from quill.core.paths import app_data_dir

        data_dir = app_data_dir()
    return data_dir / "diagnostics" / FILE_NAME


def _clean(text: str, longest: int) -> str:
    from quill.stability.redaction import redact_text_for_bundle

    cleaned = redact_text_for_bundle(str(text or "").strip())
    return cleaned if len(cleaned) <= longest else cleaned[:longest] + "…"


def load(data_dir: Path | None = None) -> list[dict[str, Any]]:
    """The records, newest first; [] when there are none or the file is unreadable."""
    from quill.core.storage import read_json

    try:
        raw = read_json(record_path(data_dir), default=[])
    except Exception:  # noqa: BLE001 - a bug report never fails on this
        return []
    return [item for item in raw if isinstance(item, dict)] if isinstance(raw, list) else []


def remember(
    where: str,
    status: str,
    *,
    layer: str = "",
    code: str = "",
    said: str = "",
    detail: str = "",
    data_dir: Path | None = None,
    now: datetime | None = None,
) -> None:
    """Keep one failure, decline or pause. Never raises."""
    try:
        from quill.core.storage import write_json_atomic

        entry = {
            "at": (now or datetime.now(UTC)).isoformat(timespec="seconds"),
            "where": _clean(where, 80),
            "status": _clean(status, 40),
            "layer": _clean(layer, 40),
            "code": _clean(code, 80),
            "said": _clean(said, 600),
            "detail": _clean(detail, _LONGEST_DETAIL),
        }
        records = [entry, *load(data_dir)][:KEEP]
        path = record_path(data_dir)
        path.parent.mkdir(parents=True, exist_ok=True)
        write_json_atomic(path, records)
    except Exception:  # noqa: BLE001 - the record is never worth the task
        logger.debug("AI failure record not written", exc_info=True)


def remember_settled(where: str, settled: Any) -> None:
    """Keep a task's ending (a :class:`~quill.core.ai.task_failures.Settled`) unless it finished."""
    if getattr(settled, "status", "") not in ("error", "declined", "paused"):
        return
    layer = getattr(settled, "layer", None)
    remember(
        where,
        settled.status,
        layer=str(layer or ""),
        code=str(getattr(settled, "code", "") or ""),
        said=str(getattr(settled, "said", "") or ""),
        detail=str(getattr(settled, "detail", "") or ""),
    )


def bundle_text(data_dir: Path | None = None) -> str:
    """The records as plain lines for the diagnostic bundle, or ""."""
    records = load(data_dir)
    if not records:
        return ""
    lines = [f"Recent AI failures and declines, newest first ({len(records)})"]
    for item in records:
        lines.append("")
        lines.append(f"{item.get('at', '')}: {item.get('where', '')}, {item.get('status', '')}")
        for label, key in (("Layer", "layer"), ("Code", "code"), ("Said", "said")):
            if item.get(key):
                lines.append(f"{label}: {item[key]}")
        lines.append(f"Detail: {item.get('detail') or '(none)'}")
    return "\n".join(lines) + "\n"
