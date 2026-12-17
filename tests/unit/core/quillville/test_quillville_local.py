"""What is on this computer, read from a fake one (no registry, no processes)."""

from __future__ import annotations

from pathlib import Path

import pytest
from quillville_fakes import FakeComputer, entry

from quill.core.quillville.catalog import AppEntry
from quill.core.quillville.local import (
    UninstallEntry,
    display_name_matches,
    find_launcher,
    probe_running,
    resolve_all,
    resolve_local,
)


@pytest.mark.parametrize(
    ("display", "wanted", "matches"),
    [
        ("Quill Radio 3.0.4", "Quill Radio", True),
        ("Quill Radio", "Quill Radio", True),
        ("quill radio 3.0.4", "Quill Radio", True),
        ("Quill Radio Pro 2.0", "Quill Radio", False),
        ("Quill Radios", "Quill Radio", False),
        ("QUILL Lite 1.1.2", "QUILL", False),
        ("QUILL for All 1.0.0", "QUILL for All", True),
        ("Anything", "", False),
    ],
)
def test_display_name_matching(display: str, wanted: str, matches: bool) -> None:
    assert display_name_matches(display, wanted) is matches


def test_an_installed_app_is_found_by_its_uninstall_key(
    computer: FakeComputer, radio: AppEntry, tmp_path: Path
) -> None:
    folder = tmp_path / "Programs" / "Quill Radio"
    computer.add_file(folder / "QuillRadio.exe")
    computer.entries = [
        UninstallEntry("Other App 1.0", str(tmp_path / "Other"), "1.0"),
        UninstallEntry(
            "Quill Radio 3.0.4", str(folder), "3.0.4", f'"{folder}\\unins000.exe"', "HKCU", "64"
        ),
    ]
    computer.registrations = {"radio"}
    found = resolve_local(radio, computer.env())
    assert found.kind == "installed"
    assert found.folder == folder
    assert found.launcher == folder / "QuillRadio.exe"
    assert found.version == "3.0.4"
    assert found.runtime_registered
    assert found.uninstall is not None and found.uninstall.hive == "HKCU"


def test_hkcu_wins_over_hklm(computer: FakeComputer, radio: AppEntry, tmp_path: Path) -> None:
    computer.entries = [
        UninstallEntry("Quill Radio 3.0.0", str(tmp_path / "machine"), "3.0.0", "", "HKLM", "64"),
        UninstallEntry("Quill Radio 3.0.4", str(tmp_path / "user"), "3.0.4", "", "HKCU", "64"),
    ]
    assert resolve_local(radio, computer.env()).version == "3.0.4"


def test_a_launcher_outside_the_folder_is_never_used(
    computer: FakeComputer, radio: AppEntry, tmp_path: Path
) -> None:
    folder = tmp_path / "Quill Radio"
    computer.add_file(tmp_path / "QuillRadio.exe")  # beside the folder, not in it
    computer.entries = [UninstallEntry("Quill Radio 3.0.4", str(folder), "3.0.4")]
    found = resolve_local(radio, computer.env())
    assert found.kind == "installed"
    assert found.launcher is None


def test_find_launcher_tries_aliases_inside_the_folder_only(
    computer: FakeComputer, tmp_path: Path
) -> None:
    app = entry(launcher_aliases=["Quill Radio.exe"])
    computer.add_file(tmp_path / "Quill Radio.exe")
    assert find_launcher(app, tmp_path, computer.env()) == tmp_path / "Quill Radio.exe"
    assert find_launcher(app, tmp_path / "elsewhere", computer.env()) is None


def test_a_runtime_registration_finds_a_renamed_install(
    computer: FakeComputer, radio: AppEntry, tmp_path: Path
) -> None:
    folder = tmp_path / "Renamed"
    computer.add_file(folder / "QuillRadio.exe")
    computer.markers[folder] = "3.0.4+2"
    computer.entries = [UninstallEntry("Some Other Name 1", str(folder), "1")]
    computer.registrations = {"radio"}
    found = resolve_local(radio, computer.env())
    assert found.kind == "installed"
    assert found.version == "3.0.4+2"


def test_registered_without_a_folder_is_said_so(computer: FakeComputer, radio: AppEntry) -> None:
    computer.registrations = {"radio"}
    found = resolve_local(radio, computer.env())
    assert found.kind == "registered"
    assert found.installed and found.launcher is None


def test_a_portable_sibling_folder_is_found(computer: FakeComputer, radio: AppEntry) -> None:
    assert computer.quillville_dir is not None
    sibling = computer.quillville_dir.parent / "QuillRadio"
    computer.add_file(sibling / "QuillRadio.exe")
    computer.markers[sibling] = "3.0.4"
    found = resolve_local(radio, computer.env())
    assert found.kind == "portable"
    assert found.folder == sibling
    assert found.version == "3.0.4"


def test_nothing_is_not_installed(computer: FakeComputer, radio: AppEntry) -> None:
    found = resolve_local(radio, computer.env())
    assert found.kind == "none" and not found.installed


def test_running_is_read_from_the_slot(computer: FakeComputer, radio: AppEntry) -> None:
    computer.held_slots["radio"] = True
    assert probe_running(radio, computer.env()) is True
    computer.held_slots["radio"] = False
    assert probe_running(radio, computer.env()) is False


def test_quill_uses_the_unnamed_slot(computer: FakeComputer) -> None:
    quill = entry(key="quill", ipc_slot="")
    computer.held_slots[""] = True
    assert probe_running(quill, computer.env()) is True


def test_lite_and_studio_use_their_mutex(computer: FakeComputer) -> None:
    lite = entry(key="quilllite", ipc_slot="")
    computer.held_mutexes["QuillLite"] = True
    assert probe_running(lite, computer.env()) is True
    studio = entry(key="studio", ipc_slot="")
    assert probe_running(studio, computer.env()) is None  # the fake cannot tell


def test_an_app_with_no_readable_guard_cannot_be_told(computer: FakeComputer) -> None:
    cast = entry(key="cast", ipc_slot="")
    assert probe_running(cast, computer.env()) is None


def test_resolve_all_reads_the_registry_once(computer: FakeComputer, tmp_path: Path) -> None:
    calls = {"entries": 0}

    def entries() -> list[UninstallEntry]:
        calls["entries"] += 1
        return [UninstallEntry("Quill Radio 3.0.4", str(tmp_path), "3.0.4")]

    from dataclasses import replace

    env = replace(computer.env(), uninstall_entries=entries)
    apps = [entry(), entry(key="weather")]
    found = resolve_all(apps, env)
    assert calls["entries"] == 1
    assert found["radio"].kind == "installed"
    assert found["weather"].kind == "none"


def test_a_broken_registry_is_no_installs_not_a_crash(computer: FakeComputer) -> None:
    from dataclasses import replace

    def broken() -> list[UninstallEntry]:
        raise OSError("registry unavailable")

    env = replace(computer.env(), uninstall_entries=broken)
    assert resolve_all([entry()], env)["radio"].kind == "none"


def test_the_legacy_studio_name_still_matches(computer: FakeComputer, tmp_path: Path) -> None:
    studio = entry(key="studio", uninstall_display_name="QUILL Studio")
    computer.entries = [UninstallEntry("QUILL Audio Studio 2.0.0", str(tmp_path), "2.0.0")]
    assert resolve_local(studio, computer.env()).version == "2.0.0"
