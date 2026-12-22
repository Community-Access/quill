"""Scan watch folders stage safely without modifying watched sources."""

from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
import time

import pytest

from quill.io.scanning import watched_folders as watch


def poll_twice(backend, profile):
    backend.poll_profile(profile)
    backend.poll_profile(profile)


def test_staging_profiles_and_persistent_acknowledgement(tmp_path):
    folder = tmp_path / "phone"
    folder.mkdir()
    existing = folder / "existing.jpg"
    existing.write_bytes(b"existing")
    data = tmp_path / "data"
    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        profile = backend.add_folder(folder, mode=watch.CURRENT_SESSION)
        backend.poll_profile(profile)
        (folder / "new.converted.PDF").write_bytes(b"pdf bytes")
        (folder / "unsupported.txt").write_bytes(b"no")
        poll_twice(backend, profile)
        assert len(backend.items("queued")) == 1
        assert backend.stage_once()
        item = backend.items("ready")[0]
        assert item.mode == watch.CURRENT_SESSION
        assert item.staged_path.read_bytes() == b"pdf bytes"
        assert item.source_path.read_bytes() == b"pdf bytes"
        assert existing.read_bytes() == b"existing"
        assert ("ready", item.item_id) in backend.events()
        assert backend.report_import_failure(item.item_id, "Cancelled after a partial import")
        assert "partial import" in backend.items("ready")[0].message
        assert backend.acknowledge(item.item_id)
        assert not backend.acknowledge(item.item_id)
    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        assert len(backend.profiles()) == 1
        poll_twice(backend, backend.profiles()[0])
        assert not backend.items("queued")
        assert backend.items("acknowledged")[0].staged_path.read_bytes() == b"pdf bytes"


def test_automatic_destination_configuration_and_retry_survive_restart(tmp_path):
    folder = tmp_path / "source"
    output = tmp_path / "output"
    folder.mkdir()
    output.mkdir()
    (folder / "page.png").write_bytes(b"image")
    data = tmp_path / "data"
    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        with pytest.raises(ValueError, match="separate documents"):
            backend.add_folder(folder, mode=watch.CURRENT_SESSION, auto_output=output)
        with pytest.raises(ValueError, match="unavailable"):
            backend.add_folder(folder, auto_output=tmp_path / "missing")
        with pytest.raises(ValueError, match="outside the watched folder"):
            backend.add_folder(folder, auto_output=folder)
        profile = backend.add_folder(folder, auto_output=output, process_existing=True)
        poll_twice(backend, profile)
        assert backend.stage_once()
        item = backend.items("ready")[0]
        assert backend.report_import_failure(item.item_id, "Automatic delivery failed: disk full")
    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        profile = backend.profiles()[0]
        assert backend.automatic_output(profile) == output.resolve()
        assert backend.items("ready")[0].message.endswith("disk full")
        assert backend.retry_delivery(item.item_id)
        assert not backend.retry_delivery(item.item_id)
        assert backend.report_import_failure(item.item_id, watch.MANUAL_DELIVERY_PAUSED)
        assert backend.retry_delivery(item.item_id)
        assert backend.report_import_failure(item.item_id, "An unrelated import needs review")
        assert not backend.retry_delivery(item.item_id)


def test_automatic_current_session_setting_survives_restart(tmp_path):
    folder = tmp_path / "source"
    folder.mkdir()
    data = tmp_path / "data"
    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        profile = backend.add_folder(
            folder,
            mode=watch.CURRENT_SESSION,
            auto_current=True,
        )
        assert profile.action_options["auto_current"] is True
    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        assert backend.profiles()[0].action_options["auto_current"] is True


def test_automatic_output_cannot_overlap_any_watched_folder(tmp_path):
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()
    output = second / "output"
    output.mkdir()
    with watch.WatchedFolders(tmp_path / "data") as backend:
        backend.add_folder(first, auto_output=output)
        with pytest.raises(ValueError, match="cannot contain"):
            backend.add_folder(second)
    with watch.WatchedFolders(tmp_path / "other-data") as backend:
        backend.add_folder(second)
        with pytest.raises(ValueError, match="outside all watched"):
            backend.add_folder(first, auto_output=output)


