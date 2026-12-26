"""QUILL Scan 1.2.0 to 1.3.0 by "Install and restart": the update must stay put.

Scan 1.1.1 to 1.2.0 shipped one-click updates, and those copies are frozen: what
they do can only be answered on the 1.3.0 side. Read from their tag
(``quill-quillscan-v1.2.0-build.1``; the health-check half of
``quill/core/self_update.py`` and all of ``quill/core/updater/apply.py`` and
``apply_script.py`` are unchanged since), a 1.2.0 copy:

* is a PyInstaller exe, so ``__main__`` has no module name and
  ``running_app_key()`` falls back to ``"quill"`` -- which has an updater
  profile, so **the health check is armed**;
* writes ``apply-pending.json`` (app ``quill``, to ``1.3.0-build.1``) into
  ``app_data_dir() / "updates"``: QUILL's own ``%APPDATA%\\Quill\\updates`` when
  installed, the copy's ``data\\updates`` when portable;
* has the helper wait 120 one-second rounds for ``started-1.3.0-build.1.ok``
  there, then try to undo. An installed copy "undoes" with whatever installer
  *QUILL's* books keep: when QUILL has updated itself lately, the helper stops
  Scan, silently reinstalls QUILL's own version, and QUILL then says its update
  to 1.3.0 did not start. With no QUILL books it leaves Scan be. A portable
  copy's swap always falls back to copying in place (its log is inside the
  folder being moved), so it has nothing to go back to and stays.

Nothing in Scan before 1.3.0 ever wrote that marker. These tests rebuild the
helper exactly as 1.2.0 builds it, run it for real for a portable copy (a short
wait instead of two minutes, as ``tests/unit/core/test_update_helper_runs.py``
does), and show that Scan 1.3.0's start answers it -- and what happened
without that answer.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

from quill.apps import scan_help_commands as shc
from quill.core import self_update as su
from quill.core.runtime_apps import frozen_app_key
from quill.core.updater import apply

ROOT = Path(__file__).resolve().parents[3]
NEW = "1.3.0-build.1"  # what 1.2.0 reads off the tag quill-quillscan-v1.3.0-build.1
OLD = "1.2.0+1"  # what 1.2.0's quill-app-version.ini says
PYTHONW = Path(sys.executable).with_name("pythonw.exe")
WAIT = 8  # seconds the health check waits here (120 in the field, as 1.2.0 builds it)


def _as_1_2_0_builds_it(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    *,
    portable: bool,
    data_dir: Path,
) -> dict[str, object]:
    """Run today's ``begin_self_update`` the way frozen 1.2.0 runs it: identity
    ``quill`` (no module name), no Authenticode check (1.2.0 had none)."""
    install = tmp_path / "QUILL Scan"
    install.mkdir(parents=True, exist_ok=True)
    (install / "QuillScan.exe").write_bytes(b"1.2.0")
    (install / "quill-app-version.ini").write_text(
        "[app]\nversion=1.2.0\nversion_build=1.2.0+1\n", encoding="ascii"
    )
    if portable:
        (install / "data").mkdir(exist_ok=True)
    monkeypatch.setattr(su, "install_root_and_exe", lambda: (install, install / "QuillScan.exe"))
    monkeypatch.setattr(su, "running_app_key", lambda: "quill")
    staged = data_dir / "updates" / "staging" / "QuillScan"
    monkeypatch.setattr(
        "quill.core.updater.update_trust.verified_update",
        lambda *a, **k: staged if portable else None,
    )
    captured: dict[str, object] = {"install": install}
    monkeypatch.setattr(
        su, "write_and_launch_helper", lambda script, folder: captured.update(script=script)
    )
    name = "QuillScan-Portable-1.3.0-amd64.zip" if portable else "QuillScan-Setup-1.3.0-x64os.exe"
    download = tmp_path / "downloads" / name
    download.parent.mkdir(parents=True, exist_ok=True)
    download.write_bytes(b"new")
    su.begin_self_update(
        download_path=download, portable=portable, app_data_dir=data_dir, pid=7, version=NEW
    )
    return captured


def _quill_books(updates: Path) -> Path:
    """QUILL has updated itself on this computer and keeps its installer."""
    kept = updates / "rollback" / "Quill-Setup-1.0.4.exe"
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_bytes(b"QUILL 1.0.4")
    (updates / "rollback" / "rollback-state.json").write_text(
        json.dumps({"version": 1, "installed": {"version": "1.0.4", "setup": str(kept)}}),
        encoding="utf-8",
    )
    return kept


# -- what 1.2.0 arms ------------------------------------------------------------------


def test_installed_1_2_0_arms_a_two_minute_check_on_quills_folder(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    quill_data = tmp_path / "AppData" / "Roaming" / "Quill"
    kept = _quill_books(quill_data / "updates")
    built = _as_1_2_0_builds_it(monkeypatch, tmp_path, portable=False, data_dir=quill_data)
    script = str(built["script"])
    marker = apply.started_marker(quill_data / "updates", NEW)
    assert f'if exist "{marker}" goto :healthy' in script
    assert "if %HEALTH% LSS 120 goto :healthloop" in script  # two minutes in the field
    # The hazard: the "undo" is QUILL's own installer, not Scan 1.2.0's.
    assert str(kept) in script
    pending = json.loads(apply.pending_path(quill_data / "updates").read_text("utf-8"))
    assert pending["app"] == "quill" and pending["to"] == NEW


def test_scan_1_3_0_answers_it_without_touching_quills_books(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    quill_data = tmp_path / "AppData" / "Roaming" / "Quill"
    updates = quill_data / "updates"
    kept = _quill_books(updates)
    _as_1_2_0_builds_it(monkeypatch, tmp_path, portable=False, data_dir=quill_data)
    books = (updates / "rollback" / "rollback-state.json").read_text("utf-8")

    monkeypatch.setattr("quill.core.paths.app_data_dir", lambda: quill_data)
    monkeypatch.setattr("quill.io.scanning.scan_paths.portable_data", lambda: None)
    shc.confirm_update_start("1.3.0+1", lambda _text: None)  # Scan 1.3.0's own version

    assert apply.started_marker(updates, NEW).is_file()
    assert not apply.pending_path(updates).exists()
    assert kept.read_bytes() == b"QUILL 1.0.4"
    assert (updates / "rollback" / "rollback-state.json").read_text("utf-8") == books


def test_the_marker_is_only_for_scans_own_update(tmp_path: Path) -> None:
    """A QUILL update of the same number is not Scan's to confirm."""
    updates = tmp_path / "updates"
    apply.record_pending(
        updates,
        app_key="quill",
        from_version="1.2.0",
        to_version=NEW,
        setup=tmp_path / "Quill-Setup-1.3.0.exe",
    )
    assert not apply.mark_started_only(updates, "1.3.0+1", setup_prefix="QuillScan")
    assert not apply.started_marker(updates, NEW).exists()
    # ...nor an update to another build of Scan.
    apply.record_pending(
        updates,
        app_key="quill",
        from_version="1.2.0",
        to_version="1.3.0-build.2",
        setup=tmp_path / "QuillScan-Setup-1.3.0-x64os.exe",
    )
    assert not apply.mark_started_only(updates, "1.3.0+1", setup_prefix="QuillScan")


