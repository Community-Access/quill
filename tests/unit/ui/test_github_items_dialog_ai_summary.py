"""A late AI summary stays with the item it was written for and does not take focus."""

from __future__ import annotations

import pytest
import wx

from quill.core.github.items_provider import GitHubItem
from quill.ui.github_items_dialog import GitHubItemsDialog
from tests.wx_session import patch_call_after, shared_wx_app


class _FakeProvider:
    def fetch_issue_comments(self, repo: str, number: int) -> list[dict[str, str]]:
        return []


def _item(number: int) -> GitHubItem:
    return GitHubItem(number, f"Item {number}", "open", f"https://x/{number}", False, body="b")


@pytest.fixture
def dlg(monkeypatch: pytest.MonkeyPatch):
    shared_wx_app()
    patch_call_after(monkeypatch, lambda fn, *a, **k: fn(*a, **k))
    frame = wx.Frame(None)
    dialog = GitHubItemsDialog(frame, _FakeProvider(), initial_repo="owner/repo")
    dialog._repo = "owner/repo"
    dialog._rows = [_item(12), _item(15)]
    dialog._fetch_comments = lambda idx, item: setattr(  # no network in a unit test
        dialog, "_comment_target", (dialog._repo, item.number)
    )
    spoken: list[str] = []
    dialog._announce = spoken.append
    dialog.spoken = spoken
    focused: list[bool] = []
    dialog._details.SetFocus = lambda: focused.append(True)
    dialog.focused = focused
    yield dialog
    dialog.dialog.Destroy()
    frame.Destroy()


def test_a_summary_for_the_selected_item_is_shown_without_moving_focus(dlg) -> None:
    dlg._show_detail(0)
    dlg._on_summary_ready(12, "Short.", "https://x/12")
    assert dlg._details.GetValue().startswith("AI SUMMARY of #12:\nShort.")
    assert dlg.focused == []
    assert dlg.spoken == ["Summary ready for #12. Tab to the details to read it."]


def test_a_late_summary_does_not_land_on_the_item_now_selected(dlg) -> None:
    dlg._show_detail(0)
    dlg._show_detail(1)  # the person arrowed on while the AI worked
    before = dlg._details.GetValue()
    dlg._on_summary_ready(12, "Short.", "https://x/12")
    assert dlg._details.GetValue() == before and "AI SUMMARY" not in before
    assert dlg.focused == []
    assert "Select it again" in dlg.spoken[-1] and "Short." not in dlg.spoken[-1]
    dlg._show_detail(0)  # back on #12: its summary is there
    assert dlg._details.GetValue().startswith("AI SUMMARY of #12:")


def test_a_second_summary_replaces_the_first_on_the_same_item(dlg) -> None:
    dlg._show_detail(0)
    dlg._on_summary_ready(12, "First.", "https://x/12")
    dlg._on_summary_ready(12, "Second.", "https://x/12")
    text = dlg._details.GetValue()
    assert text.count("AI SUMMARY of #12") == 1 and "Second." in text and "First." not in text
