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