def test_a_portable_start_settles_the_update_in_its_own_folder(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    data = tmp_path / "QUILL Scan" / "data"
    data.mkdir(parents=True)
    _as_1_2_0_builds_it(monkeypatch, tmp_path, portable=True, data_dir=data)
    monkeypatch.setattr("quill.core.paths.app_data_dir", lambda: data)
    monkeypatch.setattr("quill.io.scanning.scan_paths.portable_data", lambda: data)
    said: list[str] = []
    shc.confirm_update_start("1.3.0+1", said.append)
    assert apply.started_marker(data / "updates", NEW).is_file()
    assert not apply.pending_path(data / "updates").exists()
    assert said == []  # a good update says nothing


# -- 1.3.0 and later no longer arm QUILL's check --------------------------------------


def test_a_frozen_scan_is_scan_and_quill_exe_is_quill() -> None:
    assert frozen_app_key(r"C:\Program Files\QUILL Scan\QuillScan.exe") == "quillscan"
    assert frozen_app_key(r"C:\Program Files\Quill\quill.exe") == "quill"


def test_scan_1_3_0_updates_as_itself(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """1.3.0 to the next: the check is armed under Scan's own name, never QUILL's,
    and QUILL's kept installer is never the undo.

    Since 1.3.0 Scan is on the signed v2 feed and has an updater profile, so its
    own updates get the family's health check, as every channel app's do. That
    is safe because Scan's start answers it (``confirm_update_start``, tested
    above): the marker is written for an update whose installer is QuillScan-.
    """
    quill_data = tmp_path / "Quill"
    kept = _quill_books(quill_data / "updates")
    install = tmp_path / "QUILL Scan"
    install.mkdir()
    exe = install / "QuillScan.exe"
    exe.write_bytes(b"1.3.0")
    monkeypatch.setattr(su, "main_module", lambda: "")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(exe))
    monkeypatch.setattr(su, "launcher_exe", lambda: None)
    assert su.running_app_key() == "quillscan"
    monkeypatch.setattr("quill.core.updater.update_trust.verified_update", lambda *a, **k: None)
    captured: dict[str, str] = {}
    monkeypatch.setattr(su, "write_and_launch_helper", lambda s, f: captured.update(script=s))
    setup = tmp_path / "QuillScan-Setup-1.4.0-x64os.exe"
    setup.write_bytes(b"new")
    su.begin_self_update(
        download_path=setup, portable=False, app_data_dir=quill_data, pid=7, version="1.4.0-build.1"
    )
    script = captured["script"]
    assert ":healthloop" in script  # Scan's own check, waiting for Scan's marker
    assert apply.started_marker(quill_data / "updates", "1.4.0-build.1").name in script
    assert str(kept) not in script  # QUILL's kept installer is never Scan's undo
    pending = json.loads(apply.pending_path(quill_data / "updates").read_text("utf-8"))
    assert pending["app"] == "quillscan"
    # ...and 1.4.0, starting, clears its note.
    assert apply.mark_started_only(quill_data / "updates", "1.4.0+1", setup_prefix="QuillScan")
    assert not apply.pending_path(quill_data / "updates").exists()


# -- the helper, run for real (portable) ----------------------------------------------

_APP = """
import json, pathlib, sys
here = pathlib.Path(__file__).resolve().parent
cfg = json.loads((here / "behaviour.json").read_text(encoding="utf-8"))
with open(cfg["log"], "a", encoding="utf-8") as log:
    log.write(cfg["version"] + "\\n")
if cfg["confirms"]:
    sys.path.insert(0, cfg["root"])
    data = here / "data"
    from quill.core.paths import confine_app_data_dir
    from quill.io.scanning import scan_paths
    confine_app_data_dir(lambda: data)
    scan_paths.portable_data = lambda: data
    from quill.apps.scan_help_commands import confirm_update_start
    confirm_update_start(cfg["version"], lambda text: None)
"""


def _copy(folder: Path, version: str, launches: Path, *, confirms: bool) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "app.py").write_text(_APP, encoding="utf-8")
    behaviour = {"version": version, "log": str(launches), "confirms": confirms, "root": str(ROOT)}
    (folder / "behaviour.json").write_text(json.dumps(behaviour), encoding="utf-8")
    (folder / "data").mkdir(exist_ok=True)


