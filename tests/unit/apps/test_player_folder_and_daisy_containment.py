"""Open Folder as Book queues the folder; DAISY src values stay inside the book (#2461, #2464)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")

from quill.apps.player import QuillMediaPlayerFrame  # noqa: E402
from quill.core.media.daisy import DaisyHeading, resolve_within  # noqa: E402


class _DirDialog:
    folder = ""

    def __init__(self, *_a, **_k) -> None:
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_exc) -> None:
        return None

    def ShowModal(self) -> int:
        return wx.ID_OK

    def GetPath(self) -> str:
        return self.folder


def _host() -> SimpleNamespace:
    host = SimpleNamespace(frame=None, _playlist=[], _playlist_index=-1, _chapter_nodes=[])
    host.loaded = []
    host.refreshed = 0

    def load_book(path: Path) -> None:
        host.loaded.append(path)
        host._book_path = path
        host._chapter_nodes = []
        host._set_playlist_from_nodes()

    host._load_book = load_book
    host._set_playlist_from_nodes = lambda: QuillMediaPlayerFrame._set_playlist_from_nodes(host)

    def replace_playlist(items: list, *, whole_book: bool, current: int = 0) -> None:
        host._playlist = list(items)
        host._playlist_index = current if items else -1
        host._whole_book = whole_book

    host._replace_playlist = replace_playlist
    host._refresh_chapters = lambda: setattr(host, "refreshed", host.refreshed + 1)
    host._show_message_box = lambda *_a, **_k: None
    return host


def test_open_folder_queues_every_file_in_natural_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("10.mp3", "2.mp3", "1.mp3"):
        (tmp_path / name).write_bytes(b"x")
    _DirDialog.folder = str(tmp_path)
    monkeypatch.setattr("quill.apps.player.wx.DirDialog", _DirDialog)
    host = _host()

    QuillMediaPlayerFrame._on_open_folder(host, None)

    assert host.loaded == [tmp_path / "1.mp3"]
    names = [Path(payload[1][0]).name for _title, payload in host._playlist]
    assert names == ["1.mp3", "2.mp3", "10.mp3"]
    assert host._playlist_index == 0  # so the end of file 1 advances to file 2


@pytest.mark.parametrize(
    "name",
    [
        "//host/share/a.smil",
        r"\\host\share\a.smil",
        "C:/Windows/win.ini",
        r"..\..\x",
        "../x",
        "/abs",
    ],
)
def test_resolve_within_rejects_escapes(tmp_path: Path, name: str) -> None:
    assert resolve_within(tmp_path, name) is None


def test_resolve_within_allows_plain_and_nested_names(tmp_path: Path) -> None:
    assert resolve_within(tmp_path, "a.smil") == tmp_path / "a.smil"
    assert resolve_within(tmp_path, "sub/a.smil") == tmp_path / "sub/a.smil"


def test_daisy_build_ignores_audio_that_escapes_the_book(tmp_path: Path) -> None:
    good = DaisyHeading(
        title="One", play_order=1, depth=1, src="a.smil#x", audio_src="a.mp3", time_ms=0
    )
    bad = DaisyHeading(
        title="Evil",
        play_order=2,
        depth=1,
        src="a.smil#y",
        audio_src="//attacker/share/a.mp3",
        time_ms=0,
    )
    chapters, nodes, first = QuillMediaPlayerFrame._daisy_build([bad, good], tmp_path)
    assert first == tmp_path / "a.mp3"
    assert [n[0] for n in nodes] == ["One"]
    assert [c.title for c in chapters] == ["One"]


def test_load_daisy_never_reads_a_unc_smil(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ncx = tmp_path / "book.ncx"
    ncx.write_text("<ncx/>", encoding="utf-8")
    heading = DaisyHeading(title="One", play_order=1, depth=1, src="//attacker/share/x.smil#a")
    monkeypatch.setattr("quill.core.media.parse_ncx", lambda _t: [heading])
    asked: list[str] = []

    def fake_resolve(headings, load_smil):
        asked.append(str(load_smil(headings[0].src.partition("#")[0])))
        return []

    monkeypatch.setattr("quill.core.media.resolve_heading_times", fake_resolve)
    host = SimpleNamespace(
        _daisy_build=lambda _r, _d: ([], [], None),
        _show_message_box=lambda *_a, **_k: None,
    )
    QuillMediaPlayerFrame._load_daisy(host, ncx)
    assert asked == ["None"]
