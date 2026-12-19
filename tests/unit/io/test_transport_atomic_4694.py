"""#4694 rows 24 and 56: remote downloads and uploads keep the previous final
file until the new one is whole, and downloads are capped.

FTP has done this since #3884 (``.part`` + ``os.replace``); these pin the same
behaviour on SFTP, WebDAV and S3 (boto and the signed path), and on the
SFTP publish upload.
"""

from __future__ import annotations

import http.client
import io
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.remote_sites import RemoteSite
from quill.core.ssh.client import replace_remote
from quill.io import remote_transport, s3_sigv4, s3_transport, sftp_transport, webdav_transport
from quill.io.remote_transport import RemoteTransportError, download_to_local

OLD = b"the previous good copy"


def _existing(tmp_path: Path) -> Path:
    target = tmp_path / "doc.md"
    target.write_bytes(OLD)
    return target


def _assert_untouched(target: Path) -> None:
    assert target.read_bytes() == OLD
    assert not Path(str(target) + ".part").exists()


class _Dropping(io.RawIOBase):
    """A body that sends some bytes and then fails, as a dropped socket does."""

    def __init__(self, data: bytes, error: BaseException) -> None:
        self._data = data
        self._error = error
        self._sent = False

    def readable(self) -> bool:
        return True

    def read(self, size: int = -1) -> bytes:
        if not self._sent:
            self._sent = True
            return self._data
        raise self._error


# --- the shared helper ------------------------------------------------------


def test_a_body_past_the_cap_is_refused_and_the_old_file_kept(tmp_path: Path) -> None:
    target = _existing(tmp_path)
    with pytest.raises(RemoteTransportError):
        download_to_local(io.BytesIO(b"x" * 100), str(target), total=None, max_bytes=10)
    _assert_untouched(target)


def test_a_declared_size_past_the_cap_is_refused_before_reading(tmp_path: Path) -> None:
    target = _existing(tmp_path)
    with pytest.raises(RemoteTransportError):
        download_to_local(io.BytesIO(b""), str(target), total=11, max_bytes=10)
    _assert_untouched(target)


def test_a_short_body_is_reported_not_kept(tmp_path: Path) -> None:
    target = _existing(tmp_path)
    with pytest.raises(RemoteTransportError, match="before the whole file"):
        download_to_local(io.BytesIO(b"abc"), str(target), total=10)
    _assert_untouched(target)


def test_a_cut_connection_is_a_transport_error(tmp_path: Path) -> None:
    target = _existing(tmp_path)
    body = _Dropping(b"abc", http.client.IncompleteRead(b"abc", 7))
    with pytest.raises(RemoteTransportError):
        download_to_local(body, str(target), total=None)
    _assert_untouched(target)


def test_a_whole_body_replaces_the_file(tmp_path: Path) -> None:
    target = _existing(tmp_path)
    assert download_to_local(io.BytesIO(b"new"), str(target), total=3) == 3
    assert target.read_bytes() == b"new"


# --- WebDAV -----------------------------------------------------------------


class _Response(io.BytesIO):
    def __init__(self, data: bytes, headers: dict[str, str]) -> None:
        super().__init__(data)
        self.headers = headers
        self.status = 200


def test_webdav_short_download_keeps_the_old_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = _existing(tmp_path)
    site = RemoteSite(
        id="w", name="w", protocol="webdav", host="example.com", username="", port=443,
        root_dir="", extra={},
    )  # fmt: skip
    transport = webdav_transport.WebDavTransport(site, password="")
    response = _Response(b"half", {"Content-Length": "100"})
    monkeypatch.setattr(webdav_transport.urllib.request, "urlopen", lambda *a, **k: response)
    with pytest.raises(RemoteTransportError):
        transport.download("/doc.md", str(target))
    _assert_untouched(target)


# --- S3 ---------------------------------------------------------------------


def _s3_site() -> RemoteSite:
    return RemoteSite(
        id="s", name="s", protocol="s3", host="", username="", port=0, root_dir="",
        extra={"s3_bucket": "docs", "s3_region": "us-east-1"},
    )  # fmt: skip


