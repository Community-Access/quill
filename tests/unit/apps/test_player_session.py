"""Last listening session, using actual Player startup/restore entry points."""

from types import SimpleNamespace
from unittest.mock import Mock

from quill.apps import player_session as session


def host(paths):
    player = Mock()
    player.has_media.return_value = True
    player.playhead_ms.return_value = 12345
    player.length_ms.return_value = 50000
    player.load.return_value = True
    return SimpleNamespace(
        _player=player,
        _playlist=[(p.stem, ("track", (str(p), 0))) for p in paths],
        _playlist_index=1,
        _book_path=paths[1],
        _whole_book=True,
        _chapter_nodes=[],
        _play_queue=lambda: SimpleNamespace(order=[1, 0]),
        _read_chapters=lambda _p: [],
        _replace_playlist=Mock(),
        _now_playing=Mock(),
        _sync_chapter_buttons=Mock(),
        _refresh_chapters=Mock(),
        _refresh_bookmarks=Mock(),
        _remember_playlist_source=Mock(),
        _set_status=Mock(),
        _announce=Mock(),
        _save_resume=Mock(),
    )


def test_checkpoint_restores_exact_queue_track_and_paused_position(tmp_path, monkeypatch):
    paths = [tmp_path / "first.mp3", tmp_path / "second.mp3"]
    for p in paths:
        p.write_bytes(b"fixture")
    monkeypatch.setattr(session, "_path", lambda: tmp_path / "session.json")
    earlier = host(paths)
    session.checkpoint(earlier)
    earlier._save_resume.assert_called_once()
    later = host(paths)
    assert session.restore_session(later)
    later._player.load.assert_called_once_with(str(paths[1]), [], resume_ms=12345, autoplay=False)
    later._replace_playlist.assert_called_once_with(earlier._playlist, whole_book=True, current=1)
    assert later._book_path == paths[1]


def test_changed_missing_and_remote_never_restore(tmp_path, monkeypatch):
    paths = [tmp_path / "first.mp3", tmp_path / "second.mp3"]
    for p in paths:
        p.write_bytes(b"fixture")
    monkeypatch.setattr(session, "_path", lambda: tmp_path / "session.json")
    app = host(paths)
    session.save_session(app)
    paths[1].write_bytes(b"new content")
    assert not session.restore_session(app)
    app._player.load.assert_not_called()
    paths[1].unlink()
    assert not session.restore_session(app)
    assert session._local("https://private.example/file") is None
    assert session._local(r"\\server\share\file.mp3") is None


def test_explicit_autoplay_and_forget(tmp_path, monkeypatch):
    paths = [tmp_path / "first.mp3", tmp_path / "second.mp3"]
    for p in paths:
        p.write_bytes(b"fixture")
    checkpoint = tmp_path / "session.json"
    monkeypatch.setattr(session, "_path", lambda: checkpoint)
    app = host(paths)
    session.save_session(app)
    assert session.restore_session(app, autoplay=True)
    app._player.load.assert_called_once_with(str(paths[1]), [], resume_ms=12345, autoplay=True)
    session.forget_session(app)
    session.save_session(app)
    assert not checkpoint.exists()
    assert not session.restore_session(app)


def test_inflight_load_preserves_checkpoint(tmp_path, monkeypatch):
    paths = [tmp_path / "first.mp3", tmp_path / "second.mp3"]
    for p in paths:
        p.write_bytes(b"fixture")
    checkpoint = tmp_path / "session.json"
    monkeypatch.setattr(session, "_path", lambda: checkpoint)
    app = host(paths)
    session.save_session(app)
    before = checkpoint.read_bytes()
    app._player.has_media.return_value = False
    session.save_session(app)
    assert checkpoint.read_bytes() == before


def stopped_host(paths):
    app = host(paths)
    app._playlist_index = -1
    app._book_path = None
    app._player.has_media.return_value = False
    queue = SimpleNamespace(order=[1, 0])
    app._play_queue = lambda: queue
    return app


def test_stopped_queue_version_two_never_loads_or_autoplays(tmp_path, monkeypatch):
    import json

    paths = [tmp_path / "first.mp3", tmp_path / "second.mp3"]
    for path in paths:
        path.write_bytes(b"fixture")
    checkpoint = tmp_path / "session.json"
    monkeypatch.setattr(session, "_path", lambda: checkpoint)
    earlier = stopped_host(paths)
    assert session.save_session(earlier)
    saved = json.loads(checkpoint.read_text())
    assert saved["version"] == 2 and saved["kind"] == "stopped_queue"
    assert saved["order"] == [1, 0]
    later = stopped_host(paths)
    assert session.restore_session(later, autoplay=True)
    later._player.load.assert_not_called()
    later._player.play.assert_not_called()
    later._replace_playlist.assert_called_once_with(earlier._playlist, whole_book=False, current=-1)
    assert later._book_path is None and later._play_queue().order == [1, 0]


def test_stopped_queue_refuses_changed_path_and_never_replaces_media(tmp_path, monkeypatch):
    paths = [tmp_path / "first.mp3", tmp_path / "second.mp3"]
    for path in paths:
        path.write_bytes(b"fixture")
    checkpoint = tmp_path / "session.json"
    monkeypatch.setattr(session, "_path", lambda: checkpoint)
    assert session.save_session(stopped_host(paths))
    active = host(paths)
    assert not session.restore_session(active, autoplay=True)
    active._replace_playlist.assert_not_called()
    paths[1].unlink()
    later = stopped_host(paths)
    assert not session.restore_session(later, autoplay=True)
    later._replace_playlist.assert_not_called()


def test_clearing_saved_stopped_queue_does_not_resurrect_it(tmp_path, monkeypatch):
    paths = [tmp_path / "first.mp3", tmp_path / "second.mp3"]
    for path in paths:
        path.write_bytes(b"fixture")
    monkeypatch.setattr(session, "_path", lambda: tmp_path / "session.json")
    app = stopped_host(paths)
    assert session.save_session(app)
    app._playlist = []
    app._play_queue().order = []
    assert session.save_session(app)
    assert not session.restore_session(stopped_host(paths), autoplay=True)


def test_explicit_cold_explorer_queue_is_immediately_checkpointed(tmp_path, monkeypatch):
    from quill.apps.player_explorer import _adopt
    from quill.core.media.player_playlist import track_item

    paths = [tmp_path / "first.mp3", tmp_path / "second.mp3"]
    for path in paths:
        path.write_bytes(b"fixture")
    checkpoint = tmp_path / "session.json"
    monkeypatch.setattr(session, "_path", lambda: checkpoint)
    app = stopped_host(paths)
    app._playlist = []
    app._play_queue().order = []

    def edit(items, current, _what):
        app._playlist = items
        app._playlist_index = current

    app._edit_playlist = edit
    _adopt(app, "queue", [track_item(path) for path in paths], 0)
    assert checkpoint.exists()
    assert app._playlist_index == -1
    assert app._play_queue().order == [0, 1]
    app._player.load.assert_not_called()
    app._player.play.assert_not_called()
    later = stopped_host(paths)
    assert session.restore_session(later, autoplay=True)
    later._player.load.assert_not_called()
