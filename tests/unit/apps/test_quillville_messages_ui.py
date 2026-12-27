"""QuillVille and the family's messages: recorded, toasted once, shown once.

``qv.md`` "Talking to the town", Jeff's answers Q-N1 and Q-N3 (2026-12-22). The
frame is the real ``QuillVilleFrame`` over the fake world of
``test_quillville_app``; the toast and the once-only dialog are replaced at
their module seams, so what is asserted is what QuillVille decided to do.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.core.notifications import load_notifications
from quill.core.quillville.catalog import parse_catalogue
from quill.core.quillville.messages import load_state, target_for
from tests.unit.apps import test_quillville_app as _base
from tests.unit.apps.test_quillville_app import _ROWS, World
from tests.wx_session import patch_call_after

# The frame, its fake world and its harness: test_quillville_app's own fixtures.
harness = _base.harness
make_frame = _base.make_frame
world = _base.world

wx = pytest.importorskip("wx")


@pytest.fixture(autouse=True)
def _own_family_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The shared seen-list file is per worker by default; each test gets its own."""
    monkeypatch.setenv("QUILL_FAMILY_DIR", str(tmp_path / "family"))


def _news(*items: dict[str, Any]) -> Any:
    return parse_catalogue({"schema": 1, "apps": _ROWS, "news": list(items)})


_NOTICE = {
    "id": "2026-12-20-weather-alerts",
    "kind": "notice",
    "date": "2026-12-20",
    "ends": "2099-01-31",
    "title": "Update Quill Weather",
    "summary": "Weather 3.0 can no longer read alerts.",
    "url": "https://community-access.github.io/quill/news/weather.html",
    "target": {"apps": ["weather"], "version_below": "3.1.1"},
    "show_in": ["quillville", "family_news"],
}
_URGENT = {
    "id": "2026-12-21-pulled",
    "kind": "urgent",
    "date": "2026-12-21",
    "ends": "2099-01-31",
    "title": "A release was pulled",
    "summary": "Radio 3.0.4 can lose recordings.",
    "target": {"apps": ["radio"]},
    "show_in": ["quillville", "family_news"],
}
_STUDIO_ONLY = {
    "id": "2026-12-19-studio",
    "kind": "notice",
    "date": "2026-12-19",
    "ends": "2099-01-31",
    "title": "For Studio users",
    "target": {"apps": ["studio"]},
    "show_in": ["quillville", "family_news"],
}
#: Written before show_in existed: legacy, so Family News only, never QuillVille.
_LEGACY = {
    "id": "2026-12-07-weather-3-0-1",
    "date": "2026-12-07",
    "title": "Quill Weather 3.0.1 is out",
    "summary": "An old release.",
}
_FAMILY_NEWS_ONLY = {
    "id": "2026-12-18-family-only",
    "date": "2026-12-18",
    "title": "For the apps' Family News",
    "show_in": ["family_news"],
}


@pytest.fixture
def toasts(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str]]:
    shown: list[tuple[str, str]] = []

    def fake(title: str, body: str, **_kw: Any) -> object:
        shown.append((title, body))
        return object()

    monkeypatch.setattr("quill.ui.toast.show_toast", fake)
    return shown


def _rows(frame: Any) -> list[str]:
    lst = frame._news_list
    # Title first, the date after it (Jeff, 2026-12-26).
    return [lst.GetItemText(row, 0) for row in range(lst.GetItemCount())]


def test_only_messages_for_installed_apps_reach_the_notifications_page(
    make_frame, world: World, toasts
) -> None:
    world.catalogue = _news(_NOTICE, _STUDIO_ONLY)
    frame = make_frame(world)
    # Weather 3.0.1 is installed; Studio is not.
    assert _rows(frame) == ["Notice: Update Quill Weather"]


def test_only_messages_tagged_for_quillville_reach_it(make_frame, world: World, toasts) -> None:
    from quill.core.quillville.messages import load_state

    world.catalogue = _news(_LEGACY, _FAMILY_NEWS_ONLY, _NOTICE)
    frame = make_frame(world)
    assert _rows(frame) == ["Notice: Update Quill Weather"]
    # Untagged and Family-News-only items are not recorded, toasted or counted here.
    assert [notice.target for notice in load_notifications()] == [target_for(frame._news_items[0])]
    assert load_state().recorded == [_NOTICE["id"]]
    assert frame.frame.GetTitle() == "QuillVille, 1 new notification"


