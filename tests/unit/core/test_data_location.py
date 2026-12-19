from __future__ import annotations

import contextlib
import os
from pathlib import Path

import pytest

from quill.core import data_location, data_location_copy, storage_mode
from quill.core.paths import app_data_dir


@pytest.fixture
def current_data_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """The data dir app_data_dir() resolves to by default (mode unset).

    Deliberately does NOT use QUILL_DATA_DIR: that dev override short-
    circuits app_data_dir() before it ever consults storage_mode, which
    would make it impossible to observe a storage-mode-driven move.
    """
    monkeypatch.delenv("QUILL_DATA_DIR", raising=False)
    monkeypatch.delenv("QUILL_APP_ROOT", raising=False)
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    current = tmp_path / "appdata" / "Quill"
    current.mkdir(parents=True)
    return current


def test_request_change_to_current_location_saves_immediately_with_no_marker(
    current_data_dir: Path,
) -> None:
    target = data_location.request_data_location_change("appdata")
    assert target == current_data_dir.resolve()
    assert storage_mode.load_storage_mode() == "appdata"
    assert not (current_data_dir / "pending-data-location.json").exists()


def test_request_change_to_new_location_queues_a_marker_without_moving_anything(
    current_data_dir: Path, tmp_path: Path
) -> None:
    (current_data_dir / "settings.json").write_text("{}", encoding="utf-8")
    new_location = tmp_path / "new-data-home"

    target = data_location.request_data_location_change("custom", new_location)

    assert target == new_location.resolve()
    # Nothing moved yet -- only applied on next launch.
    assert (current_data_dir / "settings.json").exists()
    assert not new_location.exists() or not any(new_location.iterdir())
    marker = current_data_dir / "pending-data-location.json"
    assert marker.exists()


def test_pending_data_location_target_is_none_with_no_marker(
    current_data_dir: Path,
) -> None:
    assert data_location.pending_data_location_target() is None


def test_pending_data_location_target_is_none_when_change_matches_current(
    current_data_dir: Path,
) -> None:
    data_location.request_data_location_change("appdata")
    assert data_location.pending_data_location_target() is None


def test_pending_data_location_target_reports_the_queued_move(
    current_data_dir: Path, tmp_path: Path
) -> None:
    new_location = tmp_path / "new-data-home"
    data_location.request_data_location_change("custom", new_location)
    assert data_location.pending_data_location_target() == new_location.resolve()


def test_apply_pending_migration_moves_files_and_updates_storage_mode(
    current_data_dir: Path, tmp_path: Path
) -> None:
    (current_data_dir / "settings.json").write_text('{"theme": "dark"}', encoding="utf-8")
    (current_data_dir / "logs").mkdir()
    (current_data_dir / "logs" / "quill.log").write_text("hello", encoding="utf-8")
    new_location = tmp_path / "new-data-home"

    data_location.request_data_location_change("custom", new_location)
    data_location.apply_pending_data_location_migration()

    assert (new_location / "settings.json").read_text(encoding="utf-8") == '{"theme": "dark"}'
    assert (new_location / "logs" / "quill.log").read_text(encoding="utf-8") == "hello"
    assert storage_mode.load_storage_mode() == "custom"
    assert storage_mode.custom_path() == new_location.resolve()
    assert app_data_dir() == new_location.resolve()


def test_apply_pending_migration_writes_a_success_notice_at_the_new_location(
    current_data_dir: Path, tmp_path: Path
) -> None:
    new_location = tmp_path / "new-data-home"
    data_location.request_data_location_change("custom", new_location)
    data_location.apply_pending_data_location_migration()

    import json

    notice_path = new_location / "data-location-migration-notice.json"
    assert notice_path.exists()
    notice = json.loads(notice_path.read_text(encoding="utf-8"))
    assert str(new_location) in notice["message"]


def test_pop_pending_migration_notice_reads_and_clears_once(
    current_data_dir: Path, tmp_path: Path
) -> None:
    new_location = tmp_path / "new-data-home"
    data_location.request_data_location_change("custom", new_location)
    data_location.apply_pending_data_location_migration()

    # app_data_dir() now resolves to new_location, since storage-mode.json
    # was written there by apply_pending_data_location_migration().
    assert app_data_dir() == new_location.resolve()

    message = data_location.pop_pending_migration_notice()
    assert message is not None
    assert "now stored at" in message
    assert data_location.pop_pending_migration_notice() is None


