"""Exercise the real Player library menu and key handlers with no display or media."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import Mock

import pytest
import wx

from quill.core.media.player_library import FILE_NAME, MAX_RECENT, PlayerLibrary, SavedPlaylist
from quill.core.media.positions import PositionStore
from quill.core.media.up_next_entry import UpNextEntry
from tests.unit.apps.test_player_commands import host as host
from tests.unit.apps.test_player_commands import press


def _titles(record):
    return "".join(item.title for item in record.entries)


def test_new_rename_and_delete_cannot_overwrite_another_list(tmp_path):
    src = tmp_path / "book.mp3"
    src.write_bytes(b"test only")
    library = PlayerLibrary(tmp_path)
    list_a = SavedPlaylist((UpNextEntry(str(src), "A"),))
    library.create("  My    list  ", list_a)
    library.create("B", SavedPlaylist())
    for name in ("   ", " b ", "MY LIST"):
        with pytest.raises(ValueError):
            library.create(name, SavedPlaylist())
    with pytest.raises(ValueError):
        library.rename("B", "My list")
    # Labels stay inside the data file, including slashes and periods.
    library.rename("My list", "../My 2026 collection")
    library.open("../My 2026 collection")
    library.rename("../My 2026 collection", "Final")
    assert PlayerLibrary(tmp_path).active == "Final"
    library.delete("Final")
    fresh = PlayerLibrary(tmp_path)
    assert fresh.active == "" and fresh.names == ["B"]
    assert fresh.current == list_a
    assert src.read_bytes() == b"test only"


@pytest.mark.parametrize("body", ["{", '{"version": 2}', '["unknown"]'])
def test_unreadable_or_future_libraries_are_preserved(tmp_path, body):
    path = tmp_path / FILE_NAME
    path.write_text(body, encoding="utf-8")
    library = PlayerLibrary(tmp_path)
    assert library.problem
    library.create("Other", SavedPlaylist())
    assert path.read_text(encoding="utf-8") == body


def test_saved_order_is_validated_and_unsafe_streams_dropped(tmp_path):
    payload = {
        "version": 1,
        "active": "stale",
        "current": {
            "items": [None, {"path": "http://invalid.example"}, {"path": "ok.mp3"}],
            "shuffle": "yes",
            "repeat": "forever",
            "order": [True, 0, -2],
        },
    }
    (tmp_path / FILE_NAME).write_text(json.dumps(payload), encoding="utf-8")
    assert PlayerLibrary(tmp_path).current == SavedPlaylist((UpNextEntry("ok.mp3", "ok"),))


def test_history_is_recent_first_bounded_unique_and_excludes_signed_links(tmp_path):
    library = PlayerLibrary(tmp_path)
    for index in range(MAX_RECENT + 4):
        library.remember(UpNextEntry(str(tmp_path / f"{index}.wav"), str(index)))
    first = library.recent[-1]
    library.remember(first)
    assert len(library.recent) == MAX_RECENT
    assert library.recent[0] == first
    assert len(set(library.recent)) == MAX_RECENT
    assert library.folders() == [tmp_path]
    sensitive = UpNextEntry("https://example.org/listen?sig=temporary", "temporary")
    library.remember(sensitive)
    library.save_current(SavedPlaylist((sensitive, first), order=(1, 0)))
    with pytest.raises(ValueError):
        library.toggle_favourite(sensitive)
    assert "temporary" not in (tmp_path / FILE_NAME).read_text(encoding="utf-8")
    assert PlayerLibrary(tmp_path).current.entries == (first,)


def test_grab_cancel_drop_undo_and_redo_across_launches(host, quill_data_dir):
    host._start_library()
    lib = host._list_library
    lib.create("Class", host._playlist_record())
    host._playlist_view.select_rows([0])
    press(host, "M", shift=True)
    press(host, wx.WXK_END)
    assert _titles(PlayerLibrary(quill_data_dir).current) == "ABCDE"
    press(host, wx.WXK_ESCAPE)
    assert _titles(host._playlist_record()) == "ABCDE"
    press(host, "M", shift=True)
    press(host, wx.WXK_END)
    press(host, wx.WXK_RETURN)
    assert _titles(PlayerLibrary(quill_data_dir).current) == "BCDEA"
    press(host, "Z", ctrl=True)
    assert _titles(PlayerLibrary(quill_data_dir).current) == "ABCDE"
    press(host, "Y", ctrl=True)
    host._playlist = []
    host._start_library()
    assert not host.started
    assert _titles(host._playlist_record()) == "BCDEA"
    assert host._list_library.active == "Class"


def test_playlist_modes_and_new_source_do_not_overwrite_saved_list(host, quill_data_dir):
    host._start_library()
    lib = host._list_library
    lib.create("A", host._playlist_record())
    host._winamp_toggle_shuffle()
    host._winamp_cycle_repeat()
    order = tuple(host._play_queue().order)
    assert PlayerLibrary(quill_data_dir).current.order == order
    host._replace_playlist(host._playlist[:1], whole_book=False)
    assert lib.active == ""
    lib.create("B", host._playlist_record())
    host._winamp_toggle_shuffle()
    host._winamp_cycle_repeat()
    host._start_library()
    assert not host.started and host._playlist_index == -1
    assert host._play_queue().repeat == "one"
    assert not host._play_queue().shuffle
    host._restore_playlist(host._list_library.open("A"), play=True)
    assert host.started == ["ABCDE"[order[0]]]
    assert host._play_queue().shuffle
    assert host._play_queue().repeat == "all"
    assert _titles(PlayerLibrary(quill_data_dir).current) == "ABCDE"
    assert _titles(PlayerLibrary(quill_data_dir).playlists["B"]) == "A"


def test_recent_queue_and_favourite_with_confirmation(host, quill_data_dir):
    host._start_library()
    host.failed.add("C")
    host._play_row(2)
    assert not host._library_entries("Recently Played")
    host._play_row(1)
    host._play_row(0)
    a, b = host._library_entries("Recently Played")
    host._queue_library_item("Recently Played", a, False)
    host._queue_library_item("Recently Played", b, True)
    assert host._up_next.titles() == ["B", "A"]
    host._queue_library_item("Recently Played", b, False)
    assert host._up_next.titles() == ["A"]
    host._playlist_view.select_rows([1])
    host._toggle_favourite()
    host._show_message_box = Mock(side_effect=[wx.NO, wx.YES])
    host._clear_recent()
    assert len(PlayerLibrary(quill_data_dir).recent) == 2
    host._resume_last()
    assert host.started[-1] == "A"
    host._clear_recent()
    fresh = PlayerLibrary(quill_data_dir)
    assert not fresh.recent
    assert fresh.favourites == (b,)
    assert Path(host._library_entries("Folders")[0].path) == quill_data_dir
    host._play_library_item(b)
    host._toggle_favourite()
    assert not PlayerLibrary(quill_data_dir).favourites


def test_in_progress_and_recent_resume_at_saved_position(host, quill_data_dir):
    host._start_library()
    path = quill_data_dir / "A.mp3"
    path.write_bytes(b"synthetic file identity")
    PositionStore(quill_data_dir).remember(path, 67_000, duration_ms=1_000_000)
    (row,) = host._library_entries("In Progress")
    assert row.path == str(path) and row.position_ms == 67_000
    host._queue_library_item("In Progress", row, True)
    assert host._up_next.entries[0].position_ms == 67_000
    host._play_library_item(row)
    assert host._playlist[0][1] == ("track", (str(path), 67_000))
    host._resume_last()
    assert host._playlist[0][1] == ("track", (str(path), 67_000))


def test_menu_bindings_reach_the_expected_browser(host, monkeypatch):
    # Use the same append/bind code as the live File menu. No native window.
    ids = iter(range(1, 25))
    monkeypatch.setattr(wx, "NewIdRef", lambda: next(ids))
    recent = Mock()
    monkeypatch.setattr(wx, "Menu", lambda: recent)
    host.frame = Mock()
    host._keep_menu_ids = Mock()
    host._browse_library = Mock()
    file_menu = Mock()
    host._library_menu(file_menu)
    events = {call.kwargs["id"]: call.args[1] for call in host.frame.Bind.call_args_list}
    labels = {
        call.args[1]: call.args[0]
        for menu in (file_menu, recent)
        for call in menu.Append.call_args_list
    }
    assert len(events) == len(labels) == 8
    for label, key in list(labels.items())[:5]:
        events[key](None)
        host._browse_library.assert_called_with(label.split("...")[0].replace("&", ""))


def test_remove_a_favourite_after_its_file_goes_missing(host, quill_data_dir):
    from quill.ui.media.player_library_dialog import PlayerLibraryDialog

    host._start_library()
    host._playlist_view.select_rows([2])
    host._toggle_favourite()
    dialog = Mock()
    dialog._host = host
    dialog.selected.return_value = host._list_library.favourites[0]
    PlayerLibraryDialog._remove_favourite(dialog)
    assert not PlayerLibrary(quill_data_dir).favourites
    dialog._refresh.assert_called_once_with()


@pytest.mark.parametrize(
    ("source", "app"),
    [("a.rss", "cast"), ("feed/", "cast"), ("station.pls", "radio"), ("list.m3u", "radio")],
)
def test_web_handoff_requires_explicit_consent(host, monkeypatch, source, app):
    from quill.core import app_launcher
    from quill.ui import outcome_announce

    launch = Mock(return_value=True)
    copy = Mock(return_value=True)
    monkeypatch.setattr(app_launcher, "launch_app", launch)
    monkeypatch.setattr(outcome_announce, "write_clipboard_text", copy)
    host._show_message_box = Mock(side_effect=[wx.CANCEL, wx.YES])
    link = "https://media.invalid/" + source
    assert not host._open_launch_arguments([link])
    launch.assert_not_called()
    copy.assert_not_called()
    assert host._open_launch_arguments([link])
    copy.assert_called_once_with(wx, link)
    launch.assert_called_once_with(app, extra_args=())
    assert not host.started


def test_failed_copy_and_unsafe_link_stop_before_launch(host, monkeypatch):
    from quill.core import app_launcher
    from quill.ui import outcome_announce

    launch = Mock(return_value=True)
    copy = Mock(return_value=False)
    monkeypatch.setattr(app_launcher, "launch_app", launch)
    monkeypatch.setattr(outcome_announce, "write_clipboard_text", copy)
    host._show_message_box = Mock(return_value=wx.YES)
    assert not host._open_address("http://media.invalid/show.rss")
    copy.assert_not_called()
    assert not host._open_address("https://media.invalid/show.rss")
    assert "Could not copy" in host.said[-1]
    launch.assert_not_called()


def test_opml_and_station_file_use_existing_argument_shapes(host, monkeypatch, tmp_path):
    from quill.core import app_launcher
    from quill.core.podcasts.opml_cli import opml_path_from_argv
    from quill.core.radio.opened_files import parse_argv

    launch = Mock(return_value=True)
    monkeypatch.setattr(app_launcher, "launch_app", launch)
    host._show_message_box = Mock(side_effect=[wx.YES, wx.YES, wx.NO])
    opml = tmp_path / "my feeds.opml"
    opml.write_text("<opml/>")
    assert host._open_launch_arguments([str(opml)])
    launch.assert_called_once_with("cast", extra_args=(str(opml),))
    assert opml_path_from_argv(launch.call_args.kwargs["extra_args"]) == opml
    stations = tmp_path / "my stations.pls"
    stations.write_text("[playlist]\nFile1=https://media.invalid/stream\nTitle1=Music\n")
    assert host._open_launch_arguments([str(stations)])
    launch.assert_called_with("radio", extra_args=(str(stations),))
    assert list(parse_argv(launch.call_args.kwargs["extra_args"]).paths) == [str(stations)]
    assert not host.started
    assert host._open_launch_arguments([str(stations)])
    assert host.started == ["Music"]
    assert launch.call_count == 2
