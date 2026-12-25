"""#4710 / #2700: hiding File in the Menu Editor destroys that menu and the Open
Recent submenu with it; a recent-menu refresh must then do nothing, not raise.

Real wx menus, because the failure is a wrapped C++ object that has been deleted.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.ui.main_frame_recent_documents import RecentDocumentsMixin


class _Frame(RecentDocumentsMixin):
    def __init__(self, wx: Any, recent: list[Path]) -> None:
        self._wx = wx
        self.frame = None
        self.recent_files = list(recent)
        self._safe_mode = True  # no pins read from disk
        self._recent_menu_ids: dict[int, Path] = {}
        self._id_clear_recent = wx.NewIdRef()
        self.routes_reapplied = 0
        self.refresh_requests = 0

    def _menu_updates_allowed(self) -> bool:
        return True

    def _request_menu_refresh(self) -> None:
        self.refresh_requests += 1

    def _reapply_menu_routes(self) -> None:
        self.routes_reapplied += 1


@pytest.fixture
def frame(wx_session_app: Any, tmp_path: Path) -> _Frame:
    import wx

    files = [tmp_path / "a.txt", tmp_path / "b.txt"]
    for target in files:
        target.write_text("x", encoding="utf-8")
    return _Frame(wx, files)


def test_refresh_fills_a_live_open_recent_menu(frame: _Frame) -> None:
    import wx

    frame._recent_menu = wx.Menu()
    try:
        frame._refresh_recent_menu()
        labels = [item.GetItemLabelText() for item in frame._recent_menu.GetMenuItems()]
        assert len(frame._recent_menu_ids) == 2
        assert any("a.txt" in label for label in labels)
        assert frame.routes_reapplied == 1
    finally:
        frame._recent_menu.Destroy()


def test_refresh_after_file_menu_was_destroyed_does_nothing(frame: _Frame) -> None:
    import wx

    file_menu = wx.Menu()
    frame._recent_menu = wx.Menu()
    file_menu.AppendSubMenu(frame._recent_menu, "Open Recent")
    frame._refresh_recent_menu()
    assert len(frame._recent_menu_ids) == 2

    # What _apply_menu_customization does to a hidden top-level menu.
    file_menu.Destroy()

    frame._refresh_recent_menu()  # raised RuntimeError before the fix

    # The destroyed rows no longer answer, and the dead menu is let go.
    assert frame._recent_menu_ids == {}
    assert frame._recent_menu_refs == []
    assert not hasattr(frame, "_recent_menu")
    assert frame.routes_reapplied == 1  # only the live refresh

    # Later refreshes (every file open) stay quiet too.
    frame._refresh_recent_menu()
    assert frame.routes_reapplied == 1


def test_a_rebuilt_menu_bar_brings_open_recent_back(frame: _Frame) -> None:
    import wx

    dead = wx.Menu()
    frame._recent_menu = dead
    dead.Destroy()
    frame._refresh_recent_menu()

    frame._recent_menu = wx.Menu()  # the next build, File shown again
    try:
        frame._refresh_recent_menu()
        assert len(frame._recent_menu_ids) == 2
    finally:
        frame._recent_menu.Destroy()
