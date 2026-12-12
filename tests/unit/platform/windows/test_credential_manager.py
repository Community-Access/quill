from __future__ import annotations

import sys
import uuid

import pytest

from quill.platform.credential_validation import CredentialValidationError
from quill.platform.windows import credential_manager

pytestmark = pytest.mark.skipif(
    sys.platform != "win32",
    reason="Windows Credential Manager is Windows-only",
)


def test_empty_secret_is_distinct_from_absent_credential() -> None:
    target = f"quill-test-{uuid.uuid4().hex}"

    # Absent: nothing stored yet.
    assert credential_manager.load_generic_credential(target) is None

    # Empty secret: stored, but blank.
    credential_manager.save_generic_credential(target, "")
    try:
        loaded = credential_manager.load_generic_credential(target)
        assert loaded is not None
        assert loaded.secret == ""
    finally:
        credential_manager.delete_generic_credential(target)

    # Absent again after delete.
    assert credential_manager.load_generic_credential(target) is None


def test_load_validates_target_name() -> None:
    with pytest.raises(CredentialValidationError):
        credential_manager.load_generic_credential("-bad")


# --- #2745: blobs seeded by Windows tools are UTF-16LE --------------------
#
# These never touch the real credential store: CredReadW and CredFree are
# replaced by fakes that hand back a synthetic CREDENTIALW over fake bytes.

_TARGET = "quill-test-fake-target"


def _patch_cred_read(monkeypatch: pytest.MonkeyPatch, blob: bytes) -> None:
    import ctypes

    keep_alive: list[object] = []

    def fake_read(target_name, _type, _flags, credential_ref):  # noqa: ANN001
        buffer = ctypes.create_string_buffer(blob, len(blob) or 1)
        credential = credential_manager._CREDENTIALW()
        credential.Type = credential_manager._CRED_TYPE_GENERIC
        credential.TargetName = target_name
        credential.UserName = "fake-user"
        credential.CredentialBlobSize = len(blob)
        credential.CredentialBlob = ctypes.cast(buffer, credential_manager._LPBYTE)
        keep_alive.extend((buffer, credential))
        credential_ref._obj.contents = credential
        return True

    monkeypatch.setattr(credential_manager, "_cred_read", fake_read)
    monkeypatch.setattr(credential_manager, "_cred_free", lambda _ptr: None)


@pytest.mark.parametrize(
    "secret",
    ["sk-ascii-token-123", "pässwörd-日本-é"],
    ids=["ascii", "non-ascii"],
)
def test_utf8_blob_reads_back_unchanged(monkeypatch: pytest.MonkeyPatch, secret: str) -> None:
    _patch_cred_read(monkeypatch, secret.encode("utf-8"))
    loaded = credential_manager.load_generic_credential(_TARGET)
    assert loaded is not None
    assert loaded.secret == secret


@pytest.mark.parametrize(
    "secret",
    ["sk-ascii-token-123", "pässwörd-日本-é", "x"],
    ids=["ascii", "non-ascii", "single-char"],
)
def test_utf16le_blob_from_windows_tools_is_decoded(
    monkeypatch: pytest.MonkeyPatch, secret: str
) -> None:
    _patch_cred_read(monkeypatch, secret.encode("utf-16-le"))
    loaded = credential_manager.load_generic_credential(_TARGET)
    assert loaded is not None
    assert loaded.secret == secret
    assert "\x00" not in loaded.secret


def test_utf16le_blob_with_terminator_is_decoded(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_cred_read(monkeypatch, "abc123".encode("utf-16-le") + b"\x00\x00")
    loaded = credential_manager.load_generic_credential(_TARGET)
    assert loaded is not None
    assert loaded.secret == "abc123"


def test_empty_blob_reads_as_empty_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_cred_read(monkeypatch, b"")
    loaded = credential_manager.load_generic_credential(_TARGET)
    assert loaded is not None
    assert loaded.secret == ""


@pytest.mark.parametrize("encoding", ["utf-8", "utf-16-le"])
def test_decoding_never_logs_the_secret(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, encoding: str
) -> None:
    secret = "fake-secret-value-ZQ9"
    _patch_cred_read(monkeypatch, secret.encode(encoding))
    caplog.set_level("DEBUG", logger=credential_manager.__name__)
    loaded = credential_manager.load_generic_credential(_TARGET)
    assert loaded is not None
    assert loaded.secret == secret
    assert secret not in caplog.text
    assert "ZQ9" not in caplog.text
    assert secret not in repr(loaded)
