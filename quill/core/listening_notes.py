"""Listening notes with source identity and replay positions."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from html import escape


@dataclass(frozen=True, slots=True)
class ListeningNote:
    identity: str
    source_title: str
    source_kind: str
    position_ms: int
    text: str
    created_at: datetime
    replay_url: str = ""
    recording_path: str = ""


@dataclass(frozen=True, slots=True)
class ListeningNoteExport:
    title: str
    text: str


def insert_export_deduplicated(
    existing: Iterable[ListeningNote],
    selected: Iterable[ListeningNote],
) -> tuple[ListeningNote, ...]:
    kept = list(existing)
    seen = {(item.identity, item.position_ms, item.text) for item in kept}
    for item in selected:
        key = (item.identity, item.position_ms, item.text)
        if key not in seen:
            kept.append(item)
            seen.add(key)
    return tuple(kept)


def render_markdown(
    notes: Iterable[ListeningNote],
) -> str:
    lines = ["# Listening Notes", ""]
    grouped: dict[str, list[ListeningNote]] = {}
    for note in notes:
        grouped.setdefault(note.source_title or "Unknown source", []).append(note)
    for title in sorted(grouped, key=str.casefold):
        lines.append(f"## {title}")
        lines.append("")
        for note in sorted(grouped[title], key=lambda item: item.created_at):
            seconds = max(0, note.position_ms // 1000)
            hours, remainder = divmod(seconds, 3600)
            minutes, secs = divmod(remainder, 60)
            stamp = f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"
            replay = (
                f"[{stamp}]({note.replay_url})"
                if note.replay_url
                else f"{stamp} (no replay available)"
            )
            lines.append(f"- {replay} - {note.text}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_html(notes: Iterable[ListeningNote]) -> str:
    """Accessible, heading-based HTML export for QUILL or Lite."""
    grouped: dict[str, list[ListeningNote]] = {}
    for note in notes:
        grouped.setdefault(note.source_title or "Unknown source", []).append(note)
    lines = [
        "<!doctype html>",
        '<html lang="en"><head><meta charset="utf-8">',
        "<title>Listening Notes</title></head><body>",
        "<h1>Listening Notes</h1>",
    ]
    for title in sorted(grouped, key=str.casefold):
        lines.append(f"<h2>{escape(title)}</h2><ul>")
        for note in sorted(grouped[title], key=lambda item: item.created_at):
            seconds = max(0, note.position_ms // 1000)
            hours, remainder = divmod(seconds, 3600)
            minutes, secs = divmod(remainder, 60)
            stamp = f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"
            replay = (
                f'<a href="{escape(note.replay_url, quote=True)}">{escape(stamp)}</a>'
                if note.replay_url
                else f"{escape(stamp)} (no replay available)"
            )
            lines.append(f"<li>{replay} - {escape(note.text)}</li>")
        lines.append("</ul>")
    lines.append("</body></html>")
    return "\n".join(lines)
