"""Downloads, file names and stored positions (#2342 #2344 #2352 #2459 #2306 #2315)."""

from __future__ import annotations

import http.client
import os
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

import quill.core.media.local_paths as local_paths
import quill.core.media.positions as positions
import quill.core.podcasts.download_queue as download_queue
from quill.core import release_assets as ra
from quill.core.podcasts import feed_auth
from quill.core.radio import downloadable, media_download
from quill.core.radio.recording_commands import build_filename
from quill.core.safe_filename import audio_suffix, safe_file_stem
from quill.core.speech import piper_install
from quill.ui.podcasts.manager_lookups import episode_destination


class _Resp:
    """A response whose body ends (or fails) the way a bad server's does."""

    def __init__(
        self, chunks: list[bytes], *, length: str | None = None, raises: Exception | None = None
    ) -> None:
        self._chunks = list(chunks)
        self._raises = raises
        self.status = 200
        self.headers = {"Content-Length": length} if length is not None else {}

    def read(self, _n: int = -1) -> bytes:
        if self._chunks:
            return self._chunks.pop(0)
        if self._raises is not None:
            raise self._raises
        return b""

    def __enter__(self) -> _Resp:
        return self

    def __exit__(self, *_args: object) -> None:
        return None


def _fetch(tmp_path: Path, resp: _Resp, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", lambda *a, **k: resp)
    download_queue._fetch_chunked(
        "https://x/e.mp3",
        tmp_path / "e.mp3",
        pause_event=threading.Event(),
        cancel_event=threading.Event(),
        on_progress=lambda _w, _t: None,
    )


# -- #2342 ---------------------------------------------------------------


@pytest.mark.parametrize(
    "resp",
    [
        _Resp([b"x" * 16], raises=http.client.IncompleteRead(b"x" * 16)),
        _Resp([b"x"], length="abc"),
    ],
)
def test_a_malformed_or_cut_response_is_a_download_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, resp: _Resp
) -> None:
    if resp.headers.get("Content-Length") == "abc":
        # A malformed length is read as unknown, not as a crash.
        _fetch(tmp_path, resp, monkeypatch)
        assert (tmp_path / "e.mp3").read_bytes() == b"x"
    else:
        with pytest.raises(download_queue.DownloadError):
            _fetch(tmp_path, resp, monkeypatch)


def test_an_unexpected_exception_still_frees_the_worker_slot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(*_a: object, **_k: object) -> str:
        raise RuntimeError("something nobody planned for")

    monkeypatch.setattr(download_queue, "_fetch_chunked", boom)
    done = threading.Event()
    seen: list[str] = []

    def changed(item: download_queue.DownloadItem) -> None:
        seen.append(item.status)
        if item.status == "failed":
            done.set()

    queue = download_queue.PodcastDownloadQueue(on_status_changed=changed)
    try:
        queue.enqueue(
            "i", show_id="s", episode_guid="g", url="https://x/e.mp3", destination=tmp_path / "e"
        )
        assert done.wait(5)
        assert queue.get("i").status == "failed"  # type: ignore[union-attr]
        assert queue._active_count == 0
    finally:
        queue.shutdown()