def test_the_tab_carries_the_new_count(make_frame, world: World, toasts) -> None:
    world.catalogue = _news(_NOTICE, _fresh_news())
    frame = make_frame(world)
    assert frame._notebook.GetPageText(2) == "Notifications (2 new)"
    frame.mark_news_read(0)
    frame.mark_news_read(1)
    assert frame._notebook.GetPageText(2) == "Notifications"


def test_help_notifications_opens_the_notifications_page(
    make_frame, world: World, toasts, monkeypatch: pytest.MonkeyPatch
) -> None:
    world.catalogue = _news(_NOTICE)
    frame = make_frame(world)
    second_window: list[Any] = []
    monkeypatch.setattr(
        "quill.ui.notification_center.open_notification_center",
        lambda *a, **k: second_window.append(a),
    )
    frame._notebook.SetSelection(0)
    frame.open_notifications()
    assert frame._notebook.GetSelection() == 2
    assert second_window == []  # no separate list


def test_every_message_is_recorded_once_and_only_urgent_is_toasted_once(
    make_frame, world: World, toasts
) -> None:
    world.catalogue = _news(_NOTICE, _URGENT)
    frame = make_frame(world)
    targets = [notice.target for notice in load_notifications()]
    assert sorted(targets) == sorted([target_for(i) for i in frame._news_items])
    assert toasts == [("QuillVille urgent message: A release was pulled", _URGENT["summary"])]
    assert load_state().toasted == [_URGENT["id"]]
    frame._populate_news()  # the next refresh says nothing again
    assert len(toasts) == 1
    assert len(load_notifications()) == 2


def test_the_window_shows_each_due_message_once_urgent_first(
    make_frame, world: World, toasts, monkeypatch: pytest.MonkeyPatch
) -> None:
    world.catalogue = _news(_NOTICE, _URGENT)
    frame = make_frame(world)
    shown: list[tuple[str, bool]] = []
    answers = ["close", "later"]

    def dialog(_host: Any, item: Any, *, can_defer: bool = True) -> str:
        shown.append((item.id, can_defer))
        return answers.pop(0)

    monkeypatch.setattr("quill.ui.family_news.show_message_dialog", dialog)
    monkeypatch.setattr(type(frame), "_window_is_open", lambda _self: True)
    frame._show_pending_messages()
    assert shown == [(_URGENT["id"], True), (_NOTICE["id"], True)]
    assert load_state().seen == [_URGENT["id"]]
    # Put off: not again while the window stays open...
    frame._show_pending_messages()
    assert len(shown) == 2
    # ...but the next time it opens, for the last time, with no reminder offered.
    frame._messages_put_off.clear()
    answers.append("later")
    frame._show_pending_messages()
    assert shown[-1] == (_NOTICE["id"], False)
    assert _NOTICE["id"] in load_state().seen


def test_nothing_is_shown_while_the_window_is_in_the_tray(
    make_frame, world: World, toasts, monkeypatch: pytest.MonkeyPatch
) -> None:
    world.catalogue = _news(_NOTICE)
    frame = make_frame(world)
    calls: list[Any] = []
    monkeypatch.setattr(
        "quill.ui.family_news.show_message_dialog", lambda *a, **k: calls.append(a) or "close"
    )
    monkeypatch.setattr(type(frame), "_window_is_open", lambda _self: False)
    frame._show_pending_messages()
    assert calls == []
    assert load_state().seen == []


def test_help_family_news_opens_the_notifications_page_on_the_message(
    make_frame, world: World, toasts, monkeypatch: pytest.MonkeyPatch
) -> None:
    world.catalogue = _news(_fresh_news(), _NOTICE, _STUDIO_ONLY)
    frame = make_frame(world)
    calls: list[dict[str, Any]] = []
    monkeypatch.setattr(
        "quill.ui.family_news.open_family_news", lambda host, **kw: calls.append(kw)
    )
    frame.open_family_news(select_id=_NOTICE["id"])
    assert calls == []  # not the family's separate window
    assert frame._notebook.GetSelection() == 2
    index = frame._news_list.GetFirstSelected()
    assert frame._news_items[index].id == _NOTICE["id"]
    assert frame._news_summary.GetValue().startswith("Update Quill Weather")


