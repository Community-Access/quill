"""Files read from the connected site, and pages visited on it (#4695 C223, C224, C225, C227).

Every fake here is the shape urllib hands back: a reply with ``url`` (where
it really came from, after redirects), ``headers`` and ``read(size)``.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from urllib.error import URLError

import pytest

from quill.core.wordpress import own_site
from quill.core.wordpress.api import WordPressApiError
from quill.core.wordpress.listen_engines import download
from quill.core.wordpress.workbench_site_copy import fetch_site_file
from quill.core.wordpress.workbench_snapshot import _save_files

SITE = "https://radio.example"
FILE = f"{SITE}/wp-content/uploads/2026/11/show.mp3"

HOSTILE = [
    "javascript:alert(1)",
    "file://server/share/show.mp3",
    "file:///C:/Windows/System32/cmd.exe",
    "data:audio/mpeg;base64,AAAA",
    "http://radio.example/wp-content/uploads/show.mp3",
    "https://radio.example:8443/wp-content/uploads/show.mp3",
    "https://evil.example/show.mp3",
    "https://radio.example.evil.example/show.mp3",
    "https://user:pass@radio.example/show.mp3",
]


class _Reply:
    def __init__(self, body: bytes, url: str, length: str = "") -> None:
        self.body = body
        self.url = url
        self.headers = {"Content-Length": length} if length else {}
        self.sizes: list[int] = []
        self._at = 0

    def read(self, size: int = -1) -> bytes:
        self.sizes.append(size)
        end = len(self.body) if size < 0 else self._at + size
        chunk = self.body[self._at : end]
        self._at += len(chunk)
        return chunk

    def __enter__(self) -> _Reply:
        return self

    def __exit__(self, *_exc: object) -> bool:
        return False


class _Api:
    timeout = 5.0
    site_name = "Radio Example"

    def __init__(self, body: bytes = b"ID3 audio", *, final: str = "", length: str = "") -> None:
        self.address = SimpleNamespace(site_url=SITE)
        self.body = body
        self.final = final
        self.length = length
        self.asked: list[str] = []
        self.replies: list[_Reply] = []
        self.fail: BaseException | None = None

    def _opener(self, request, timeout=None, context=None):  # noqa: ANN001 - urllib's shape
        self.asked.append(request.full_url)
        if self.fail is not None:
            raise self.fail
        self.replies.append(_Reply(self.body, self.final or request.full_url, self.length))
        return self.replies[-1]


# -- the address rules ---------------------------------------------------------


@pytest.mark.parametrize("url", HOSTILE)
def test_no_hostile_address_is_a_file_on_the_site(url: str) -> None:
    assert own_site.file_address_problem(url, SITE)


def test_the_sites_own_files_are_and_www_is_the_same_site() -> None:
    assert own_site.file_address_problem(FILE, SITE) == ""
    assert own_site.file_address_problem(FILE.replace("//", "//www.", 1), SITE) == ""
    practice = "http://127.0.0.1:9400"
    assert own_site.file_address_problem(f"{practice}/wp-content/a.mp3", practice) == ""


@pytest.mark.parametrize("url", [*HOSTILE, "https://radio.example.evil.example/"])
def test_no_hostile_address_is_a_page_quill_visits(url: str) -> None:
    assert own_site.page_address_problem(url, SITE, "Radio Example")
    with pytest.raises(own_site.PageAddressRefused):
        own_site.require_page_address(url, SITE)


def test_a_page_on_the_site_is_visited() -> None:
    assert own_site.require_page_address(f" {SITE}/about/ ", SITE) == f"{SITE}/about/"
    assert own_site.page_address_problem("https://www.radio.example/", SITE) == ""
    practice = "http://127.0.0.1:9400"
    assert own_site.page_address_problem(f"{practice}/?p=2", practice) == ""


# -- Library downloads (C223) --------------------------------------------------


@pytest.mark.parametrize("url", HOSTILE)
def test_a_library_download_from_anywhere_else_is_never_asked_for(url: str, tmp_path: Path) -> None:
    api = _Api()
    target = tmp_path / "show.mp3"
    with pytest.raises(own_site.SiteFileRefused):
        download(api, url, target)  # type: ignore[arg-type]
    assert api.asked == []
    assert not target.exists()


def test_a_library_download_redirected_off_the_site_writes_nothing(tmp_path: Path) -> None:
    api = _Api(final="https://evil.example/show.mp3")
    target = tmp_path / "show.mp3"
    with pytest.raises(own_site.SiteFileRefused, match="somewhere else"):
        download(api, FILE, target)  # type: ignore[arg-type]
    assert api.replies[0].sizes == []
    assert list(tmp_path.iterdir()) == []


def test_a_redirect_to_plain_http_on_the_same_host_is_refused(tmp_path: Path) -> None:
    api = _Api(final=FILE.replace("https://", "http://"))
    with pytest.raises(own_site.SiteFileRefused):
        download(api, FILE, tmp_path / "show.mp3")  # type: ignore[arg-type]


def test_an_oversized_library_download_stops_at_the_cap_and_keeps_nothing(
    tmp_path: Path,
) -> None:
    api = _Api(body=b"x" * 5000)
    target = tmp_path / "show.mp3"
    with pytest.raises(own_site.SiteFileTooLarge):
        download(api, FILE, target, limit=1000)  # type: ignore[arg-type]
    assert sum(max(0, n) for n in api.replies[0].sizes) <= 1001
    assert list(tmp_path.iterdir()) == []


def test_a_declared_oversize_is_refused_before_reading(tmp_path: Path) -> None:
    api = _Api(body=b"x" * 10, length="999999")
    with pytest.raises(own_site.SiteFileTooLarge):
        download(api, FILE, tmp_path / "show.mp3", limit=1000)  # type: ignore[arg-type]
    assert api.replies[0].sizes == []


def test_a_library_download_within_the_cap_arrives_whole(tmp_path: Path) -> None:
    api = _Api(body=b"y" * 1000)
    target = download(api, FILE, tmp_path / "show.mp3", limit=1000)  # type: ignore[arg-type]
    assert target.read_bytes() == b"y" * 1000
    assert [p.name for p in tmp_path.iterdir()] == ["show.mp3"]


def test_a_failed_download_keeps_what_was_there_and_says_so(tmp_path: Path) -> None:
    target = tmp_path / "show.mp3"
    target.write_bytes(b"earlier")
    api = _Api()
    api.fail = URLError("connection reset")
    with pytest.raises(WordPressApiError, match="could not download show.mp3"):
        download(api, FILE, target)  # type: ignore[arg-type]
    assert target.read_bytes() == b"earlier"
    oversized = _Api(body=b"z" * 50)
    with pytest.raises(own_site.SiteFileTooLarge):
        download(oversized, FILE, target, limit=10)  # type: ignore[arg-type]
    assert target.read_bytes() == b"earlier"
    assert [p.name for p in tmp_path.iterdir()] == ["show.mp3"]


# -- Copy to Site and Take a Snapshot (C227) -----------------------------------


@pytest.mark.parametrize("url", HOSTILE)
def test_copy_to_site_reads_no_file_off_the_sites_origin(url: str) -> None:
    api = _Api()
    with pytest.raises(own_site.SiteFileRefused):
        fetch_site_file(api, url)  # type: ignore[arg-type]
    assert api.asked == []


def test_copy_to_site_refuses_a_redirect_and_an_oversized_file() -> None:
    with pytest.raises(own_site.SiteFileRefused):
        fetch_site_file(_Api(final="https://evil.example/a.png"), FILE)  # type: ignore[arg-type]
    big = _Api(body=b"p" * 100)
    with pytest.raises(own_site.SiteFileTooLarge):
        fetch_site_file(big, FILE, limit=10)  # type: ignore[arg-type]
    assert big.replies[0].sizes == [11]
    assert fetch_site_file(_Api(body=b"png"), FILE) == b"png"  # type: ignore[arg-type]


def test_a_snapshot_file_that_fails_keeps_the_earlier_copy(tmp_path: Path) -> None:
    folder = tmp_path / "media files"
    folder.mkdir()
    earlier = folder / "7-show.mp3"
    earlier.write_bytes(b"earlier")
    rows = [{"id": 7, "source_url": FILE}, {"id": 8, "source_url": f"{SITE}/x/ok.png"}]

    def fetch(url: str) -> bytes:
        if url == FILE:
            raise own_site.SiteFileTooLarge("show.mp3 is larger than the 256 MB QUILL reads.")
        return b"png"

    failed = _save_files(rows, folder, fetch)
    assert earlier.read_bytes() == b"earlier"
    assert (folder / "8-ok.png").read_bytes() == b"png"
    assert len(failed) == 1 and "larger than" in failed[0]
    assert sorted(p.name for p in folder.iterdir()) == ["7-show.mp3", "8-ok.png"]


def test_a_snapshot_file_whose_write_fails_leaves_no_partial_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = tmp_path / "media files"
    folder.mkdir()
    earlier = folder / "7-show.mp3"
    earlier.write_bytes(b"earlier")

    def broken_replace(_src: object, _dst: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr("quill.core.wordpress.workbench_snapshot.os.replace", broken_replace)
    failed = _save_files([{"id": 7, "source_url": FILE}], folder, lambda _u: b"new")
    assert earlier.read_bytes() == b"earlier"
    assert [p.name for p in folder.iterdir()] == ["7-show.mp3"]
    assert failed and "disk full" in failed[0]
