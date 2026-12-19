"""#4694 row 29 (and the media_download part of row 33, #2454): two downloads
with the same title stay two files, and neither is skipped as the other.

The name carries a short tag derived from the file's address (host and path),
so the same episode always maps to the same name -- a stopped download still
resumes from its ``.part`` -- and two episodes a show titles alike never share
one. A copy saved before the tag existed is found by its old name, and adopted
by a later download only when the server's size for this address matches it.
"""

from __future__ import annotations

from pathlib import Path

from quill.core.radio import downloadable, downloaded_media, media_download
from quill.core.radio.media_download import download_one
from quill.core.radio.models import RadioStation


def _episode(name: str, url: str) -> RadioStation:
    return RadioStation(name=name, stream_url=url, source="LibriVox", is_recording=True)


class _Body:
    """A urlopen() result: status, headers and a chunked body."""

    def __init__(self, body: bytes, *, status: int = 200) -> None:
        self._body = body
        self.status = status
        self.headers = {"Content-Length": str(len(body)), "Content-Type": "audio/mpeg"}
        self._pos = 0
        self.reads = 0

    def read(self, size: int = -1) -> bytes:
        self.reads += 1
        end = len(self._body) if size < 0 else self._pos + size
        chunk = self._body[self._pos : end]
        self._pos += len(chunk)
        return chunk

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        return False


def _serve(monkeypatch, bodies: dict[str, bytes]) -> list:
    """Answer each address with its body; record (url, Range header, response)."""
    seen: list = []

    def _urlopen(request, **_kwargs):
        body = _Body(bodies[request.full_url])
        seen.append((request.full_url, request.get_header("Range"), body))
        return body

    monkeypatch.setattr(media_download.urllib.request, "urlopen", _urlopen)
    return seen


def test_same_title_different_files_get_different_names() -> None:
    first = _episode("Episode 1", "https://cdn.example/show/a.mp3")
    second = _episode("Episode 1", "https://cdn.example/show/b.mp3")
    assert downloadable.suggested_filename(first) != downloadable.suggested_filename(second)
    # Still the readable title first, and still the source's extension.
    assert downloadable.suggested_filename(first).startswith("Episode 1 (")
    assert downloadable.suggested_filename(first).endswith(").mp3")


def test_the_same_file_always_gets_the_same_name() -> None:
    plain = _episode("Episode 1", "https://cdn.example/show/a.mp3")
    restamped = _episode("Episode 1", "HTTP://CDN.example/show/a.mp3?updated=17&ad=2")
    assert downloadable.suggested_filename(plain) == downloadable.suggested_filename(restamped)


def test_a_second_episode_with_the_same_title_is_downloaded_not_skipped(
    monkeypatch, tmp_path: Path
) -> None:
    seen = _serve(
        monkeypatch,
        {"https://cdn.example/a.mp3": b"first", "https://cdn.example/b.mp3": b"second!"},
    )
    one = download_one(_episode("Bonus", "https://cdn.example/a.mp3"), tmp_path)
    two = download_one(_episode("Bonus", "https://cdn.example/b.mp3"), tmp_path)
    assert one != two
    assert one.read_bytes() == b"first"
    assert two.read_bytes() == b"second!"
    assert [url for url, _r, _b in seen] == [
        "https://cdn.example/a.mp3",
        "https://cdn.example/b.mp3",
    ]


def test_a_stopped_download_still_resumes_under_the_tagged_name(
    monkeypatch, tmp_path: Path
) -> None:
    station = _episode("Chapter 1", "https://cdn.example/c1.mp3")
    name = downloadable.suggested_filename(station)
    (tmp_path / f"{name}.part").write_bytes(b"half")
    seen = _serve(monkeypatch, {"https://cdn.example/c1.mp3": b"rest"})
    download_one(station, tmp_path)
    assert seen[0][1] == "bytes=4-"


def test_an_old_untagged_copy_of_this_file_is_adopted_without_transferring(
    monkeypatch, tmp_path: Path
) -> None:
    station = _episode("Chapter 1", "https://cdn.example/c1.mp3")
    legacy = tmp_path / downloadable.legacy_filename(station)
    legacy.write_bytes(b"audio")
    (tmp_path / f"{legacy.name}.licence.txt").write_text("CC", encoding="utf-8")
    seen = _serve(monkeypatch, {"https://cdn.example/c1.mp3": b"audio"})

    path = download_one(station, tmp_path)

    assert path.name == downloadable.suggested_filename(station)
    assert path.read_bytes() == b"audio"
    assert not legacy.exists()
    assert (tmp_path / f"{path.name}.licence.txt").read_text(encoding="utf-8") == "CC"
    assert seen[0][2].reads == 0, "the body was transferred again"


def test_an_old_copy_of_a_different_same_titled_file_is_left_alone(
    monkeypatch, tmp_path: Path
) -> None:
    """The #2454 case on upgrade: the untagged file is the other episode's."""
    station = _episode("Bonus", "https://cdn.example/b.mp3")
    legacy = tmp_path / downloadable.legacy_filename(station)
    legacy.write_bytes(b"someone else's episode")
    _serve(monkeypatch, {"https://cdn.example/b.mp3": b"this one"})

    path = download_one(station, tmp_path)

    assert path != legacy
    assert path.read_bytes() == b"this one"
    assert legacy.read_bytes() == b"someone else's episode"


def test_an_old_untagged_copy_is_still_found_as_downloaded(tmp_path: Path, monkeypatch) -> None:
    station = _episode("Chapter 1", "https://cdn.example/c1.mp3")
    folder = tmp_path / "books"
    folder.mkdir()
    monkeypatch.setattr(downloaded_media, "_candidate_folders", lambda *_a, **_k: [folder])
    legacy = folder / downloadable.legacy_filename(station)
    legacy.write_bytes(b"audio")
    assert downloaded_media.downloaded_path(tmp_path, station) == legacy
    tagged = folder / downloadable.suggested_filename(station)
    tagged.write_bytes(b"audio")
    assert downloaded_media.downloaded_path(tmp_path, station) == tagged