def test_remove_saved_copy_preserves_source_and_deduplication_across_restart(tmp_path):
    folder = tmp_path / "source"
    folder.mkdir()
    original = folder / "page.png"
    original.write_bytes(b"original")
    data = tmp_path / "data"
    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        profile = backend.add_folder(folder, process_existing=True)
        poll_twice(backend, profile)
        assert backend.stage_once()
        item = backend.items("ready")[0]
        assert not backend.remove_saved_copy(item.item_id)
        assert item.staged_path.read_bytes() == b"original"
        assert backend.acknowledge(item.item_id)
        assert backend.remove_saved_copy(item.item_id)
        assert not item.staged_path.exists()
        assert original.read_bytes() == b"original"
        assert not backend.remove_saved_copy(item.item_id)
    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        poll_twice(backend, backend.profiles()[0])
        assert not backend.items("queued")
        assert backend.items("acknowledged")[0].staged_path is None
        assert original.read_bytes() == b"original"


def test_remove_saved_copy_refuses_untrusted_path_and_reports_unlink_failure(tmp_path, monkeypatch):
    folder = tmp_path / "source"
    folder.mkdir()
    original = folder / "page.png"
    original.write_bytes(b"original")
    with watch.WatchedFolders(tmp_path / "data", settle_seconds=0) as backend:
        profile = backend.add_folder(folder, process_existing=True)
        poll_twice(backend, profile)
        backend.stage_once()
        item = backend.items("ready")[0]
        backend.acknowledge(item.item_id)
        with backend._db:
            backend._db.execute(
                "UPDATE jobs SET staged=? WHERE id=?", (str(original), item.item_id)
            )
        with pytest.raises(OSError, match="invalid"):
            backend.remove_saved_copy(item.item_id)
        assert original.read_bytes() == b"original"
        with backend._db:
            backend._db.execute(
                "UPDATE jobs SET staged=? WHERE id=?", (str(item.staged_path), item.item_id)
            )
        original_unlink = watch.Path.unlink

        def denied(path, *args, **kwargs):
            if path == item.staged_path:
                raise PermissionError("locked")
            return original_unlink(path, *args, **kwargs)

        monkeypatch.setattr(watch.Path, "unlink", denied)
        with pytest.raises(PermissionError, match="locked"):
            backend.remove_saved_copy(item.item_id)
        assert backend.items("acknowledged")[0].staged_path == item.staged_path
        assert item.staged_path.exists()


def test_remove_saved_copy_recovers_when_copy_is_already_missing(tmp_path):
    folder = tmp_path / "source"
    folder.mkdir()
    (folder / "page.png").write_bytes(b"original")
    with watch.WatchedFolders(tmp_path / "data", settle_seconds=0) as backend:
        profile = backend.add_folder(folder, process_existing=True)
        poll_twice(backend, profile)
        backend.stage_once()
        item = backend.items("ready")[0]
        backend.acknowledge(item.item_id)
        item.staged_path.unlink()
        assert backend.remove_saved_copy(item.item_id)
        assert backend.items("acknowledged")[0].staged_path is None


def test_existing_opt_in_offline_arrivals_and_changed_versions(tmp_path):
    folder = tmp_path / "inbox"
    folder.mkdir()
    source = folder / "page.KES"
    source.write_bytes(b"first")
    data = tmp_path / "state"
    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        profile = backend.add_folder(folder, process_existing=True)
        poll_twice(backend, profile)
        assert backend.stage_once()
        first = backend.items("ready")[0]
    source.write_bytes(b"second version")
    (folder / "offline.png").write_bytes(b"offline")
    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        poll_twice(backend, backend.profiles()[0])
        assert len(backend.items("queued")) == 2
        assert backend.stage_once() and backend.stage_once()
        assert len(backend.items("ready")) == 3
        assert first.staged_path.read_bytes() == b"first"
        assert source.read_bytes() == b"second version"


