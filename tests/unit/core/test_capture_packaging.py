from pathlib import Path
from zipfile import ZipFile, ZipInfo

import pytest

from quill.core import capture_paths, paths
from standalone.capture.scripts import verify_payload


@pytest.fixture
def profile(monkeypatch, tmp_path):
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    exe = bundle / capture_paths.EXE_NAME
    exe.touch()
    monkeypatch.setattr(capture_paths.sys, "frozen", True, raising=False)
    monkeypatch.setattr(capture_paths.sys, "executable", str(exe))
    monkeypatch.setattr(capture_paths.tempfile, "tempdir", None)
    monkeypatch.setattr(paths, "_CONFINED_APP_DATA_DIR", None)
    monkeypatch.setattr(paths, "_RUNNING_APP_DATA_DIR", None)
    monkeypatch.setattr(paths, "_FAMILY_DATA_DIR", None)
    monkeypatch.setattr(capture_paths, "_packaged_data", None)
    for k in ("QUILL_PORTABLE", "QUILL_APP_ROOT", "TEMP", "TMP", "TMPDIR", "QUILL_FAMILY_DIR"):
        monkeypatch.setenv(k, "preexisting")
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    return tmp_path, bundle


def test_portable_stays_in_bundle_even_without_data_folder(profile):
    home, bundle = profile
    (bundle / capture_paths.PORTABLE_MARKER).write_bytes(b"QUILL Capture Portable\r\n")
    data = capture_paths.prepare_packaged_storage()
    assert data == bundle / "data"
    assert paths.app_data_dir() == paths.running_app_data_dir() == data
    assert paths.portable_bundle_root() == bundle
    assert Path(capture_paths.tempfile.gettempdir()) == data / "temp"
    for name in ("APPDATA", "LOCALAPPDATA"):
        assert capture_paths.os.environ[name] == str(data)
    assert not (home / "Roaming").exists()
    assert not (home / "Local").exists()


def test_installed_uses_own_roaming_profile(profile):
    home, bundle = profile
    data = capture_paths.prepare_packaged_storage()
    assert data == home / "Roaming" / "QUILL Capture"
    assert data.is_dir() and paths.app_data_dir() == data
    assert paths.portable_bundle_root() is None
    assert "QUILL_PORTABLE" not in capture_paths.os.environ
    assert not (bundle / "data").exists()


def test_installed_capture_backs_up_the_family_and_itself_apart(profile, monkeypatch):
    """Issue #5295: the family's files are not in Capture's own folder."""
    from quill.core.quillville.backup_extras import location_dir
    from quill.core.quillville.restore_at_launch import _folder

    home, _bundle = profile
    monkeypatch.delenv("QUILL_DATA_DIR", raising=False)
    data = capture_paths.prepare_packaged_storage()
    assert location_dir("capture") == data
    assert location_dir("shared") == home / "Roaming" / "Quill" == _folder(None)
    assert paths.app_data_dir() == data  # what Capture itself reads has not moved


def test_portable_capture_keeps_a_restore_inside_the_portable_copy(profile, monkeypatch):
    from quill.core.quillville.backup_extras import location_dir
    from quill.core.quillville.restore_at_launch import _folder

    _home, bundle = profile
    monkeypatch.delenv("QUILL_DATA_DIR", raising=False)
    (bundle / capture_paths.PORTABLE_MARKER).write_bytes(b"QUILL Capture Portable\r\n")
    data = capture_paths.prepare_packaged_storage()
    assert location_dir("capture") == data
    assert location_dir("shared") == data / "Quill" == _folder(None)


def test_another_app_finds_the_installed_captures_folder(profile, monkeypatch):
    from quill.core.quillville.backup_extras import location_dir

    home, _bundle = profile
    for name in ("QUILL_PORTABLE", "QUILL_APP_ROOT", "QUILL_DATA_DIR"):
        monkeypatch.delenv(name, raising=False)
    assert location_dir("capture") == home / "Roaming" / "QUILL Capture"
    assert not (home / "Roaming").exists()  # asking creates nothing


def test_source_launch_does_not_change_profile(profile, monkeypatch):
    home, bundle = profile
    monkeypatch.setattr(capture_paths.sys, "frozen", False)
    assert capture_paths.prepare_packaged_storage() is None
    assert not (bundle / "data").exists()
    assert not (home / "Roaming").exists()


def test_invalid_marker_or_unwritable_folder_never_falls_back(profile):
    home, bundle = profile
    marker = bundle / capture_paths.PORTABLE_MARKER
    marker.write_text("unexpected")
    with pytest.raises(OSError, match="invalid"):
        capture_paths.prepare_packaged_storage()
    marker.write_bytes(b"QUILL Capture Portable")
    (bundle / "data").touch()
    with pytest.raises(OSError):
        capture_paths.prepare_packaged_storage()
    assert not (home / "Roaming").exists()


def test_data_junction_never_becomes_usable_profile(profile):
    home, bundle = profile
    target = home / "host-profile"
    target.mkdir()
    (bundle / capture_paths.PORTABLE_MARKER).write_bytes(b"QUILL Capture Portable")
    try:
        (bundle / "data").symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("Creating a symlink is not permitted here.")
    with pytest.raises(OSError, match="regular folder"):
        capture_paths.prepare_packaged_storage()
    assert not list(target.iterdir())


def _payload():
    pe = b"MZ" + b"\0" * 58 + (64).to_bytes(4, "little") + b"PE\0\0\x64\x86"
    return {
        **{name: pe if name.endswith(".exe") else b"fixture" for name in verify_payload.REQUIRED},
        "_internal/prism/_prism_cffi.pyd": b"fixture",
        "_internal/windows_capture/windows_capture.cp313-win_amd64.pyd": b"fixture",
        "_internal/_sounddevice_data/libportaudio64bit.dll": b"fixture",
    }


def test_verify_installed_staging_rejects_portable_marker(tmp_path):
    for name, body in _payload().items():
        entry = tmp_path / name
        entry.parent.mkdir(parents=True, exist_ok=True)
        entry.write_bytes(body)
    verify_payload.verify(tmp_path)
    (tmp_path / "capture-portable.flag").touch()
    with pytest.raises(ValueError, match="portable files"):
        verify_payload.verify(tmp_path)


@pytest.mark.parametrize(
    "fault", [None, "../private", "QuillCapture\\wrong", "QuillCapture/data/preset.json"]
)
def test_verify_zip_layout_and_no_user_profile(tmp_path, fault):
    path = tmp_path / "portable.zip"
    with ZipFile(path, "w") as archive:
        for name, body in _payload().items():
            archive.writestr("QuillCapture/" + name, body)
        archive.writestr("QuillCapture/data/README.txt", "hi")
        archive.writestr("QuillCapture/capture-portable.flag", "QUILL Capture Portable")
        if fault:
            # Bypass ZipInfo.__init__ path normalization on Windows so the
            # ZIP actually contains the malformed name we are trying to reject.
            entry = ZipInfo("malformed")
            entry.filename = fault
            archive.writestr(entry, "invalid")
    if fault:
        with pytest.raises(ValueError):
            verify_payload.verify(path)
    else:
        verify_payload.verify(path)
