"""The Items list in Full mode does not repeat the row the screen reader already speaks."""

from __future__ import annotations

import pytest
import wx

from quill.core.github.items_provider import GitHubBranch
from quill.ui.github_items_dialog import VIEW_BRANCHES, GitHubItemsDialog
from tests.wx_session import patch_call_after, shared_wx_app


class _FakeProvider:
    pass


@pytest.fixture
def dlg(monkeypatch: pytest.MonkeyPatch):
    shared_wx_app()
    patch_call_after(monkeypatch, lambda fn, *a, **k: fn(*a, **k))
    frame = wx.Frame(None)
    dialog = GitHubItemsDialog(frame, _FakeProvider(), initial_repo="owner/repo")
    dialog._repo = "owner/repo"
    spoken: list[str] = []
    dialog._announce = spoken.append
    dialog.spoken = spoken
    yield dialog
    dialog.dialog.Destroy()
    frame.Destroy()


def test_full_mode_selection_is_not_announced_a_second_time(dlg) -> None:
    dlg._view = VIEW_BRANCHES
    dlg._rows = [GitHubBranch(name="main", commit_sha="a" * 40, url="u")]
    dlg._list_mode = "full"

    class _Event:
        @staticmethod
        def GetIndex() -> int:
            return 0

    dlg._on_select(_Event())
    assert dlg.spoken == []
