"""Exercise the real Player menu handlers without a live audio engine."""

from quill.apps.player_playlist import PlayerPlaylistMixin
from quill.core.arrange_presentation import ViewCollection
from quill.core.media.player_playlist import PlaylistUndo, item_path, track_item
from quill.core.media.player_relocation import single_plan
from quill.core.radio.play_queue import PlayQueue


class Host(PlayerPlaylistMixin):
    def __init__(self, paths):
        self._playlist = [track_item(path) for path in paths]
        self._playlist_index = 0
        self._playlist_views = ViewCollection()
        self._playlist_undo = PlaylistUndo()
        self._queue = PlayQueue()
        self._queue.set_rows(range(len(paths)))
        self._player = self
        self.active = True
        self.messages = []
        self.chosen = []
        self.review = True

    def has_media(self):
        return self.active

    def _play_queue(self):
        return self._queue

    def _announce(self, message):
        self.messages.append(message)

    def _selected_rows(self):
        return [1]

    def _select_playlist_rows(self, rows):
        self.chosen = rows

    def _refresh_playlist(self):
        pass

    def _choose_relocation_plan(self, items, rows, *, selected=None):
        self.eligible = rows
        return (single_plan(items, rows[0], self.destination),)

    def _review_relocation(self, matches, *, library=False):
        return self.review


def test_playlist_relocation_keeps_active_row_and_undo_is_guarded(tmp_path, monkeypatch):
    from quill.apps import player_relocation

    monkeypatch.setattr(player_relocation, "app_data_dir", lambda: tmp_path)
    host = Host([tmp_path / "active.mp3", tmp_path / "missing.mp3"])
    original = list(host._playlist)
    host.destination = tmp_path / "new.mp3"
    host.destination.write_bytes(b"synthetic")
    host._queue.shuffle = True
    host._queue.order = [1, 0]
    host._on_relocate_tracks()
    assert host.eligible == [1]
    assert host._playlist[0] is original[0]
    assert item_path(host._playlist[1]) == str(host.destination)
    assert host._queue.order == [1, 0]
    assert host._playlist_index == 0
    host._playlist_index = 1
    host._on_playlist_undo()
    assert "Open another track" in host.messages[-1]
    assert item_path(host._playlist[1]) == str(host.destination)
    host._playlist_index = 0
    host._on_playlist_undo()
    assert host._playlist == original
    assert host._queue.order == [1, 0]


def test_canceled_preview_does_not_change_playlist(tmp_path):
    host = Host([tmp_path / "active.mp3", tmp_path / "missing.mp3"])
    original = host._playlist
    host.destination = tmp_path / "new.mp3"
    host.destination.write_bytes(b"synthetic")
    host.review = False
    host._on_relocate_tracks()
    assert host._playlist is original
    assert len(host._playlist_undo) == 0


def test_relocated_playback_uses_old_bookmark_key_only_for_verified_content(tmp_path):
    from types import SimpleNamespace

    from quill.core.media.positions import media_identity

    path = tmp_path / "new.mp3"
    path.write_bytes(b"original synthetic recording")
    identity = media_identity(path)
    host = Host([path])
    host._whole_book = False
    host._now_playing = SimpleNamespace(SetValue=lambda _title: None)
    host._play_payload = lambda *_a, **_kw: True
    host._refresh_bookmarks = lambda: None
    old_path = str(tmp_path / "old.mp3")
    host._relocation_origins = {str(path): (old_path, identity)}
    host._book_key = "unrelated"
    host._play_row(0)
    assert host._book_key == old_path
    path.write_bytes(b"a different synthetic recording")
    host._play_row(0)
    assert host._book_key == f"media:{media_identity(path)}"
    assert host._book_key != old_path