def test_apply_pending_migration_is_a_no_op_when_no_marker_exists(
    current_data_dir: Path,
) -> None:
    data_location.apply_pending_data_location_migration()
    assert data_location.pop_pending_migration_notice() is None


def test_apply_pending_migration_failure_leaves_old_location_intact(
    current_data_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (current_data_dir / "settings.json").write_text('{"theme": "dark"}', encoding="utf-8")
    new_location = tmp_path / "new-data-home"
    data_location.request_data_location_change("custom", new_location)

    def _boom(*_args: object, **_kwargs: object) -> None:
        raise OSError("simulated transient lock")

    monkeypatch.setattr(data_location_copy.shutil, "copy2", _boom)
    data_location.apply_pending_data_location_migration()

    # Old location is untouched; storage mode was never switched.
    assert (current_data_dir / "settings.json").exists()
    assert storage_mode.load_storage_mode() is None
    notice_path = current_data_dir / "data-location-migration-notice.json"
    assert notice_path.exists()
    assert "Could not move" in notice_path.read_text(encoding="utf-8")


def test_resolve_target_rejects_unknown_mode(current_data_dir: Path) -> None:
    with pytest.raises(ValueError, match="Unknown storage mode"):
        data_location.resolve_target("bogus")


def test_resolve_target_requires_custom_path_for_custom_mode(current_data_dir: Path) -> None:
    with pytest.raises(ValueError, match="requires a path"):
        data_location.resolve_target("custom")


def test_resolve_target_rejects_portable_without_a_bundle(
    current_data_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_exe_dir = tmp_path / "fake-python" / "bin"
    fake_exe_dir.mkdir(parents=True)
    monkeypatch.setattr(storage_mode.sys, "executable", str(fake_exe_dir / "python.exe"))
    with pytest.raises(ValueError, match="Portable mode is not available"):
        data_location.resolve_target("portable")


@pytest.fixture
def legacy_setup(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> tuple[Path, Path]:
    """A populated prior-install dir plus a fresh, empty current data dir.

    Models the upgrade case the import feature exists for: the active
    (current) data dir is fresh, while a real QUILL install's data is
    stranded at a different location -- here the %APPDATA%/Quill default,
    while the current dir is a separate custom location.
    """
    monkeypatch.delenv("QUILL_DATA_DIR", raising=False)
    monkeypatch.delenv("QUILL_APP_ROOT", raising=False)
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    legacy = tmp_path / "appdata" / "Quill"
    legacy.mkdir(parents=True)
    (legacy / "settings.json").write_text('{"theme": "dark"}', encoding="utf-8")
    (legacy / "keymap.json").write_text('{"edit.find": "Ctrl+Shift+Grave, Z"}', encoding="utf-8")
    current = tmp_path / "custom-home"
    current.mkdir()
    storage_mode.save_storage_mode("custom", path=current)
    assert app_data_dir().resolve() == current.resolve()
    return legacy, current


def test_detect_finds_populated_legacy_dir(legacy_setup: tuple[Path, Path]) -> None:
    legacy, _current = legacy_setup
    assert data_location.detect_importable_legacy_dir() == legacy.resolve()


def test_detect_returns_none_when_current_already_has_a_keymap(
    legacy_setup: tuple[Path, Path],
) -> None:
    _legacy, current = legacy_setup
    (current / "keymap.json").write_text("{}", encoding="utf-8")
    assert data_location.detect_importable_legacy_dir() is None


def test_detect_returns_none_when_no_legacy_dir_is_populated(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv("QUILL_DATA_DIR", raising=False)
    monkeypatch.delenv("QUILL_APP_ROOT", raising=False)
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    (tmp_path / "appdata" / "Quill").mkdir(parents=True)
    assert data_location.detect_importable_legacy_dir() is None


def test_apply_legacy_import_moves_content_and_leaves_storage_mode_behind(
    legacy_setup: tuple[Path, Path],
) -> None:
    legacy, current = legacy_setup

    data_location.request_legacy_data_import(legacy)
    data_location.apply_pending_legacy_import()

    # User content imported into the current (active) dir.
    assert (current / "settings.json").read_text(encoding="utf-8") == '{"theme": "dark"}'
    assert (current / "keymap.json").exists()
    # storage-mode.json is never carried across -- moving it would re-point the
    # active data dir back at the now-emptied source.
    assert not (current / "storage-mode.json").exists()
    assert (legacy / "storage-mode.json").exists()
    # One-time success notice is queued for the UI to surface.
    notice = data_location.pop_pending_migration_notice()
    assert notice is not None and "Imported" in notice
    # The pending marker is consumed.
    assert not (current / "pending-legacy-import.json").exists()


def test_apply_legacy_import_is_a_noop_without_a_marker(
    legacy_setup: tuple[Path, Path],
) -> None:
    _legacy, current = legacy_setup
    data_location.apply_pending_legacy_import()
    assert not (current / "settings.json").exists()


def test_decline_legacy_import_round_trips(legacy_setup: tuple[Path, Path]) -> None:
    legacy, _current = legacy_setup
    assert data_location.legacy_data_import_declined(legacy) is False
    data_location.decline_legacy_data_import(legacy)
    assert data_location.legacy_data_import_declined(legacy) is True


@pytest.mark.parametrize("failure", ["second-entry", "mode"])
def test_next_launch_keeps_the_profile_and_retries_after_a_lock(
    current_data_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    target = tmp_path / "Moved Profile"
    files = {"settings.json": b'{"theme":"dark"}', "keymap.json": b'{"cast":"F8"}'}
    for name, data in files.items():
        (current_data_dir / name).write_bytes(data)
    data_location.request_data_location_change("custom", target)
    real_copy = data_location_copy.shutil.copy2
    copied = 0

    def busy(source, dest):
        nonlocal copied
        if Path(source).parent == current_data_dir:
            copied += 1
            if failure == "second-entry" and copied >= 2:
                raise OSError("profile busy")
        return real_copy(source, dest)

    def unavailable(*args, **kwargs):
        raise OSError("mode busy")

    with monkeypatch.context() as patch:
        patch.setattr(data_location_copy.shutil, "copy2", busy)
        if failure == "mode":
            patch.setattr(storage_mode, "save_storage_mode", unavailable)
        data_location.apply_pending_at_launch()

    assert app_data_dir() == current_data_dir
    assert data_location.pending_data_location_target() == target
    assert "Could not move" in (data_location.pop_pending_migration_notice() or "")
    for name, data in files.items():
        assert (current_data_dir / name).read_bytes() == data
        assert not (target / name).exists()

    data_location.apply_pending_at_launch()
    assert app_data_dir() == target
    for name, data in files.items():
        assert (target / name).read_bytes() == data
    assert not (current_data_dir / "pending-data-location.json").exists()
    assert data_location.pending_data_location_target() is None


@pytest.mark.parametrize("nested", [False, True])
def test_launch_refuses_an_overlapping_or_conflicting_destination(
    current_data_dir: Path, tmp_path: Path, nested: bool
) -> None:
    target = current_data_dir / "subfolder" if nested else tmp_path / "existing"
    (current_data_dir / "settings.json").write_bytes(b"original")
    (current_data_dir / "keymap.json").write_bytes(b"keys")
    if not nested:
        target.mkdir()
        (target / "keymap.json").write_bytes(b"other")
    data_location.request_data_location_change("custom", target)
    data_location.apply_pending_at_launch()
    assert app_data_dir() == current_data_dir
    assert (current_data_dir / "settings.json").read_bytes() == b"original"
    assert (current_data_dir / "keymap.json").read_bytes() == b"keys"
    assert "Could not move" in (data_location.pop_pending_migration_notice() or "")
    if nested:
        assert not target.exists()
    else:
        assert (target / "keymap.json").read_bytes() == b"other"
        assert not (target / "settings.json").exists()


def test_a_failed_switch_never_touches_the_original_profile(
    current_data_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "destination"
    original = current_data_dir / "settings.json"
    original.write_bytes(b"before")
    (current_data_dir / "keymap.json").write_bytes(b"keys")
    data_location.request_data_location_change("custom", target)

    def concurrent_write(*args, **kwargs):
        original.write_bytes(b"concurrent")
        raise OSError("mode locked")

    monkeypatch.setattr(storage_mode, "save_storage_mode", concurrent_write)
    data_location.apply_pending_at_launch()

    # The originals are only ever deleted after the switch, which failed.
    assert original.read_bytes() == b"concurrent"
    assert (current_data_dir / "keymap.json").read_bytes() == b"keys"
    # The unused copy is cleared away, manifest included.
    assert not (target / "settings.json").exists()
    assert not (target / "keymap.json").exists()
    assert not (target / data_location_copy.MOVE_MANIFEST_NAME).exists()
    assert "Could not move" in (data_location.pop_pending_migration_notice() or "")
    assert data_location.pending_data_location_target() == target


def test_a_move_to_another_drive_resumes_after_a_partial_copy(
    current_data_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A cross-drive move that died half way through a folder must not
    dead-end on "already exists" at the next launch, and must not have
    deleted anything from the old folder before the switch."""
    import errno
    import os
    import shutil

    target = tmp_path / "Other Drive" / "Quill"
    (current_data_dir / "settings.json").write_bytes(b"settings")
    logs = current_data_dir / "logs"
    logs.mkdir()
    (logs / "a.log").write_bytes(b"first")
    (logs / "b.log").write_bytes(b"second")
    data_location.request_data_location_change("custom", target)

    def other_drive(*args, **kwargs):
        raise OSError(errno.EXDEV, "not the same device")

    real_copyfile = shutil.copyfile
    failing = {"b.log"}
    stranded: list[Path] = []

    def copyfile(source, dest, *args, **kwargs):
        if Path(source).name in failing:
            # The drive vanished mid-folder, and the half-copied folder cannot
            # be cleared either (a scanner holds it): it stays at the target.
            stranded.append(Path(dest).parent)
            raise OSError(errno.EIO, "drive went away")
        return real_copyfile(source, dest, *args, **kwargs)

    monkeypatch.setattr(os, "rename", other_drive)  # shutil.move falls back to copying
    winapi = getattr(shutil, "_winapi", None)
    if winapi is not None:  # copy2's native fast path would skip copyfile
        monkeypatch.delattr(winapi, "CopyFile2", raising=False)
    monkeypatch.setattr(shutil, "copyfile", copyfile)
    real_rmtree = shutil.rmtree

    def rmtree(path, *args, **kwargs):
        if failing and Path(path) in stranded:
            raise PermissionError(errno.EACCES, "in use")
        return real_rmtree(path, *args, **kwargs)

    monkeypatch.setattr(shutil, "rmtree", rmtree)
    data_location.apply_pending_at_launch()

    assert app_data_dir() == current_data_dir
    assert "Could not move" in (data_location.pop_pending_migration_notice() or "")
    assert (current_data_dir / "settings.json").read_bytes() == b"settings"
    assert (logs / "a.log").read_bytes() == b"first"
    assert (logs / "b.log").read_bytes() == b"second"
    assert (target / "logs" / "a.log").exists()  # the partial copy really is there

    failing.clear()  # the drive is back
    data_location.apply_pending_at_launch()

    notice = data_location.pop_pending_migration_notice() or ""
    assert "now stored at" in notice, notice
    assert app_data_dir() == target.resolve()
    assert (target / "settings.json").read_bytes() == b"settings"
    assert (target / "logs" / "a.log").read_bytes() == b"first"
    assert (target / "logs" / "b.log").read_bytes() == b"second"
    assert not (target / data_location_copy.MOVE_MANIFEST_NAME).exists()
    # Only after the switch are the old copies removed.
    assert not (current_data_dir / "settings.json").exists()
    assert not logs.exists()
    assert data_location.pending_data_location_target() is None


# --- a second app launched while a move is running ------------------------------


def test_the_wait_for_another_apps_move_is_bounded() -> None:
    assert 0 < data_location.MOVE_WAIT_SECONDS <= 5


def test_a_second_app_says_a_move_is_running_and_does_not_start_in_the_old_folder(
    current_data_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.file_lock import guarded_write

    (current_data_dir / "settings.json").write_bytes(b"settings")
    target = tmp_path / "moving-to"
    data_location.request_data_location_change("custom", target)
    marker = current_data_dir / "pending-data-location.json"
    told: list[str] = []
    monkeypatch.setattr(data_location, "MOVE_WAIT_SECONDS", 0.3, raising=False)
    monkeypatch.setattr(data_location, "_tell_user_move_in_progress", told.append, raising=False)

    # Another app holds the move lock for the whole of its move.
    with guarded_write(marker, require_lock=True):
        with pytest.raises(SystemExit) as stopped:
            data_location.apply_pending_at_launch()

    assert stopped.value.code == 0  # the user was told; not a crash to report
    assert told == ["QUILL is moving your data, try again in a moment."]
    # The waiting app touched nothing: the move is still the other app's.
    assert (current_data_dir / "settings.json").read_bytes() == b"settings"
    assert not (target / "settings.json").exists()
    assert data_location.pending_data_location_target() == target.resolve()


def test_a_second_app_carries_on_when_the_move_finishes_within_the_wait(
    current_data_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import threading

    from quill.core.file_lock import guarded_write

    (current_data_dir / "settings.json").write_bytes(b"settings")
    target = tmp_path / "moving-to"
    data_location.request_data_location_change("custom", target)
    marker = current_data_dir / "pending-data-location.json"
    told: list[str] = []
    monkeypatch.setattr(data_location, "_tell_user_move_in_progress", told.append)
    holding, release = threading.Event(), threading.Event()

    def other_app() -> None:
        with guarded_write(marker, require_lock=True):
            holding.set()
            release.wait(5)

    thread = threading.Thread(target=other_app)
    thread.start()
    try:
        assert holding.wait(5)
        threading.Timer(0.3, release.set).start()
        data_location.apply_pending_at_launch()  # waits, then applies the move
    finally:
        release.set()
        thread.join(5)

    assert told == []
    assert app_data_dir() == target.resolve()
    assert (target / "settings.json").read_bytes() == b"settings"


# -- review #3150: never move underneath another running family app ---------


@contextlib.contextmanager
def _other_app_lock(data_dir: Path):
    """Another process's single-instance lock, held exactly as ipc holds one."""
    import msvcrt

    lock = data_dir / "ipc" / "instance-radio.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text('{"pid": 1}', encoding="utf-8")
    with lock.open("r+", encoding="utf-8") as handle:
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        try:
            yield lock
        finally:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


windows_only = pytest.mark.skipif(
    os.name != "nt", reason="the lock can only be observed without taking it on Windows"
)


@windows_only
def test_a_launch_beside_a_running_app_defers_the_move_and_says_so(
    current_data_dir: Path, tmp_path: Path
) -> None:
    (current_data_dir / "settings.json").write_bytes(b"settings")
    target = tmp_path / "moving-to"
    data_location.request_data_location_change("custom", target)

    with _other_app_lock(current_data_dir):
        data_location.apply_pending_at_launch()

    # The live data root is untouched and the move is still queued.
    assert (current_data_dir / "settings.json").read_bytes() == b"settings"
    assert not (target / "settings.json").exists()
    assert app_data_dir().resolve() == current_data_dir.resolve()
    assert data_location.pending_data_location_target() == target.resolve()
    assert data_location.pop_pending_migration_notice() == data_location.MOVE_DEFERRED_MESSAGE

    # The other app exits (its OS lock goes with it): the next launch moves.
    data_location.apply_pending_at_launch()
    assert (target / "settings.json").read_bytes() == b"settings"


@windows_only
def test_a_queued_import_also_waits_for_the_running_app(
    current_data_dir: Path, tmp_path: Path
) -> None:
    old = tmp_path / "old-install"
    old.mkdir()
    (old / "keymap.json").write_text("{}", encoding="utf-8")
    data_location.request_legacy_data_import(old)
    with _other_app_lock(current_data_dir):
        data_location.apply_pending_at_launch()
    assert (old / "keymap.json").exists()
    assert not (current_data_dir / "keymap.json").exists()


def test_this_process_never_counts_itself_as_another_app(current_data_dir: Path) -> None:
    from quill.core import ipc

    assert ipc.try_claim_primary_instance()
    try:
        assert ipc.other_running_instances() == []
    finally:
        ipc.release_primary_instance()
