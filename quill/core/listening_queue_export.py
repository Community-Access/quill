"""Portable listening-queue review and export scope."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class QueueItem:
    title: str
    source_id: str
    local_path: str = ""
    downloadable_url: str = ""
    public_identifier: str = ""
    expires: bool = False


@dataclass(frozen=True, slots=True)
class QueueExportReview:
    included: tuple[QueueItem, ...]
    excluded: tuple[tuple[QueueItem, str], ...]

    @property
    def count(self) -> int:
        return len(self.included)


def review_queue(
    items: tuple[QueueItem, ...],
    *,
    allow_copy: bool,
    allow_download: bool,
) -> QueueExportReview:
    included: list[QueueItem] = []
    excluded: list[tuple[QueueItem, str]] = []
    for item in items:
        if item.local_path:
            candidate = Path(item.local_path)
            if allow_copy and candidate.is_file():
                included.append(item)
            elif not allow_copy:
                excluded.append((item, "Copying local files was not selected."))
            else:
                excluded.append((item, "The local file is missing or unavailable."))
        elif item.downloadable_url:
            if item.expires:
                excluded.append((
                    item,
                    "The download link expires and cannot be transferred safely.",
                ))
            elif allow_download:
                included.append(item)
            else:
                excluded.append((item, "Downloading was not selected."))
        else:
            excluded.append((item, "This item has no transferable local file or stable download."))
    return QueueExportReview(tuple(included), tuple(excluded))
