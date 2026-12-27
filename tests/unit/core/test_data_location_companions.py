"""QUILL Lite's and QUILL Scan's own folders follow the family's chosen Data Folder.

Pointing the family at a OneDrive folder used to leave both behind. Now each
companion's settings live in a subfolder of a chosen Data Folder and a move
carries them there and back, while what belongs to this computer (recovery,
logs, the scanner) stays put.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core import data_location, data_location_companions
from quill.core.data_location_companions import Companion, companion_moves


def _companion(local: Path) -> Companion:
    return Companion("quilllite", "QUILL Lite", "QuillLite", lambda: local, frozenset({"recovery"}))


def _fill(folder: Path) -> None:
    (folder / "recovery").mkdir(parents=True)
    (folder / "recovery" / "slot.txt").write_text("unsaved", encoding="utf-8")
    (folder / "settings.json").write_text('{"theme": "dark"}', encoding="utf-8")
    (folder / "abbreviations.json").write_text("{}", encoding="utf-8")


def test_moving_to_a_chosen_folder_takes_the_settings_and_leaves_this_computer(
    tmp_path: Path,
) -> None:
    local = tmp_path / "Local" / "QuillLite"
    _fill(local)
    chosen = tmp_path / "OneDrive" / "QUILL"
    [move] = companion_moves(None, chosen, (_companion(local),))
    assert move.source == local and move.target == chosen / "QuillLite"
    assert move.names == ("abbreviations.json", "settings.json")


def test_moving_back_returns_them_to_the_usual_place(tmp_path: Path) -> None:
    local = tmp_path / "Local" / "QuillLite"
    chosen = tmp_path / "OneDrive" / "QUILL"
    _fill(chosen / "QuillLite")
    [move] = companion_moves(chosen, None, (_companion(local),))
    assert move.target == local and "recovery" not in move.names


def test_a_companion_that_does_not_follow_is_left_alone(tmp_path: Path) -> None:
    portable = Companion("quillscan", "QUILL Scan", "QUILL Scan", lambda: None, frozenset())
    assert companion_moves(None, tmp_path / "chosen", (portable,)) == []


def test_a_data_folder_move_carries_the_companions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    current = tmp_path / "Roaming" / "Quill"
    current.mkdir(parents=True)
    (current / "settings.json").write_text("{}", encoding="utf-8")
    local = tmp_path / "Local" / "QuillLite"
    _fill(local)
    target = tmp_path / "OneDrive" / "QUILL"
    saved: list[tuple[str, object]] = []
    monkeypatch.setattr(
        data_location,
        "_companion_moves",
        lambda family: companion_moves(None, family, (_companion(local),)),
    )
    monkeypatch.setattr(data_location, "resolve_target", lambda _mode, path=None: target)
    monkeypatch.setattr(
        data_location.storage_mode,
        "save_storage_mode",
        lambda mode, path=None: saved.append((mode, path)),
    )
    leftovers = data_location._change_location(current, target, "custom")
    assert leftovers == []
    assert saved == [("custom", target)]
    assert json.loads((target / "QuillLite" / "settings.json").read_text()) == {"theme": "dark"}
    assert (target / "settings.json").is_file()
    assert not (local / "settings.json").exists()
    assert (local / "recovery" / "slot.txt").is_file()  # this computer's, never moved


def test_lite_reads_its_settings_from_the_chosen_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.lite import paths as lite_paths

    monkeypatch.delenv("QUILL_LITE_DATA_DIR", raising=False)
    monkeypatch.delenv("QUILL_PORTABLE", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    chosen = tmp_path / "OneDrive" / "QUILL"
    monkeypatch.setattr(data_location_companions, "family_custom_dir", lambda: chosen)
    assert lite_paths.data_dir() == chosen / "QuillLite"
    assert lite_paths.local_dir() == tmp_path / "Local" / "QuillLite"
    assert lite_paths.recovery_dir().parent == tmp_path / "Local" / "QuillLite"
    assert lite_paths.instance_marker_path().parent == tmp_path / "Local" / "QuillLite"
    monkeypatch.setattr(data_location_companions, "family_custom_dir", lambda: None)
    assert lite_paths.data_dir() == tmp_path / "Local" / "QuillLite"


def test_scan_keeps_this_computers_files_local(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.io.scanning import scan_paths

    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    chosen = tmp_path / "OneDrive" / "QUILL"
    monkeypatch.setattr(data_location_companions, "family_custom_dir", lambda: chosen)
    settings = scan_paths.config_dir() / "scanner.json"
    assert settings.parent == chosen / "QUILL Scan"
    local = tmp_path / "Roaming" / "QUILL Scan"
    assert scan_paths.machine_file(settings, "scanner.json") == local / "scanner.json"
    assert scan_paths.logs_dir() == local / "logs"
    elsewhere = tmp_path / "test" / "scanner.json"
    assert scan_paths.machine_file(elsewhere, "phone.json") == tmp_path / "test" / "phone.json"


def test_the_test_suites_data_folder_never_moves_a_companion(quill_data_dir: Path) -> None:
    assert data_location_companions.dev_override_active()
    assert data_location._companion_moves(Path("C:/somewhere")) == []
    assert data_location_companions.family_custom_dir() is None