def test_s3_boto_download_that_drops_keeps_the_old_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = _existing(tmp_path)
    transport = s3_transport.S3Transport(_s3_site())

    class _Client:
        def get_object(self, **_kw: Any) -> Any:
            return {"Body": _Dropping(b"abc", OSError("reset")), "ContentLength": 50}

    monkeypatch.setattr(transport, "_ensure_boto", lambda: _Client())
    with pytest.raises(OSError):
        transport.download("doc.md", str(target))
    _assert_untouched(target)


def test_s3_boto_download_past_the_cap_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = _existing(tmp_path)
    transport = s3_transport.S3Transport(_s3_site())

    class _Client:
        def get_object(self, **_kw: Any) -> Any:
            return {
                "Body": io.BytesIO(b""),
                "ContentLength": remote_transport.MAX_DOWNLOAD_BYTES + 1,
            }

    monkeypatch.setattr(transport, "_ensure_boto", lambda: _Client())
    with pytest.raises(RemoteTransportError):
        transport.download("doc.md", str(target))
    _assert_untouched(target)


def test_s3_signed_download_short_body_keeps_the_old_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = _existing(tmp_path)
    transport = s3_transport.S3Transport(_s3_site())
    monkeypatch.setattr(transport, "_ensure_boto", lambda: None)
    response = _Response(b"half", {"Content-Length": "100"})
    monkeypatch.setattr(s3_sigv4.urllib.request, "urlopen", lambda *a, **k: response)
    with pytest.raises(RemoteTransportError):
        transport.download("doc.md", str(target))
    _assert_untouched(target)


# --- SFTP -------------------------------------------------------------------


class _RemoteFile(io.BytesIO):
    def __init__(self, store: dict[str, bytes], name: str, fail_after: int | None) -> None:
        super().__init__()
        self._store = store
        self._name = name
        self._fail_after = fail_after

    def write(self, data: Any) -> int:
        if self._fail_after is not None and self.tell() + len(data) > self._fail_after:
            raise OSError("connection lost")
        return super().write(data)

    def close(self) -> None:
        if not self.closed:
            self._store[self._name] = self.getvalue()
        super().close()

    def prefetch(self) -> None:
        return None


class _RemoteReader(io.BytesIO):
    def prefetch(self) -> None:
        return None


class _FakeSftp:
    """An in-memory SFTP server; ``posix`` False drops the posix-rename extension."""

    def __init__(self, files: dict[str, bytes], *, posix: bool = True) -> None:
        self.files = files
        self.fail_write_after: int | None = None
        self.fail_rename_from: str | None = None
        self.posix = posix

    def open(self, name: str, mode: str) -> Any:
        if "r" in mode:
            if name not in self.files:
                raise OSError("No such file")
            return _RemoteReader(self.files[name])
        return _RemoteFile(self.files, name, self.fail_write_after)

    def posix_rename(self, src: str, dst: str) -> None:
        if not self.posix:
            raise OSError("operation unsupported")
        self.rename(src, dst, overwrite=True)

    def rename(self, src: str, dst: str, *, overwrite: bool = False) -> None:
        if src not in self.files or (dst in self.files and not overwrite):
            raise OSError("rename refused")
        if src == self.fail_rename_from:
            raise OSError("rename failed")
        self.files[dst] = self.files.pop(src)

    def remove(self, name: str) -> None:
        if name not in self.files:
            raise OSError("No such file")
        del self.files[name]


def _sftp_transport(fake: _FakeSftp) -> sftp_transport.SftpTransport:
    site = RemoteSite(
        id="f", name="f", protocol="sftp", host="h", username="u", port=22, root_dir="",
        extra={},
    )  # fmt: skip
    transport = sftp_transport.SftpTransport(site, password="pw")
    transport._client, transport._sftp = object(), fake
    return transport


def test_sftp_upload_that_drops_leaves_the_remote_file_intact(tmp_path: Path) -> None:
    fake = _FakeSftp({"/doc.md": OLD})
    fake.fail_write_after = 3
    local = tmp_path / "new.md"
    local.write_bytes(b"new content that will not all arrive")
    with pytest.raises(OSError):
        _sftp_transport(fake).upload(str(local), "/doc.md")
    assert fake.files == {"/doc.md": OLD}  # no stray .part either


