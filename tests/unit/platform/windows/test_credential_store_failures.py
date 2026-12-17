"""A secret save that fails says so, and never costs the other keys (#2427, #2353).

The portable ``keys.enc`` store used to read an unreadable or damaged file as
empty, so the next save wrote a one-entry file over every other key; and a
failed write, a refused Credential Manager write or an over-size token bundle
all returned as if saved. DPAPI is stubbed so these run on any host.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import quill.platform.windows.credential_store as cs
from quill.core.error_codes import CodedError

_CRED = "quill-openrouter-api-key"
_OTHER = "quill-youtube-api-key"


@pytest.fixture
def portable(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    path = tmp_path / "keys.enc"
    monkeypatch.setattr(cs, "_IS_WINDOWS", True)
    monkeypatch.setattr(cs, "_IS_MACOS", False)
    monkeypatch.setattr(cs, "is_portable_mode", lambda: True)
    monkeypatch.setattr(cs, "_keys_enc_path", lambda: path)
    monkeypatch.setattr(
        "quill.platform.windows.dpapi.protect_secret", lambda s, entropy=None: f"enc:{s}"
    )
    monkeypatch.setattr(
        "quill.platform.windows.dpapi.unprotect_secret",
        lambda s, entropy=None: s.removeprefix("enc:"),
    )
    for env in ("QUILL_OPENROUTER_KEY", "QUILL_YOUTUBE_KEY"):
        monkeypatch.delenv(env, raising=False)
    return path


def _write(path: Path, creds: dict[str, str]) -> None:
    path.write_text(json.dumps({"version": 1, "credentials": creds}), encoding="utf-8")


def test_the_error_is_coded_and_an_oserror() -> None:
    error = cs.CredentialStoreError("it broke")
    assert isinstance(error, CodedError)
    assert isinstance(error, OSError)
    assert error.reason == "it broke"
    assert cs.CredentialStoreError.code in str(error)


def test_a_save_keeps_the_other_keys(portable: Path) -> None:
    _write(portable, {_OTHER: "enc:yt"})
    assert cs.save_secret(_CRED, "sk-new") is True
    stored = json.loads(portable.read_text(encoding="utf-8"))["credentials"]
    assert stored == {_OTHER: "enc:yt", _CRED: "enc:sk-new"}


def test_a_first_save_creates_the_store(portable: Path) -> None:
    assert cs.save_secret(_CRED, "sk-new") is True
    assert cs.load_secret(_CRED) == "sk-new"


def test_an_unreadable_store_refuses_the_save_and_is_left_alone(
    portable: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write(portable, {_OTHER: "enc:yt"})
    before = portable.read_bytes()
    real_read_bytes = Path.read_bytes

    def locked(self: Path) -> bytes:
        if self == portable:
            raise PermissionError(13, "The process cannot access the file")
        return real_read_bytes(self)

    monkeypatch.setattr(Path, "read_bytes", locked)
    with pytest.raises(cs.CredentialStoreError, match="could not be read"):
        cs.save_secret(_CRED, "sk-new")
    monkeypatch.setattr(Path, "read_bytes", real_read_bytes)
    assert portable.read_bytes() == before


def test_a_damaged_store_is_moved_aside_and_the_save_refused(portable: Path) -> None:
    portable.write_bytes(b'{"version": 1, "credentials": {"half-synced')
    with pytest.raises(cs.CredentialStoreError, match="damaged") as caught:
        cs.save_secret(_CRED, "sk-new")
    kept = list(portable.parent.glob("keys.enc.damaged-*"))
    assert len(kept) == 1
    assert kept[0].read_bytes() == b'{"version": 1, "credentials": {"half-synced'
    assert kept[0].name in caught.value.reason
    assert not portable.exists()
    # The next save starts a fresh store; the damaged copy stays.
    assert cs.save_secret(_CRED, "sk-new") is True
    assert cs.load_secret(_CRED) == "sk-new"
    assert kept[0].exists()


def test_a_store_of_the_wrong_shape_counts_as_damaged(portable: Path) -> None:
    portable.write_text(json.dumps({"credentials": ["not", "a", "map"]}), encoding="utf-8")
    with pytest.raises(cs.CredentialStoreError):
        cs.save_secret(_CRED, "sk-new")
    assert list(portable.parent.glob("keys.enc.damaged-*"))


def test_a_failed_write_is_reported(portable: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(path: Path, data: object, **_kwargs: object) -> None:
        raise OSError(28, "There is not enough space on the disk")

    monkeypatch.setattr("quill.core.storage.write_json_atomic", refuse)
    with pytest.raises(cs.CredentialStoreError, match="could not be written"):
        cs.save_secret(_CRED, "sk-new")


def test_a_failed_encryption_is_reported(portable: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(secret: str, entropy: bytes | None = None) -> str:
        raise OSError("CryptProtectData failed")

    monkeypatch.setattr("quill.platform.windows.dpapi.protect_secret", refuse)
    with pytest.raises(cs.CredentialStoreError, match="encrypt"):
        cs.save_secret(_CRED, "sk-new")
    assert not portable.exists()


def test_delete_never_rewrites_a_store_it_could_not_read(portable: Path) -> None:
    portable.write_bytes(b"not json")
    assert cs.delete_secret(_CRED) is False
    assert portable.read_bytes() == b"not json"


def test_load_from_a_damaged_store_reads_nothing(portable: Path) -> None:
    portable.write_bytes(b"not json")
    assert cs.load_secret(_CRED) == ""
    assert portable.read_bytes() == b"not json"


def test_an_env_override_is_not_saved_and_says_so(
    portable: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("QUILL_OPENROUTER_KEY", "from-env")
    assert cs.save_secret(_CRED, "sk-new") is False
    assert not portable.exists()


# -- Windows Credential Manager -------------------------------------------------


@pytest.fixture
def credman(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    import quill.platform.windows.credential_manager as cm

    saved: dict[str, str] = {}
    monkeypatch.setattr(cs, "_IS_WINDOWS", True)
    monkeypatch.setattr(cs, "is_portable_mode", lambda: False)
    monkeypatch.setattr(cm, "credential_manager_available", lambda: True)
    monkeypatch.setattr(cm, "save_generic_credential", lambda n, s: saved.__setitem__(n, s))
    monkeypatch.delenv("QUILL_OPENROUTER_KEY", raising=False)
    return saved


def test_credential_manager_save_returns_true(credman: dict[str, str]) -> None:
    assert cs.save_secret(_CRED, "sk-new") is True
    assert credman == {_CRED: "sk-new"}


def test_an_oversize_bundle_is_refused_with_a_reason(credman: dict[str, str]) -> None:
    bundle = json.dumps({"access_token": "a" * 2000, "refresh_token": "r" * 1000})
    with pytest.raises(cs.CredentialStoreError, match="too long") as caught:
        cs.save_secret(_CRED, bundle)
    assert "2560" in caught.value.reason
    assert "aaaa" not in str(caught.value)  # never the secret
    assert credman == {}


def test_a_refused_credential_manager_write_is_reported(
    credman: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.platform.windows.credential_manager as cm

    def refuse(name: str, secret: str) -> None:
        raise OSError(1783, "CredWriteW failed")

    monkeypatch.setattr(cm, "save_generic_credential", refuse)
    with pytest.raises(cs.CredentialStoreError, match="refused"):
        cs.save_secret(_CRED, "sk-new")


def test_an_unavailable_credential_manager_is_reported(
    credman: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.platform.windows.credential_manager as cm

    monkeypatch.setattr(cm, "credential_manager_available", lambda: False)
    with pytest.raises(cs.CredentialStoreError, match="not available"):
        cs.save_secret(_CRED, "sk-new")


def test_credential_manager_refuses_an_oversize_blob_itself() -> None:
    import quill.platform.windows.credential_manager as cm

    if not cm.credential_manager_available():
        pytest.skip("Windows Credential Manager only")
    with pytest.raises(OSError, match="at most 2560"):
        cm.save_generic_credential("quill-test-oversize-never-written", "x" * 3000)


# -- what the own-key path says -------------------------------------------------


def test_the_own_key_path_gets_the_reason_not_success(monkeypatch: pytest.MonkeyPatch) -> None:
    import quill.core.assistant_ai as aai
    from quill.core.ai.provider_key_save import provider_api_key_save_problem

    def refuse(name: str, secret: str) -> bool:
        raise cs.CredentialStoreError("the key file is damaged")

    monkeypatch.setattr(aai, "_cs_save", refuse)
    assert provider_api_key_save_problem("openai", "sk-x") == "the key file is damaged"
    assert aai.save_provider_api_key("openai", "sk-x") is False


def test_the_own_key_path_names_an_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    import quill.core.assistant_ai as aai
    from quill.core.ai.provider_key_save import provider_api_key_save_problem

    target = aai.provider_credential_target("openai")
    env_name = cs._cred_to_env_var(target)
    monkeypatch.setenv(env_name, "from-env")
    monkeypatch.setattr(aai, "_cs_save", lambda name, secret: False)
    assert env_name in provider_api_key_save_problem("openai", "sk-x")


def test_the_own_key_path_reports_a_clean_save(monkeypatch: pytest.MonkeyPatch) -> None:
    import quill.core.assistant_ai as aai
    from quill.core.ai.provider_key_save import provider_api_key_save_problem

    monkeypatch.setattr(aai, "_cs_save", lambda name, secret: True)
    assert provider_api_key_save_problem("openai", "sk-x") == ""
