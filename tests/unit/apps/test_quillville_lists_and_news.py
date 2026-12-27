"""QuillVille's three lists under the arrow keys, new apps on Refresh, and clearing news.

Four requests from Jeff of 2026-12-26, against the real ``QuillVilleFrame`` over
``test_quillville_app``'s fake world:

* **"Not selected" on Up Arrow.** What's New and Notifications were refilled
  with their first row *selected but not focused*; the native list then had no
  focused row, so the first arrow press only moved the focus onto the row
  already selected and Up from there moved nothing -- the reader said "not
  selected". The arrows are driven here through the real Win32 list (a
  ``WM_KEYDOWN`` sent to its window), and every step asserts exactly one row
  focused and that same row selected, in both directions and across a refresh.
* **New apps on F5**: seeded on the first check, said once on Refresh in the
  catalogue's own words, never by a background check, and marked New until
  the row is selected.
* **Name first, date after** on the Notifications page.
* **Clearing news**: one, all read, shown again and restored, remembered in the
  family's shared file, and never counted new.
"""

from __future__ import annotations

import sys
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from quill.core.quillville.catalog import parse_catalogue
from quill.core.quillville.messages import load_state, mark, today
from tests.unit.apps import test_quillville_app as _base
from tests.unit.apps.test_quillville_app import _ROWS, World, _app, _release

harness = _base.harness
make_frame = _base.make_frame
world = _base.world

wx = pytest.importorskip("wx")

_VK_UP = 0x26
_VK_DOWN = 0x28


@pytest.fixture(autouse=True)
def _own_family_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The shared messages file is per test: clearing in one never leaks to the next."""
    monkeypatch.setenv("QUILL_FAMILY_DIR", str(tmp_path / "family"))


# -- the arrow keys ----------------------------------------------------------------- #


def _press(lst: Any, vk: int) -> None:
    """One arrow key, through the native list's own window procedure."""
    import ctypes

    send = ctypes.windll.user32.SendMessageW  # type: ignore[attr-defined]
    send(lst.GetHandle(), 0x0100, vk, 0)  # WM_KEYDOWN
    send(lst.GetHandle(), 0x0101, vk, 0)  # WM_KEYUP


def _place(lst: Any) -> tuple[int, list[int]]:
    """(the focused row, every selected row)."""
    selected = [
        row
        for row in range(lst.GetItemCount())
        if lst.GetItemState(row, wx.LIST_STATE_SELECTED) & wx.LIST_STATE_SELECTED
    ]
    return int(lst.GetFocusedItem()), selected


def _assert_on(lst: Any, row: int) -> None:
    focused, selected = _place(lst)
    assert (focused, selected) == (row, [row]), (
        f"row {row} should be focused and the only one selected; "
        f"focused {focused}, selected {selected}"
    )


def _news_item(news_id: str, title: str, days_ago: int = 0, **extra: Any) -> dict[str, Any]:
    item: dict[str, Any] = {
        "id": news_id,
        "kind": "news",
        "date": (today() - timedelta(days=days_ago)).isoformat(),
        "title": title,
        "show_in": ["quillville", "family_news"],
    }
    item.update(extra)
    return item


def _with_news(world: World, *items: dict[str, Any]) -> None:
    world.catalogue = parse_catalogue({"schema": 1, "apps": _ROWS, "news": list(items)})


_THREE = (
    _news_item("2026-12-26-one", "First", 0),
    _news_item("2026-12-25-two", "Second", 1),
    _news_item("2026-12-24-three", "Third", 2),
)

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="drives the Win32 list view")


def _walk(lst: Any, start: int, count: int) -> None:
    """Down to the bottom and Up to the top, one row focused and selected at every step."""
    _assert_on(lst, start)
    for row in range(start + 1, count):
        _press(lst, _VK_DOWN)
        _assert_on(lst, row)
    for row in range(count - 2, -1, -1):
        _press(lst, _VK_UP)
        _assert_on(lst, row)


@windows_only
def test_the_app_list_selects_the_row_the_arrows_land_on(make_frame, world) -> None:
    frame = make_frame(world)
    frame.frame.Show()
    lst = frame._list
    lst.SetFocus()
    _walk(lst, 0, lst.GetItemCount())
    _press(lst, _VK_DOWN)
    _press(lst, _VK_DOWN)
    key = frame.selected_row().key
    frame._rebuild()  # a background check, or coming back to the window
    _assert_on(lst, 2)
    assert frame.selected_row().key == key
    _press(lst, _VK_UP)
    _assert_on(lst, 1)


