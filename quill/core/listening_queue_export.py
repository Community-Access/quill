"""Portable listening-queue review and export scope."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape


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


def queue_playlist_text(items: tuple[QueueItem, ...]) -> str:
    """Ordered XSPF text for a listening queue or saved playlist."""
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<playlist version="1" xmlns="http://xspf.org/ns/0/">',
        "  <title>QUILL Listening Queue</title>",
        "  <trackList>",
    ]
    for item in items:
        address = item.local_path or item.downloadable_url
        if not address:
            continue
        lines.append("    <track>")
        lines.append(f"      <title>{escape(item.title)}</title>")
        if item.local_path:
            location = Path(item.local_path)
            try:
                location_text = location.resolve().as_uri()
            except (OSError, ValueError):
                location_text = str(location)
            lines.append(f"      <location>{escape(location_text)}</location>")
        else:
            lines.append(f"      <location>{escape(address)}</location>")
        if item.public_identifier:
            lines.append(f"      <identifier>{escape(item.public_identifier)}</identifier>")
        lines.append("    </track>")
    lines.append("  </trackList>")
    lines.append("</playlist>")
    return "\n".join(lines) + "\n"
