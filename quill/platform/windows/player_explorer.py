"""Player's own classic Explorer verbs; not file-default registration."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

from quill.core.windows_media import PLAYER_AUDIO_TYPES, PLAYER_PLAYLIST_TYPES

LABELS = (
    ("play", "Play with QUILL Player"),
    ("next", "Play Next in QUILL Player"),
    ("queue", "Add to QUILL Player Queue"),
    ("play-tree", "Play Folder Including Subfolders with QUILL Player"),
    ("queue-tree", "Queue Folder Including Subfolders with QUILL Player"),
)
DEFAULTS = frozenset({"play", "next", "queue"})


def verb_keys(action: str) -> tuple[str, ...]:
    if action not in dict(LABELS):
        raise ValueError("Unknown Player verb")
    owned = f"QuillPlayer.Explorer.{action}"
    directory = rf"Software\Classes\Directory\shell\{owned}"
    if action.endswith("-tree"):
        return (directory,)
    return (
        directory,
        *(
            rf"Software\Classes\SystemFileAssociations\{ext}\shell\{owned}"
            for ext in (*PLAYER_AUDIO_TYPES, *PLAYER_PLAYLIST_TYPES)
        ),
    )


def command(executable: Path, action: str) -> str:
    if action not in dict(LABELS) or '"' in str(executable) or "%" in str(executable):
        raise ValueError("Invalid Explorer command")
    return f'"{executable}" --player-explorer {action} -- "%1"'


class Registry:
    """Current-user view; every changed value is a Player-specific LegacyDisable."""

    def __init__(self) -> None:
        import winreg

        self.w = winreg
        self.access = winreg.KEY_READ | winreg.KEY_WOW64_64KEY

    def read(self, path: str, name: str) -> tuple[Any, int] | None:
        with self.w.OpenKey(self.w.HKEY_CURRENT_USER, path, 0, self.access) as key:
            try:
                return self.w.QueryValueEx(key, name)
            except FileNotFoundError:
                return None

    def set_disabled(self, path: str, value: tuple[Any, int] | None) -> None:
        with self.w.OpenKey(
            self.w.HKEY_CURRENT_USER, path, 0, self.w.KEY_SET_VALUE | self.w.KEY_WOW64_64KEY
        ) as key:
            if value is not None:
                self.w.SetValueEx(key, "LegacyDisable", 0, value[1], value[0])
            else:
                try:
                    self.w.DeleteValue(key, "LegacyDisable")
                except FileNotFoundError:
                    pass


def installed_registry() -> Registry | None:
    if (
        sys.platform != "win32"
        or not getattr(sys, "frozen", False)
        or os.environ.get("QUILL_PORTABLE")
    ):
        return None
    exe = Path(sys.executable)
    if exe.name.casefold() != "quillplayer.exe" or not exe.is_file():
        return None
    registry = Registry()
    try:
        for action, label in LABELS:
            for key in verb_keys(action):
                actual = registry.read(key + "\\command", "")
                model = registry.read(key, "MultiSelectModel")
                title = registry.read(key, "MUIVerb")
                if (
                    actual is None
                    or actual[0] != command(exe, action)
                    or model is None
                    or model[0] != "Single"
                    or title is None
                    or title[0] != label
                ):
                    return None
    except (OSError, ValueError):
        return None
    return registry


def current(registry: Any) -> set[str]:
    return {
        action
        for action, _ in LABELS
        if all(registry.read(path, "LegacyDisable") is None for path in verb_keys(action))
    }


def update(registry: Any, wanted: set[str]) -> None:
    if not wanted <= set(dict(LABELS)):
        raise ValueError("Unknown Explorer action")
    changes = [
        (action, path, registry.read(path, "LegacyDisable"))
        for action, _ in LABELS
        for path in verb_keys(action)
    ]
    completed = []
    try:
        for action, path, previous in changes:
            value = None if action in wanted else ("", 1)  # REG_SZ
            if previous != value:
                registry.set_disabled(path, value)
                completed.append((path, previous))
    except OSError:
        rollback_failed = False
        for path, previous in reversed(completed):
            try:
                registry.set_disabled(path, previous)
            except OSError:
                rollback_failed = True
        if rollback_failed:
            raise OSError("Explorer preferences rollback incomplete; reinstall to repair") from None
        raise
