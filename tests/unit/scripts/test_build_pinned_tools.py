"""Release build tool downloads are pinned and their archives extracted safely (#4704 Row 32).

No download runs: the network call is replaced and the archives are made here.
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pytest

import scripts.build_windows_distribution as bwd


def _zip(members: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in members.items():
            zf.writestr(name, data)
    return buf.getvalue()


def test_pandoc_is_always_the_pinned_release_with_its_hash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[tuple[str, str | None]] = []

    def _fake(url: str, target: Path, expected_sha256: str | None) -> None:
        seen.append((url, expected_sha256))
        target.write_bytes(_zip({"pandoc-3.10/pandoc.exe": b"exe"}))

    monkeypatch.setattr(bwd, "_download_with_verification", _fake)
    bwd._download_and_stage_pandoc(tmp_path)
    assert seen == [(bwd.PANDOC_PINNED_URL, bwd.PANDOC_PINNED_SHA256)]


def test_whisper_is_always_the_pinned_release_with_its_hash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[tuple[str, str | None]] = []

    def _fake(url: str, target: Path, expected_sha256: str | None) -> None:
        seen.append((url, expected_sha256))
        target.write_bytes(_zip({"Release/whisper-cli.exe": b"exe", "Release/whisper.dll": b"d"}))

    monkeypatch.setattr(bwd, "_download_with_verification", _fake)
    bwd._download_and_stage_whisper(tmp_path)
    assert seen == [(bwd.WHISPERCPP_PINNED_URL, bwd.WHISPERCPP_PINNED_SHA256)]
    assert len(bwd.WHISPERCPP_PINNED_SHA256) == 64


def test_no_latest_release_lookup_remains() -> None:
    assert not hasattr(bwd, "_fetch_latest_github_asset_url")


def test_an_archive_member_outside_the_folder_is_refused(tmp_path: Path) -> None:
    archive = zipfile.ZipFile(io.BytesIO(_zip({"../escaped.txt": b"x"})))
    with pytest.raises(RuntimeError, match="outside"):
        bwd._safe_extractall(archive, tmp_path / "out")
    assert not (tmp_path / "escaped.txt").exists()
