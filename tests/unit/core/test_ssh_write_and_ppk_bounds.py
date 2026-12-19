"""#4694 row 46: SSH key loading is bounded and validated; a failed SFTP write
keeps the original remote file; a failed connect closes its client."""

from __future__ import annotations

import hashlib
import hmac
import io
from typing import Any

import pytest

from quill.core.ssh import client as client_mod
from quill.core.ssh import putty_key
from quill.core.ssh.client import SftpFileService
from quill.core.ssh.putty_key import PuttyKeyError

# -- SFTP write_file -----------------------------------------------------------


class _Sftp:
    def __init__(self, *, fail_write: bool = False, fail_rename_to: str = "") -> None:
        self.files: dict[str, bytes] = {}
        self.fail_write = fail_write
        self.fail_rename_to = fail_rename_to

    def stat(self, path: str) -> object:
        if path not in self.files:
            raise OSError("no such file")
        return object()

    def open(self, path: str, mode: str) -> Any:
        sftp = self

        class _Handle(io.BytesIO):
            def write(self_inner, data: Any) -> int:  # type: ignore[override]
                if sftp.fail_write:
                    sftp.files[path] = b"hal"  # the partial bytes a drop leaves
                    raise OSError("connection lost")
                return super().write(data)

            def __exit__(self_inner, *exc: object) -> bool:
                if exc[0] is None:
                    sftp.files[path] = self_inner.getvalue()
                return False

        return _Handle()

    def posix_rename(self, src: str, dst: str) -> None:
        if dst == self.fail_rename_to:
            raise OSError("rename refused")
        self.files[dst] = self.files.pop(src)

    def rename(self, src: str, dst: str) -> None:
        # A server refusing the new file's move refuses it whichever rename is
        # used; putting the backup back is allowed.
        refused = dst == self.fail_rename_to and src.endswith(".quill-part")
        if src not in self.files or refused:
            raise OSError("rename refused")
        self.files[dst] = self.files.pop(src)

    def remove(self, path: str) -> None:
        self.files.pop(path, None)


def test_a_failed_write_leaves_the_original_in_place() -> None:
    sftp = _Sftp(fail_write=True)
    sftp.files["/etc/app.conf"] = b"good\n"
    with pytest.raises(OSError):
        SftpFileService(sftp).write_file("/etc/app.conf", b"new content\n")
    assert sftp.files == {"/etc/app.conf": b"good\n"}


def test_a_failed_final_move_puts_the_original_back() -> None:
    sftp = _Sftp(fail_rename_to="/etc/app.conf")
    sftp.files["/etc/app.conf"] = b"good\n"
    with pytest.raises(OSError):
        SftpFileService(sftp).write_file("/etc/app.conf", b"new\n")
    assert sftp.files["/etc/app.conf"] == b"good\n"
    assert "/etc/app.conf.quill-part" not in sftp.files


def test_a_good_write_still_backs_up_and_replaces() -> None:
    sftp = _Sftp()
    sftp.files["/etc/app.conf"] = b"old\n"
    assert SftpFileService(sftp).write_file("/etc/app.conf", b"new\n") == "/etc/app.conf~"
    assert sftp.files == {"/etc/app.conf": b"new\n", "/etc/app.conf~": b"old\n"}


# -- connect closes its client on failure -----------------------------------------


def test_a_failed_connect_closes_the_client(monkeypatch: pytest.MonkeyPatch) -> None:
    closed: list[bool] = []

    class _Client:
        def load_system_host_keys(self) -> None:
            return None

        def set_missing_host_key_policy(self, _policy: object) -> None:
            return None

        def connect(self, **_kwargs: Any) -> None:
            raise OSError("refused")

        def close(self) -> None:
            closed.append(True)

    class _Paramiko:
        SSHClient = _Client
        RejectPolicy = AutoAddPolicy = object

    monkeypatch.setattr(client_mod, "_import_paramiko", lambda: _Paramiko)
    monkeypatch.setattr(client_mod, "_load_pinned_host_keys", lambda *a, **k: None)
    with pytest.raises(OSError):
        client_mod.connect("host.example", trust_first_use=False)
    assert closed == [True]


# -- PPK --------------------------------------------------------------------------


def _v3_headers(**over: str) -> dict[str, str]:
    headers = {
        "Key-Derivation": "Argon2id",
        "Argon2-Memory": "8192",
        "Argon2-Passes": "8",
        "Argon2-Parallelism": "1",
        "Argon2-Salt": "00" * 16,
    }
    headers.update(over)
    return headers


@pytest.mark.parametrize(
    "over",
    [
        {"Argon2-Memory": str(64 * 1024 * 1024)},  # 64 GiB
        {"Argon2-Passes": "100000000"},
        {"Argon2-Parallelism": "100000"},
        {"Argon2-Memory": str(1024 * 1024), "Argon2-Passes": "1000"},
        {"Argon2-Passes": "0"},
    ],
)
def test_argon2_parameters_past_the_ceiling_are_refused_before_hashing(
    monkeypatch: pytest.MonkeyPatch, over: dict[str, str]
) -> None:
    import cryptography.hazmat.primitives.kdf.argon2 as argon2

    def _never(*_a: Any, **_k: Any) -> Any:
        raise AssertionError("Argon2 must not run with these parameters")

    monkeypatch.setattr(argon2, "Argon2id", _never)
    with pytest.raises(PuttyKeyError, match="key-derivation work"):
        putty_key._derive_v3(_v3_headers(**over), b"pw")


def test_puttygen_defaults_are_accepted() -> None:
    key, iv, mac = putty_key._derive_v3(_v3_headers(), b"pw")
    assert (len(key), len(iv), len(mac)) == (32, 16, 32)


def test_an_unencrypted_v2_key_verifies_whatever_passphrase_is_offered(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PuTTY keys an unencrypted v2 MAC with the empty passphrase, so a stray
    passphrase must not turn a good key into "MAC check failed"."""
    import base64

    monkeypatch.setattr(putty_key, "_build_crypto_key", lambda *a: "crypto-key")
    monkeypatch.setattr(putty_key, "_to_paramiko", lambda _alg, key: key)
    algorithm, public, private = "ssh-ed25519", b"public-blob", b"private-blob"
    mac_key = hashlib.sha1(b"putty-private-key-file-mac-key").digest()
    mac_data = b"".join(
        len(part).to_bytes(4, "big") + part
        for part in (algorithm.encode(), b"none", b"c", public, private)
    )
    mac = hmac.new(mac_key, mac_data, hashlib.sha1).hexdigest()
    text = (
        f"PuTTY-User-Key-File-2: {algorithm}\nEncryption: none\nComment: c\n"
        f"Public-Lines: 1\n{base64.b64encode(public).decode()}\n"
        f"Private-Lines: 1\n{base64.b64encode(private).decode()}\nPrivate-MAC: {mac}\n"
    )
    assert putty_key.load_ppk(text, "a stray passphrase") == "crypto-key"
    assert putty_key.load_ppk(text) == "crypto-key"