@windows_only
def test_whats_new_has_a_focused_row_and_keeps_it_across_a_refresh(make_frame, world) -> None:
    frame = make_frame(world)
    frame.frame.Show()
    frame.show_page(1)
    lst = frame._releases_list
    assert lst.GetItemCount() == 3
    # The bug: row 0 selected, no row focused, so Up moved nothing at all.
    _walk(lst, 0, 3)
    _press(lst, _VK_DOWN)
    _assert_on(lst, 1)
    shown = lst.GetItemText(1, 0)
    frame._rebuild()
    _assert_on(lst, 1)
    assert lst.GetItemText(1, 0) == shown
    assert frame._release_notes.GetValue() == frame._release_rows[1].notes
    _press(lst, _VK_UP)
    _assert_on(lst, 0)


@windows_only
def test_the_messages_list_has_a_focused_row_and_keeps_it_across_a_refresh(
    make_frame, world
) -> None:
    _with_news(world, *_THREE)
    frame = make_frame(world)
    frame.frame.Show()
    frame.show_page(2)
    lst = frame._news_list
    _walk(lst, 0, 3)
    _press(lst, _VK_DOWN)
    _press(lst, _VK_DOWN)
    frame._populate_news()  # a refresh while the reader is on the third message
    _assert_on(lst, 2)
    assert frame._news_items[2].id == "2026-12-24-three"
    _press(lst, _VK_UP)
    _assert_on(lst, 1)


def test_a_focused_row_that_is_not_selected_becomes_the_selected_row(make_frame, world) -> None:
    """``select_follows_focus``: whatever puts the focus on a row, the selection follows."""
    frame = make_frame(world)
    lst = frame._releases_list
    lst.SetItemState(2, wx.LIST_STATE_FOCUSED, wx.LIST_STATE_FOCUSED)
    event = wx.ListEvent(wx.wxEVT_LIST_ITEM_FOCUSED, lst.GetId())
    event.SetIndex(2)
    event.SetEventObject(lst)
    lst.GetEventHandler().ProcessEvent(event)
    _assert_on(lst, 2)


def test_refreshing_says_nothing_about_the_lists(make_frame, world, harness) -> None:
    """GATE-13: keeping the reader's row is silent; the reader reads the row."""
    _with_news(world, *_THREE)
    frame = make_frame(world)
    harness.said.clear()
    frame._rebuild()
    frame._populate_news()
    assert harness.said == []


# -- new apps on F5 ------------------------------------------------------------------ #


def _light(world: World, *keys: str) -> None:
    rows = {
        "beacon": _app(
            "beacon",
            "Quill Beacon",
            "Quill-Beacon",
            order=70,
            summary="Save exact places in pages and files, and get back to them.",
        ),
        "player": _app(
            "player", "QUILL Player", "QUILL-Player", order=80, summary="Play music and audiobooks"
        ),
    }
    added = [rows[key] for key in keys]
    world.catalogue = parse_catalogue({"schema": 1, "apps": [*_ROWS, *added], "news": []})
    world.payload = [
        *(world.payload or []),
        *(
            _release(
                f"quill-{row['key']}-v1.0.0", f"{row['asset_prefix']}-Setup-Shared-1.0.0.exe", "08"
            )
            for row in added
        ),
    ]


@pytest.fixture
def spoken(make_frame, harness, monkeypatch) -> list[tuple[str, str]]:
    """What is said, with the sound it leads with."""
    said: list[tuple[str, str]] = []

    def announce(_self: Any, message: str, **kw: Any) -> None:
        said.append((message, str(kw.get("sound", ""))))
        harness.said.append(message)

    from quill.apps import quillville as quillville_app

    monkeypatch.setattr(quillville_app.QuillVilleFrame, "_announce", announce)
    return said


def test_the_first_check_seeds_what_is_offered_and_nothing_is_new(
    make_frame, world, quill_data_dir
) -> None:
    from quill.core.quillville.settings import load_settings

    frame = make_frame(world)
    assert not any(row.is_new for row in frame._rows)
    saved = load_settings(quill_data_dir)
    # Every lit app the list offers; the dark Lantern offers nothing, so is not.
    assert saved.offered_app_keys == sorted({"radio", "cast", "studio", "weather", "future"})
    assert set(saved.offered_app_keys) <= set(saved.seen_app_keys)


