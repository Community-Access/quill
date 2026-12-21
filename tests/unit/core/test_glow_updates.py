"""GLOW-8 consented engine updates: manifest, verification, and apply paths."""

from __future__ import annotations

import base64
import hashlib
import json
import subprocess
from pathlib import Path

import pytest
from nacl import signing as nacl_signing

from quill.core import glow_updates as gu

_TEST_KEY = nacl_signing.SigningKey.generate()
_TEST_SEED_B64 = base64.b64encode(bytes(_TEST_KEY)).decode("ascii")
_TEST_PUB_B64 = base64.b64encode(bytes(_TEST_KEY.verify_key)).decode("ascii")


@pytest.fixture(autouse=True)
def _pinned_test_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gu, "_glow_public_key_b64", lambda: _TEST_PUB_B64)


def _sign(payload: dict, seed_b64: str = _TEST_SEED_B64) -> str:
    unsigned = gu.GlowUpdateManifest(
        version=payload["version"],
        component=payload["component"],
        published_at=payload["published_at"],
        notes=payload["notes"],
        signature="",
        wheels=tuple(
            gu.GlowWheel(filename=w["filename"], url=w["url"], sha256=w["sha256"])
            for w in payload["wheels"]
        ),
    )
    return gu.glow_manifest_signature(unsigned, seed_b64)


def _manifest_dict(version: str = "8.1.0") -> dict:
    payload = {
        "version": version,
        "component": "quill-glow-core",
        "published_at": "2026-06-03T00:00:00Z",
        "notes": "Bug fixes",
        "wheels": [
            {
                "filename": "quill_glow_core-8.1.0-py3-none-any.whl",
                "url": "https://community-access.github.io/quill/updates/quill_glow_core-8.1.0-py3-none-any.whl",
                "sha256": "a" * 64,
            }
        ],
    }
    payload["signature"] = _sign(payload)
    return payload


# --- Manifest parsing + signature -------------------------------------------


def test_parse_valid_manifest_round_trips() -> None:
    manifest = gu.parse_glow_manifest(json.dumps(_manifest_dict()))
    assert manifest.version == "8.1.0"
    assert manifest.component == "quill-glow-core"
    assert len(manifest.wheels) == 1
    assert manifest.wheels[0].filename.endswith(".whl")


def test_parse_rejects_tampered_signature() -> None:
    raw = _manifest_dict()
    raw["version"] = "9.9.9"  # change content without re-signing
    with pytest.raises(ValueError, match="signature verification failed"):
        gu.parse_glow_manifest(json.dumps(raw))


def test_parse_rejects_non_https_wheel_url() -> None:
    raw = _manifest_dict()
    raw["wheels"][0]["url"] = "http://example.com/x.whl"
    raw["signature"] = _sign(raw)
    with pytest.raises(ValueError):
        gu.parse_glow_manifest(json.dumps(raw))


def test_parse_rejects_empty_wheels() -> None:
    raw = _manifest_dict()
    raw["wheels"] = []
    raw["signature"] = _sign(raw)
    with pytest.raises(ValueError, match="at least one wheel"):
        gu.parse_glow_manifest(json.dumps(raw))


def test_verify_signature_true_for_signed_manifest() -> None:
    manifest = gu.parse_glow_manifest(json.dumps(_manifest_dict()))
    assert gu.verify_glow_manifest_signature(manifest) is True


# --- Version comparison ------------------------------------------------------


def test_check_reports_update_when_installed_older(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gu, "installed_glow_version", lambda: "8.0.0")
    monkeypatch.setattr(
        gu,
        "fetch_glow_manifest",
        lambda *a, **k: gu.parse_glow_manifest(json.dumps(_manifest_dict("8.1.0"))),
    )
    check = gu.check_for_glow_update()
    assert check.update_available is True
    assert check.available_version == "8.1.0"
    assert check.installed_version == "8.0.0"


def test_check_reports_no_update_when_current(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gu, "installed_glow_version", lambda: "8.1.0")
    monkeypatch.setattr(
        gu,
        "fetch_glow_manifest",
        lambda *a, **k: gu.parse_glow_manifest(json.dumps(_manifest_dict("8.1.0"))),
    )
    check = gu.check_for_glow_update()
    assert check.update_available is False


def test_check_reports_update_when_nothing_installed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gu, "installed_glow_version", lambda: "")
    monkeypatch.setattr(
        gu,
        "fetch_glow_manifest",
        lambda *a, **k: gu.parse_glow_manifest(json.dumps(_manifest_dict("8.1.0"))),
    )
    check = gu.check_for_glow_update()
    assert check.update_available is True


# --- Download + checksum -----------------------------------------------------


