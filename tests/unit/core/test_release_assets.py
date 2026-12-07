from __future__ import annotations

import hashlib
import io
import zipfile

import pytest

from quill.core import release_assets as ra


def test_is_pinned_accepts_real_rejects_placeholder_and_moving_ref() -> None:
    assert ra.is_pinned(ra.ASSETS["whispercpp"]) is True
    # Placeholder SHA -> not pinned.
    assert ra.is_pinned(ra.ReleaseAsset("x", "assets-v1", "f.zip", "<REPLACE>")) is False
    # Non-hex / wrong length -> not pinned.
    assert ra.is_pinned(ra.ReleaseAsset("x", "assets-v1", "f.zip", "zz")) is False
    # Moving ref in the URL -> not pinned even with a real-looking SHA.
    assert ra.is_pinned(ra.ReleaseAsset("x", "latest", "f.zip", "a" * 64)) is False


def test_safe_mode_blocks_fetch(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    with pytest.raises(ra.ReleaseAssetError, match="Safe Mode"):
        ra.fetch_component("whispercpp", tmp_path / "d")


def test_unknown_component_raises(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    with pytest.raises(ra.ReleaseAssetError, match="Unknown component"):
        ra.fetch_component("does-not-exist", tmp_path / "d")


def test_unpinned_asset_refused(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    monkeypatch.setitem(
        ra.ASSETS, "ph", ra.ReleaseAsset("ph", "assets-v1", "p.zip", "<PLACEHOLDER>")
    )
    with pytest.raises(ra.ReleaseAssetError, match="unpinned"):
        ra.fetch_component("ph", tmp_path / "d")


def test_checksum_mismatch_raises(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    monkeypatch.setitem(ra.ASSETS, "t", ra.ReleaseAsset("t", "assets-v1", "t.zip", "0" * 64))
    monkeypatch.setattr(
        ra,
        "_download_resumable",
        lambda url, dest, progress, **k: dest.write_bytes(b"not-the-bytes"),
    )
    with pytest.raises(ra.ReleaseAssetError, match="[Cc]hecksum mismatch"):
        ra.fetch_component("t", tmp_path / "d")


def test_should_cancel_raises_download_cancelled_without_network(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    # should_cancel is checked at the top of the download (before any network),
    # and a cancel is never retried -- it surfaces immediately as DownloadCancelled.
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    with pytest.raises(ra.DownloadCancelled):
        ra.fetch_component("whispercpp", tmp_path / "d", should_cancel=lambda: True)


def test_kokoro_asset_is_pinned() -> None:
    assert ra.is_pinned(ra.ASSETS["kokoro"]) is True
    assert ra.ASSETS["kokoro"].expect_member == "kokoro-v1.0.int8.onnx"


def test_vosk_asset_is_pinned_wheel_on_assets_v1() -> None:
    """Vosk is self-hosted: a pinned .whl on assets-v1, byte-identical to the PyPI wheel."""
    asset = ra.ASSETS["vosk"]
    assert asset.tag == "assets-v1"
    assert asset.filename.endswith("win_amd64.whl")
    assert ra.is_pinned(asset) is True
    assert asset.url.endswith("/assets-v1/vosk-0.3.45-py3-none-win_amd64.whl")


def test_fetch_file_verifies_and_returns_raw_file_without_unpacking(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    payload = b"PK-fake-wheel-bytes"
    import hashlib

    sha = hashlib.sha256(payload).hexdigest()
    monkeypatch.setitem(
        ra.ASSETS, "wheelish", ra.ReleaseAsset("wheelish", "assets-v1", "x.whl", sha)
    )
    monkeypatch.setattr(
        ra, "_download_resumable", lambda url, dest, progress, **k: dest.write_bytes(payload)
    )
    out = ra.fetch_file("wheelish", tmp_path / "dl")
    assert out == tmp_path / "dl" / "x.whl"
    assert out.read_bytes() == payload  # returned as-is, not extracted


def test_fetch_file_rejects_checksum_mismatch(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    monkeypatch.setitem(ra.ASSETS, "w", ra.ReleaseAsset("w", "assets-v1", "w.whl", "0" * 64))
    monkeypatch.setattr(
        ra, "_download_resumable", lambda url, dest, progress, **k: dest.write_bytes(b"nope")
    )
    with pytest.raises(ra.ReleaseAssetError, match="[Cc]hecksum mismatch"):
        ra.fetch_file("w", tmp_path / "dl")


def test_fetch_file_refuses_unpinned(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    monkeypatch.setitem(
        ra.ASSETS, "ph", ra.ReleaseAsset("ph", "assets-v1", "p.whl", "<PLACEHOLDER>")
    )
    with pytest.raises(ra.ReleaseAssetError, match="unpinned|placeholder"):
        ra.fetch_file("ph", tmp_path / "dl")


def test_fetch_verifies_then_unpacks_expected_member(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("Release/whisper-cli.exe", b"exe")
        zf.writestr("Release/whisper.dll", b"dll")
    data = buf.getvalue()
    sha = hashlib.sha256(data).hexdigest()
    monkeypatch.setitem(
        ra.ASSETS,
        "t",
        ra.ReleaseAsset("t", "assets-v1", "t.zip", sha, expect_member="whisper-cli.exe"),
    )
    monkeypatch.setattr(
        ra, "_download_resumable", lambda url, dest, progress, **k: dest.write_bytes(data)
    )

    dest = tmp_path / "speech-engine"
    out = ra.fetch_component("t", dest)
    assert (out / "whisper-cli.exe").is_file()  # the engine binary lands flat in the target
    assert (out / "whisper.dll").is_file()  # alongside its deps


def test_libmpv_asset_is_pinned_pack_on_assets_v1() -> None:
    """libmpv is self-hosted: a pinned zip carrying the DLL + GPL texts + source offer."""
    asset = ra.ASSETS["libmpv"]
    assert asset.tag == "assets-v1"
    assert asset.expect_member == "libmpv-2.dll"
    assert ra.is_pinned(asset) is True
    assert asset.url.endswith("/assets-v1/libmpv-pack.zip")
    assert "GPL" in asset.license and "source offer" in asset.license


def test_mathcat_asset_is_pinned_pack_on_assets_v1() -> None:
    """MathCAT is self-hosted: a pinned zip carrying the DLL plus its Rules data."""
    asset = ra.ASSETS["mathcat"]
    assert asset.tag == "assets-v1"
    assert asset.expect_member == "libmathcat_c.dll"
    assert ra.is_pinned(asset) is True
    assert asset.url.endswith("/assets-v1/mathcat-pack.zip")
    assert "MIT" in asset.license


@pytest.mark.parametrize(
    ("component_id", "expect_member"),
    [
        ("git-windows", "git/LICENSE.txt"),
        ("gh-windows", "bin/gh.exe"),
        ("gh-macos", "bin/gh"),
    ],
)
def test_git_gh_bundling_entries_are_pinned_real_uploads(
    component_id: str, expect_member: str
) -> None:
    """docs/planning/github.md section 2: git/gh bundling manifest entries are
    real, self-hosted re-publishes on assets-v1 (byte-identical to upstream
    MinGit/gh CLI releases), pinned by SHA-256 like every other asset here."""
    asset = ra.ASSETS[component_id]
    assert ra.is_pinned(asset) is True
    assert asset.expect_member == expect_member
    assert asset.url.endswith(f"/assets-v1/{asset.filename}")
    assert asset.version != "PENDING"


def test_download_falls_back_to_a_mirror(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    # A primary-host outage must not block a component: the same file is fetched
    # from a mirror, and the SHA check afterward keeps every mirror safe.
    calls: list[str] = []

    class _Resp:
        status = 200
        headers = {"Content-Length": "3"}

        def __enter__(self):
            self._sent = False
            return self

        def __exit__(self, *_a):
            return False

        def read(self, _n):
            if self._sent:
                return b""
            self._sent = True
            return b"abc"

    def fake_urlopen(request, timeout, context=None):
        calls.append(request.full_url)
        if "primary" in request.full_url:
            raise OSError("primary host is down")
        return _Resp()

    monkeypatch.setattr(ra.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(ra.time, "sleep", lambda _s: None)
    dest = tmp_path / "f.bin"
    ra._download_resumable(
        ["https://primary.example/f.bin", "https://mirror.example/f.bin"],
        dest,
        None,
        retries=2,
    )
    assert dest.read_bytes() == b"abc"
    assert any("mirror" in url for url in calls)  # fell back after the primary failed


def test_release_asset_urls_are_primary_then_mirrors() -> None:
    asset = ra.ReleaseAsset("x", "assets-v1", "f.zip", "a" * 64, mirrors=("https://m/f.zip",))
    assert asset.urls == (asset.url, "https://m/f.zip")


def test_download_verified_moves_on_match_and_raises_on_mismatch(monkeypatch, tmp_path) -> None:
    import hashlib

    payload = b"hello component"
    good = hashlib.sha256(payload).hexdigest()

    def fake_dl(urls, dest, progress, **_kw):
        dest.write_bytes(payload)

    monkeypatch.setattr(ra, "_download_resumable", fake_dl)
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)

    out = ra.download_verified(["https://x/f.bin"], tmp_path / "f.bin", sha256=good)
    assert out == tmp_path / "f.bin"
    assert out.read_bytes() == payload

    with pytest.raises(ra.ReleaseAssetError):
        ra.download_verified(["https://x/f.bin"], tmp_path / "g.bin", sha256="0" * 64)


def _http_416(content_range: str | None):
    import email.message
    import urllib.error

    headers = email.message.Message()
    if content_range:
        headers["Content-Range"] = content_range
    return urllib.error.HTTPError("https://x/f", 416, "Range", headers, None)


def test_a_kept_partial_that_is_already_whole_is_not_downloaded_again(
    monkeypatch, tmp_path
) -> None:
    """#2741: a 416 on a complete partial was retried four times, deleted, refetched."""
    calls = {"n": 0}

    def fake_urlopen(request, timeout, context=None):
        calls["n"] += 1
        raise _http_416("bytes */5")

    monkeypatch.setattr(ra.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(ra.time, "sleep", lambda _s: pytest.fail("must not back off"))
    dest = tmp_path / "f.bin"
    dest.write_bytes(b"whole")
    ra._download_resumable(["https://x/f"], dest, None, retries=4)
    assert calls["n"] == 1
    assert dest.read_bytes() == b"whole"


def test_a_416_for_a_different_length_starts_over(monkeypatch, tmp_path) -> None:
    class _Whole:
        status = 200
        headers = {"Content-Length": "3"}
        _sent = False

        def __enter__(self):
            return self

        def __exit__(self, *_a):
            return False

        def read(self, _n):
            if self._sent:
                return b""
            self._sent = True
            return b"new"

    def fake_urlopen(request, timeout, context=None):
        if request.has_header("Range"):
            raise _http_416("bytes */3")
        return _Whole()

    monkeypatch.setattr(ra.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(ra.time, "sleep", lambda _s: None)
    dest = tmp_path / "f.bin"
    dest.write_bytes(b"a stale and longer partial")
    ra._download_resumable(["https://x/f"], dest, None, retries=3)
    assert dest.read_bytes() == b"new"


def test_a_cancel_during_the_retry_backoff_is_noticed(monkeypatch, tmp_path) -> None:
    def fake_urlopen(request, timeout, context=None):
        raise OSError("down")

    monkeypatch.setattr(ra.urllib.request, "urlopen", fake_urlopen)
    flips = iter([False, False, True, True, True, True])
    with pytest.raises(ra.DownloadCancelled):
        ra._download_resumable(
            ["https://x/f"],
            tmp_path / "f.bin",
            None,
            retries=4,
            should_cancel=lambda: next(flips, True),
        )


# -- #2398 / #2405 --------------------------------------------------------


class _Body:
    def __init__(self, chunks: list[bytes], length: str | None) -> None:
        self._chunks = list(chunks)
        self.status = 200
        self.headers = {"Content-Length": length} if length else {}

    def read(self, _n: int) -> bytes:
        return self._chunks.pop(0) if self._chunks else b""

    def __enter__(self) -> _Body:
        return self

    def __exit__(self, *_a: object) -> None:
        return None


def _http_error(code: int, headers: dict[str, str] | None = None) -> Exception:
    import email.message
    import urllib.error

    msg = email.message.Message()
    for key, value in (headers or {}).items():
        msg[key] = value
    return urllib.error.HTTPError("https://x/m", code, "err", msg, None)


def test_a_404_moves_to_the_next_mirror_without_retrying(tmp_path, monkeypatch) -> None:
    sleeps: list[float] = []
    monkeypatch.setattr(ra.time, "sleep", sleeps.append)
    seen: list[str] = []

    def urlopen(request, **_k):  # type: ignore[no-untyped-def]
        seen.append(request.full_url)
        if request.full_url.endswith("/a"):
            raise _http_error(404)
        return _Body([b"ok"], "2")

    monkeypatch.setattr(ra.urllib.request, "urlopen", urlopen)
    dest = tmp_path / "m.bin"
    ra._download_resumable(["https://x/a", "https://x/b"], dest, None)
    assert seen == ["https://x/a", "https://x/b"]
    assert sleeps == []
    assert dest.read_bytes() == b"ok"


def test_a_429_honours_retry_after(tmp_path, monkeypatch) -> None:
    sleeps: list[float] = []
    monkeypatch.setattr(ra.time, "sleep", sleeps.append)
    calls = {"n": 0}

    def urlopen(_request, **_k):  # type: ignore[no-untyped-def]
        calls["n"] += 1
        if calls["n"] == 1:
            raise _http_error(429, {"Retry-After": "5"})
        return _Body([b"ok"], "2")

    monkeypatch.setattr(ra.urllib.request, "urlopen", urlopen)
    ra._download_resumable(["https://x/a"], tmp_path / "m.bin", None)
    assert sleeps == [5.0]


def test_a_body_over_its_content_length_is_refused_and_deleted(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(ra.time, "sleep", lambda _s: None)
    monkeypatch.setattr(
        ra.urllib.request, "urlopen", lambda *_a, **_k: _Body([b"x" * 10, b"y" * 10], "10")
    )
    dest = tmp_path / "m.bin"
    with pytest.raises(ra.ReleaseAssetError, match="refused"):
        ra._download_resumable(["https://x/a"], dest, None)
    assert not dest.exists()


def test_a_download_over_the_ceiling_is_refused(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(ra.urllib.request, "urlopen", lambda *_a, **_k: _Body([b"x" * 50], None))
    with pytest.raises(ra.ReleaseAssetError, match="limit|more bytes"):
        ra._download_resumable(["https://x/a"], tmp_path / "m.bin", None, max_bytes=20)


def test_install_tree_keeps_other_files_and_replaces_its_own(tmp_path) -> None:
    source = tmp_path / "src"
    (source / "sub").mkdir(parents=True)
    (source / "a.dll").write_text("new")
    (source / "sub" / "b.txt").write_text("new")
    target = tmp_path / "dst"
    target.mkdir()
    (target / "a.dll").write_text("old")
    (target / "other.dic").write_text("keep")
    ra._install_tree(source, target)
    assert (target / "a.dll").read_text() == "new"
    assert (target / "sub" / "b.txt").read_text() == "new"
    assert (target / "other.dic").read_text() == "keep"
    assert sorted(p.name for p in target.rglob("*.quill-*")) == []


def test_install_tree_rolls_back_when_a_file_is_locked(tmp_path, monkeypatch) -> None:
    source = tmp_path / "src"
    source.mkdir()
    (source / "a.dll").write_text("new-a")
    (source / "b.dll").write_text("new-b")
    target = tmp_path / "dst"
    target.mkdir()
    (target / "a.dll").write_text("old-a")
    (target / "b.dll").write_text("old-b")
    import quill.core.component_install as ci

    real_replace = ci.os.replace

    def replace(src, dst):  # type: ignore[no-untyped-def]
        if str(src).endswith("b.dll"):
            raise PermissionError("in use")
        return real_replace(src, dst)

    monkeypatch.setattr(ci.os, "replace", replace)
    with pytest.raises(ra.ComponentInstallError, match="in use"):
        ra._install_tree(source, target)
    assert (target / "a.dll").read_text() == "old-a"
    assert (target / "b.dll").read_text() == "old-b"
    assert sorted(p.name for p in target.iterdir()) == ["a.dll", "b.dll"]