def test_refresh_leads_with_one_new_app_in_the_catalogues_words(
    make_frame, world, harness, spoken
) -> None:
    from quill.core.sound_events import SoundEvent

    frame = make_frame(world)
    _light(world, "beacon")
    spoken.clear()
    frame.cmd_refresh()
    assert spoken == [
        (
            "New in QuillVille: Quill Beacon. Save exact places in pages and files, and get "
            "back to them. The app list is up to date. 2 updates are ready: Quill Radio and "
            "QUILL Cast.",
            SoundEvent.CAST_NEW_EPISODES,
        )
    ]
    beacon = next(row for row in frame._rows if row.key == "beacon")
    assert beacon.status_cell == "New, not installed"
    # Said once: the next Refresh is the plain sentence again.
    spoken.clear()
    frame.cmd_refresh()
    assert spoken == [
        ("The app list is up to date. 2 updates are ready: Quill Radio and QUILL Cast.", "")
    ]


def test_two_new_apps_are_counted_named_and_each_introduced(make_frame, world, spoken) -> None:
    frame = make_frame(world)
    _light(world, "beacon", "player")
    spoken.clear()
    frame.cmd_refresh()
    assert spoken[0][0].startswith(
        "2 new apps: Quill Beacon and QUILL Player. Quill Beacon: Save exact places in "
        "pages and files, and get back to them. QUILL Player: Play music and audiobooks. "
        "The app list is up to date."
    )


def test_a_background_check_only_marks_the_row_and_refresh_still_says_it(
    make_frame, world, harness, spoken
) -> None:
    frame = make_frame(world)
    _light(world, "beacon")
    selected = frame.selected_row().key
    spoken.clear()
    frame._settings.last_checked = "2026-01-01T00:00:00+00:00"
    assert frame._background_check() is True
    assert not any("Beacon" in text for text, _sound in spoken)
    beacon = next(row for row in frame._rows if row.key == "beacon")
    assert beacon.is_new
    assert frame.selected_row().key == selected  # neither focus nor selection moved
    frame.cmd_refresh()
    assert spoken[-1][0].startswith("New in QuillVille: Quill Beacon.")


def test_an_app_already_selected_is_not_announced_as_new(make_frame, world, spoken) -> None:
    frame = make_frame(world)
    _light(world, "beacon")
    frame._settings.last_checked = "2026-01-01T00:00:00+00:00"
    frame._background_check()
    frame.select_app("beacon")
    frame._on_app_selected(_base._Skippable())  # the person arrowed to it
    spoken.clear()
    frame.cmd_refresh()
    assert not spoken[-1][0].startswith("New in QuillVille")
    assert next(row for row in frame._rows if row.key == "beacon").status_cell == "Not installed"


def test_the_new_apps_sentence_reads_the_catalogue() -> None:
    from types import SimpleNamespace

    from quill.apps.quillville_refresh import new_apps_sentence

    assert new_apps_sentence([]) == ""
    one = SimpleNamespace(name="QUILL Scan", summary="Scan paper and read it")
    assert new_apps_sentence([one]) == "New in QuillVille: QUILL Scan. Scan paper and read it."
    bare = SimpleNamespace(name="Quill Future", summary="")
    assert new_apps_sentence([bare]) == "New in QuillVille: Quill Future."


# -- the Notifications page's rows: name first, date after -------------------------------- #


def test_each_message_row_is_its_title_then_its_spoken_date(make_frame, world) -> None:
    from quill.core.quillville.news_pages import long_date

    _with_news(
        world,
        _news_item("2026-12-26-weather", 'Quill Weather 3.2.2 says "No rain"', 0),
        _news_item("2026-12-25-tip", "Press F6", 1, kind="tip"),
    )
    frame = make_frame(world)
    lst = frame._news_list
    assert lst.GetColumn(0).GetText() == "Title" and lst.GetColumn(1).GetText() == "Date"
    assert lst.GetItemText(0, 0) == 'Quill Weather 3.2.2 says "No rain"'
    assert lst.GetItemText(0, 1) == long_date(today().isoformat())
    assert lst.GetItemText(1, 0) == "Tip: Press F6"


