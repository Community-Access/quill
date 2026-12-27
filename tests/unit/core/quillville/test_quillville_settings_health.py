"""QuillVille's own settings, and the Check the Family report."""

from __future__ import annotations

import json
from pathlib import Path

from quillville_fakes import entry

from quill.core.quillville.health import app_health, health_report
from quill.core.quillville.local import LocalInstall, UninstallEntry
from quill.core.quillville.settings import (
    DEFAULT_INTERVAL_HOURS,
    QuillVilleSettings,
    load_settings,
    mark_seen,
    new_app_keys,
    save_settings,
    settings_path,
)


def test_defaults() -> None:
    settings = QuillVilleSettings()
    assert settings.check_automatically is True
    assert settings.check_interval_hours == DEFAULT_INTERVAL_HOURS == 12
    assert settings.install_automatically is False
    assert settings.seen_app_keys == []
    assert settings.last_checked == ""


def test_round_trip(tmp_path: Path) -> None:
    settings = QuillVilleSettings(
        check_automatically=False,
        check_interval_hours=24,
        install_automatically=True,
        seen_app_keys=["radio", "cast"],
        last_checked="2026-12-09T10:00:00Z",
    )
    save_settings(tmp_path, settings)
    raw = json.loads(settings_path(tmp_path).read_text(encoding="utf-8"))
    assert raw["schema_version"] == 1
    loaded = load_settings(tmp_path)
    assert loaded.check_automatically is False
    assert loaded.check_interval_hours == 24
    assert loaded.install_automatically is True
    assert loaded.seen_app_keys == ["cast", "radio"]
    assert loaded.last_checked == "2026-12-09T10:00:00Z"


def test_each_field_is_checked_on_its_own(tmp_path: Path) -> None:
    settings_path(tmp_path).write_text(
        json.dumps({
            "check_automatically": "yes",
            "check_interval_hours": 99999,
            "install_automatically": 1,
            "seen_app_keys": ["radio", "../x", 3],
            "last_checked": 5,
        }),
        encoding="utf-8",
    )
    loaded = load_settings(tmp_path)
    assert loaded.check_automatically is True
    assert loaded.check_interval_hours == 168
    assert loaded.install_automatically is False
    assert loaded.seen_app_keys == ["radio"]
    assert loaded.last_checked == ""


def test_a_damaged_file_is_defaults(tmp_path: Path) -> None:
    settings_path(tmp_path).write_text("{broken", encoding="utf-8")
    assert load_settings(tmp_path).check_automatically is True


def test_a_newer_file_is_never_written_back(tmp_path: Path) -> None:
    settings_path(tmp_path).write_text(
        json.dumps({"schema_version": 9, "future": "kept"}), encoding="utf-8"
    )
    loaded = load_settings(tmp_path)
    assert loaded.read_only
    save_settings(tmp_path, loaded)
    assert json.loads(settings_path(tmp_path).read_text(encoding="utf-8"))["future"] == "kept"


def test_new_marker_until_seen() -> None:
    # offered_app_keys set: seeded already, so an app offered and not seen is new.
    settings = QuillVilleSettings(seen_app_keys=["radio"], offered_app_keys=["radio"])
    assert new_app_keys(settings, frozenset({"radio", "beacon"})) == frozenset({"beacon"})
    assert mark_seen(settings, {"beacon"})
    assert new_app_keys(settings, frozenset({"radio", "beacon"})) == frozenset()
    assert not mark_seen(settings, {"beacon"})


# -- health ------------------------------------------------------------------------


def test_a_healthy_install(tmp_path: Path) -> None:
    local = LocalInstall(
        "radio",
        "installed",
        tmp_path,
        tmp_path / "QuillRadio.exe",
        "3.0.4",
        uninstall=UninstallEntry("Quill Radio 3.0.4", str(tmp_path), "3.0.4", "", "HKCU"),
        runtime_registered=True,
        running=False,
    )
    health = app_health(entry(), local)
    assert health.ok
    assert "Launcher: present (QuillRadio.exe)" in health.lines
    assert "Shared runtime: registered" in health.lines
    assert "Installed for: this user" in health.lines


def test_problems_are_named_with_what_to_do(tmp_path: Path) -> None:
    local = LocalInstall("radio", "installed", tmp_path, None, "3.0.4", runtime_registered=False)
    report = health_report(
        [entry(), entry(key="weather")],
        {"radio": local},
        quillville_version="1.0.0",
        generated_at="2026-12-09 10:00",
    )
    assert report.startswith("QuillVille 1.0.0: Check the Family\nChecked: 2026-12-09 10:00\n")
    assert "2 problems found." in report
    assert "Quill Radio's launcher is missing. Repair it." in report
    assert "Quill Weather" not in report  # not installed, not listed
    assert "What to do:" in report


def test_nothing_installed() -> None:
    report = health_report([entry()], {}, quillville_version="1.0.0")
    assert "No QUILL apps are installed on this computer." in report


def test_quill_carries_its_own_runtime(tmp_path: Path) -> None:
    quill = entry(key="quill")
    local = LocalInstall("quill", "installed", tmp_path, tmp_path / "QuillQuill.exe", "1.0.0")
    health = app_health(quill, local)
    assert health.ok
    assert "Shared runtime: not used (carries its own)" in health.lines
