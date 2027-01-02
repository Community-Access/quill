"""Back Up and Restore Family Settings in Quill Beacon's File menu and palette.

The same two commands, on the same keys, as every other QUILL app
(:mod:`quill.ui.family_backup_commands`). The zip holds settings: Beacon's own
preferences and edition among them, never the library. Sync History's snapshots
are a different thing and stay as they are: whole copies of the library, made
before each sync, that one sync can be rolled back to
(:mod:`quill.apps.beacon.sync_snapshots`).
"""

from __future__ import annotations

from typing import Any

from quill.apps.beacon.commands import Command
from quill.core.app_keymaps import APP_KEYMAPS

__all__ = ["append_rows", "palette_rows"]

_KEYS = APP_KEYMAPS["beacon"]


def _handlers(frame: Any) -> tuple[Any, Any]:
    from quill.ui.family_backup_commands import family_backup_handlers

    back_up, restore = family_backup_handlers(
        frame, app_key="beacon", app_name="Quill Beacon", announce=frame.announcer.say
    )
    return (lambda _e: back_up()), (lambda _e: restore())


def append_rows(frame: Any, menu: Any) -> None:
    """The two rows, a separator on each side."""
    back_up, restore = _handlers(frame)
    menu.AppendSeparator()
    frame._add(
        menu,
        f"Back &Up Family Settings...\t{_KEYS['beacon.family_backup']}",
        back_up,
        "Save the settings of every QUILL app in one file",
    )
    frame._add(
        menu,
        f"&Restore Family Settings...\t{_KEYS['beacon.family_restore']}",
        restore,
        "Read back a family settings backup",
    )
    menu.AppendSeparator()


def palette_rows(frame: Any) -> list[Command]:
    back_up, restore = _handlers(frame)
    return [
        Command("Back Up Family Settings", _KEYS["beacon.family_backup"], back_up),
        Command("Restore Family Settings", _KEYS["beacon.family_restore"], restore),
    ]
