"""Going through many unfollows after Sync Now, with a real window."""

from __future__ import annotations

from typing import Any

import pytest

from quill.core.sync.subscriptions_state import load_state, save_state
from quill.ui import sync_unfollow_review as review

wx = pytest.importorskip("wx")


@pytest.fixture
def held(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> Any:
    monkeypatch.setattr(review, "app_data_dir", lambda: tmp_path)
    state = load_state(tmp_path)
    state["held"] = {
        f"sub:{n}": {"title": f"Show & {n}", "device": "Phone", "at": "2027-01-01T00:00:00Z"}
        for n in range(6)
    }
    save_state(tmp_path, state)
    return tmp_path


@pytest.fixture
def frame() -> Any:
    app = wx.App.Get() or wx.App()
    window = wx.Frame(None)
    yield window
    window.Destroy()
    del app


def _boxes(window: Any) -> list[Any]:
    found = [window] if isinstance(window, wx.CheckBox) else []
    for child in window.GetChildren():
        found += _boxes(child)
    return found


def test_checked_ones_are_unfollowed_and_the_rest_kept(held: Any, frame: Any) -> None:
    def answer(dialog: Any, _title: str) -> int:
        boxes = _boxes(dialog)
        assert len(boxes) == 6 and not any(box.GetValue() for box in boxes)
        assert "Show && 0, unfollowed on Phone" in boxes[0].GetLabel()
        boxes[0].SetValue(True)
        return wx.ID_OK

    assert review.review_unfollows(frame, announce=lambda _m: None, show_modal=answer)
    answers = load_state(held)["answers"]
    assert [key for key, one in answers.items() if one["unfollow"]] == ["sub:0"]
    assert len(answers) == 6


def test_deciding_later_changes_nothing(held: Any, frame: Any) -> None:
    said: list[str] = []
    assert not review.review_unfollows(
        frame, announce=said.append, show_modal=lambda _d, _t: wx.ID_CANCEL
    )
    assert "Nothing was unfollowed" in said[0]
    assert len(load_state(held)["held"]) == 6


def test_nothing_waiting_opens_nothing(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> None:
    monkeypatch.setattr(review, "app_data_dir", lambda: tmp_path)
    assert not review.review_unfollows(None, announce=pytest.fail)
