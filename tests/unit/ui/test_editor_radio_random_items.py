"""The editor's Radio menu must build on a frame that is not an AppShell.

QUILL's MainFrame has no ``_keep_menu_ids`` (only the standalone app shells
do), so ``_radio_add_random_items`` crashed QUILL at startup on a fresh
profile with Radio turned on.
"""

from __future__ import annotations

from typing import Any

import quill.apps.radio_random_menu as random_menu
from quill.ui.main_frame_radio import RadioMixin


class _EditorLikeFrame:
    """No _keep_menu_ids, like the editor's MainFrame."""

    _wx = object()


class _ShellLikeFrame(_EditorLikeFrame):
    def __init__(self) -> None:
        self.kept: list[Any] = []

    def _keep_menu_ids(self, *refs: Any) -> None:
        self.kept.extend(refs)


def _fake_build(app: Any, menu: Any, wx: Any) -> tuple[str, str]:
    return ("station-id", "favorite-id")


def test_editor_frame_without_keep_menu_ids_pins_the_refs(monkeypatch: Any) -> None:
    monkeypatch.setattr(random_menu, "build_random_items", _fake_build)
    frame = _EditorLikeFrame()
    RadioMixin._radio_add_random_items(frame, object())  # type: ignore[arg-type]
    assert frame._radio_menu_id_refs == ["station-id", "favorite-id"]  # type: ignore[attr-defined]


def test_app_shell_frame_still_uses_keep_menu_ids(monkeypatch: Any) -> None:
    monkeypatch.setattr(random_menu, "build_random_items", _fake_build)
    frame = _ShellLikeFrame()
    RadioMixin._radio_add_random_items(frame, object())  # type: ignore[arg-type]
    assert frame.kept == ["station-id", "favorite-id"]
    assert not hasattr(frame, "_radio_menu_id_refs")