def _write_wheel(tmp_path: Path, name: str, body: bytes) -> Path:
    path = tmp_path / name
    path.write_bytes(body)
    return path


def test_download_verifies_checksum(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    body = b"fake wheel bytes"
    digest = hashlib.sha256(body).hexdigest()
    raw = _manifest_dict()
    raw["wheels"][0]["sha256"] = digest
    raw["signature"] = _sign(raw)
    manifest = gu.parse_glow_manifest(json.dumps(raw))

    def fake_download(url: str, destination, timeout: int = 60, progress=None) -> None:
        Path(destination).write_bytes(body)

    monkeypatch.setattr(gu, "download_release_asset", fake_download)
    paths = gu.download_glow_wheels(manifest, tmp_path / "staging")
    assert len(paths) == 1
    assert paths[0].exists()


def test_download_rejects_bad_checksum(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    manifest = gu.parse_glow_manifest(json.dumps(_manifest_dict()))  # sha is "aaaa..."

    def fake_download(url: str, destination, timeout: int = 60, progress=None) -> None:
        Path(destination).write_bytes(b"not matching")

    monkeypatch.setattr(gu, "download_release_asset", fake_download)
    with pytest.raises(ValueError, match="checksum verification"):
        gu.download_glow_wheels(manifest, tmp_path / "staging")
    # The partial file is cleaned up.
    assert not (tmp_path / "staging" / manifest.wheels[0].filename).exists()


# --- Install + apply + rollback ---------------------------------------------


def test_install_builds_offline_pip_command(tmp_path: Path) -> None:
    wheel = _write_wheel(tmp_path, "quill_glow_core-8.1.0-py3-none-any.whl", b"x")
    captured: list[list[str]] = []

    def runner(args) -> int:
        captured.append(list(args))
        return 0

    gu.install_glow_wheels([wheel], runner=runner)
    assert captured, "runner was not invoked"
    args = captured[0]
    assert "install" in args
    assert "--no-index" in args  # offline guarantee
    assert "--find-links" in args


def test_install_raises_on_nonzero(tmp_path: Path) -> None:
    wheel = _write_wheel(tmp_path, "quill_glow_core-8.1.0-py3-none-any.whl", b"x")
    with pytest.raises(RuntimeError, match="exit code 1"):
        gu.install_glow_wheels([wheel], runner=lambda args: 1)


def test_apply_success(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    body = b"good wheel"
    raw = _manifest_dict()
    raw["wheels"][0]["sha256"] = hashlib.sha256(body).hexdigest()
    raw["signature"] = _sign(raw)
    manifest = gu.parse_glow_manifest(json.dumps(raw))

    def fake_download(url: str, destination, timeout: int = 60, progress=None) -> None:
        Path(destination).write_bytes(body)

    monkeypatch.setattr(gu, "download_release_asset", fake_download)
    result = gu.apply_glow_update(manifest, tmp_path / "staging", runner=lambda args: 0)
    assert result.applied is True
    assert result.version == "8.1.0"
    assert "Restart QUILL" in result.message


def test_apply_rolls_back_on_install_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    body = b"good wheel"
    raw = _manifest_dict()
    raw["wheels"][0]["sha256"] = hashlib.sha256(body).hexdigest()
    raw["signature"] = _sign(raw)
    manifest = gu.parse_glow_manifest(json.dumps(raw))

    def fake_download(url: str, destination, timeout: int = 60, progress=None) -> None:
        Path(destination).write_bytes(body)

    monkeypatch.setattr(gu, "download_release_asset", fake_download)

    # Provide a rollback dir holding a vendored wheel to reinstall.
    rollback = tmp_path / "vendor"
    rollback.mkdir()
    (rollback / "quill_glow_core-8.0.0-py3-none-any.whl").write_bytes(b"old")

    calls: list[list[str]] = []

    def runner(args) -> int:
        calls.append(list(args))
        # Fail the first (update) install, succeed the rollback install.
        return 1 if len(calls) == 1 else 0

    result = gu.apply_glow_update(
        manifest, tmp_path / "staging", rollback_dir=rollback, runner=runner
    )
    assert result.applied is False
    assert result.rolled_back is True
    assert len(calls) == 2  # update attempt + rollback


def test_apply_download_failure_reports_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = gu.parse_glow_manifest(json.dumps(_manifest_dict()))  # sha won't match

    def fake_download(url: str, destination, timeout: int = 60, progress=None) -> None:
        Path(destination).write_bytes(b"mismatch")

    monkeypatch.setattr(gu, "download_release_asset", fake_download)
    result = gu.apply_glow_update(manifest, tmp_path / "staging", runner=lambda args: 0)
    assert result.applied is False
    assert "download failed" in result.message


@pytest.mark.parametrize(
    "name", ["..\\..\\x.whl", "../x.whl", "sub/x.whl", "C:x.whl", "x.exe", ".whl"]
)
def test_parse_rejects_a_wheel_name_that_is_not_a_plain_wheel_name(name: str) -> None:
    """The filename becomes a path under the staging folder (#2397)."""
    raw = _manifest_dict()
    raw["wheels"][0]["filename"] = name
    raw["signature"] = _sign(raw)
    with pytest.raises(ValueError, match="plain wheel name"):
        gu.parse_glow_manifest(json.dumps(raw))


# --- Trust root (#2390, #2397) ------------------------------------------------


def test_old_public_constant_hmac_signature_is_rejected() -> None:
    """The retired HMAC with the constant key in the source must verify as nothing."""
    import hashlib as _h
    import hmac as _hmac

    raw = _manifest_dict()
    canonical = json.dumps(
        {
            "component": raw["component"],
            "notes": raw["notes"],
            "published_at": raw["published_at"],
            "version": raw["version"],
            "wheels": raw["wheels"],
        },
        separators=(",", ":"),
        sort_keys=True,
    )
    raw["signature"] = _hmac.new(
        b"quill-glow-update-signature-v1", canonical.encode(), _h.sha256
    ).hexdigest()
    with pytest.raises(ValueError, match="signature verification failed"):
        gu.parse_glow_manifest(json.dumps(raw))


def test_manifest_signed_by_another_key_is_rejected() -> None:
    other = nacl_signing.SigningKey.generate()
    raw = _manifest_dict()
    raw["signature"] = _sign(raw, base64.b64encode(bytes(other)).decode("ascii"))
    with pytest.raises(ValueError, match="signature verification failed"):
        gu.parse_glow_manifest(json.dumps(raw))


def test_missing_pinned_key_fails_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gu, "_glow_public_key_b64", lambda: "")
    with pytest.raises(ValueError, match="signature verification failed"):
        gu.parse_glow_manifest(json.dumps(_manifest_dict()))


def test_env_variable_cannot_supply_a_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUILL_GLOW_UPDATE_MANIFEST_KEY", "anything")
    raw = _manifest_dict()
    raw["signature"] = "00" * 32
    with pytest.raises(ValueError, match="signature verification failed"):
        gu.parse_glow_manifest(json.dumps(raw))


def test_wheel_url_outside_quill_publishing_locations_is_rejected() -> None:
    raw = _manifest_dict()
    raw["wheels"][0]["url"] = "https://github.com/someone-else/repo/releases/download/v1/x.whl"
    raw["signature"] = _sign(raw)
    with pytest.raises(ValueError, match="publishing location"):
        gu.parse_glow_manifest(json.dumps(raw))


def test_pip_runner_has_a_timeout_and_reports_start_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import quill.stability.safe_subprocess as ss

    seen: dict = {}

    def fake_run(args, *, timeout_seconds, **kw):
        seen["timeout"] = timeout_seconds
        raise subprocess.TimeoutExpired(args, timeout_seconds)

    monkeypatch.setattr(ss, "run_subprocess_safely", fake_run)
    with pytest.raises(RuntimeError, match="in time"):
        gu._default_runner(["pip"])
    assert seen["timeout"] > 0

    def fake_missing(args, *, timeout_seconds, **kw):
        raise FileNotFoundError("nope")

    monkeypatch.setattr(ss, "run_subprocess_safely", fake_missing)
    with pytest.raises(RuntimeError, match="could not be started"):
        gu._default_runner(["pip"])


def test_cancel_during_glow_wheel_download_never_invokes_installer(tmp_path, monkeypatch):
    from threading import Event
    from unittest.mock import Mock

    cancelled = Event()
    manifest = gu.parse_glow_manifest(json.dumps(_manifest_dict()))

    def download(_url, _target, *, timeout, progress):
        progress(0, 100)
        cancelled.set()
        progress(30, 100)

    runner = Mock()
    monkeypatch.setattr(gu, "download_release_asset", download)
    result = gu.apply_glow_update(manifest, tmp_path, runner=runner, should_cancel=cancelled.is_set)
    assert result.cancelled and not result.applied and not result.rolled_back
    runner.assert_not_called()


def test_refused_install_boundary_never_invokes_glow_installer(tmp_path, monkeypatch):
    from unittest.mock import Mock

    manifest = gu.parse_glow_manifest(json.dumps(_manifest_dict()))
    monkeypatch.setattr(gu, "download_glow_wheels", lambda *_a, **_kw: [])
    runner = Mock()
    result = gu.apply_glow_update(manifest, tmp_path, runner=runner, begin_install=lambda: False)
    assert result.cancelled and not result.applied and not result.rolled_back
    runner.assert_not_called()
