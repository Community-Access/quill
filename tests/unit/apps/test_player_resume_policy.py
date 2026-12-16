"""Standalone Player's real file, playlist, queue and asynchronous decoder callbacks."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock

import pytest

from quill.apps import player
from quill.core.media.folder_book import open_folder_book
from quill.core.media.listening_item import ListeningItem
from quill.core.media.player_library import PlayerLibrary
from quill.core.media.player_playlist import track_item
from quill.core.media.playlist_availability import play_payload
from quill.core.media.positions import PositionStore
from quill.core.media.up_next import UpNextEntry, load_up_next
from quill.core.speech.chapters import Chapter
from quill.ui.media.player_transport import ListeningPanel
from tests.unit.apps.test_player_commands import host as host
from tests.unit.apps.test_player_commands import press


@pytest.fixture
def listener(host, quill_data_dir, monkeypatch):
    # The wx object is allocated without a native window. Keep the production
    # panel's load, ready, failure and play paths, substituting only the engine
    # and the controls it would otherwise draw to.
    monkeypatch.setattr(player, "play_payload", play_payload)
    monkeypatch.setattr(player, "refresh_player_card", Mock())
    panel = ListeningPanel.__new__(ListeningPanel)
    panel._owner = host
    panel.item = panel._next_item = None
    panel.awaiting_audio = panel._loaded = False
    panel._engine = engine = Mock()
    engine.load.return_value = True
    engine.position_ms.return_value = 0
    engine.is_playing.return_value = False
    engine.length_ms.return_value = 0
    panel._announce_fn = host.said.append
    for name in (
        "_apply_book_prefs",
        "_sync_enabled",
        "_sync_play_label",
        "_update_status",
        "_position",
        "_status",
        "_timer",
        "_rew_btn",
        "_fwd_btn",
    ):
        setattr(panel, name, Mock())
    host._player = panel
    host._magical = True
    host._safe_mode = False
    host._book_minutes = lambda: 10
    host._read_chapters = Mock(return_value=[])
    host._chapters = []
    host._refresh_chapters = Mock()
    host._refresh_bookmarks = Mock()
    host._start_library()
    del host._save_resume
    return host


def _book(folder: Path, name: str, duration: int = 900_000) -> Path:
    path = folder / name
    path.write_bytes(("only a synthetic ID " + name).encode())
    PositionStore(folder).remember(path, 45_000, duration_ms=duration)
    return path


def _loaded(host, duration):
    host._player._engine.length_ms.return_value = duration
    host._player._on_engine_loaded(duration)


@pytest.mark.parametrize(
    ("name", "duration", "chapters", "resume"),
    [
        ("Song.mp3", 180_000, False, False),
        ("On the line.mp3", 600_000, False, False),
        ("Talk.mp3", 600_001, False, True),
        ("Story.M4B", 240_000, False, True),
        ("Parts.mp3", 240_000, True, True),
    ],
)
def test_open_file_waits_for_duration_then_resume_and_x_use_one_rule(
    listener, quill_data_dir, name, duration, chapters, resume
):
    path = _book(quill_data_dir, name)
    if chapters:
        listener._read_chapters.return_value = [Chapter(1, "One", 0, duration)]
    assert listener._open_launch_arguments([str(path)])
    engine = listener._player._engine
    engine.seek.assert_not_called()
    assert not listener._list_library.recent
    _loaded(listener, duration)
    assert listener._playing_a_book() is resume
    assert listener._list_library.recent[0].path == str(path)
    assert any("Welcome back" in s for s in listener.said) is resume
    if resume:
        engine.seek.assert_called_once_with(45_000, resume=False)
    else:
        engine.seek.assert_not_called()
    engine.seek.reset_mock()
    engine.is_playing.return_value = True
    press(listener, "X")
    if resume:
        assert listener.said[-1] == "Already playing"
        engine.seek.assert_not_called()
    else:
        assert engine.seek.call_args.args[0] == 0
    engine.position_ms.return_value = 91_000
    listener._save_resume()
    assert PositionStore(quill_data_dir).position_for(path) == (91_000 if resume else 45_000)


def test_single_file_folder_stays_a_book_and_a_saved_playlist(listener, quill_data_dir):
    folder = quill_data_dir / "Directory"
    folder.mkdir()
    path = folder / "Part.mp3"
    path.write_bytes(b"part one")
    PositionStore(quill_data_dir).remember(path, 45_000, duration_ms=240_000)
    listener._autoplay_folder = True
    assert open_folder_book(listener, folder)
    listener._autoplay_folder = False
    _loaded(listener, 240_000)
    listener._player._engine.seek.assert_called_once_with(45_000, resume=False)
    assert listener._playing_a_book()
    assert PlayerLibrary(quill_data_dir).current.whole_book
    listener._start_library()
    assert listener._whole_book


def test_missing_decoder_leaves_row_and_no_new_recent_then_real_duration_decides(
    listener, quill_data_dir
):
    path = _book(quill_data_dir, "Long.mp3")
    entry = UpNextEntry(str(path), "Long")
    listener._up_next.add([entry])
    listener._play_up_next_row(0)
    assert listener._up_next.entries == (entry,)
    listener._player._on_engine_error("Synthetic load failed.")
    assert listener._up_next.entries == (entry,)
    assert listener._up_next_playing is None
    assert not listener._heard
    assert not listener._list_library.recent
    listener._play_up_next_row(0)
    _loaded(listener, 1_000_000)
    (saved,) = load_up_next(quill_data_dir)[0]
    assert saved.in_progress and saved.position_ms == 45_000
    listener._player._engine.position_ms.return_value = 77_000
    listener._save_resume()
    assert load_up_next(quill_data_dir)[0][0].position_ms == 77_000
    listener._after_track_finished()
    assert not listener._up_next.entries


def test_short_queued_song_leaves_only_when_ready_and_starts_at_zero(listener, quill_data_dir):
    path = _book(quill_data_dir, "Song.mp3")
    listener._up_next.add([UpNextEntry(str(path), "Song", 45_000, in_progress=True)])
    listener._play_up_next_row(0)
    assert listener._up_next.entries
    _loaded(listener, 160_000)
    assert not listener._up_next.entries
    listener._player._engine.seek.assert_not_called()


def test_chapter_jump_overrides_saved_position_even_at_zero(listener, quill_data_dir):
    path = _book(quill_data_dir, "Part.mp3")
    listener._replace_playlist([track_item(path)], whole_book=True)
    listener._play_track_node(("track", (str(path), 0)), "First")
    _loaded(listener, 185_000)
    listener._player._engine.seek.assert_not_called()
    listener._play_track_node(("track", (str(path), 24_000)), "Next")
    _loaded(listener, 185_000)
    listener._player._engine.seek.assert_called_once_with(24_000, resume=False)
    assert not any("Welcome back" in s for s in listener.said)


def test_threshold_change_and_unrelated_queue_do_not_borrow_folder_identity(
    listener, quill_data_dir
):
    song = _book(quill_data_dir, "Brief.mp3")
    chapter = _book(quill_data_dir, "Book.mp3")
    listener._replace_playlist([track_item(chapter)], whole_book=True)
    listener._up_next.add([UpNextEntry(str(song), "Brief")])
    listener._play_up_next_row(0)
    _loaded(listener, 420_000)
    assert not listener._playing_a_book()
    listener._book_minutes = lambda: 5
    assert listener._playing_a_book()


def test_explicit_position_and_unknown_duration_do_not_invent_resume(tmp_path):
    item = ListeningItem("a.mp3", "A", explicit_ms=25_000)
    assert item.start_ms(tmp_path, 60_000, book=False, requested_ms=800) == 25_000
    assert item.start_ms(tmp_path, 0, book=True, requested_ms=800) == 0


def test_safe_mode_blocks_web_sources_from_launch_and_queue(listener):
    listener._safe_mode = True
    link = "https://media.invalid/clip.mp3"
    assert not listener._open_launch_arguments([link])
    listener._up_next.add([UpNextEntry(link, "Web")])
    listener._play_up_next_row(0)
    assert listener._up_next.entries
    listener._player._engine.load.assert_not_called()
    assert any("Safe Mode" in s for s in listener.said)