def test_the_first_start_welcome_comes_before_any_message(
    make_frame, world: World, toasts, monkeypatch: pytest.MonkeyPatch
) -> None:
    world.catalogue = _news(_NOTICE)
    frame = make_frame(world)
    queued = patch_call_after(monkeypatch, lambda *_a, **_k: None)
    frame._settings.welcome_shown = False
    frame._queue_message_dialogs()
    assert len(queued) == 0
    frame._settings.welcome_shown = True
    frame._queue_message_dialogs()
    assert [call[0] for call in queued.calls] == [frame._show_pending_messages]


# -- how many are new: the title and the Notifications row -------------------- #


def _fresh_news(news_id: str = "2026-12-22-news", **kw: Any) -> dict[str, Any]:
    """News dated today, so it is new whatever day the suite runs."""
    from quill.core.quillville.messages import today

    item = {
        "id": news_id,
        "kind": "news",
        "date": today().isoformat(),
        "title": "Hello",
        "show_in": ["quillville"],
    }
    item.update(kw)
    return item


def _row_label(frame: Any) -> str:
    return str(frame.frame.GetMenuBar().GetLabel(int(frame._unseen_menu_id)))


def _chord(frame: Any) -> str:
    return str(frame._menu_label("&Notifications...", "app.notifications")).partition("\t")[2]


def _expected(frame: Any, name: str) -> str:
    """*name* with the row's access letter where the menu put it, and its chord.

    QuillVille's Help menu already uses N, so the row's letter is O
    ("N&otifications"); it stays O whatever the count.
    """
    from quill.apps.quillville_messages import keep_access_index

    return keep_access_index(f"{name}\t{_chord(frame)}", frame._unseen_menu_access)


def test_the_title_and_wording_follow_the_count() -> None:
    from quill.apps.quillville_messages import window_title

    assert window_title(0) == "QuillVille"
    assert window_title(1) == "QuillVille, 1 new notification"
    assert window_title(2) == "QuillVille, 2 new notifications"


def test_the_title_and_notifications_row_carry_the_unseen_count(
    make_frame, world: World, toasts, harness
) -> None:
    world.catalogue = _news(_NOTICE, _fresh_news(), _STUDIO_ONLY)
    frame = make_frame(world)
    chord = _chord(frame)
    assert chord  # the row keeps its key
    # The notice for Weather and today's news; Studio's notice is not for here.
    assert frame.frame.GetTitle() == "QuillVille, 2 new notifications"
    assert _row_label(frame) == f"N&otifications (2 new)\t{chord}"
    assert _row_label(frame) == _expected(frame, "Notifications (2 new)")
    harness.said.clear()
    # Read on the Notifications page: seen everywhere, and both places follow.
    frame.mark_news_read(next(i for i, m in enumerate(frame._news_items) if m.kind == "news"))
    assert frame.frame.GetTitle() == "QuillVille, 1 new notification"
    assert _row_label(frame) == _expected(frame, "Notifications (1 new)")
    # The notice read too: none left, and the title is the plain name.
    frame.mark_news_read(next(i for i, m in enumerate(frame._news_items) if m.kind == "notice"))
    assert frame.frame.GetTitle() == "QuillVille"
    assert _row_label(frame) == _expected(frame, "Notifications")
    # GATE-13: the reader reads a title and a menu row itself; nothing is said.
    assert harness.said == []


def test_a_message_read_in_another_app_comes_off_when_the_window_is_activated(
    make_frame, world: World, toasts
) -> None:
    from quill.core.quillville.messages import mark

    world.catalogue = _news(_fresh_news())
    frame = make_frame(world)
    assert frame.frame.GetTitle() == "QuillVille, 1 new notification"
    mark(seen=[_fresh_news()["id"]])  # Family News in Quill Weather, say
    frame._on_messages_activate(wx.ActivateEvent(wx.wxEVT_ACTIVATE, True))
    assert frame.frame.GetTitle() == "QuillVille"
    assert _row_label(frame) == _expected(frame, "Notifications")


def test_a_new_catalogue_raises_the_count(make_frame, world: World, toasts) -> None:
    frame = make_frame(world)
    assert frame.frame.GetTitle() == "QuillVille"
    frame._catalogue = _news(_fresh_news(), _fresh_news("2026-12-22-more"))
    frame._populate_news()
    assert frame.frame.GetTitle() == "QuillVille, 2 new notifications"
    assert _row_label(frame) == _expected(frame, "Notifications (2 new)")


