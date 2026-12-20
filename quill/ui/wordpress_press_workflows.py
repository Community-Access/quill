"""QuillPress entry points for local drafts and site-wide changes."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any


def workflow_commands(commands: Any) -> list[tuple[str, str, Callable[[], None]]]:
    return [
        ("wordpress.open_local_draft", "Open Local &Draft...", commands.cmd_open_local_draft),
        (
            "wordpress.site_find_replace",
            "Site-wide &Find and Replace...",
            commands.cmd_site_find_replace,
        ),
        ("wordpress.undo_site_fix", "&Undo Site Fix...", commands.cmd_undo_site_fix),
        ("wordpress.sites", "Si&tes...", commands.cmd_sites),
    ]


def start_home(commands: Any) -> None:
    if not commands.sites().sites:
        commands.cmd_connect()
    commands.host.press_refresh_waiting()
    if commands.offline_queue().entries():
        commands.watch_documents()


def waiting_rows(commands: Any) -> list[str]:
    entries = commands.offline_queue().entries()
    if not entries:
        return []
    names = {s.id: s.name for s in commands.sites().sites}
    return [
        f"{entry.title or 'Untitled'}, {'publish' if entry.publish else 'draft'}, "
        f"{names.get(entry.site_id, 'site no longer connected')}"
        for entry in entries
    ]
