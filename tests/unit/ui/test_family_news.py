"""Family News: the family's messages in every app, and the once-only dialog.

``qv.md`` "Talking to the town", Jeff's answers Q-N1 and Q-N2 (2026-12-22).
The window is reached through its one seam, ``family_news._show_modal_dialog``: the
fake inspects the real dialog the code built, presses what a listener would
press, and returns -- so what is tested is the window people meet, not a
description of it.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.core.quillville.catalog import NewsItem
from quill.core.quillville.messages import load_state, mark, target_for
from quill.ui import family_news

wx = pytest.importorskip("wx")


@pytest.fixture(autouse=True)
def _own_family_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The shared seen-list file is per worker by default; each test gets its own."""
    monkeypatch.setenv("QUILL_FAMILY_DIR", str(tmp_path / "family"))


def _item(news_id: str, **kw: Any) -> NewsItem:
    base: dict[str, Any] = {"date": "2026-12-20", "title": news_id.title(), "summary": "Words."}
    base.update(kw)
    return NewsItem(id=news_id, **base)


class _Host:
    """A frame-less host: the dialog parents to nothing, and speech is kept."""

    def __init__(self) -> None:
        self.frame = None
        self.said: list[str] = []
        self._services = type("S", (), {"open_url": staticmethod(self._open)})()
        self.opened: list[str] = []

    def _open(self, url: str) -> bool:
        self.opened.append(url)
        return True

    def _announce(self, message: str) -> None:
        self.said.append(message)


def _children(dialog: Any, kind: Any) -> list[Any]:
    return [child for child in dialog.GetChildren() if isinstance(child, kind)]


def _press(dialog: Any, label: str) -> None:
    button = next(b for b in _children(dialog, wx.Button) if b.GetLabel() == label)
    event = wx.CommandEvent(wx.EVT_BUTTON.typeId, button.GetId())
    event.SetEventObject(button)
    button.GetEventHandler().ProcessEvent(event)


# -- the rows ----------------------------------------------------------------


def test_a_row_leads_with_its_kind_and_news_says_none() -> None:
    assert family_news.row_label(_item("a", kind="urgent")) == "Urgent: A, 20 December 2026"
    assert family_news.row_label(_item("b", kind="notice", title="Update")).startswith("Notice")
    assert family_news.row_label(_item("c")) == "C, 20 December 2026"


def test_a_row_says_tip_first() -> None:
    row = family_news.row_label(_item("t", kind="tip", title="Arrow"))
    assert row == "Tip: Arrow, 20 December 2026"


def test_the_text_says_until_when_a_notice_applies() -> None:
    text = family_news.message_text(_item("n", kind="notice", ends="2027-01-31"))
    assert text.endswith("Applies until 2027-01-31.")
    # Every message has its own page now, so nothing says there is none.
    assert "online" not in text
    assert "Applies until" not in family_news.message_text(_item("x", ends="2027-01-31"))
    tip = _item("t", kind="tip", ends="2027-01-31")
    assert "Applies until" not in family_news.message_text(tip)


def test_the_text_is_the_title_the_date_and_then_the_whole_body() -> None:
    item = _item("b", title="Big news", summary="Short.", body="First part.\n\nSecond part.")
    assert family_news.message_text(item) == (
        "Big news\nPublished 20 December 2026.\n\nFirst part.\n\nSecond part."
    )
    # Without a body the summary is the whole message, in the same order.
    assert family_news.message_text(_item("s", title="Small")) == (
        "Small\nPublished 20 December 2026.\n\nWords."
    )


class _FakeItem:
    def __init__(self, label: str) -> None:
        self._label = label

    def GetItemLabel(self) -> str:  # noqa: N802 - wx's name
        return self._label


class _FakeMenu:
    def __init__(self, *labels: str) -> None:
        self._items = [_FakeItem(label) for label in labels]

    def GetMenuItems(self) -> list[_FakeItem]:  # noqa: N802 - wx's name
        return self._items


def test_the_row_carries_the_family_key_and_moves_its_letter_off_a_taken_one() -> None:
    assert family_news.FAMILY_NEWS_KEY in family_news.FAMILY_NEWS_LABEL
    assert family_news.family_news_label(_FakeMenu("&Help")) == family_news.FAMILY_NEWS_LABEL
    moved = family_news.family_news_label(_FakeMenu("Find a Setting or Co&mmand...", "&File"))
    assert moved.startswith("Fam&ily News...")  # M and F are taken: I, before the late A
    assert moved.endswith("\tCtrl+Alt+PageDown")


def test_a_menu_with_every_letter_taken_gets_no_letter_rather_than_a_duplicate() -> None:
    menu = _FakeMenu(*(f"&{letter}" for letter in "familynews"))
    assert family_news.family_news_label(menu) == "Family News...\tCtrl+Alt+PageDown"


# -- the window ---------------------------------------------------------------