def test_family_news_and_the_dialog_take_what_they_show_off_the_count(
    make_frame, world: World, toasts, monkeypatch: pytest.MonkeyPatch
) -> None:
    world.catalogue = _news(_NOTICE, _fresh_news())
    frame = make_frame(world)
    assert frame.frame.GetTitle() == "QuillVille, 2 new notifications"
    # Help > Family News opens the page on the message; arriving there reads it.
    frame.open_family_news(select_id=_fresh_news()["id"])
    frame._on_news_focus(wx.FocusEvent(wx.wxEVT_SET_FOCUS))
    assert frame.frame.GetTitle() == "QuillVille, 1 new notification"
    monkeypatch.setattr("quill.ui.family_news.show_message_dialog", lambda *_a, **_k: "close")
    monkeypatch.setattr(type(frame), "_window_is_open", lambda _self: True)
    frame._show_pending_messages()
    assert frame.frame.GetTitle() == "QuillVille"


def test_arriving_in_the_notifications_list_reads_its_selected_row(
    make_frame, world: World, toasts
) -> None:
    world.catalogue = _news(_fresh_news())
    frame = make_frame(world)
    # Filling the list selected the first row; that alone is not reading it.
    assert frame.frame.GetTitle() == "QuillVille, 1 new notification"
    frame._on_news_focus(wx.FocusEvent(wx.wxEVT_SET_FOCUS))
    assert frame.frame.GetTitle() == "QuillVille"
    assert _fresh_news()["id"] in load_state().seen


def test_the_row_keeps_its_letter_when_the_count_changes() -> None:
    from quill.apps.quillville_messages import access_index, keep_access_index

    moved = "N&otifications...\tCtrl+Alt+N"
    assert access_index(moved) == 1
    assert keep_access_index("&Notifications (3 new)...\tCtrl+Alt+N", 1) == (
        "N&otifications (3 new)...\tCtrl+Alt+N"
    )
    assert keep_access_index("&Notifications...", -1) == "Notifications..."


def test_f1_in_the_counted_window_is_still_quillvilles_purpose() -> None:
    from quill.core.quillville import surface_help

    counted = "QuillVille, 2 new notifications"
    assert surface_help.purpose_for_title(counted) == surface_help.PURPOSES["QuillVille"]


def test_a_tip_is_listed_as_a_tip_and_never_counted(make_frame, world: World, toasts) -> None:
    from quill.core.quillville.messages import load_state

    world.catalogue = _news(_fresh_news("2026-12-22-tip", kind="tip", title="Press F6"))
    frame = make_frame(world)
    assert _rows(frame) == ["Tip: Press F6"]
    assert frame._notebook.GetPageText(2) == "Notifications"  # nothing new
    assert frame.frame.GetTitle() == "QuillVille"
    assert toasts == [] and load_state().recorded == []  # never shown, never recorded


def test_the_page_shows_the_whole_message_and_its_links(make_frame, world: World, toasts) -> None:
    from quill.core.quillville.news_schema import page_url

    world.catalogue = _news(
        _fresh_news(
            "2026-12-22-long",
            title="A long one",
            summary="Short.",
            body="All of it.\n\nAnd more.",
            more_url="https://example.org/download",
        ),
        _fresh_news("2026-12-21-plain", title="Plain", date="2026-12-21"),
    )
    frame = make_frame(world)
    assert frame._news_summary.GetValue().endswith("All of it.\n\nAnd more.")
    assert frame._news_button.IsEnabled() and frame._news_more.IsShown()
    frame.cmd_open_news()
    frame.cmd_open_news_more()
    assert world.opened == [page_url("2026-12-22-long"), "https://example.org/download"]
    # A message with no second link: Open in Browser still opens its page, and
    # there is no More Information button to Tab to.
    state = wx.LIST_STATE_SELECTED | wx.LIST_STATE_FOCUSED
    frame._news_list.SetItemState(1, state, state)
    frame._show_news(1)
    assert frame._news_button.IsEnabled() and not frame._news_more.IsShown()
    frame.cmd_open_news()
    assert world.opened[-1] == page_url("2026-12-21-plain")
