"""Every family installer reports its progress, and stops before changing anything when asked.

``installer/progress-report.isi`` is included by ``desktop-and-launch.isi``, which
every family installer includes, so each one picks it up with its next build.
Given ``/PROGRESSFILE="<path>"`` it writes ``stage=``, ``percent=`` and ``cancel=``
lines (read by :mod:`quill.core.updater.setup_progress`); with ``<path>.cancel``
beside it, the setup stops at Preparing to Install, before Restart Manager
closes a program or a file is copied.

The text checks run everywhere. The compiled probe, like
``test_components_page.py``, runs the real Pascal under Inno Setup 7 -- in CI,
or when ``QUILL_RUN_NATIVE_PROGRAMS=1`` asks for it.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import pytest

from quill.core.updater import setup_progress
from tests.unit.structure.test_components_page import _scripts, _with_includes

REPO = Path(__file__).resolve().parents[3]
REPORT = REPO / "installer" / "progress-report.isi"
FAMILY = REPO / "installer" / "desktop-and-launch.isi"

pytestmark = pytest.mark.timeout(600)


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


FAMILY_SCRIPTS = [
    pytest.param(script, id=script.relative_to(REPO).as_posix())
    for script in _scripts()
    if re.search(r'^\s*#include\s+"[^"]*desktop-and-launch\.isi"', _text(script), re.M)
]


def test_every_family_installer_is_covered() -> None:
    assert len(FAMILY_SCRIPTS) >= 19
    assert '#include "progress-report.isi"' in _text(FAMILY)


@pytest.mark.parametrize("script", FAMILY_SCRIPTS)
def test_each_installer_reports_progress(script: Path) -> None:
    expanded = _with_includes(script)
    assert "procedure FamilyReportProgress(" in expanded, script.name
    assert expanded.count("procedure FamilyReportProgress(") == 1, (
        f"{script.name} includes progress-report.isi twice"
    )


def test_the_fragment_writes_what_the_reader_reads() -> None:
    code = _text(REPORT)
    assert code.startswith("[Code]")
    assert "{param:PROGRESSFILE|}" in code
    for stage in ("preparing", "installing", "finishing", "done"):
        assert f"'{stage}'" in code
        parsed = setup_progress.parse_progress_file(f"stage={stage}\r\npercent=5\r\ncancel=no\r\n")
        assert parsed is not None and parsed.percent == 5
    # Replaced whole, in one step: a reader never sees half a file.
    assert "MoveFileExW@kernel32.dll stdcall" in code
    assert "FamilyMoveFileReplaceExisting = 1" in code
    # Cancel only at Preparing to Install, before anything is closed or copied.
    assert re.search(r"<event\('PrepareToInstall'\)>", code)
    assert "+ '.cancel'" in code
    assert "FamilyReportProgress('installing', 0, False)" in code


def test_a_first_install_can_ask_for_the_desktop_icon() -> None:
    code = _text(FAMILY)
    assert "{param:DESKTOPICON|no}" in code
    assert "FamilyHadIcon or" in code


# -- the real Pascal, compiled and run --------------------------------------------

_PROBE = """
#define AppName "Progress Probe"
#define FamilyLaunchExe "probe.txt"

[Setup]
AppId=QuillProgressProbe
AppName=Quill progress probe
AppVersion=1.0.0
DefaultDirName={{localappdata}}\\QuillProgressProbe
PrivilegesRequired=lowest
Compression=none
OutputDir={out}
OutputBaseFilename=progress-probe
Uninstallable=no
DisableDirPage=yes
DisableProgramGroupPage=yes

[Types]
Name: "full"; Description: "Full"
Name: "compact"; Description: "Compact"
Name: "custom"; Description: "Custom"; Flags: iscustom

[Components]
Name: "main"; Description: "Probe (required)"; Types: full compact custom; Flags: fixed
Name: "docs"; Description: "Documentation (User Guide)"; Types: full custom

[Files]
Source: "{payload}\\*"; DestDir: "{{app}}"; Components: main; Flags: ignoreversion

#include "{family}"

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var
  Answer: string;
begin
  if CurStep <> ssPostInstall then
    exit;
  if WantsDesktopIcon() then
    Answer := 'icon'
  else
    Answer := 'no icon';
  if WizardIsComponentSelected('docs') then
    Answer := Answer + #10 + 'docs'
  else
    Answer := Answer + #10 + 'no docs';
  if WizardForm.Visible then
    Answer := Answer + #10 + WizardForm.Caption;
  SaveStringToFile(ExpandConstant('{{param:PROBE|}}'), Answer, False);