def test_family_news_reads_the_same_name_then_date() -> None:
    from types import SimpleNamespace

    from quill.ui.family_news import message_text, row_label

    item = SimpleNamespace(kind="urgent", title="A release was pulled", date="2026-12-21")
    assert row_label(item) == "Urgent: A release was pulled, 21 December 2026"
    news = SimpleNamespace(kind="news", title="Hello", date="2026-12-26", summary="Hi.", body="")
    assert message_text(news).splitlines()[:2] == ["Hello", "Published 26 December 2026."]


# -- clearing news ------------------------------------------------------------------- #


def _fire_later(harness: Any) -> None:
    for item in list(harness.later):
        if not item.stopped:
            item.fire()
    harness.later.clear()


def _news_frame(make_frame: Any, world: World, *items: dict[str, Any]) -> Any:
    _with_news(world, *(items or _THREE))
    frame = make_frame(world)
    frame.show_page(2)
    frame._news_window_active = lambda: True  # the person is in QuillVille's window
    return frame


def _ids(frame: Any) -> list[str]:
    return [item.id for item in frame._news_items]


def test_clearing_one_takes_it_off_and_lands_on_the_next(make_frame, world, harness) -> None:
    frame = _news_frame(make_frame, world)
    lst = frame._news_list
    state = wx.LIST_STATE_SELECTED | wx.LIST_STATE_FOCUSED
    lst.SetItemState(1, state, state)
    harness.said.clear()
    frame.cmd_clear_news()
    assert _ids(frame) == ["2026-12-26-one", "2026-12-24-three"]
    _assert_on(lst, 1)  # the next message, focused and selected
    assert frame._news_summary.GetValue().startswith("Third")
    assert harness.said == []  # said only once the reader has read the row it landed on
    _fire_later(harness)
    assert harness.said == ["Cleared. 2 left."]
    assert "2026-12-25-two" in load_state().cleared


def test_quick_clears_say_only_the_latest_outcome(make_frame, world, harness) -> None:
    frame = _news_frame(make_frame, world)
    harness.said.clear()
    frame.cmd_clear_news()
    frame.cmd_clear_news()
    _fire_later(harness)
    assert harness.said == ["Cleared. 1 left."]


def test_nothing_is_said_when_the_window_is_not_in_front(make_frame, world, harness) -> None:
    frame = _news_frame(make_frame, world)
    frame._news_window_active = lambda: False
    harness.said.clear()
    frame.cmd_clear_news()
    _fire_later(harness)
    assert harness.said == []
    assert "2026-12-26-one" in load_state().cleared  # cleared all the same


def test_clearing_the_last_row_lands_on_the_one_before(make_frame, world, harness) -> None:
    frame = _news_frame(make_frame, world)
    lst = frame._news_list
    state = wx.LIST_STATE_SELECTED | wx.LIST_STATE_FOCUSED
    lst.SetItemState(2, state, state)
    frame.cmd_clear_news()
    assert _ids(frame) == ["2026-12-26-one", "2026-12-25-two"]
    _assert_on(lst, 1)


def test_clearing_the_only_message_says_none_left_and_keeps_focus_on_its_words(
    make_frame, world, harness, monkeypatch
) -> None:
    frame = _news_frame(make_frame, world, _news_item("2026-12-26-only", "Only", 0))
    focused: list[Any] = []
    monkeypatch.setattr(frame._news_summary, "SetFocus", lambda: focused.append(True))
    harness.said.clear()
    frame.cmd_clear_news()
    assert frame._news_list.GetItemCount() == 0
    assert focused == [True]
    # The Summary box's own words say it; nothing is spoken over them.
    assert frame._news_summary.GetValue().startswith("All notifications cleared.")
    _fire_later(harness)
    assert harness.said == []


def test_delete_on_the_messages_list_clears(make_frame, world, monkeypatch) -> None:
    frame = _news_frame(make_frame, world)
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: frame._news_list))

    class _Key:
        def GetKeyCode(self) -> int:  # noqa: N802 - wx's name
            return wx.WXK_DELETE

        def ControlDown(self) -> bool:  # noqa: N802
            return False

        AltDown = ShiftDown = ControlDown  # noqa: N815

        def Skip(self, *_a: Any) -> None:  # noqa: N802
            raise AssertionError("Delete went on to the list")

    frame._on_char_hook(_Key())
    assert _ids(frame) == ["2026-12-25-two", "2026-12-24-three"]


