"""Radio Local Media refresh and folder scan races, with no native window or device."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import get_ident
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.radio import local_media_files
from quill.core.radio.local_media import LocalMediaLibrary, MediaItem
from quill.ui.radio import local_media_ui as ui
from quill.ui.radio import local_media_window as view


class Tasks:
    """Hold worker and UI delivery apart, like the application's task manager."""

    def __init__(self):
        self.jobs = []

    def submit(self, name, work, *, on_success, on_failure):
        self.jobs.append((name, work, on_success, on_failure))

    def run(self):
        name, work, success, _failure = self.jobs.pop(0)
        with ThreadPoolExecutor(max_workers=1) as worker:
            result = worker.submit(work).result(timeout=10)
        return lambda: success(name, result)


def _host(count=0):
    lib = LocalMediaLibrary()
    for index in range(3):
        playlist = lib.add_playlist(f"List {index}")
        playlist.items = [
            playlist.make_item(f"disk{index}/track{i}.mp3", title=f"Track {i}", now=0)
            for i in range(count)
        ]
    return SimpleNamespace(_local_media_library=lib, _task_manager=Tasks(), _announce=Mock())


def _window(host, monkeypatch):
    window = view.LocalMediaWindow.__new__(view.LocalMediaWindow)
    window._host = host
    window._presence = view.FilePresence()
    window._marker = ("", 0, "")
    window._win = True
    window._shown_id = ""
    window._row_text = []
    window._item_ids = []
    window._playlist_ids = []
    window._playlists = Mock()
    window._playlists.GetSelection.return_value = 0
    window._items = Mock()
    window._items.GetFirstSelected.return_value = -1
    window._items_label = Mock()
    window._status = Mock()
    window._timer = Mock()
    window._menu_items = {}
    window._columns = [SimpleNamespace(id="title")]
    window._show_state = Mock()
    window._select_rows = Mock()
    window._current_marker = Mock(return_value=("", 0, ""))
    monkeypatch.setattr(view.follow, "change_item_rows", Mock())
    monkeypatch.setattr(view.follow, "keep_reader", Mock())
    monkeypatch.setattr(view, "capture_report", lambda _: view.NO_ANCHOR)

    def labels(target, names, ids, wanted):
        target.labels = names
        target._playlist_ids = ids
        target._playlists.GetSelection.return_value = ids.index(wanted)

    monkeypatch.setattr(view.follow, "fill_playlists", labels)
    return window


def test_large_reload_and_playback_do_no_ui_file_checks(monkeypatch):
    host = _host(4000)
    window = _window(host, monkeypatch)
    playlist = ui.library(host).playlists[0]
    main = get_ident()
    checks = []

    def exists(item):
        checks.append((get_ident(), item.path))
        return item.path != playlist.items[1].path

    monkeypatch.setattr(MediaItem, "exists", exists)
    window.reload()
    window.reload()
    window._current_marker.return_value = (playlist.id, playlist.items[0].id, "playing")
    window._tick()
    window.cmd_summary()
    assert not checks
    assert len(host._task_manager.jobs) == 1
    assert window._row_text[0]["title"] == "Track 0, playing"
    assert window._row_text[1]["title"] == "Track 1"
    host._task_manager.run()()
    assert len(checks) == 4000
    assert all(thread != main and path.startswith("disk0/") for thread, path in checks)
    assert window._row_text[1]["title"] == "Track 1, missing"
    assert "1 missing" in window._status.SetLabel.call_args.args[0]
    window.cmd_summary()
    assert "1 missing" in host._announce.call_args.args[0]
    assert not host._task_manager.jobs
    assert len(checks) == 4000
    window._select_rows.assert_not_called()
    window._items.SetFocus.assert_not_called()


def test_presence_results_never_follow_a_changed_file_playlist_or_closed_window(monkeypatch):
    host = _host(2)
    window = _window(host, monkeypatch)
    monkeypatch.setattr(MediaItem, "exists", lambda _: False)
    first, second, _ = ui.library(host).playlists
    window.reload()
    old = host._task_manager.run()
    first.items[0].path = "replacement.mp3"
    window.reload()
    old()
    assert window._row_text[0]["title"] == "Track 0"
    old = host._task_manager.run()
    second.folder = "disk1"
    second.watch = True
    window._playlists.GetSelection.return_value = 1
    window._on_playlist_chosen()
    old()
    assert window._row_text[0]["title"] == "Track 0"
    assert len(host._task_manager.jobs) == 1  # presence only, no recursive scan
    result = host._task_manager.run()
    window._teardown()
    result()
    assert window._row_text[0]["title"] == "Track 0"


def test_scan_coalesces_reopens_and_rechecks_live_paths_before_saving(monkeypatch):
    host = _host()
    playlist = ui.library(host).playlists[0]
    playlist.folder = "Mail"
    playlist.watch = True
    paths = [Path("Mail/One.mp3"), Path("Mail/Two.mp3"), Path("MAIL/TWO.mp3")]
    monkeypatch.setattr(local_media_files, "new_files_in", lambda _: paths)
    commit = Mock()
    tags = Mock()
    monkeypatch.setattr(ui, "commit", commit)
    monkeypatch.setattr(ui, "read_tags_later", tags)
    for _ in range(3):
        ui.rescan_folder(host, playlist.id, quiet=True)
    assert len(host._task_manager.jobs) == 1
    completed = host._task_manager.run()
    playlist.items.append(playlist.make_item(r"Mail\ONE.mp3"))
    completed()
    assert [item.path for item in playlist.items] == [r"Mail\ONE.mp3", str(paths[1])]
    commit.assert_called_once_with(host)
    tags.assert_called_once_with(host, playlist.id, [playlist.items[1].id])