def _run_portable(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, *, confirms: bool) -> list[str]:
    if sys.platform != "win32" or not PYTHONW.is_file():
        pytest.skip("the helper is a Windows batch file run with pythonw.exe")
    install = tmp_path / "QUILL Scan"
    data = install / "data"
    launches = tmp_path / "launches.txt"
    _copy(install, OLD, launches, confirms=False)
    (data / "scanner.json").write_text('{"scanner": "mine"}', encoding="utf-8")
    staged = data / "updates" / "staging" / "QuillScan"
    _copy(staged, "1.3.0+1", launches, confirms=confirms)
    gone = subprocess.Popen([str(PYTHONW), "-c", "pass"])
    gone.wait(timeout=30)
    captured = _as_1_2_0_builds_it(monkeypatch, tmp_path, portable=True, data_dir=data)
    script = str(captured["script"])
    assert "if %HEALTH% LSS 120 goto :healthloop" in script
    script = script.replace("LSS 120 goto :healthloop", f"LSS {WAIT} goto :healthloop")
    script = script.replace("PID eq 7", f"PID eq {gone.pid}").replace('" 7 "', f'" {gone.pid} "')
    exe = install / "QuillScan.exe"
    app = install / "app.py"
    script = script.replace(f'start "" "{exe}"', f'start "" "{PYTHONW}" "{app}"')
    bat = tmp_path / "helper" / "apply-update.bat"
    bat.parent.mkdir()
    bat.write_text(script, encoding="utf-8")
    subprocess.run(
        ["cmd.exe", "/c", str(bat)],
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        timeout=180,
        check=False,
    )
    want = 1
    deadline = time.monotonic() + 60
    seen: list[str] = []
    while time.monotonic() < deadline:
        seen = launches.read_text("utf-8").split() if launches.exists() else []
        if len(seen) >= want:
            break
        time.sleep(0.2)
    time.sleep(1)
    assert (install / "data" / "scanner.json").read_text("utf-8") == '{"scanner": "mine"}'
    return launches.read_text("utf-8").split() if launches.exists() else []