def test_sftp_upload_replaces_once_whole(tmp_path: Path) -> None:
    fake = _FakeSftp({"/doc.md": OLD})
    local = tmp_path / "new.md"
    local.write_bytes(b"new")
    _sftp_transport(fake).upload(str(local), "/doc.md")
    assert fake.files == {"/doc.md": b"new"}


def test_sftp_download_goes_through_a_part_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = _existing(tmp_path)
    fake = _FakeSftp({"/doc.md": b"x" * 64})
    monkeypatch.setattr(
        sftp_transport,
        "download_to_local",
        lambda *a, **k: download_to_local(*a, **{**k, "max_bytes": 10}),
    )
    with pytest.raises(RemoteTransportError):
        _sftp_transport(fake).download("/doc.md", str(target))
    _assert_untouched(target)


def test_sftp_channel_gets_the_transfer_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    timeouts: list[float] = []
    channel = SimpleNamespace(settimeout=timeouts.append)
    sftp = SimpleNamespace(get_channel=lambda: channel)
    client = SimpleNamespace(
        set_missing_host_key_policy=lambda _p: None,
        connect=lambda **_k: None,
        open_sftp=lambda: sftp,
    )
    paramiko = SimpleNamespace(
        SSHClient=lambda: client,
        RejectPolicy=object,
        AutoAddPolicy=object,
        BadHostKeyException=type("BadHostKey", (Exception,), {}),
        AuthenticationException=type("Auth", (Exception,), {}),
        SSHException=type("SSH", (Exception,), {}),
    )
    monkeypatch.setattr(sftp_transport, "_import_paramiko", lambda: paramiko)
    monkeypatch.setattr("quill.core.ssh.client.apply_pinned_host_keys", lambda *_a, **_k: None)
    site = RemoteSite(
        id="f", name="f", protocol="sftp", host="h", username="u", port=22, root_dir="",
        extra={},
    )  # fmt: skip
    sftp_transport.SftpTransport(site, password="pw", timeout=12.5)._connect()
    assert timeouts == [12.5]


def test_replace_remote_without_posix_rename_puts_the_original_back() -> None:
    fake = _FakeSftp({"/doc.md": OLD, "/doc.md.part": b"new"}, posix=False)
    fake.fail_rename_from = "/doc.md.part"
    with pytest.raises(OSError):
        replace_remote(fake, "/doc.md.part", "/doc.md")
    assert fake.files["/doc.md"] == OLD


def test_replace_remote_without_posix_rename_still_replaces() -> None:
    fake = _FakeSftp({"/doc.md": OLD, "/doc.md.part": b"new"}, posix=False)
    replace_remote(fake, "/doc.md.part", "/doc.md")
    assert fake.files == {"/doc.md": b"new"}


# --- SFTP publish -----------------------------------------------------------


def test_publish_upload_that_fails_leaves_the_published_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.ssh.client as ssh_client
    from quill.core.publish.destinations import SftpDestination
    from quill.core.publish.sftp_publish import PublishError, publish_files

    fake = _FakeSftp({"/pod/book.m4b": OLD})
    puts: list[str] = []

    def put(local: str, remote: str, confirm: bool = True, callback: Any = None) -> None:
        puts.append(remote)
        fake.files[remote] = b"partial"
        raise OSError("connection lost")

    fake.put = put  # type: ignore[attr-defined]

    class _Connection:
        service = SimpleNamespace(_sftp=fake)

        def __enter__(self) -> _Connection:
            return self

        def __exit__(self, *_a: object) -> None:
            return None

    monkeypatch.setattr(ssh_client, "connect", lambda *a, **k: _Connection())
    book = tmp_path / "book.m4b"
    book.write_bytes(b"new episode")
    dest = SftpDestination(name="d", host="h", username="u", remote_dir="/pod")
    with pytest.raises(PublishError):
        publish_files(dest, [book], "pw")
    assert puts == ["/pod/book.m4b.part"]
    assert fake.files == {"/pod/book.m4b": OLD}
