"""Tests for the optional assets-v1 speech-model mirrors (HF-removal prep)."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pytest

from quill.core import release_assets
from quill.core.release_assets import ReleaseAssetError
from quill.core.speech import catalog, model_mirrors
from quill.core.speech.model_mirrors import MirrorAsset
from quill.core.speech.providers import fasterwhisper as fw
from quill.core.speech.providers import whispercpp

# --------------------------------------------------------------------------- #
# Manifest resolution
# --------------------------------------------------------------------------- #


def test_whispercpp_everyday_models_are_mirrored() -> None:
    # The everyday whisper.cpp models are hosted on assets-v1 now.
    for model_id in ("tiny", "base", "small", "small.en-tdrz", "medium"):
        assert model_mirrors.mirror_for("whispercpp", model_id) is not None
    # large-v3 (~3.1 GB) exceeds GitHub's 2 GiB/file limit, so it is not mirrored.
    assert model_mirrors.mirror_for("whispercpp", "large-v3") is None


def test_faster_whisper_models_that_fit_are_mirrored() -> None:
    for model_id in ("tiny", "base", "small", "medium", "distil-large-v3"):
        asset = model_mirrors.mirror_for("fasterwhisper", model_id)
        assert asset is not None
        assert asset.archive_member == "model.bin"  # zip integrity guard
    # large-v3 (~3 GB fp16) exceeds the 2 GiB release-asset limit -> not mirrored.
    assert model_mirrors.mirror_for("fasterwhisper", "large-v3") is None


def test_mirrored_whisper_sha_matches_the_catalog_pin() -> None:
    # The mirror is a re-publish of the same GGML file, so its pin must equal the
    # catalog's -- a guard against the two drifting apart.
    for model_id in ("tiny", "base", "small", "small.en-tdrz", "medium"):
        info = catalog.model_by_id(model_id)
        mirror = model_mirrors.mirror_for("whispercpp", model_id)
        assert info is not None and mirror is not None
        assert mirror.sha256.lower() == (info.sha256 or "").lower()


def test_mirror_for_ignores_placeholder_sha(monkeypatch) -> None:
    monkeypatch.setitem(
        model_mirrors._MIRRORS, "whispercpp:x", MirrorAsset("ggml-x.bin", "PENDING")
    )
    assert model_mirrors.mirror_for("whispercpp", "x") is None


def test_mirror_for_returns_a_validly_pinned_entry(monkeypatch) -> None:
    asset = MirrorAsset("ggml-x.bin", "a" * 64)
    monkeypatch.setitem(model_mirrors._MIRRORS, "whispercpp:x", asset)
    assert model_mirrors.mirror_for("whispercpp", "x") is asset


def test_mirror_url_points_at_assets_v1() -> None:
    url = model_mirrors.mirror_url(MirrorAsset("ggml-tiny.bin", "a" * 64))
    assert url == (
        "https://github.com/Community-Access/quill/releases/download/assets-v1/ggml-tiny.bin"
    )


# --------------------------------------------------------------------------- #
# Fetch helpers
# --------------------------------------------------------------------------- #


def test_fetch_mirror_file_hands_url_and_sha_to_the_shared_core(monkeypatch, tmp_path) -> None:
    asset = MirrorAsset("ggml-x.bin", "b" * 64)
    seen: dict[str, object] = {}

    def _dv(url, dest, **kwargs):
        seen["url"] = url
        seen["sha256"] = kwargs.get("sha256")
        Path(dest).write_bytes(b"model-bytes")
        return Path(dest)

    monkeypatch.setattr(release_assets, "download_verified", _dv)
    out = model_mirrors.fetch_mirror_file(asset, tmp_path / "m.bin")
    assert out.read_bytes() == b"model-bytes"
    assert seen["url"].endswith("/assets-v1/ggml-x.bin")
    assert seen["sha256"] == "b" * 64


def _zip_bytes(members: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in members.items():
            zf.writestr(name, data)
    return buf.getvalue()


def test_fetch_mirror_archive_verifies_then_unpacks(monkeypatch, tmp_path) -> None:
    payload = _zip_bytes({
        "faster-whisper-small/model.bin": b"weights",
        "faster-whisper-small/config.json": b"{}",
    })
    asset = MirrorAsset("fw-small.zip", "c" * 64, archive_member="model.bin")

    def _dv(_url, dest, **_kwargs):
        Path(dest).write_bytes(payload)
        return Path(dest)

    monkeypatch.setattr(release_assets, "download_verified", _dv)
    target = tmp_path / "out"
    model_mirrors.fetch_mirror_archive(asset, target)
    assert (target / "model.bin").read_bytes() == b"weights"
    assert (target / "config.json").exists()


def test_fetch_mirror_archive_rejects_a_zip_missing_the_member(monkeypatch, tmp_path) -> None:
    payload = _zip_bytes({"x/other.txt": b"nope"})
    asset = MirrorAsset("fw.zip", "d" * 64, archive_member="model.bin")

    def _dv(_url, dest, **_kwargs):
        Path(dest).write_bytes(payload)
        return Path(dest)

    monkeypatch.setattr(release_assets, "download_verified", _dv)
    with pytest.raises(ReleaseAssetError):
        model_mirrors.fetch_mirror_archive(asset, tmp_path / "out")


def _serve(monkeypatch, payload: bytes) -> None:
    def _dv(_url, dest, **_kwargs):
        Path(dest).write_bytes(payload)
        return Path(dest)

    monkeypatch.setattr(release_assets, "download_verified", _dv)


def test_a_failed_promotion_leaves_the_installed_model_as_it_was(monkeypatch, tmp_path) -> None:
    # #4694 row 40: copytree straight into the live folder left a half-new,
    # half-old model, and an OSError escaped the caller's fallback.
    target = tmp_path / "voices"
    target.mkdir()
    (target / "model.bin").write_bytes(b"old weights")
    (target / "config.json").write_bytes(b"old config")
    (target / "other-voice.onnx").write_bytes(b"someone else")
    _serve(monkeypatch, _zip_bytes({"m/model.bin": b"new weights", "m/config.json": b"new"}))
    real_replace = model_mirrors.os.replace

    def fail_on_marker(src, dst):
        staged = "new" in Path(src).parts  # moving the download in, not a rollback
        if staged and Path(dst).name == "model.bin" and Path(dst).parent == target:
            raise OSError("disk full")
        return real_replace(src, dst)

    monkeypatch.setattr(model_mirrors.os, "replace", fail_on_marker)
    asset = MirrorAsset("fw.zip", "e" * 64, archive_member="model.bin")
    with pytest.raises(ReleaseAssetError):
        model_mirrors.fetch_mirror_archive(asset, target)
    assert (target / "model.bin").read_bytes() == b"old weights"
    assert (target / "config.json").read_bytes() == b"old config"
    assert (target / "other-voice.onnx").read_bytes() == b"someone else"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["voices"]  # no staging left


def test_a_fresh_install_that_fails_leaves_no_marker(monkeypatch, tmp_path) -> None:
    target = tmp_path / "out"
    _serve(monkeypatch, _zip_bytes({"m/model.bin": b"w", "m/config.json": b"{}"}))
    real_replace = model_mirrors.os.replace

    def fail_on_marker(src, dst):
        if Path(dst).name == "model.bin":
            raise OSError("disk full")
        return real_replace(src, dst)

    monkeypatch.setattr(model_mirrors.os, "replace", fail_on_marker)
    asset = MirrorAsset("fw.zip", "e" * 64, archive_member="model.bin")
    with pytest.raises(ReleaseAssetError):
        model_mirrors.fetch_mirror_archive(asset, target)
    assert not (target / "model.bin").exists() and not (target / "config.json").exists()


def test_a_damaged_zip_is_a_release_asset_error(monkeypatch, tmp_path) -> None:
    _serve(monkeypatch, b"not a zip at all")
    asset = MirrorAsset("fw.zip", "e" * 64, archive_member="model.bin")
    with pytest.raises(ReleaseAssetError):
        model_mirrors.fetch_mirror_archive(asset, tmp_path / "out")


def test_promotion_keeps_other_files_and_replaces_its_own(monkeypatch, tmp_path) -> None:
    target = tmp_path / "voices"
    target.mkdir()
    (target / "a.onnx").write_bytes(b"keep")
    (target / "b.onnx").write_bytes(b"old")
    _serve(monkeypatch, _zip_bytes({"v/b.onnx": b"new", "v/b.onnx.json": b"{}"}))
    asset = MirrorAsset("v.zip", "e" * 64, archive_member="b.onnx")
    model_mirrors.fetch_mirror_archive(asset, target)
    assert (target / "a.onnx").read_bytes() == b"keep"
    assert (target / "b.onnx").read_bytes() == b"new"
    assert (target / "b.onnx.json").exists()


# --------------------------------------------------------------------------- #
# Provider preference: mirror first, Hugging Face as the fallback
# --------------------------------------------------------------------------- #


def test_whispercpp_downloads_from_the_mirror(monkeypatch, tmp_path) -> None:
    info = catalog.model_by_id("small")
    assert info is not None
    monkeypatch.setattr(
        model_mirrors, "mirror_for", lambda _p, _m: MirrorAsset("ggml-small.bin", info.sha256)
    )
    used = {"mirror": False}

    def _fetch(_asset, dest, **_kwargs):
        used["mirror"] = True
        Path(dest).write_bytes(b"ggml")
        return Path(dest)

    monkeypatch.setattr(model_mirrors, "fetch_mirror_file", _fetch)
    target = tmp_path / "ggml-small.bin"
    whispercpp._download_to_file(info, target, None)
    assert used["mirror"] is True
    assert target.read_bytes() == b"ggml"


def test_whispercpp_no_hugging_face_fallback_on_mirror_failure(monkeypatch, tmp_path) -> None:
    # HF is gone: a mirror failure surfaces a coded error, it does not reach HF.
    info = catalog.model_by_id("small")
    assert info is not None
    monkeypatch.setattr(
        model_mirrors, "mirror_for", lambda _p, _m: MirrorAsset("ggml-small.bin", info.sha256)
    )

    def _boom(_asset, _dest, **_kwargs):
        raise ReleaseAssetError("mirror not reachable")

    monkeypatch.setattr(model_mirrors, "fetch_mirror_file", _boom)
    with pytest.raises(whispercpp.WhisperModelDownloadNetworkError):
        whispercpp._download_to_file(info, tmp_path / "ggml-small.bin", None)


def test_fasterwhisper_downloads_from_the_mirror(monkeypatch, tmp_path) -> None:
    info = catalog.fw_model_by_id("small")
    assert info is not None
    monkeypatch.setattr(
        model_mirrors,
        "mirror_for",
        lambda _p, _m: MirrorAsset("fw-small.zip", "e" * 64, archive_member="model.bin"),
    )
    used = {"mirror": False}

    def _fetch(_asset, target, **_kwargs):
        used["mirror"] = True
        return target

    monkeypatch.setattr(model_mirrors, "fetch_mirror_archive", _fetch)
    fw._download_repo(tmp_path / "out", info, None)
    assert used["mirror"] is True


def test_fasterwhisper_unmirrored_model_gives_manual_message(monkeypatch, tmp_path) -> None:
    from quill.core.speech.provider import SpeechError

    info = catalog.fw_model_by_id("large-v3")
    assert info is not None
    monkeypatch.setattr(model_mirrors, "mirror_for", lambda _p, _m: None)
    with pytest.raises(SpeechError, match="too large"):
        fw._download_repo(tmp_path / "out", info, None)


def test_a_failed_fasterwhisper_redownload_keeps_the_installed_model(monkeypatch, tmp_path) -> None:
    """#3351: a failed repair while offline used to rmtree the working install."""
    from quill.core.speech.provider import SpeechError

    info = catalog.fw_model_by_id("small")
    assert info is not None
    monkeypatch.setattr(
        model_mirrors, "mirror_for", lambda _p, _m: MirrorAsset("fw-small.zip", "e" * 64)
    )
    target = tmp_path / "models" / info.id
    monkeypatch.setattr(fw, "_model_dir", lambda _id: target)
    monkeypatch.setattr(fw.models, "record_installed_model", lambda _m: None)
    target.mkdir(parents=True)
    (target / "model.bin").write_bytes(b"working")

    def _offline(_asset, _target, **_kwargs):
        Path(_target).mkdir(parents=True, exist_ok=True)
        (Path(_target) / "half.bin").write_bytes(b"x")
        raise ReleaseAssetError("offline")

    monkeypatch.setattr(model_mirrors, "fetch_mirror_archive", _offline)
    with pytest.raises(SpeechError):
        fw.FasterWhisperProvider().download_model(info.id)
    assert (target / "model.bin").read_bytes() == b"working"
    assert sorted(p.name for p in target.parent.iterdir()) == [target.name]


def test_a_successful_fasterwhisper_redownload_swaps_the_folder(monkeypatch, tmp_path) -> None:
    info = catalog.fw_model_by_id("small")
    assert info is not None
    monkeypatch.setattr(
        model_mirrors, "mirror_for", lambda _p, _m: MirrorAsset("fw-small.zip", "e" * 64)
    )
    target = tmp_path / "models" / info.id
    monkeypatch.setattr(fw, "_model_dir", lambda _id: target)
    monkeypatch.setattr(fw.models, "record_installed_model", lambda _m: None)
    target.mkdir(parents=True)
    (target / "stale.bin").write_bytes(b"old")

    def _fresh(_asset, _target, **_kwargs):
        Path(_target).mkdir(parents=True, exist_ok=True)
        (Path(_target) / "model.bin").write_bytes(b"new")
        return _target

    monkeypatch.setattr(model_mirrors, "fetch_mirror_archive", _fresh)
    fw.FasterWhisperProvider().download_model(info.id)
    assert [p.name for p in target.iterdir()] == ["model.bin"]
    assert sorted(p.name for p in target.parent.iterdir()) == [target.name]
