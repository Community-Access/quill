"""Recovery for JSON that parses but is not a usable abbreviation library."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core import settings_recovery
from quill.core.abbreviations import load_abbreviation_library, save_abbreviation_library


@pytest.fixture(autouse=True)
def clean_notices():
    settings_recovery._forget()
    yield
    settings_recovery._forget()


def _write(tmp_path: Path, data: object) -> Path:
    path = tmp_path / "abbreviations.json"
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return path


@pytest.mark.parametrize("rows", [None, 0, False, "notes", {"entry": "sample"}])
def test_non_list_uses_defaults_keeps_original_and_warns_once(tmp_path, rows):
    path = _write(tmp_path, {"version": 2, "abbreviations": rows})
    original = path.read_bytes()
    library = load_abbreviation_library(tmp_path)
    assert library.abbreviations
    assert path.read_bytes() == original
    (backup,) = tmp_path.glob("abbreviations.damaged-*.json")
    assert backup.name in settings_recovery.take_notice("Quill Inkwell")
    load_abbreviation_library(tmp_path)
    assert not settings_recovery.take_notice("Quill Inkwell")
    library.add("phrase", "Ready")
    save_abbreviation_library(library, tmp_path)
    assert backup.read_bytes() == original
    assert load_abbreviation_library(tmp_path).find_by_trigger("phrase") is not None


@pytest.mark.parametrize("version", [None, "broken", True, 1.5, [], {}])
def test_bad_version_recovers_real_entries_instead_of_replacing_them(tmp_path, version):
    row = {"abbreviation": "phrase", "expansion": "Ready"}
    path = _write(tmp_path, {"version": version, "abbreviations": [row]})
    original = path.read_bytes()
    library = load_abbreviation_library(tmp_path)
    assert [a.expansion for a in library.abbreviations] == ["Ready"]
    assert type(library.version) is int
    notice = settings_recovery.take_notice("Quill Inkwell")
    (backup,) = tmp_path.glob("abbreviations.damaged-*.json")
    assert backup.name in notice and "built-in" not in notice
    save_abbreviation_library(library, tmp_path)
    assert backup.read_bytes() == original
    assert load_abbreviation_library(tmp_path).abbreviations[0].expansion == "Ready"


def test_empty_legacy_library_remains_empty_without_recovery(tmp_path):
    _write(tmp_path, {"abbreviations": []})
    assert not load_abbreviation_library(tmp_path).abbreviations
    assert not settings_recovery.take_notice("Quill Inkwell")
    assert not list(tmp_path.glob("abbreviations.damaged-*.json"))


def test_failed_recovery_copy_blocks_save_over_original(tmp_path, monkeypatch):
    path = _write(tmp_path, {"abbreviations": "unavailable"})
    original = path.read_bytes()
    monkeypatch.setattr(settings_recovery, "keep_damaged", lambda *args, **kwargs: None)
    library = load_abbreviation_library(tmp_path)
    with pytest.raises(OSError):
        save_abbreviation_library(library, tmp_path)
    assert path.read_bytes() == original


def test_repaired_file_is_not_replaced_by_a_stale_recovery_save(tmp_path):
    path = _write(tmp_path, {"abbreviations": "unavailable"})
    library = load_abbreviation_library(tmp_path)
    _write(tmp_path, {"abbreviations": [{"abbreviation": "mine", "expansion": "repaired"}]})
    repaired = path.read_bytes()
    with pytest.raises(OSError):
        save_abbreviation_library(library, tmp_path)
    assert path.read_bytes() == repaired


def test_mixed_library_keeps_usable_entries_and_can_save_twice(tmp_path):
    path = _write(
        tmp_path, {"abbreviations": [None, {"abbreviation": "mine", "expansion": "value"}]}
    )
    original = path.read_bytes()
    library = load_abbreviation_library(tmp_path)
    assert [a.expansion for a in library.abbreviations] == ["value"]
    save_abbreviation_library(library, tmp_path)
    library.add("next", "second")
    save_abbreviation_library(library, tmp_path)
    assert len(load_abbreviation_library(tmp_path).abbreviations) == 2
    (backup,) = tmp_path.glob("abbreviations.damaged-*.json")
    assert backup.read_bytes() == original
    assert set(json.loads(path.read_text(encoding="utf-8"))) == {"abbreviations", "version"}