end;
"""


@pytest.fixture(scope="module")
def probe(tmp_path_factory: pytest.TempPathFactory) -> Path:
    from tests.unit.native.compiled_harness import may_run_real_programs

    if not may_run_real_programs():
        pytest.skip("runs a compiled setup: CI only, or QUILL_RUN_NATIVE_PROGRAMS=1")
    if os.name != "nt":
        pytest.skip("Inno Setup is Windows-only")
    from scripts.build_windows_distribution import find_inno_setup_compiler

    iscc = find_inno_setup_compiler()
    if iscc is None:
        pytest.skip("Inno Setup 7 is not installed")
    root = tmp_path_factory.mktemp("progress probe")
    payload = root / "payload"
    payload.mkdir()
    for index in range(40):  # enough files for the copy to report several percents
        (payload / f"file{index:02}.bin").write_bytes(os.urandom(64 * 1024))
    script = root / "progress-probe.iss"
    script.write_text(
        _PROBE.format(out=root / "out", payload=payload, family=FAMILY), encoding="utf-8"
    )
    command = [str(iscc), "/Q", str(script)]
    done = subprocess.run(command, capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stdout[-4000:] + done.stderr[-4000:]
    return root / "out" / "progress-probe.exe"


def _run(setup: Path, tmp: Path, *extra: str) -> tuple[int, Path, Path, Path]:
    progress = tmp / "setup.progress"
    log = tmp / "setup log.txt"
    answer = tmp / "answer.txt"
    args = setup_progress.quiet_arguments(log=log, progress=progress, first_install=bool(extra))
    done = subprocess.run(
        [
            str(setup),
            *[a.replace('"', "") for a in args],
            f"/DIR={tmp / 'app'}",
            f"/PROBE={answer}",
        ],
        timeout=180,
        check=False,
    )
    return done.returncode, progress, log, answer


def test_a_quiet_install_reports_every_stage_and_ends_done(probe: Path, tmp_path: Path) -> None:
    code, progress, log, answer = _run(probe, tmp_path)
    assert code == 0
    report = setup_progress.parse_progress_file(progress.read_text(encoding="utf-8"))
    assert report == setup_progress.ProgressReport("done", 100, cancellable=False)
    # An update keeps what was there: no icon asked for, the default type's docs.
    assert answer.read_text(encoding="utf-8").split("\n") == ["no icon", "docs"]
    lines = log.read_text(encoding="utf-8-sig").splitlines()
    stages = [s for s in map(setup_progress.stage_for_line, lines) if s]
    assert stages[0] == setup_progress.PREPARING and stages[-1] == setup_progress.DONE
    assert setup_progress.APP in stages and setup_progress.FINISHING in stages


@pytest.mark.parametrize("log", ["updates/setup-Quill-Radio-Setup.log", "winget.log"])
def test_an_older_apps_update_shows_the_installing_page(
    probe: Path, tmp_path: Path, log: str
) -> None:
    # The exact arguments Quill Radio 4.0.1's own updater passes: no /PROGRESSFILE.
    answer = tmp_path / "answer.txt"
    (tmp_path / "updates").mkdir()
    args = ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/LOG={tmp_path / log}"]
    done = subprocess.run(
        [str(probe), *args, f"/DIR={tmp_path / 'app'}", f"/PROBE={answer}"],
        timeout=180,
        check=False,
    )
    assert done.returncode == 0
    shown = answer.read_text(encoding="utf-8").split("\n")[2:]
    assert shown == (["Updating Progress Probe"] if log.startswith("updates") else [])


def test_a_first_install_takes_the_owners_defaults(probe: Path, tmp_path: Path) -> None:
    code, _progress, _log, answer = _run(probe, tmp_path, "first")
    assert code == 0
    assert answer.read_text(encoding="utf-8").split("\n") == ["icon", "no docs"]


def test_a_cancel_left_beside_the_file_stops_before_anything_changes(
    probe: Path, tmp_path: Path
) -> None:
    (tmp_path / "setup.progress.cancel").write_text("cancel\n", encoding="ascii")
    code, progress, log, answer = _run(probe, tmp_path)
    assert code == 7
    assert not (tmp_path / "app").exists()
    assert not answer.exists()
    lines = log.read_text(encoding="utf-8-sig").splitlines()
    assert any("PrepareToInstall failed" in line for line in lines)
    assert not any("Starting the installation process" in line for line in lines)
    assert setup_progress.parse_progress_file(progress.read_text(encoding="utf-8")).stage == "done"
    sentence = setup_progress.exit_sentence(
        "Progress Probe", "1.0.0", code, log_lines=lines, cancelled=True
    )
    assert sentence == (
        "Progress Probe 1.0.0 was not installed: you cancelled it before anything was changed."
    )
