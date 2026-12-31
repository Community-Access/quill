"""The family's one installer preference: show each setup's full window, or run it quietly.

Owner decision, 2026-12-29: every install and update QuillVille or an app
starts runs quietly by default -- no wizard to find and no Next to press --
and says what it is doing in words instead
(:mod:`quill.core.updater.setup_progress`). The full wizard is kept behind one
preference, **Show each installer's full setup window**, off by default, for
anyone who wants to make each choice themselves.

**One switch for the family, not one per app.** It is about the family's
installers, and the same installer runs whether QuillVille or an app's own
Check for Updates starts it, so two copies of it could only disagree. It is set
in QuillVille (Options) and kept beside ``channels.json`` in the family folder
(:func:`quill.core.updater.channels.family_dir`), where every app reads it.

Written atomically; a damaged or missing file means the default. wx-free.
"""

from __future__ import annotations

from pathlib import Path

__all__ = ["FILE_NAME", "preferences_path", "set_show_setup_window", "show_setup_window"]

FILE_NAME = "install-preferences.json"


def preferences_path() -> Path:
    from quill.core.updater.channels import family_dir

    return family_dir() / FILE_NAME


def show_setup_window(path: Path | None = None) -> bool:
    """True when the person asked to see each installer's full setup window. Never raises."""
    from quill.core.storage import read_json

    try:
        raw = read_json(path or preferences_path(), default={})
    except Exception:  # noqa: BLE001 - an unreadable preference is the default
        return False
    value = raw.get("show_setup_window", False) if isinstance(raw, dict) else False
    return value if isinstance(value, bool) else False


def set_show_setup_window(enabled: bool, path: Path | None = None) -> None:
    """Remember the choice for the whole family. Raises :class:`OSError` when it cannot."""
    from quill.core.storage import read_json, write_json_atomic

    target = path or preferences_path()
    raw = read_json(target, default={})
    data = dict(raw) if isinstance(raw, dict) else {}
    data["show_setup_window"] = bool(enabled)
    target.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(target, data)