def test_a_cut_book_chapter_is_one_failed_chapter_not_an_aborted_book(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    resp = _Resp([b"x"], raises=http.client.IncompleteRead(b"x"))
    monkeypatch.setattr(media_download.urllib.request, "urlopen", lambda *a, **k: resp)
    with pytest.raises(media_download.DownloadError):
        media_download._fetch_to_file("https://x/c.mp3", tmp_path / "c.mp3")


# -- #2344 / #2352 -------------------------------------------------------


def _show(title: str, sid: str = "show-1") -> SimpleNamespace:
    return SimpleNamespace(id=sid, title=title)


def _ep(title: str, guid: str, url: str = "https://x/a.mp3") -> SimpleNamespace:
    return SimpleNamespace(title=title, guid=guid, audio_url=url)


def test_non_latin_titles_get_their_own_names(tmp_path: Path) -> None:
    show = _show("日本語の番組")
    one = episode_destination(tmp_path, show, _ep("第1回", "g1"))  # type: ignore[arg-type]
    two = episode_destination(tmp_path, show, _ep("第2回", "g2"))  # type: ignore[arg-type]
    assert one != two
    assert "第1回" in one.name
    other = episode_destination(tmp_path, _show("Другое шоу", "s2"), _ep("12", "g1"))  # type: ignore[arg-type]
    assert other.parent != one.parent


def test_two_episodes_with_the_same_title_do_not_collide(tmp_path: Path) -> None:
    show = _show("Show")
    a = episode_destination(tmp_path, show, _ep("Bonus", "guid-a"))  # type: ignore[arg-type]
    b = episode_destination(tmp_path, show, _ep("Bonus", "guid-b"))  # type: ignore[arg-type]
    assert a != b
    assert a == episode_destination(tmp_path, show, _ep("Bonus", "guid-a"))  # type: ignore[arg-type]


@pytest.mark.parametrize("ext", [".exe", ".bat", ".lnk", ".scr", ".html"])
def test_a_hostile_extension_is_not_kept(tmp_path: Path, ext: str) -> None:
    dest = episode_destination(
        tmp_path,
        _show("S"),  # type: ignore[arg-type]
        _ep("T", "g", f"https://x/file{ext}?a=1"),  # type: ignore[arg-type]
    )
    assert dest.suffix == ".mp3"
    assert audio_suffix("https://x/a.M4A") == ".m4a"


def test_station_named_con_does_not_name_the_console_device() -> None:
    from datetime import datetime

    name = build_filename("{station}", station="CON", when=datetime(2026, 1, 1))
    assert name.casefold() != "con"
    assert downloadable.suggested_filename(SimpleNamespace(name="CON"), url="https://x/a.mp3") != (
        "CON.mp3"
    )


def test_control_characters_and_long_names_are_cleaned() -> None:
    from datetime import datetime

    name = build_filename("{station}", station="A\x07B\x00C" + "z" * 400, when=datetime(2026, 1, 1))
    assert not any(ord(ch) < 32 for ch in name)
    assert len(name) <= 120
    assert safe_file_stem("name. . ") == "name"
    assert safe_file_stem("NUL.txt") == "download"


# -- #2459 ---------------------------------------------------------------


def test_position_store_evicts_least_recently_used(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(positions, "MAX_ENTRIES", 5)
    files = []
    for i in range(8):
        path = tmp_path / f"f{i}.mp3"
        path.write_bytes(bytes([i]) * 4096)
        files.append(path)
    store = positions.PositionStore(tmp_path)
    minute = 60_000
    store.remember(files[0], 5 * minute)
    for i in (1, 2, 3):
        store.remember(files[i], 5 * minute)
    store.remember(files[0], 9 * minute)  # the book in progress is updated
    for i in (4, 5, 6, 7):
        store.remember(files[i], 5 * minute)
    assert store.position_for(files[0]) == 9 * minute


def test_local_paths_evict_least_recently_used(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(local_paths, "MAX_ENTRIES", 3)
    target = tmp_path / "book.mp3"
    target.write_bytes(b"x")
    local_paths.remember(tmp_path, "a", target)
    local_paths.remember(tmp_path, "b", target)
    local_paths.remember(tmp_path, "c", target)
    local_paths.remember(tmp_path, "a", target)  # touched again
    local_paths.remember(tmp_path, "d", target)
    assert local_paths.path_for(tmp_path, "a") == target
    assert local_paths.path_for(tmp_path, "b") is None


# -- #2306 / #2315 -------------------------------------------------------


def test_a_short_release_download_is_retried_not_treated_as_complete(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ra.time, "sleep", lambda _s: None)
    calls = {"n": 0}

    def urlopen(*_a: object, **_k: object) -> _Resp:
        calls["n"] += 1
        return _Resp([b"x" * 500], length="1000")

    monkeypatch.setattr(ra.urllib.request, "urlopen", urlopen)
    dest = tmp_path / "m.bin"
    with pytest.raises(ra.ReleaseAssetError):
        ra._download_resumable(["https://x/m"], dest, None, retries=2)
    assert calls["n"] == 2  # retried, rather than returning a short file as done


def test_a_full_disk_is_reported_at_once(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import errno

    calls = {"n": 0}

    def urlopen(*_a: object, **_k: object) -> _Resp:
        calls["n"] += 1
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(ra.urllib.request, "urlopen", urlopen)
    with pytest.raises(ra.ReleaseAssetError, match="disk space"):
        ra._download_resumable(["https://x/m"], tmp_path / "m.bin", None, retries=4)
    assert calls["n"] == 1


class _Opener:
    """Stands in for the shared download helper's opener."""

    def __init__(self, make) -> None:  # type: ignore[no-untyped-def]
        self._make = make
        self.urls: list[str] = []

    def open(self, request: object, timeout: float = 0.0) -> _Resp:
        self.urls.append(request.full_url)  # type: ignore[attr-defined]
        return self._make()


def _patch_helper(monkeypatch: pytest.MonkeyPatch, make) -> _Opener:  # type: ignore[no-untyped-def]
    from quill.core import download

    opener = _Opener(make)
    monkeypatch.setattr(download, "_https_only_opener", lambda: opener)
    return opener


def test_a_truncated_piper_voice_is_not_installed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _patch_helper(monkeypatch, lambda: _Resp([b"x" * 500], length="1000"))
    onnx = tmp_path / "v.onnx"
    meta = tmp_path / "v.onnx.json"
    with pytest.raises(piper_install.PiperInstallError, match="cut short"):
        piper_install._download_piper_voice_files(
            [("https://x/v.onnx", onnx), ("https://x/v.json", meta)], None, None
        )
    assert not onnx.exists()
    assert not list(tmp_path.iterdir())


def test_a_whole_piper_voice_lands_under_its_final_names(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _patch_helper(monkeypatch, lambda: _Resp([b"x" * 10], length="10"))
    onnx = tmp_path / "v.onnx"
    meta = tmp_path / "v.onnx.json"
    piper_install._download_piper_voice_files(
        [("https://x/v.onnx", onnx), ("https://x/v.json", meta)], None, None
    )
    assert onnx.read_bytes() == b"x" * 10 and meta.exists()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["v.onnx", "v.onnx.json"]


def test_a_failed_second_voice_file_leaves_no_half_installed_voice(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """#2717: the .onnx used to be in place when the .onnx.json request failed."""
    answers = iter([_Resp([b"x" * 10], length="10"), _Resp([b"y"], length="50")])
    _patch_helper(monkeypatch, lambda: next(answers))
    with pytest.raises(piper_install.PiperInstallError):
        piper_install._download_piper_voice_files(
            [("https://x/v.onnx", tmp_path / "v.onnx"), ("https://x/v.json", tmp_path / "v.json")],
            None,
            None,
        )
    assert list(tmp_path.iterdir()) == []


def test_the_voice_config_takes_its_final_name_before_the_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _patch_helper(monkeypatch, lambda: _Resp([b"z" * 4], length="4"))
    order: list[str] = []
    real = os.replace
    monkeypatch.setattr(
        piper_install.os, "replace", lambda a, b: (order.append(Path(b).name), real(a, b))
    )
    piper_install._download_piper_voice_files(
        [("https://x/v.onnx", tmp_path / "v.onnx"), ("https://x/v.json", tmp_path / "v.onnx.json")],
        None,
        None,
    )
    finals = [n for n in order if not n.endswith((".stage", ".part"))]
    assert finals == ["v.onnx.json", "v.onnx"]


def test_a_piper_voice_download_can_be_cancelled_and_leaves_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _patch_helper(monkeypatch, lambda: _Resp([b"x" * 10, b"x" * 10], length="20"))
    with pytest.raises(piper_install.PiperInstallError, match="cancelled"):
        piper_install._download_piper_voice_files(
            [("https://x/v.onnx", tmp_path / "v.onnx")], None, lambda: True
        )
    assert list(tmp_path.iterdir()) == []


def test_a_non_https_piper_voice_address_is_refused(tmp_path: Path) -> None:
    with pytest.raises(piper_install.PiperInstallError, match="HTTPS"):
        piper_install._download_piper_voice_files(
            [("http://x/v.onnx", tmp_path / "v.onnx")], None, None
        )