@pytest.mark.timeout(300)
def test_without_the_answer_a_portable_copy_waits_and_cannot_undo(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """What a portable copy met without the answer. Its helper log sits inside
    the copy (``data\\updates``), held open by the ``move`` that would swap the
    folders, so the swap always falls back to copying in place: no
    ``.previous`` is kept, the two minutes run out, and the helper cannot go
    back. The update stays -- by luck, not by design."""
    assert _run_portable(monkeypatch, tmp_path, confirms=False) == ["1.3.0+1"]
    install = tmp_path / "QUILL Scan"
    assert json.loads((install / "behaviour.json").read_text("utf-8"))["version"] == "1.3.0+1"
    log = (install / "data" / "updates" / "apply-update.log").read_text("utf-8", errors="replace")
    assert "copying in place instead" in log
    assert f"{NEW} did not start in time" in log
    assert "could not go back" in log


@pytest.mark.timeout(300)
def test_scan_1_3_0_answers_and_the_portable_update_stays(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    assert _run_portable(monkeypatch, tmp_path, confirms=True) == ["1.3.0+1"]
    install = tmp_path / "QUILL Scan"
    assert json.loads((install / "behaviour.json").read_text("utf-8"))["version"] == "1.3.0+1"
    assert not apply.result_path(install / "data" / "updates").exists()
    log = (install / "data" / "updates" / "apply-update.log").read_text("utf-8", errors="replace")
    assert f"{NEW} started" in log


def test_quills_own_update_still_keeps_quills_undo(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The guard that keeps Scan off QUILL's books leaves QUILL's own undo alone."""
    quill_data = tmp_path / "Quill"
    kept = _quill_books(quill_data / "updates")
    install = tmp_path / "QUILL app"
    install.mkdir()
    monkeypatch.setattr(su, "install_root_and_exe", lambda: (install, install / "quill.exe"))
    monkeypatch.setattr(su, "running_app_key", lambda: "quill")
    monkeypatch.setattr("quill.core.updater.update_trust.verified_update", lambda *a, **k: None)
    captured: dict[str, str] = {}
    monkeypatch.setattr(su, "write_and_launch_helper", lambda s, f: captured.update(script=s))
    setup = tmp_path / "Quill-Setup-1.0.5-x64os.exe"
    setup.write_bytes(b"new")
    su.begin_self_update(
        download_path=setup, portable=False, app_data_dir=quill_data, pid=7, version="1.0.5"
    )
    assert ":healthloop" in captured["script"]
    assert str(kept) in captured["script"]
