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
    for private in ("media_paths.json", "keys.json", "phone.json", "scanner.json"):
        assert all(private not in source.files for source in keys.values())