def test_waits_for_stable_signature_and_refuses_changed_source(tmp_path, monkeypatch):
    folder = tmp_path / "in"
    folder.mkdir()
    source = folder / "page.png"
    source.write_bytes(b"one")
    clock = [10.0]
    monkeypatch.setattr(watch.time, "monotonic", lambda: clock[0])
    with watch.WatchedFolders(tmp_path / "data", settle_seconds=2) as backend:
        profile = backend.add_folder(folder, process_existing=True)
        backend.poll_profile(profile)
        clock[0] += 1
        source.write_bytes(b"two two")
        backend.poll_profile(profile)
        clock[0] += 1
        backend.poll_profile(profile)
        assert not backend.items("queued")
        clock[0] += 1
        backend.poll_profile(profile)
        assert len(backend.items("queued")) == 1
        source.write_bytes(b"changed after enqueue")
        assert backend.stage_once()
        assert not backend.items("ready")
        assert "changed" in backend.items("queued")[0].message.lower()


def test_failure_retry_and_restart_recover_published_copy(tmp_path, monkeypatch):
    folder = tmp_path / "in"
    folder.mkdir()
    source = folder / "page.jpg"
    source.write_bytes(b"image")
    with watch.WatchedFolders(tmp_path / "data", settle_seconds=0) as backend:
        profile = backend.add_folder(folder, process_existing=True)
        poll_twice(backend, profile)
        item_id = backend.items("queued")[0].item_id
        source.unlink()
        for _ in range(3):
            with backend._db:
                backend._db.execute("UPDATE jobs SET not_before=0")
            assert backend.stage_once()
        assert backend.items("failed")[0].message
        assert backend.retry(item_id)
        source.write_bytes(b"image")
        # A retry cannot substitute a new source version for the original.
        assert backend.stage_once()
        assert not backend.items("ready")

    # Simulate a process crash after atomic publication and before DB commit.
    with watch.WatchedFolders(tmp_path / "data", settle_seconds=0) as backend:
        published = backend._stage_dir / (item_id + ".jpg")
        published.write_bytes(b"original staged bytes")
        with backend._db:
            backend._db.execute(
                "UPDATE jobs SET state='staging',not_before=0 WHERE id=?", (item_id,)
            )
    with watch.WatchedFolders(tmp_path / "data", settle_seconds=0) as backend:
        assert backend.stage_once()
        assert backend.items("ready")[0].staged_path.read_bytes() == b"original staged bytes"


def test_multiple_folders_exclude_overlaps_and_lock_data(tmp_path):
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()
    child = first / "child"
    child.mkdir()
    data = tmp_path / "data"
    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        a = backend.add_folder(first, include_subfolders=True, process_existing=True)
        b = backend.add_folder(second, process_existing=True, mode=watch.CURRENT_SESSION)
        with pytest.raises(ValueError, match="Overlapping"):
            backend.add_folder(child)
        with pytest.raises(RuntimeError, match="already in use"):
            watch.WatchedFolders(data)
        (child / "a.tiff").write_bytes(b"a")
        (second / "b.heic").write_bytes(b"b")
        poll_twice(backend, a)
        poll_twice(backend, b)
        assert backend.stage_once() and backend.stage_once()
        assert {item.mode for item in backend.items("ready")} == {
            watch.SEPARATE_DOCUMENT,
            watch.CURRENT_SESSION,
        }