def test_family_news_lists_newest_first_and_reading_a_message_marks_it_seen(
    wx_session_app: Any, quill_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: dict[str, Any] = {}

    def run(dialog: Any, title: str) -> int:
        listbox = _children(dialog, wx.ListBox)[0]
        text = _children(dialog, wx.TextCtrl)[0]
        seen["title"] = title
        seen["rows"] = list(listbox.GetStrings())
        seen["start"] = text.GetValue()
        listbox.SetSelection(1)
        event = wx.CommandEvent(wx.EVT_LISTBOX.typeId, listbox.GetId())
        event.SetInt(1)
        listbox.GetEventHandler().ProcessEvent(event)
        seen["after"] = text.GetValue()
        return wx.ID_CANCEL

    monkeypatch.setattr(
        family_news, "_show_modal_dialog", lambda _host, dialog, title: run(dialog, title)
    )
    items = [
        _item("old", date="2026-12-01"),
        _item("note", kind="notice", ends="2027-01-31", date="2026-11-30", title="Act"),
    ]
    family_news.open_family_news(_Host(), app_key="weather", items=items)
    assert seen["title"] == "Family News"
    assert seen["rows"] == ["Old, 1 December 2026", "Notice: Act, 30 November 2026"]
    assert seen["start"].startswith("Old")
    assert seen["after"].startswith("Act")
    # Read here is read everywhere: QuillVille will not show the notice again,
    # and neither row is counted new in its title any more -- news included.
    assert "note" in load_state().seen
    assert "old" in load_state().seen


def test_an_empty_list_says_so_and_details_is_off(
    wx_session_app: Any, quill_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: dict[str, Any] = {}

    def run(dialog: Any) -> int:
        seen["rows"] = list(_children(dialog, wx.ListBox)[0].GetStrings())
        details = next(b for b in _children(dialog, wx.Button) if b.GetId() == wx.ID_OK)
        seen["enabled"] = details.IsEnabled()
        return wx.ID_CANCEL

    monkeypatch.setattr(family_news, "_show_modal_dialog", lambda _h, dialog, _t: run(dialog))
    family_news.open_family_news(_Host(), app_key="radio", items=[])
    assert seen["rows"] == ["There is no family news for this app right now."]
    assert seen["enabled"] is False


def test_open_details_hands_the_link_to_the_browser(
    wx_session_app: Any, quill_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = _Host()
    monkeypatch.setattr(
        family_news,
        "_show_modal_dialog",
        lambda _h, dialog, _t: _press(dialog, "Open &Details") or 0,
    )
    family_news.open_family_news(
        host, app_key="radio", items=[_item("a", url="https://example.org/a")]
    )
    assert host.opened == ["https://example.org/a"]
    assert host.said == []  # success is the browser's to show, not ours to say


def _buttons(dialog: Any) -> dict[str, Any]:
    return {b.GetLabel(): b for b in _children(dialog, wx.Button)}


@pytest.fixture
def help_provider(wx_session_app: Any) -> None:
    """SetHelpText stores nothing without one; every app installs it at start."""
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider(wx)


def test_family_news_offers_more_information_only_for_a_message_with_a_second_link(
    help_provider: None, quill_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = _Host()
    seen: dict[str, Any] = {}

    def run(dialog: Any) -> int:
        listbox = _children(dialog, wx.ListBox)[0]
        buttons = _buttons(dialog)
        more = buttons["More &Information"]
        seen["first"] = (buttons["Open &Details"].IsEnabled(), more.IsShown())
        _press(dialog, "More &Information")
        listbox.SetSelection(1)
        event = wx.CommandEvent(wx.EVT_LISTBOX.typeId, listbox.GetId())
        event.SetInt(1)
        listbox.GetEventHandler().ProcessEvent(event)
        seen["second"] = (buttons["Open &Details"].IsEnabled(), more.IsShown())
        seen["help"] = more.GetHelpText()
        return wx.ID_CANCEL

    monkeypatch.setattr(family_news, "_show_modal_dialog", lambda _h, dialog, _t: run(dialog))
    first = _item(
        "a", date="2026-12-21", url="https://example.org/a", more_url="https://example.org/more"
    )
    family_news.open_family_news(
        host, app_key="radio", items=[first, _item("b", url="https://example.org/b")]
    )
    assert seen["first"] == (True, True)
    assert host.opened == ["https://example.org/more"]
    # No second link, no button -- but Open Details is always there.
    assert seen["second"] == (True, False)
    assert seen["help"]


def test_family_news_close_is_bound(
    wx_session_app: Any, quill_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ended: list[int] = []

    def run(dialog: Any) -> int:
        dialog.EndModal = ended.append
        _press(dialog, "Close")
        return wx.ID_CANCEL

    monkeypatch.setattr(family_news, "_show_modal_dialog", lambda _h, dialog, _t: run(dialog))
    family_news.open_family_news(_Host(), app_key="radio", items=[_item("a")])
    assert ended == [wx.ID_CANCEL]


# -- the once-only dialog -------------------------------------------------------


@pytest.mark.parametrize(
    ("label", "choice"),
    [("Remind Me &Later", "later"), ("Read &Online", "details")],
)
def test_the_message_dialog_reports_the_choice(
    wx_session_app: Any, monkeypatch: pytest.MonkeyPatch, label: str, choice: str
) -> None:
    host = _Host()

    def run(dialog: Any) -> int:
        dialog.EndModal = lambda _code: None
        _press(dialog, label)
        return 0

    monkeypatch.setattr(family_news, "_show_modal_dialog", lambda _h, dialog, _t: run(dialog))
    item = _item("u", kind="urgent", ends="2027-01-01", url="https://example.org/u")
    assert family_news.show_message_dialog(host, item) == choice


def test_closing_is_the_default_and_the_title_names_the_kind(
    wx_session_app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: dict[str, Any] = {}

    def run(dialog: Any, title: str) -> int:
        seen["title"] = title
        seen["labels"] = [b.GetLabel() for b in _children(dialog, wx.Button)]
        seen["focus_text"] = _children(dialog, wx.TextCtrl)[0].GetValue()
        return wx.ID_CANCEL

    monkeypatch.setattr(
        family_news, "_show_modal_dialog", lambda _h, dialog, title: run(dialog, title)
    )
    item = _item("u", kind="urgent", ends="2027-01-01", title="Pulled release")
    assert family_news.show_message_dialog(_Host(), item, can_defer=False) == "close"
    assert seen["title"] == "QuillVille urgent message"
    # The last showing does not offer a reminder it would not keep, and a
    # message with no second link has no More Information.
    assert seen["labels"] == ["Read &Online", "Close"]
    assert seen["focus_text"].startswith("Pulled release")


def test_the_message_window_shows_the_whole_body_in_a_read_only_box(
    help_provider: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = _Host()
    seen: dict[str, Any] = {}

    def run(dialog: Any) -> int:
        text = _children(dialog, wx.TextCtrl)[0]
        seen["value"] = text.GetValue()
        seen["style"] = (text.IsMultiLine(), text.IsEditable())
        seen["help"] = {b.GetLabel(): b.GetHelpText() for b in _children(dialog, wx.Button)}
        dialog.EndModal = lambda _code: None
        _press(dialog, "More &Information")
        return 0

    focused: list[Any] = []
    real_set_focus = wx.TextCtrl.SetFocus
    monkeypatch.setattr(
        wx.TextCtrl, "SetFocus", lambda self: focused.append(self) or real_set_focus(self)
    )
    monkeypatch.setattr(family_news, "_show_modal_dialog", lambda _h, dialog, _t: run(dialog))
    item = _item(
        "n",
        kind="notice",
        ends="2027-01-31",
        title="Update now",
        body="One.\n\nTwo.\n\nThree.",
        url="https://example.org/n",
        more_url="https://example.org/download",
    )
    assert family_news.show_message_dialog(host, item) == "details"
    assert seen["value"] == (
        "Update now\nPublished 20 December 2026.\n\nOne.\n\nTwo.\n\nThree."
        "\n\nApplies until 2027-01-31."
    )
    assert seen["style"] == (True, False)
    assert len(focused) == 1  # the focus starts in the message, and nothing is said
    assert host.said == []
    assert host.opened == ["https://example.org/download"]
    assert list(seen["help"]) == ["Read &Online", "More &Information", "Remind Me &Later", "Close"]
    assert all(seen["help"].values())  # F1 has a sentence for each


def test_the_message_windows_close_button_closes_it(
    wx_session_app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    ended: list[int] = []

    def run(dialog: Any) -> int:
        dialog.EndModal = ended.append
        _press(dialog, "Close")
        return 0

    monkeypatch.setattr(family_news, "_show_modal_dialog", lambda _h, dialog, _t: run(dialog))
    item = _item("u", kind="urgent", ends="2027-01-01", url="https://example.org/u")
    assert family_news.show_message_dialog(_Host(), item) == "close"
    assert ended == [wx.ID_CANCEL]


# -- from the Notifications list ------------------------------------------------


def test_a_notifications_row_for_a_message_opens_it_in_family_news(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[dict[str, Any]] = []
    monkeypatch.setattr(family_news, "open_family_news", lambda host, **kw: calls.append(kw))
    host = _Host()
    host._app_keymap_id = "radio"
    assert family_news.open_message_target(host, target_for(_item("m"))) is True
    assert calls == [{"app_key": "radio", "select_id": "m"}]
    assert family_news.open_message_target(host, "show:abc") is False


def test_a_host_with_its_own_view_opens_that(monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[str] = []

    class Town(_Host):
        def open_family_news(self, *, select_id: str = "") -> None:
            opened.append(select_id)

    assert family_news.open_message_target(Town(), target_for(_item("m"))) is True
    assert opened == ["m"]


def test_marking_seen_is_shared_with_the_state_file(quill_data_dir: Path) -> None:
    mark(seen=["a"])
    assert "a" in load_state().seen
