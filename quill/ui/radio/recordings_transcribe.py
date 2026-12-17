"""Radio Recordings: offer an existing file to an installed QUILL Transcribe."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from quill.core import app_launcher
from quill.core.quillville import actions, builtin, local
from quill.core.quillville.catalog import AppEntry
from quill.core.radio import recording_handoff
from quill.core.radio.recordings_index import STATUS_RECORDED
from quill.ui.list_stay_still import selected_rows
from quill.ui.radio.marks_shared import marks_on


@dataclass(frozen=True)
class _Target:
    app: AppEntry
    install: local.LocalInstall
    env: local.LocalEnvironment
    identity: tuple[Path, int, int, int, int]


def _target() -> _Target | None:
    """A concrete launcher is required. A shared interpreter alone proves nothing."""
    if not app_launcher.is_app_released("transcribe"):
        return None
    try:
        app = next(row for row in builtin.builtin_catalogue().apps if row.key == "transcribe")
        env = local.default_environment()
        # A portable Radio stays with its portable siblings. Do not even read
        # the PC's installations. Installed Radio uses Transcribe's own entry.
        entries = (
            []
            if env.portable
            else [
                item
                for item in env.uninstall_entries()
                if local.display_name_matches(item.display_name, app.uninstall_display_name)
                and recording_handoff.local_path(Path(item.install_location))
            ]
        )
        env = replace(
            env,
            quillville_dir=env.quillville_dir if env.portable else None,
            probe_slot=lambda _: None,
        )
        found = local.resolve_local(app, env, entries=entries, registrations=frozenset())
        exe = found.launcher
        if not exe or not recording_handoff.local_path(exe):
            return None
        if env.portable and not (exe.parent / "data").is_dir():
            return None
        stat = exe.stat()
        return _Target(
            app, found, env, (exe, stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns)
        )
    except Exception:  # noqa: BLE001 - an unavailable companion must not break Recordings
        return None


def _selection(dialog: Any) -> tuple[str, ...]:
    rows = selected_rows(dialog._list)
    if len(rows) != 1 or dialog._list.GetFocusedItem() not in (-1, rows[0]):
        return ()
    entry = dialog._selected()
    if not entry or entry.status != STATUS_RECORDED or entry.path is None:
        return ()
    marks = marks_on(dialog)
    if marks and (len(marks) != 1 or entry.id not in marks):
        return ()
    if any(item.path == entry.path for item in dialog._active_recordings()):
        return ()
    safe = bool(getattr(dialog._app_host, "_safe_mode", False))
    return recording_handoff.arguments(entry, safe=safe)


def _refuse(dialog: Any, reason: str) -> None:
    dialog._list.SetFocus()
    dialog._status.SetLabel(reason)
    dialog._announce(reason)


def menu_action(dialog: Any) -> Callable[[], None] | None:
    """Capture the choice while the menu is built; recheck both ends on activation."""
    args = _selection(dialog)
    if not args or (offered := _target()) is None:
        return None

    def run() -> None:
        if not dialog._list or dialog._list.IsBeingDeleted():
            return
        current = _target()
        if current is None or current.identity != offered.identity:
            _refuse(dialog, "QUILL Transcribe is no longer available. Reopen the recording menu.")
            return
        if _selection(dialog) != args:
            _refuse(
                dialog, "The recording changed or is unavailable. Select one saved recording again."
            )
            return
        if not actions.launch_app(
            current.app, current.install, local_env=current.env, extra_args=args
        ).ok:
            _refuse(dialog, "Could not open QUILL Transcribe. Your recording is still selected.")

    return lambda: dialog._wx.CallAfter(run)