@pytest.mark.parametrize("change", ["folder", "subfolders", "unfollow", "replace"])
def test_late_scan_does_not_modify_a_changed_playlist(monkeypatch, change):
    host = _host()
    lib = ui.library(host)
    playlist = lib.playlists[0]
    playlist.folder = "Mail"
    playlist.watch = True
    monkeypatch.setattr(local_media_files, "new_files_in", lambda _: [Path("Mail/One.mp3")])
    commit = Mock()
    monkeypatch.setattr(ui, "commit", commit)
    monkeypatch.setattr(ui, "read_tags_later", Mock())
    ui.rescan_folder(host, playlist.id, quiet=True)
    completed = host._task_manager.run()
    if change == "folder":
        playlist.folder = "Other"
    elif change == "subfolders":
        playlist.subfolders = not playlist.subfolders
    elif change == "unfollow":
        playlist.watch = False
    else:
        from dataclasses import replace

        lib.playlists[0] = replace(playlist, items=[])
    completed()
    assert not lib.playlists[0].items
    commit.assert_not_called()


def test_scan_failure_releases_the_next_request():
    host = _host()
    playlist = ui.library(host).playlists[0]
    playlist.folder = "Mail"
    ui.rescan_folder(host, playlist.id)
    name, _, _, fail = host._task_manager.jobs.pop()
    fail(name, OSError("Unavailable"))
    ui.rescan_folder(host, playlist.id)
    assert len(host._task_manager.jobs) == 1


def test_opening_the_same_window_again_does_not_walk_every_watched_folder(monkeypatch):
    from quill.ui.radio import local_media_commands

    host = _host()
    host._windows = SimpleNamespace(activate_title=Mock(side_effect=[False, True, True]))
    for item in ui.library(host).playlists:
        item.folder = item.name
        item.watch = True
    monkeypatch.setattr(view, "LocalMediaWindow", Mock())
    monkeypatch.setattr(local_media_files, "new_files_in", lambda _: [])
    local_media_commands.open_window(host)
    assert len(host._task_manager.jobs) == 3
    while host._task_manager.jobs:
        host._task_manager.run()()
    local_media_commands.open_window(host)
    local_media_commands.open_window(host)
    assert not host._task_manager.jobs


def test_restored_file_clears_missing_without_losing_playback_marker(monkeypatch):
    host = _host(1)
    window = _window(host, monkeypatch)
    playlist = ui.library(host).playlists[0]
    window._current_marker.return_value = (playlist.id, playlist.items[0].id, "paused")
    monkeypatch.setattr(MediaItem, "exists", lambda _: False)
    window.reload()
    host._task_manager.run()()
    assert window._row_text[0]["title"] == "Track 0, paused, missing"
    assert "1 missing" in window._playlists.SetString.call_args.args[1]
    monkeypatch.setattr(MediaItem, "exists", lambda _: True)
    window.reload()
    host._task_manager.run()()
    assert window._row_text[0]["title"] == "Track 0, paused"
    assert "missing" not in window._playlists.SetString.call_args.args[1]


def test_without_task_manager_refresh_never_falls_back_to_synchronous_io(monkeypatch):
    host = _host(10)
    host._task_manager = None
    playlist = ui.library(host).playlists[0]
    playlist.folder = "Mail"
    window = _window(host, monkeypatch)
    monkeypatch.setattr(MediaItem, "exists", lambda _: pytest.fail("stat on UI"))
    monkeypatch.setattr(local_media_files, "new_files_in", lambda _: pytest.fail("walk on UI"))
    window.reload()
    ui.rescan_folder(host, playlist.id)
    assert "unavailable" in host._announce.call_args.args[0]


def test_manual_rescan_saves_each_discovered_file_once_after_a_concurrent_add(
    monkeypatch, tmp_path
):
    from quill.core.radio import local_media

    host = _host()
    playlist = ui.library(host).playlists[0]
    folder = tmp_path / "music"
    disc = folder / "disc"
    disc.mkdir(parents=True)
    first = folder / "a.mp3"
    second = disc / "b.mp3"
    for song in (first, second):
        song.write_bytes(b"fixture")
    playlist.folder = str(folder)
    playlist.watch = False  # explicitly requested rescans still work
    save = local_media.save_library
    monkeypatch.setattr(local_media, "save_library", lambda library: save(library, tmp_path))
    monkeypatch.setattr(ui, "notify", Mock())
    tags = Mock()
    monkeypatch.setattr(ui, "read_tags_later", tags)
    ui.rescan_folder(host, playlist.id)
    ready = host._task_manager.run()
    playlist.items.append(playlist.make_item(first))
    ready()
    ui.rescan_folder(host, playlist.id)
    host._task_manager.run()()
    saved = local_media.load_library(tmp_path).playlists[0]
    assert [item.path for item in saved.items] == [str(first), str(second)]
    tags.assert_called_once_with(host, playlist.id, [saved.items[1].id])