def test_first_baseline_includes_recent_empty_files(tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    source = folder / "unfinished.png"
    source.write_bytes(b"")
    with watch.WatchedFolders(tmp_path / "data", settle_seconds=0) as backend:
        profile = backend.add_folder(folder)
        backend.poll_profile(profile)
        poll_twice(backend, profile)
        assert not backend.items("queued")
        source.write_bytes(b"finished")
        poll_twice(backend, profile)
        assert backend.stage_once()
        assert backend.items("ready")[0].staged_path.read_bytes() == b"finished"


def test_arrival_after_add_before_first_poll_survives_restart(tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    existing = folder / "existing.png"
    existing.write_bytes(b"old")
    data = tmp_path / "data"
    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        backend.add_folder(folder, process_existing=False)
        (folder / "new.png").write_bytes(b"new")

    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        poll_twice(backend, backend.profiles()[0])
        assert [item.source_path.name for item in backend.items("queued")] == ["new.png"]
        assert [item.source_path.name for item in backend.items("ignored")] == ["existing.png"]
        assert backend.stage_once()
        assert backend.items("ready")[0].staged_path.read_bytes() == b"new"


def test_incomplete_baseline_aborts_profile_creation(tmp_path, monkeypatch):
    folder = tmp_path / "in"
    folder.mkdir()
    (folder / "page.png").write_bytes(b"page")

    def failed(path):
        raise OSError("share unavailable")

    with watch.WatchedFolders(tmp_path / "data") as backend:
        monkeypatch.setattr(watch, "_signature_text", failed)
        with pytest.raises(OSError, match="share unavailable"):
            backend.add_folder(folder)
        assert backend.profiles() == []
        assert backend.items() == []


def test_missing_baseline_recovery_does_not_ignore_arrivals(tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    data = tmp_path / "data"
    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        profile = backend.add_folder(folder)
        with backend._db:
            backend._db.execute("DELETE FROM baselines WHERE profile_id=?", (profile.profile_id,))
        (folder / "page.png").write_bytes(b"page")
    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        poll_twice(backend, backend.profiles()[0])
        assert [item.source_path.name for item in backend.items("queued")] == ["page.png"]


def test_source_changed_during_copy_is_not_offered(tmp_path, monkeypatch):
    folder = tmp_path / "in"
    folder.mkdir()
    source = folder / "page.png"
    source.write_bytes(b"original")
    copy = watch.shutil.copyfileobj

    def changing_copy(src, target, length):
        copy(src, target, length)
        source.write_bytes(b"changed")

    with watch.WatchedFolders(tmp_path / "data", settle_seconds=0) as backend:
        profile = backend.add_folder(folder, process_existing=True)
        poll_twice(backend, profile)
        monkeypatch.setattr(watch.shutil, "copyfileobj", changing_copy)
        assert backend.stage_once()
        assert not backend.items("ready")
        assert "changed" in backend.items("queued")[0].message.lower()
        assert source.read_bytes() == b"changed"


def test_background_lifecycle_and_notification(tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    (folder / "page.png").write_bytes(b"picture")
    with watch.WatchedFolders(tmp_path / "data", settle_seconds=0) as backend:
        profile = backend.add_folder(folder, process_existing=True, poll_interval_seconds=2)
        assert backend.start() == [profile.profile_id]
        deadline = time.monotonic() + 8
        while not backend.items("ready") and time.monotonic() < deadline:
            time.sleep(0.05)
        ready = backend.items("ready")
        assert len(ready) == 1
        assert ("ready", ready[0].item_id) in backend.events()
        backend.stop()
        assert not backend.manager.is_running


def test_pause_survives_restart_and_resume_processes_preserved_queue(tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    (folder / "first.png").write_bytes(b"first")
    data = tmp_path / "data"
    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        profile = backend.add_folder(folder, process_existing=True)
        poll_twice(backend, profile)
        backend.pause()
        assert backend.is_paused
        assert not backend.stage_once()
        (folder / "second.png").write_bytes(b"second")
        poll_twice(backend, profile)
        assert len(backend.items("queued")) == 1
    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        assert backend.is_paused
        assert backend.start() == []
        assert not backend.manager.is_running
        assert not backend.stage_once()
        assert backend.resume() == [profile.profile_id]
        assert not backend.is_paused
        deadline = time.monotonic() + 8
        while len(backend.items("ready")) < 2 and time.monotonic() < deadline:
            time.sleep(0.05)
        assert {item.source_path.name for item in backend.items("ready")} == {
            "first.png",
            "second.png",
        }
        backend.stop()
    with watch.WatchedFolders(data) as backend:
        assert not backend.is_paused


def test_resume_unavailable_folder_remains_paused_across_restart(tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    data = tmp_path / "data"
    with watch.WatchedFolders(data) as backend:
        profile = backend.add_folder(folder)
        backend.pause()
        folder.rename(tmp_path / "offline")
        with pytest.raises(ValueError, match="does not exist"):
            backend.resume()
        assert backend.is_paused
    with watch.WatchedFolders(data) as backend:
        assert backend.is_paused
        assert backend.start() == []
        (tmp_path / "offline").rename(folder)
        assert backend.resume() == [profile.profile_id]
        backend.stop()


def test_resume_repauses_when_folder_disappears_during_start(tmp_path, monkeypatch):
    folder = tmp_path / "in"
    folder.mkdir()
    data = tmp_path / "data"
    with watch.WatchedFolders(data) as backend:
        backend.add_folder(folder)
        backend.pause()
        monkeypatch.setattr(backend.manager, "start", lambda profiles: [])
        with pytest.raises(OSError, match="could not be started"):
            backend.resume()
        assert backend.is_paused
        assert not backend.manager.is_running
    with watch.WatchedFolders(data) as backend:
        assert backend.is_paused


def test_pause_write_failure_stops_and_surfaces_non_durable_state(tmp_path, monkeypatch):
    folder = tmp_path / "in"
    folder.mkdir()
    data = tmp_path / "data"
    with watch.WatchedFolders(data) as backend:
        backend.add_folder(folder)
        backend.start()

        def fail(paused):
            raise sqlite3.OperationalError("disk unavailable")

        monkeypatch.setattr(backend, "_set_paused_locked", fail)
        with pytest.raises(sqlite3.OperationalError, match="disk unavailable"):
            backend.pause()
        assert backend.is_paused
        assert not backend.manager.is_running
        assert backend.start() == []
    # A failed write cannot promise a durable pause; the exception must be shown.
    with watch.WatchedFolders(data) as backend:
        assert not backend.is_paused


def test_remove_profile_preserves_queue_staged_and_sources(tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    first = folder / "first.png"
    second = folder / "second.png"
    first.write_bytes(b"first")
    second.write_bytes(b"second")
    data = tmp_path / "data"
    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        profile = backend.add_folder(folder, process_existing=True)
        poll_twice(backend, profile)
        assert backend.stage_once()
        ready = backend.items("ready")[0]
        assert backend.remove_folder(profile.profile_id)
        assert backend.profiles() == []
        assert not backend.remove_folder("unknown")
        poll_twice(backend, profile)
        assert len(backend.items("queued")) == 1
        assert first.read_bytes() == b"first" and second.read_bytes() == b"second"
        assert ready.staged_path.read_bytes() == b"first"
        stored = json.loads((data / "watch" / "watch-profiles.json").read_text(encoding="utf-8"))
        assert not stored["profiles"]
    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        assert backend.profiles() == []
        assert backend.stage_once()
        assert len(backend.items("ready")) == 2
        assert ready.staged_path.read_bytes() == b"first"


def test_interrupted_removal_stays_removed_and_can_retry_offline(tmp_path, monkeypatch):
    folder = tmp_path / "in"
    folder.mkdir()
    source = folder / "page.png"
    source.write_bytes(b"source")
    data = tmp_path / "data"
    with watch.WatchedFolders(data, settle_seconds=0) as backend:
        profile = backend.add_folder(folder, process_existing=True)
        poll_twice(backend, profile)
        assert backend.stage_once()
        ready = backend.items("ready")[0]
        with monkeypatch.context() as patch:
            # Also detects the core store's possible silent save failure.
            patch.setattr(watch, "write_json_atomic", lambda path, data: None)
            with pytest.raises(OSError, match="removal is recorded"):
                backend.remove_folder(profile.profile_id)
        assert backend.profiles() == []
        assert ready.staged_path.read_bytes() == b"source"
    with watch.WatchedFolders(data) as backend:
        assert backend.profiles() == []
        assert backend.start() == []
        backend.stop()
        folder.rename(tmp_path / "offline")
        assert backend.remove_folder(profile.profile_id)
        assert backend.items("ready")[0].staged_path.read_bytes() == b"source"
        assert (tmp_path / "offline" / "page.png").read_bytes() == b"source"
    with watch.WatchedFolders(data) as backend:
        assert backend.profiles() == []


def test_removal_journal_failure_keeps_profile_and_sources(tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    source = folder / "page.png"
    source.write_bytes(b"source")
    data = tmp_path / "data"
    with watch.WatchedFolders(data) as backend:
        profile = backend.add_folder(folder)
        with backend._db:
            backend._db.execute(
                "CREATE TRIGGER deny_removal BEFORE INSERT ON removed_profiles "
                "BEGIN SELECT RAISE(FAIL, 'state unavailable'); END"
            )
        with pytest.raises(sqlite3.IntegrityError, match="state unavailable"):
            backend.remove_folder(profile.profile_id)
        assert [p.profile_id for p in backend.profiles()] == [profile.profile_id]
        assert source.read_bytes() == b"source"
    with watch.WatchedFolders(data) as backend:
        assert [p.profile_id for p in backend.profiles()] == [profile.profile_id]


def test_profile_reload_failure_is_reported_without_hiding_other_folders(tmp_path, monkeypatch):
    first, second = tmp_path / "first", tmp_path / "second"
    first.mkdir()
    second.mkdir()
    with watch.WatchedFolders(tmp_path / "data") as backend:
        removed = backend.add_folder(first)
        kept = backend.add_folder(second)

        class BadReload:
            def __init__(self, *, storage_path):
                pass

            def profiles(self):
                return []

        with monkeypatch.context() as patch:
            patch.setattr(watch, "WatchProfileStore", BadReload)
            with pytest.raises(OSError, match="removal is recorded"):
                backend.remove_folder(removed.profile_id)
        assert [p.profile_id for p in backend.profiles()] == [kept.profile_id]
        assert backend.remove_folder(removed.profile_id)
        assert [p.profile_id for p in backend.profiles()] == [kept.profile_id]


def test_removing_running_profile_requires_stop_or_pause(tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    with watch.WatchedFolders(tmp_path / "data") as backend:
        profile = backend.add_folder(folder)
        backend.start()
        with pytest.raises(RuntimeError, match="Stop watching"):
            backend.remove_folder(profile.profile_id)
        backend.pause()
        assert backend.remove_folder(profile.profile_id)
        assert backend.is_paused


def test_missing_or_damaged_pause_state_fails_closed(tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    data = tmp_path / "data"
    with watch.WatchedFolders(data) as backend:
        backend.add_folder(folder)
        backend.pause()
    database = data / "scan-watch.sqlite3"
    db = sqlite3.connect(database)
    try:
        with db:
            db.execute("DELETE FROM watch_control")
    finally:
        db.close()
    with pytest.raises(ValueError, match="pause state"):
        watch.WatchedFolders(data)
    database.unlink()
    with pytest.raises(OSError, match="state is missing"):
        watch.WatchedFolders(data)


def test_unclean_exit_after_pause_keeps_intake_disabled(tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    data = tmp_path / "data"
    script = (
        "import os,sys; from pathlib import Path; "
        "from quill.io.scanning.watched_folders import WatchedFolders; "
        "b=WatchedFolders(Path(sys.argv[1])); b.add_folder(Path(sys.argv[2])); "
        "b.pause(); os._exit(0)"
    )
    subprocess.run([sys.executable, "-c", script, str(data), str(folder)], check=True, timeout=30)
    (folder / "new.png").write_bytes(b"new")
    with watch.WatchedFolders(data) as backend:
        assert backend.is_paused
        assert backend.start() == []
        assert not backend.items("queued")


def test_crash_after_removal_journal_does_not_restart_profile(tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    data = tmp_path / "data"
    script = (
        "import os,sys; from pathlib import Path; "
        "from quill.io.scanning import watched_folders as w; "
        "b=w.WatchedFolders(Path(sys.argv[1])); p=b.add_folder(Path(sys.argv[2])); "
        "w.write_json_atomic=lambda *args: os._exit(0); b.remove_folder(p.profile_id)"
    )
    subprocess.run([sys.executable, "-c", script, str(data), str(folder)], check=True, timeout=30)
    stored = json.loads((data / "watch" / "watch-profiles.json").read_text(encoding="utf-8"))
    profile_id = stored["profiles"][0]["profile_id"]
    with watch.WatchedFolders(data) as backend:
        assert backend.profiles() == []
        assert backend.start() == []
        backend.stop()
        assert backend.remove_folder(profile_id)
