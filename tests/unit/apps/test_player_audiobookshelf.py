"""Quill Player's Audiobookshelf adapter, against the local fake server.

The frame is a stand-in carrying only what the mixin touches, so these tests
watch the adapter's seams -- what is loaded, what is kept, what is sent --
without building the whole player.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.apps.player_audiobookshelf import PlayerAudiobookshelfMixin
from quill.core.audiobookshelf import playback as abs_playback
from quill.core.audiobookshelf.address import parse_address
from quill.core.audiobookshelf.client import Credentials
from quill.core.audiobookshelf.servers import SavedServer, ServerStore, save_credentials
from tests.unit.core.audiobookshelf_fake import BOOK_MULTI, BOOK_SINGLE, TOKEN, FakeAbs, _serve


@pytest.fixture
def abs_server() -> Any:
    yield from _serve(FakeAbs())


class _Tasks:
    def submit(self, name: str, func: Any, *, on_success: Any = None, **_kw: Any) -> None:
        result = func()
        if on_success:
            on_success(name, result)


class _Engine:
    def __init__(self) -> None:
        self.loads: list[tuple[str, list, int]] = []
        self.playhead = 0

    def load(self, address: str, chapters: list, *, resume_ms: int = 0, autoplay: bool = False):
        self.loads.append((address, chapters, resume_ms))
        return True

    def playhead_ms(self) -> int:
        return self.playhead


class _Text:
    def SetValue(self, _v: str) -> None: ...


class _Base:
    """What the real frame provides, recorded."""

    def __init__(self) -> None:
        self._player = _Engine()
        self._task_manager = _Tasks()
        self._book_path: Path | None = None
        self._book_key = ""
        self._playlist: list = []
        self._playlist_index = -1
        self._chapter_nodes: list = []
        self._chapters: list = []
        self._now_playing = _Text()
        self.said: list[str] = []
        self.history: list[tuple[str, str]] = []
        self.local_saves = 0

    def _announce(self, text: str) -> None:
        self.said.append(text)

    def _save_resume(self) -> None:
        self.local_saves += 1

    def _remember_played(self, title: str, location: str) -> None:
        self.history.append((title, location))

    def _replace_playlist(self, items: list, *, whole_book: bool, current: int = -1) -> None:
        self._playlist = list(items)

    def _set_playlist_from_nodes(self) -> None:
        self._playlist = [(t, p) for t, p, _d in self._chapter_nodes if p[0] == "load"]

    def _play_payload(self, payload: tuple, title: str, *, autoplay: bool) -> bool:
        self._save_resume()
        payload, kept = self._abs_payload(payload)  # type: ignore[attr-defined]
        address = payload[1] if payload[0] == "load" else payload[1][0]
        start = payload[1][1] if payload[0] == "track" else 0
        self._player.load(address, [], resume_ms=start, autoplay=autoplay)
        self._remember_played(title, kept or address)
        return True

    def _sync_chapter_buttons(self) -> None: ...
    def _refresh_chapters(self) -> None: ...
    def _refresh_bookmarks(self) -> None: ...


class _Frame(PlayerAudiobookshelfMixin, _Base):
    pass


def _server(fake: FakeAbs, data_dir: Path) -> SavedServer:
    address = parse_address(f"http://127.0.0.1:{fake.port}")
    assert address is not None
    server = SavedServer.new("Home", address, user_name="jeff", plain_http_ok=True)
    ServerStore(data_dir).put(server)
    save_credentials(server.id, Credentials(TOKEN))
    return server


def test_a_one_file_book_loads_with_chapters_at_the_servers_place(
    abs_server: FakeAbs, tmp_path: Path
) -> None:
    abs_server.progress[(BOOK_SINGLE, "")] = {"currentTime": 360.5, "duration": 127200.0}
    server = _server(abs_server, tmp_path)
    frame = _Frame()
    play = abs_playback.open_playback(tmp_path, server.id, BOOK_SINGLE)
    frame._abs_begin(play, resumed=True)
    address, chapters, resume = frame._player.loads[-1]
    assert address.endswith(f"?token={TOKEN}") and resume == 360_500
    assert [c.start_ms for c in chapters] == [0, 360500, 4000000]
    assert frame._chapter_nodes[1] == (chapters[1].title, ("seek", 360500), 1)
    kept = [location for _t, location in frame.history] + [p[1] for _t, p in frame._playlist]
    assert kept and all("token" not in location for location in kept)
    assert frame.said[-1].startswith("Resuming Title at 6 minutes")
    assert frame._book_key == f"audiobookshelf:{server.id}:{BOOK_SINGLE}"  # bookmarks stay local


def test_a_several_file_book_is_a_playlist_of_parts(abs_server: FakeAbs, tmp_path: Path) -> None:
    server = _server(abs_server, tmp_path)
    frame = _Frame()
    play = abs_playback.open_playback(tmp_path, server.id, BOOK_MULTI, start=450.0)
    frame._abs_begin(play, resumed=False)
    assert [title for title, _p in frame._playlist] == ["Part 1", "Part 2"]
    address, _chapters, resume = frame._player.loads[-1]
    assert address.endswith(f"?token={TOKEN}") and resume == 50_000  # part 2, 50 s in
    assert frame.local_saves == 1  # what was playing before kept its own place, once
    assert all("token" not in location for _t, location in frame.history)


def test_the_place_goes_to_the_server_not_the_local_store(
    abs_server: FakeAbs, tmp_path: Path
) -> None:
    server = _server(abs_server, tmp_path)
    frame = _Frame()
    frame._abs_begin(
        abs_playback.open_playback(tmp_path, server.id, BOOK_SINGLE, start=0.0), resumed=False
    )
    saves = frame.local_saves
    frame._player.playhead = 900_000
    frame._save_resume()
    assert abs_server.synced[-1][1]["currentTime"] == 900.0
    assert frame.local_saves == saves


def test_the_end_marks_the_book_finished_once(abs_server: FakeAbs, tmp_path: Path) -> None:
    server = _server(abs_server, tmp_path)
    frame = _Frame()
    frame._abs_begin(
        abs_playback.open_playback(tmp_path, server.id, BOOK_SINGLE, start=0.0), resumed=False
    )
    frame._player.playhead = 127_195_000
    frame._save_resume()
    frame._save_resume()
    assert [p[1]["isFinished"] for p in abs_server.patched] == [True]
    assert frame.said[-1] == "Finished Title. Marked finished on Home."


def test_playing_something_else_lets_the_book_go(abs_server: FakeAbs, tmp_path: Path) -> None:
    server = _server(abs_server, tmp_path)
    frame = _Frame()
    frame._abs_begin(
        abs_playback.open_playback(tmp_path, server.id, BOOK_SINGLE, start=0.0), resumed=False
    )
    payload, kept = frame._abs_payload(("load", "https://example.org/librivox.mp3"))
    assert payload == ("load", "https://example.org/librivox.mp3") and kept == ""
    assert frame._abs_play is None
    saves = frame.local_saves
    frame._save_resume()
    assert frame.local_saves == saves + 1  # back to the player's own store
