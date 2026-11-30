"""The update payload gate: the *old* updater must accept what the *new* build ships.

An installed copy applies a portable update with the updater code it already
has -- the previous release's -- so every guard it carries (zip-slip check,
decompression-bomb limits, "must contain the exe") is applied to files the new
build invented after that code was written: new asset folders, new engine
packs, new languages. A guard that is too narrow turns a release into a
silent "could not update" for everyone already installed. These tests run the
current updater code over a fixture build laid out like the next release,
including asset folders no older build had, and over a release that has no
asset for the running platform.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from quill.core.self_update import SelfUpdateError, stage_portable_update
from quill.core.updates import GitHubRelease, _release_from_json, select_latest

#: A portable build's tree, including folders that did not exist in earlier
#: releases (``assets/earcons``, ``data/engine-packs``, ``locale/xx``). Content
#: is varied, not zero-filled: a real payload is not 1000:1 compressible.
_NEW_BUILD_FILES = {
    "QUILL/quill.exe": b"MZ" + bytes(range(256)) * 40,
    "QUILL/runtime/python314.dll": bytes((i * 7) % 251 for i in range(40_000)),
    "QUILL/assets/earcons/open.wav": bytes((i * 13) % 253 for i in range(20_000)),
    "QUILL/assets/fonts/ui.ttf": bytes((i * 31) % 247 for i in range(20_000)),
    "QUILL/data/engine-packs/whisper/model.bin": bytes((i * 17) % 241 for i in range(30_000)),
    "QUILL/locale/fr/LC_MESSAGES/quill.mo": b"\xde\x12\x04\x95" + bytes(range(200)),
    "QUILL/locale/és/readme.txt": b"unicode folder name",
    "QUILL/docs/deep/a/b/c/d/e/f/guide.html": b"<html>guide</html>",
}


def _zip(path: Path, files: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return path


def test_every_file_the_new_build_emits_is_staged(tmp_path: Path) -> None:
    update = _zip(tmp_path / "update.zip", _NEW_BUILD_FILES)
    staged = stage_portable_update(update, tmp_path / "staging", exe_name="quill.exe")
    for name, data in _NEW_BUILD_FILES.items():
        relative = name.split("/", 1)[1]
        assert (staged / relative).read_bytes() == data, f"{name} was not staged intact"


def test_a_zip_with_the_exe_at_the_root_stages_the_same_way(tmp_path: Path) -> None:
    flat = {name.split("/", 1)[1]: data for name, data in _NEW_BUILD_FILES.items()}
    update = _zip(tmp_path / "flat.zip", flat)
    staged = stage_portable_update(update, tmp_path / "staging", exe_name="quill.exe")
    assert staged == tmp_path / "staging"
    assert (staged / "assets" / "earcons" / "open.wav").is_file()


def test_the_gate_still_refuses_a_payload_without_the_exe(tmp_path: Path) -> None:
    files = {k: v for k, v in _NEW_BUILD_FILES.items() if not k.endswith("quill.exe")}
    update = _zip(tmp_path / "bad.zip", files)
    with pytest.raises(SelfUpdateError):
        stage_portable_update(update, tmp_path / "staging", exe_name="quill.exe")


def test_the_gate_still_refuses_a_path_that_escapes_the_staging_folder(tmp_path: Path) -> None:
    files = dict(_NEW_BUILD_FILES)
    files["../evil.dll"] = b"x"
    update = _zip(tmp_path / "evil.zip", files)
    with pytest.raises(SelfUpdateError):
        stage_portable_update(update, tmp_path / "staging", exe_name="quill.exe")
    assert not (tmp_path / "evil.dll").exists()


def _release(tag: str, asset_names: list[str], *, prerelease: bool = False) -> GitHubRelease:
    return _release_from_json({
        "tag_name": tag,
        "name": tag,
        "html_url": f"https://github.com/Community-Access/quill/releases/tag/{tag}",
        "prerelease": prerelease,
        "body": "",
        "assets": [
            {
                "name": name,
                "browser_download_url": f"https://github.com/x/y/releases/download/{tag}/{name}",
            }
            for name in asset_names
        ],
    })


def test_a_release_with_no_asset_for_this_platform_does_not_block_updates(monkeypatch) -> None:
    monkeypatch.setattr(
        "quill.core.updates._platform_asset_suffixes", lambda: (".exe", ".msi", ".zip")
    )
    older = _release("v1.0.0", ["Quill-Setup-1.0.0.exe"])
    # The newest release published only a macOS disk image: nothing to install here.
    newest = _release("v1.1.0", ["Quill-1.1.0.dmg"])
    assert newest.has_platform_asset is False
    assert older.has_platform_asset is True

    chosen = select_latest([older, newest])
    assert chosen is not None
    # The user is offered the newest release they can actually install...
    assert chosen.version == older.version
    # ...and when nothing at all is installable, there is simply no update.
    assert select_latest([newest]) is None


def test_cleanup_never_removes_the_updates_folder_for_a_flat_zip(tmp_path: Path) -> None:
    """A zip with the exe at its root stages into ``updates/staging`` itself; the
    helper must delete that folder, not its parent (#2326)."""
    from quill.core.self_update import build_apply_update_script

    updates = tmp_path / "updates"
    staging = updates / "staging"
    for source in (staging, staging / "QUILL"):
        script = build_apply_update_script(
            pid=1,
            mode="portable",
            install_dir=tmp_path / "app",
            exe_path=tmp_path / "app" / "quill.exe",
            log_path=tmp_path / "apply.log",
            source_dir=source,
        )
        removals = [line for line in script.splitlines() if line.startswith("rmdir /S /Q")]
        assert removals == [f'rmdir /S /Q "{staging}" >>"%LOG%" 2>&1']
        assert f'rmdir /S /Q "{updates}"' not in script
