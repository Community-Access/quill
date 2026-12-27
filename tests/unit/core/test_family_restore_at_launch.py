"""Restore Family Settings from inside an app: ready on Yes, written at the next launch.

The app asking is open, and an open app writes its settings back when it closes,
so the restore it makes ready must touch no data folder until a later launch
finds no other QUILL app open -- and must not be applied by another computer
when a synced Data Folder carries the copy across.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core.quillville import backup
from quill.core.quillville.backup import BackupSource, backup_family_settings
from quill.core.quillville.restore_at_launch import (
    PENDING_NAME,
    apply_pending_restore,
    join_names,
    pending_restore,
    ready_message,
    restored_message,
    stage_restore,
    waiting_message,
)


def _sources(root: Path) -> list[BackupSource]:
    radio, quill = root / "shared", root / "shared"
    return [
        BackupSource("quill", "QUILL", quill, ("settings.json",)),
        BackupSource("radio", "Quill Radio", radio, ("radio_recording_schedule.json",)),
    ]


def _make_backup(tmp_path: Path) -> tuple[Path, list[BackupSource]]:
    old = tmp_path / "old"
    (old / "shared").mkdir(parents=True)
    (old / "shared" / "settings.json").write_text('{"font": 21}', encoding="utf-8")
    (old / "shared" / "radio_recording_schedule.json").write_text(
        '{"schedule": ["Morning news"]}', encoding="utf-8"
    )
    target = tmp_path / "family.zip"
    result = backup_family_settings(target, stamped="2026-12-27T09:00:00", sources=_sources(old))
    assert result.ok and result.apps == ("QUILL", "Quill Radio")
    new = tmp_path / "new"
    (new / "shared").mkdir(parents=True)
    return target, _sources(new)


def test_staging_writes_nothing_into_any_data_folder(tmp_path: Path) -> None:
    source, new_sources = _make_backup(tmp_path)
    stage = tmp_path / "machine"
    pending = stage_restore(source, folder=stage)
    assert pending is not None
    assert pending.apps == (("quill", "QUILL"), ("radio", "Quill Radio"))
    assert (stage / PENDING_NAME).is_file()
    assert not any((tmp_path / "new" / "shared").iterdir())
    assert pending_restore(folder=stage) == pending


def test_the_next_launch_with_nothing_else_open_writes_it_and_says_so(tmp_path: Path) -> None:
    source, new_sources = _make_backup(tmp_path)
    stage = tmp_path / "machine"
    stage_restore(source, folder=stage)
    said: list[str] = []
    result = apply_pending_restore(
        folder=stage, sources=new_sources, others_open=lambda: [], tell=said.append
    )
    assert result is not None and result.restored == 2
    schedule = json.loads(
        (tmp_path / "new" / "shared" / "radio_recording_schedule.json").read_text("utf-8")
    )
    assert schedule == {"schedule": ["Morning news"]}
    assert pending_restore(folder=stage) is None, "applied once, then forgotten"
    assert said and said[0].startswith("Restored from family.zip: QUILL and Quill Radio.")
    assert "Passwords" in said[0]


def test_a_launch_while_another_app_is_open_waits_and_says_why(tmp_path: Path) -> None:
    source, new_sources = _make_backup(tmp_path)
    stage = tmp_path / "machine"
    stage_restore(source, folder=stage)
    said: list[str] = []
    result = apply_pending_restore(
        folder=stage,
        sources=new_sources,
        others_open=lambda: ["QUILL Cast"],
        tell=said.append,
    )
    assert result is None
    assert not any((tmp_path / "new" / "shared").iterdir())
    assert pending_restore(folder=stage) is not None, "still waiting for the next launch"
    assert said == [waiting_message(["QUILL Cast"])]
    assert "QUILL Cast is open" in said[0]


def test_nothing_waiting_costs_nothing(tmp_path: Path) -> None:
    def never() -> list[str]:
        raise AssertionError("no open-app probe when nothing waits")

    assert apply_pending_restore(folder=tmp_path, others_open=never) is None


def test_a_file_that_is_not_a_backup_is_never_staged(tmp_path: Path) -> None:
    bogus = tmp_path / "notes.zip"
    bogus.write_bytes(b"not a zip")
    assert stage_restore(bogus, folder=tmp_path / "machine") is None
    assert not (tmp_path / "machine" / PENDING_NAME).exists()


def test_the_launch_hook_runs_the_restore(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core import data_location

    calls: list[object] = []
    monkeypatch.setattr(data_location, "_deferred_while_family_runs", lambda: False)
    monkeypatch.setattr(data_location, "apply_pending_data_location_migration", lambda: None)
    monkeypatch.setattr(data_location, "apply_pending_legacy_import", lambda: None)
    monkeypatch.setattr(
        "quill.core.quillville.restore_at_launch.apply_pending_restore",
        lambda **kw: calls.append(kw),
    )
    data_location.apply_pending_at_launch()
    assert len(calls) == 1 and "tell" in calls[0]


def test_the_sentences() -> None:
    assert join_names(["A"]) == "A"
    assert join_names(["A", "B", "C"]) == "A, B and C"
    assert ready_message("Quill Radio", ["QUILL", "Quill Radio"]).startswith(
        "The restore is ready. Close Quill Radio now"
    )
    failed = backup.RestoreResult(False, "", failed=("QUILL, settings.json: damaged",))
    assert "could not be restored" in restored_message(failed, "x.zip")


def test_the_player_and_scan_are_in_the_family_backup() -> None:
    """Both apps now back up from their own File menu, so their files must travel."""
    keys = {source.app_key: source for source in backup.default_sources()}
    assert "player_sound.json" in keys["player"].files
    assert "options.json" in keys["quillscan"].files
    # keys.json is the Scan key the person chose (scan_system.saved_scan_key), not
    # a pairing: it travels since the inventory (2026-12-27). The phone pairing,
    # this computer's scanner and its media folders still stay behind.
    assert "keys.json" in keys["quillscan"].files
    for private in ("media_paths.json", "phone.json", "scanner.json"):
        assert all(private not in source.files for source in keys.values())


def _held(stage: Path) -> list[Path]:
    return sorted(stage.glob("pending-family-restore-*.zip"))


def test_failed_replacement_keeps_previous_exact_approved_archive(tmp_path, monkeypatch):
    from quill.core.quillville import restore_at_launch as restore

    source, _sources = _make_backup(tmp_path)
    stage = tmp_path / "machine"
    original = stage_restore(source, folder=stage)
    assert original is not None
    before = original.archive.read_bytes()
    original_source = source.read_bytes()

    def broken_copy(_source, temp):
        temp.write_bytes(b"partial zip")
        raise OSError("full disk")

    with monkeypatch.context() as patch:
        patch.setattr(restore, "copy_approved_archive", broken_copy)
        assert stage_restore(source, folder=stage) is None
    with monkeypatch.context() as patch:

        def broken_replace(_temp, _archive):
            raise OSError("locked destination")

        patch.setattr(restore, "publish_family_restore_archive", broken_replace)
        assert stage_restore(source, folder=stage) is None
    assert original.archive.read_bytes() == before
    assert pending_restore(folder=stage) == original
    assert source.read_bytes() == original_source
    assert not list(stage.glob("*.tmp"))


def test_exact_source_changed_after_review_refuses_replacement(tmp_path):
    import zipfile

    from quill.core.quillville.restore_at_launch import review_restore_source

    source, _sources = _make_backup(tmp_path)
    stage = tmp_path / "machine"
    existing = stage_restore(source, folder=stage)
    assert existing is not None
    approved = review_restore_source(source)
    before = existing.archive.read_bytes()
    with zipfile.ZipFile(source, "a") as archive:
        archive.comment = b"changed after confirmation"
    assert stage_restore(source, folder=stage, approved=approved) is None
    assert existing.archive.read_bytes() == before
    current = stage_restore(source, folder=stage)
    assert current is not None and pending_restore(folder=stage) == current


def test_legacy_note_is_never_authority_and_old_reader_can_use_new_zip(tmp_path):
    import shutil
    import zipfile

    source, new_sources = _make_backup(tmp_path)
    stage = tmp_path / "machine"
    stage.mkdir()
    legacy = stage / PENDING_NAME
    shutil.copyfile(source, legacy)
    note = stage / "pending-family-restore.json"
    contents = backup.describe_backup(legacy)
    assert contents is not None
    note.write_text(
        json.dumps({"source": "legacy.zip", "apps": [list(item) for item in contents.apps]}),
        encoding="utf-8",
    )
    assert pending_restore(folder=stage).source_name == "legacy.zip"
    staged = stage_restore(source, folder=stage)
    assert staged is not None and not note.exists()
    assert backup.describe_backup(staged.archive) == contents
    with zipfile.ZipFile(staged.archive) as archive:
        private = json.loads(archive.comment.split(b"\n", 1)[1])
        assert private == {"source": source.name, "apps": ["quill", "radio"]}
    outcome = backup.restore_family_settings(
        staged.archive, sources=new_sources, only_apps={key for key, _name in contents.apps}
    )
    assert outcome.restored == 2 and source.is_file()


@pytest.mark.parametrize(
    "note_text", ["bad JSON", '{"source":"wrong.zip","apps":[["radio","Radio"]]}']
)
def test_malformed_or_mismatched_legacy_note_holds_without_applying(tmp_path, note_text):
    import shutil

    source, new_sources = _make_backup(tmp_path)
    stage = tmp_path / "machine"
    stage.mkdir()
    shutil.copyfile(source, stage / PENDING_NAME)
    (stage / "pending-family-restore.json").write_text(note_text, encoding="utf-8")
    assert pending_restore(folder=stage) is None
    said = []
    result = apply_pending_restore(
        folder=stage, sources=new_sources, others_open=list, tell=said.append
    )
    assert result is not None and not result.restored
    assert not (stage / PENDING_NAME).exists()
    assert len(_held(stage)) == 1 and _held(stage)[0].read_bytes() == source.read_bytes()
    assert "will not retry automatically" in said[0]
    assert not any((tmp_path / "new" / "shared").iterdir())


def test_note_unlink_failure_preserves_previous_legacy_pair(tmp_path, monkeypatch):
    import shutil

    source, _sources = _make_backup(tmp_path)
    stage = tmp_path / "machine"
    stage.mkdir()
    old = stage / PENDING_NAME
    shutil.copyfile(source, old)
    note = stage / "pending-family-restore.json"
    contents = backup.describe_backup(old)
    assert contents is not None
    note.write_text(
        json.dumps({"source": "legacy.zip", "apps": [list(item) for item in contents.apps]}),
        encoding="utf-8",
    )
    before = old.read_bytes(), note.read_bytes()
    unlink = Path.unlink

    def locked(path, *args, **kwargs):
        if path == note:
            raise PermissionError("note locked")
        return unlink(path, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", locked)
    assert stage_restore(source, folder=stage) is None
    assert (old.read_bytes(), note.read_bytes()) == before


def test_partial_actual_restore_holds_backup_and_never_retries(tmp_path, monkeypatch):
    from quill.core import storage

    source, new_sources = _make_backup(tmp_path)
    stage = tmp_path / "machine"
    staged = stage_restore(source, folder=stage)
    assert staged is not None
    write = storage.write_json_atomic

    def fail_one(path, data, **kwargs):
        if path.name == "radio_recording_schedule.json":
            raise OSError("locked file")
        return write(path, data, **kwargs)

    monkeypatch.setattr(storage, "write_json_atomic", fail_one)
    said = []
    result = apply_pending_restore(
        folder=stage, sources=new_sources, others_open=list, tell=said.append
    )
    assert result is not None and result.restored == 1 and len(result.failed) == 1
    assert not (stage / PENDING_NAME).exists()
    assert len(_held(stage)) == 1 and "held" in _held(stage)[0].name
    assert "1 file could not be restored" in said[0] and str(_held(stage)[0]) in said[0]
    settings = new_sources[0].folder / "settings.json"
    settings.write_text('{"font": 33}', encoding="utf-8")
    assert apply_pending_restore(folder=stage, sources=new_sources, others_open=list) is None
    assert json.loads(settings.read_text()) == {"font": 33}
    assert source.is_file()


def test_crash_after_claim_preserves_archive_and_reports_without_retry(tmp_path, monkeypatch):
    from quill.core.quillville import restore_at_launch as restore

    source, new_sources = _make_backup(tmp_path)
    stage = tmp_path / "machine"
    staged = stage_restore(source, folder=stage)
    assert staged is not None
    before = staged.archive.read_bytes()

    def crashed(*_a, **_k):
        raise KeyboardInterrupt

    monkeypatch.setattr(restore, "restore_family_settings", crashed)
    with pytest.raises(KeyboardInterrupt):
        apply_pending_restore(folder=stage, sources=new_sources, others_open=list)
    assert not (stage / PENDING_NAME).exists()
    assert len(_held(stage)) == 1 and _held(stage)[0].read_bytes() == before
    said = []
    assert apply_pending_restore(folder=stage, others_open=list, tell=said.append) is None
    assert len(said) == 1 and "previous family restore was interrupted" in said[0]
    assert "Some settings may have changed" in said[0] and str(_held(stage)[0]) in said[0]
    assert apply_pending_restore(folder=stage, others_open=list, tell=said.append) is None
    assert len(said) == 1


def test_concurrent_launches_claim_exactly_one_restore(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from quill.core.quillville import restore_at_launch as restore

    source, new_sources = _make_backup(tmp_path)
    stage = tmp_path / "machine"
    assert stage_restore(source, folder=stage) is not None
    actual = restore.restore_family_settings
    entered, resume = Event(), Event()
    calls = []

    def run(path, **kwargs):
        calls.append(path)
        entered.set()
        assert resume.wait(1)
        return actual(path, **kwargs)

    monkeypatch.setattr(restore, "restore_family_settings", run)

    def launch():
        return apply_pending_restore(folder=stage, sources=new_sources, others_open=list)

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(launch)
        assert entered.wait(1)
        second = pool.submit(launch)
        resume.set()
        assert first.result(timeout=3).restored == 2
        assert second.result(timeout=3) is None
    assert len(calls) == 1 and not _held(stage)


def test_truncated_active_archive_holds_exact_bytes(tmp_path):
    stage = tmp_path / "machine"
    stage.mkdir()
    active = stage / PENDING_NAME
    active.write_bytes(b"partial zip")
    said = []
    result = apply_pending_restore(folder=stage, others_open=list, tell=said.append)
    assert result is not None and not result.restored
    assert not active.exists() and len(_held(stage)) == 1
    assert _held(stage)[0].read_bytes() == b"partial zip"
    assert "damaged or changed" in said[0]


def test_unreviewed_file_or_malformed_comment_is_refused(tmp_path):
    import zipfile

    from quill.core.quillville.restore_at_launch import review_restore_source

    source, _sources = _make_backup(tmp_path)
    stage = tmp_path / "machine"
    staged = stage_restore(source, folder=stage)
    assert staged is not None
    with zipfile.ZipFile(staged.archive, "a") as archive:
        archive.comment = b"QUILL-STAGED-RESTORE/99\n{}"
    assert pending_restore(folder=stage) is None
    with zipfile.ZipFile(source, "a") as archive:
        archive.writestr("apps/quill/unreviewed.json", "{}")
    assert review_restore_source(source) is None
    assert stage_restore(source, folder=stage) is None


def test_unknown_partial_failure_does_not_claim_nothing_changed(tmp_path, monkeypatch):
    from quill.core.quillville import restore_at_launch as restore

    source, new_sources = _make_backup(tmp_path)
    stage = tmp_path / "machine"
    assert stage_restore(source, folder=stage) is not None

    def unknown_outcome(*_args, **_kwargs):
        target = new_sources[0].folder / "settings.json"
        target.write_text('{"font": 99}', encoding="utf-8")
        raise OSError("interrupted after writing")

    monkeypatch.setattr(restore, "restore_family_settings", unknown_outcome)
    said = []
    result = apply_pending_restore(
        folder=stage, sources=new_sources, others_open=list, tell=said.append
    )
    assert result is not None and not result.ok
    assert "Some settings may have changed" in said[0] and "Nothing was changed" not in said[0]
    assert len(_held(stage)) == 1 and not (stage / PENDING_NAME).exists()
    assert apply_pending_restore(folder=stage, sources=new_sources, others_open=list) is None


def test_family_restore_archive_remains_discovered_as_durable_content():
    from quill.tools.persistence_audit import _REVIEWED_PERSISTENCE, discover_persistence_sites

    discovered = discover_persistence_sites()
    for name in ("stage_restore", "_apply_claim", "_report_interrupted"):
        site = f"core/quillville/restore_at_launch.py::{name}"
        assert _REVIEWED_PERSISTENCE[site] == "content"
        assert site in discovered