def test_clear_away_from_the_notifications_page_does_nothing(make_frame, world, harness) -> None:
    frame = _news_frame(make_frame, world)
    frame.show_page(0)
    frame.cmd_clear_news()
    assert len(frame._news_items) == 3
    assert harness.said[-1] == "Go to the Notifications page first, on the View menu."


def _seven(world: World) -> tuple[dict[str, Any], ...]:
    return tuple(_news_item(f"2026-12-2{n}-item", f"Item {n}", n) for n in range(7))


def test_clear_all_read_asks_first_when_many_would_go_and_no_clears_nothing(
    make_frame, world, harness
) -> None:
    frame = _news_frame(make_frame, world, *_seven(world))
    mark(seen=[item.id for item in frame._news_items[:6]])
    harness.answers = [wx.NO]
    frame.cmd_clear_read_news()
    assert harness.asked == [
        (
            "Clear Read Notifications",
            "Clear 6 read notifications? Show Cleared Notifications, on the View menu, "
            "brings them back.",
        )
    ]
    assert len(frame._news_items) == 7 and load_state().cleared == []


def test_clear_all_read_yes_clears_every_read_one_and_says_how_many(
    make_frame, world, harness
) -> None:
    frame = _news_frame(make_frame, world, *_seven(world))
    mark(seen=[item.id for item in frame._news_items[:6]])
    harness.answers = [wx.YES]
    frame.cmd_clear_read_news()
    assert len(frame._news_items) == 1
    _assert_on(frame._news_list, 0)
    _fire_later(harness)
    assert harness.said[-1] == "Cleared 6 read notifications. 1 left."


def test_clear_all_read_of_a_few_does_not_ask(make_frame, world, harness) -> None:
    frame = _news_frame(make_frame, world)
    mark(seen=["2026-12-26-one", "2026-12-24-three"])
    frame.cmd_clear_read_news()
    assert harness.asked == []
    assert _ids(frame) == ["2026-12-25-two"]


def test_show_cleared_marks_them_and_restore_puts_one_back(make_frame, world, harness) -> None:
    frame = _news_frame(make_frame, world)
    frame.cmd_clear_news()  # the first
    frame.cmd_show_cleared_news(True)
    _fire_later(harness)
    assert harness.said[-1] == "Showing 1 cleared notification."
    lst = frame._news_list
    assert lst.GetItemText(0, 0) == "Cleared: First"
    state = wx.LIST_STATE_SELECTED | wx.LIST_STATE_FOCUSED
    lst.SetItemState(0, state, state)
    frame.cmd_restore_news()
    assert lst.GetItemText(0, 0) == "First"
    _assert_on(lst, 0)
    assert load_state().cleared == []
    _fire_later(harness)
    assert harness.said[-1] == "Restored."
    frame.cmd_show_cleared_news(False)
    assert len(frame._news_items) == 3


def test_a_cleared_message_stays_cleared_after_a_restart_and_a_refresh(make_frame, world) -> None:
    frame = _news_frame(make_frame, world)
    frame.cmd_clear_news()
    frame.cmd_refresh()
    assert "2026-12-26-one" not in _ids(frame)
    again = make_frame(world)
    assert _ids(again) == ["2026-12-25-two", "2026-12-24-three"]


def test_a_cleared_message_is_not_counted_new(make_frame, world) -> None:
    frame = _news_frame(make_frame, world)
    before = frame._unseen_count()
    assert before >= 2
    # Cleared in another app's Family News, say, without being read anywhere.
    unread = next(item.id for item in frame._news_items if item.id not in load_state().seen)
    mark(cleared=[unread])
    frame._populate_news()
    assert frame._unseen_count() == before - 1
    assert unread not in _ids(frame)


def test_the_context_menu_enables_what_the_selected_message_can_take(make_frame, world) -> None:
    from quill.apps.quillville_menus import build_news_context_menu

    frame = _news_frame(make_frame, world)
    menu = build_news_context_menu(frame)
    try:
        rows = {
            item.GetItemLabelText(): item.IsEnabled()
            for item in menu.GetMenuItems()
            if not item.IsSeparator()
        }
    finally:
        menu.Destroy()
    assert rows == {
        "Clear This Notification": True,
        "Clear All Read Notifications": True,
        "Restore This Notification": False,
        "Show Cleared Notifications": True,
    }
