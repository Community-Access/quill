"""Local Media track starts only persist small, revision-bound resume markers."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.radio import local_media
from quill.ui.radio import local_media_playback as playback


class _Tasks:
    def __init__(self):
        self.work = []

    def submit(self, name, work, **kwargs):
        self.work.append(work)

    def drain(self):
        while self.work:
            self.work.pop(0)()


def _host(library):
    host = SimpleNamespace(
        _local_media_library=library,
        _radio_controller=SimpleNamespace(play_station=Mock()),
        _task_manager=_Tasks(),
        _announce=Mock(),
    )
    playback.remember_app(host)
    return host


@pytest.fixture
def library(quill_data_dir, monkeypatch):
    monkeypatch.setattr(local_media.MediaItem, "exists", lambda self: True)
    lib = local_media.LocalMediaLibrary()
    for name in ("Songs", "Favorites"):
        playlist = lib.add_playlist(name)
        for number in range(5):
            playlist.items.append(playlist.make_item(f"{name}-{number}.mp3"))
    local_media.save_library(lib)
    return lib


def test_rapid_track_starts_do_not_serialize_or_write_the_library(
    library, quill_data_dir, monkeypatch
):
    songs, favorites = library.playlists
    for n in range(5, 10000):
        songs.items.append(songs.make_item(f"track-{n}.mp3"))
    local_media.save_library(library)
    path = quill_data_dir / local_media.FILE_NAME
    before = path.read_bytes()
    serialize = Mock(wraps=local_media.serialize)
    monkeypatch.setattr(local_media, "serialize", serialize)
    host = _host(library)
    for item in songs.items[-3:]:
        assert playback.play_item(host, songs.id, item.id)
    assert playback.play_playlist(host, favorites.id, shuffle=True)
    assert serialize.call_count == 0
    assert len(host._task_manager.work) == 1
    assert songs.last_item_id == songs.items[-1].id
    assert local_media.load_library().playlists[0].last_item_id == songs.items[-1].id
    serialize.reset_mock()  # loading validates the JSON by serializing its parsed form
    host._task_manager.drain()
    assert path.read_bytes() == before
    assert serialize.call_count == 0
    loaded = local_media.load_library()
    assert loaded.playlists[1].shuffle
    assert loaded.playlists[1].last_item_id == favorites.last_item_id
    restarted = _host(loaded)
    assert playback.continue_playlist(restarted, songs.id)
    station = restarted._radio_controller.play_station.call_args.args[0]
    assert station.stream_url == songs.items[-1].path
    restarted._task_manager.drain()


def test_delayed_start_cannot_restore_an_old_playlist_or_undo_an_edit(library, quill_data_dir):
    stale = _host(library)
    assert playback.play_item(stale, library.playlists[0].id, 3)
    edited = local_media.load_library()
    edited.playlists.pop(0)
    edited.playlists[0].name = "Kept favorites"
    edited.playlists[0].items.reverse()
    edited.add_playlist("New")
    local_media.save_library(edited)
    current = _host(edited)
    assert playback.play_item(current, edited.playlists[0].id, 4)
    before = (quill_data_dir / local_media.FILE_NAME).read_bytes()
    current._task_manager.drain()
    stale._task_manager.drain()
    assert (quill_data_dir / local_media.FILE_NAME).read_bytes() == before
    restored = local_media.load_library()
    assert [p.name for p in restored.playlists] == ["Kept favorites", "New"]
    assert restored.playlists[0].ids() == [5, 4, 3, 2, 1]
    assert restored.playlists[0].last_item_id == 4


def test_two_players_finishing_out_of_order_keep_the_latest_start(library):
    first = _host(library)
    playlist = library.playlists[0]
    assert playback.play_item(first, playlist.id, 1)
    second = _host(local_media.load_library())
    assert playback.play_item(second, playlist.id, 2)
    second._task_manager.drain()
    first._task_manager.drain()
    assert local_media.load_library().playlists[0].last_item_id == 2


def test_playing_from_a_stale_window_does_not_replace_newer_disk_edits(library):
    stale = _host(library)
    fresh = local_media.load_library()
    fresh.playlists[1].name = "My new favorites"
    fresh.playlists[0].last_item_id = 5
    local_media.save_library(fresh)
    assert playback.play_item(stale, library.playlists[0].id, 1)
    stale._task_manager.drain()
    restored = local_media.load_library()
    assert restored.playlists[0].last_item_id == 5
    assert restored.playlists[1].name == "My new favorites"


def test_task_shutdown_does_not_fall_back_to_synchronous_saving(library, quill_data_dir):
    host = _host(library)
    host._task_manager.submit = Mock(side_effect=RuntimeError("shutting down"))
    path = quill_data_dir / local_media.FILE_NAME
    before = path.read_bytes()
    assert playback.play_item(host, library.playlists[0].id, 2)
    assert library.playlists[0].last_item_id == 2
    assert path.read_bytes() == before


def test_natural_advance_during_a_worker_write_is_drained_without_another_job(library, monkeypatch):
    import threading
    from concurrent.futures import ThreadPoolExecutor

    host = _host(library)
    controller = host._radio_controller
    playlist = library.playlists[0]
    store = library.resume
    entered, release = threading.Event(), threading.Event()
    write = store._write

    def delayed(batch):
        entered.set()
        assert release.wait(5)
        write(batch)

    monkeypatch.setattr(store, "_write", delayed)
    assert playback.play_item(host, playlist.id, 1)
    controller._state = SimpleNamespace(station=controller.play_station.call_args.args[0])
    with ThreadPoolExecutor(max_workers=1) as pool:
        worker = pool.submit(host._task_manager.work.pop())
        try:
            assert entered.wait(2)
            assert playback.handle_finished(controller)
            assert playlist.last_item_id == 2
            assert host._task_manager.work == []
        finally:
            release.set()
        worker.result(timeout=3)
    assert local_media.load_library().playlists[0].last_item_id == 2


def test_unreadable_resume_cache_never_rewrites_the_library(library, quill_data_dir):
    playlist = library.playlists[0]
    playlist.last_item_id = 3
    local_media.save_library(library)
    path = quill_data_dir / local_media.FILE_NAME
    before = path.read_bytes()
    (quill_data_dir / "radio-local-media-resume.sqlite3").write_bytes(b"invalid cache")
    host = _host(local_media.load_library())
    assert playback.play_item(host, playlist.id, 4)
    host._task_manager.drain()
    assert path.read_bytes() == before
    assert local_media.load_library().playlists[0].last_item_id == 3


@pytest.mark.parametrize("drain", [True, False])
def test_backup_restores_the_latest_resume_even_while_queued(
    library, quill_data_dir, tmp_path, drain
):
    from quill.core.radio import backup

    host = _host(library)
    assert playback.play_item(host, library.playlists[0].id, 3)
    if drain:
        host._task_manager.drain()
    archive = tmp_path / "saved.qrbackup"
    backup.create_backup(quill_data_dir, archive)
    destination = tmp_path / "restored"
    result = backup.restore_backup(archive, destination)
    host._task_manager.drain()
    assert result.data_files == (local_media.FILE_NAME,)
    assert local_media.load_library(destination).playlists[0].last_item_id == 3


def test_migration_to_portable_includes_positions_without_writing_to_the_profile(
    library, quill_data_dir, tmp_path
):
    from quill.core.radio import portable_migration
    from quill.core.radio.favorites import FavoriteStation, RadioFavoritesStore, save_favorites
    from quill.core.radio.models import RadioStation

    station = RadioStation(name="Sample", stream_url="https://radio.invalid/")
    save_favorites(quill_data_dir, RadioFavoritesStore(favorites=[FavoriteStation(station)]))
    host = _host(library)
    assert playback.play_item(host, library.playlists[0].id, 4)
    host._task_manager.drain()
    source = quill_data_dir / local_media.FILE_NAME
    before = source.read_bytes()
    earlier = portable_migration.EarlierData(source=quill_data_dir, favorites=1)
    target = tmp_path / "stick" / "data"
    copied = portable_migration.copy_earlier_data(earlier, target)
    assert source.read_bytes() == before
    assert local_media.FILE_NAME in copied
    assert local_media.load_library(target).playlists[0].last_item_id == 4


def test_an_unrelated_edit_in_another_view_preserves_the_latest_position(library):
    editor = local_media.load_library()
    host = _host(library)
    assert playback.play_item(host, library.playlists[0].id, 4)
    host._task_manager.drain()
    editor.playlists[1].name = "Edited elsewhere"
    local_media.save_library(editor)
    restored = local_media.load_library()
    assert restored.playlists[1].name == "Edited elsewhere"
    assert restored.playlists[0].last_item_id == 4


def test_portable_update_moves_the_data_directory_with_resume_intact(library, tmp_path):
    profile = tmp_path / "old" / "data"
    profile.mkdir(parents=True)
    local_media.save_library(library, profile)
    host = _host(library)
    assert playback.play_item(host, library.playlists[0].id, 5)
    host._task_manager.drain()
    moved = tmp_path / "new" / "data"
    moved.parent.mkdir()
    profile.rename(moved)
    assert local_media.load_library(moved).playlists[0].last_item_id == 5


def test_first_play_after_legacy_migration_is_remembered(quill_data_dir, monkeypatch):
    monkeypatch.setattr(local_media.MediaItem, "exists", lambda self: True)
    (quill_data_dir / local_media.FILE_NAME).write_text(
        '{"playlists":[{"name":"Old","files":["a.mp3","b.mp3"]}]}', encoding="utf-8"
    )
    migrated = local_media.load_library()
    host = _host(migrated)
    assert playback.play_item(host, migrated.playlists[0].id, 2)
    host._task_manager.drain()
    assert local_media.load_library().playlists[0].last_item_id == 2


def test_turning_shuffle_off_wins_over_the_previous_resume_record(library, monkeypatch):
    from quill.ui.radio import local_media_ui

    monkeypatch.setattr(local_media_ui, "notify", lambda *_args, **_kwargs: None)
    host = _host(library)
    playlist = library.playlists[0]
    assert playback.play_playlist(host, playlist.id, shuffle=True)
    host._task_manager.drain()
    assert playback.toggle_shuffle(host, playlist.id) is False
    assert local_media.load_library().playlists[0].shuffle is False


def test_shutdown_does_not_cancel_a_waiting_resume_write(library, monkeypatch):
    import threading

    from quill.apps import radio_shutdown
    from quill.stability.task_manager import TaskManager

    host = _host(library)
    tasks = host._task_manager = TaskManager(max_workers=1)
    host._stamp_radio_last_seen = host.stop_weather_monitoring = Mock()
    host._clear_radio_recording_marker = host._unregister_media_keys = Mock()
    host._unregister_global_hotkeys = host._remove_tray_icon = Mock()
    for name in (
        "_stop_scrobbling",
        "_stop_catalog_refresh",
        "_stop_second_output",
        "_release_favorite_hotkeys",
        "_flush_radio_history",
    ):
        monkeypatch.setattr(radio_shutdown, name, Mock())
    started, resume = threading.Event(), threading.Event()

    def hold(**kwargs):
        started.set()
        assert resume.wait(5)

    try:
        tasks.submit("fixture", hold)
        assert started.wait(2)
        assert playback.play_item(host, library.playlists[0].id, 2)
        queued = next(t for t in tasks.snapshot() if t.name == "radio-local-media-resume")
        radio_shutdown.run_radio_shutdown(host)
        assert not queued.future.cancelled()
    finally:
        resume.set()
        tasks.shutdown(wait=True)
    queued.future.result()
    assert local_media.load_library().playlists[0].last_item_id == 2


def test_cancelled_before_start_does_not_strand_later_playback(library):
    from concurrent.futures import Future

    host = _host(library)
    queue = host._task_manager
    future = Future()
    host._task_manager = SimpleNamespace(
        submit=lambda *args, **kwargs: SimpleNamespace(future=future)
    )
    playlist = library.playlists[0]
    assert playback.play_item(host, playlist.id, 1)
    assert future.cancel()
    host._task_manager = queue
    assert playback.play_item(host, playlist.id, 3)
    assert len(queue.work) == 1
    queue.drain()
    assert local_media.load_library().playlists[0].last_item_id == 3
