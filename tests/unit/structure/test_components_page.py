"""No installer shows the Select Components page; the documentation is a real checkbox.

Inno Setup draws the Select Components page as a custom check list that a
screen reader reads as "not checked" whatever its state -- the same control
``test_installer_accessible_checkboxes.py`` keeps out of ``[Tasks]``. A tester
met it as a "Shared QuillVille runtime" row that was checked, deaf to Space and
announced as an ordinary box, so it sounded broken; the optional Documentation
row beside it read no better.

``installer/components-as-tasks.isi`` (included by ``installer/shared-runtime.iss``
and by every installer with a ``[Components]`` section that does not carry the
runtime) therefore skips the page in every installer. The fixed rows -- the
runtime and the app -- stay always installed, and the one optional row, the
documentation, becomes a native checkbox on the Additional Tasks page, starting
from the selection Inno already made (the default type on a first install, the
previous install's choice on an upgrade). QuillVille runs an app's setup quietly
since 2026-12-29 (``install_handoff.py``), passing ``/TYPE=compact`` on a first
install so the documentation stays out, and the same pages only when Options,
Show Each Installer's Full Setup Window, is on; the silent updater never builds
the box and keeps the same selection.

The text checks run everywhere. The compiled probe, like
``test_shared_runtime_channel_compiled.py``, runs the real Pascal under Inno
Setup 7 -- in CI, or when ``QUILL_RUN_NATIVE_PROGRAMS=1`` asks for it.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from quill.core.updater.runtime_slots import PYTHON_MAJOR

REPO = Path(__file__).resolve().parents[3]
FRAGMENT = REPO / "installer" / "shared-runtime.iss"
TASKS_FRAGMENT = REPO / "installer" / "components-as-tasks.isi"
FAMILY_FRAGMENT = REPO / "installer" / "desktop-and-launch.isi"

pytestmark = pytest.mark.timeout(600)


def _scripts() -> list[Path]:
    return sorted([*REPO.glob("standalone/*/installer/*.iss"), *REPO.glob("installer/*.iss")])


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig", errors="replace")


def _with_includes(script: Path) -> str:
    """The script and every file it ``#include``s, nested includes too."""
    seen: set[Path] = set()
    parts: list[str] = []
    pending = [script.resolve()]
    while pending:
        path = pending.pop()
        if path in seen or not path.is_file():
            continue
        seen.add(path)
        text = _text(path)
        parts.append(text)
        for name in re.findall(r'^\s*#include\s+"([^"]+)"', text, re.M):
            pending.append((path.parent / name.replace("\\", "/")).resolve())
    return "\n".join(parts)


def _components(script: Path) -> list[tuple[str, str, bool]]:
    """(name, description, fixed) for each row of the script's [Components]."""
    match = re.search(r"^\[Components\]\s*$(.*?)(?=^\[|\Z)", _text(script), re.M | re.S)
    if not match:
        return []
    rows = []
    for line in match.group(1).splitlines():
        if not line.startswith("Name:"):
            continue
        name = re.search(r'Name:\s*"([^"]+)"', line)
        description = re.search(r'Description:\s*"([^"]*)"', line)
        flags = re.search(r"Flags:\s*([^;]*)", line)
        rows.append((
            name.group(1) if name else "",
            description.group(1) if description else "",
            bool(flags and "fixed" in flags.group(1).split()),
        ))
    return rows


SCRIPTS_WITH_COMPONENTS = [
    pytest.param(script, id=script.relative_to(REPO).as_posix())
    for script in _scripts()
    if _components(script)
]

_SKIP_ALWAYS = re.compile(
    r"function\s+FamilyHidesPage\(PageID:\s*Integer\):\s*Boolean;\s*"
    r"begin\s*Result\s*:=\s*PageID\s*=\s*wpSelectComponents;\s*end;.*?"
    r"<event\('ShouldSkipPage'\)>\s*function\s+\w+\(PageID:\s*Integer\):\s*Boolean;\s*"
    r"begin\s*Result\s*:=\s*FamilyHidesPage\(PageID\);\s*end;",
    re.I | re.S,
)


def test_there_are_installers_with_components_to_check() -> None:
    assert len(SCRIPTS_WITH_COMPONENTS) >= 15


@pytest.mark.parametrize("script", SCRIPTS_WITH_COMPONENTS)
def test_no_installer_shows_a_components_page(script: Path) -> None:
    expanded = _with_includes(script)
    assert "components-as-tasks.isi" in expanded and _SKIP_ALWAYS.search(expanded), (
        f"{script.name} has [Components] but does not include installer/components-as-tasks.isi,"
        " so it shows Inno's components check list, which a screen reader reads as 'not checked'"
    )


@pytest.mark.parametrize("script", SCRIPTS_WITH_COMPONENTS)
def test_the_only_choice_is_the_documentation(script: Path) -> None:
    """With the page gone, a second optional row would be a choice nobody can make."""
    optional = [(name, text) for name, text, fixed in _components(script) if not fixed]
    assert [name for name, _text in optional] == ["docs"], (script.name, optional)
    # The fragment finds the row by its caption to word the checkbox.
    assert optional[0][1].startswith("Documentation"), (script.name, optional[0][1])


def test_the_page_is_never_shown_and_the_box_is_a_native_checkbox() -> None:
    code = _text(TASKS_FRAGMENT)
    assert code.startswith("[Code]")
    assert _SKIP_ALWAYS.search(code)
    assert "FamilyDocsCheck := TNewCheckBox.Create(Page);" in code
    assert "TNewCheckListBox" not in code
    # Its default is the selection Inno made: the default type, or the previous install's.
    assert "FamilyDocsCheck.Checked := WizardIsComponentSelected('docs');" in code
    # Written back on leaving the page, both ways.
    assert "WizardSelectComponents('docs')" in code
    assert "WizardSelectComponents('!docs')" in code
    assert "FamilyApplyDocsCheck(CurPageID);" in code
    # Only on the Additional Tasks page desktop-and-launch.isi builds.
    assert "SetupMessage(msgWizardSelectTasks)" in code
    assert "SetupMessage(msgWizardSelectTasks)" in _text(FAMILY_FRAGMENT)
    assert '#include "components-as-tasks.isi"' in _text(FRAGMENT)


def test_no_installer_turns_off_the_previous_components() -> None:
    """An upgrade keeps the documentation choice only while Inno restores it."""
    for script in _scripts():
        assert not re.search(r"^UsePreviousComponents\s*=\s*no", _text(script), re.M | re.I), (
            script.name
        )


# -- the real Pascal, compiled and run --------------------------------------------

_PROBE = """
#define RuntimeVersion "{runtime}"
#define RuntimeSourceDir "{payload}"
#define AppRefId "probe"
#define AppName "Components Probe"
#define FamilyLaunchExe "probe.exe"

[Setup]
AppId=QuillComponentsProbe
AppName=Quill components probe
AppVersion=1.0.0
DefaultDirName={{localappdata}}\\QuillComponentsProbe
PrivilegesRequired=lowest
Compression=none
OutputDir={out}
OutputBaseFilename=probe-{name}
Uninstallable=no

[Types]
Name: "full"; Description: "Full"
Name: "compact"; Description: "Compact"
Name: "custom"; Description: "Custom"; Flags: iscustom

[Components]
Name: "runtime"; Description: "Shared QuillVille runtime (Python)"; Types: full compact custom; \\
  Flags: fixed
Name: "main"; Description: "Probe (required)"; Types: full compact custom; Flags: fixed
{docs}

#include "{fragment}"
#include "{family}"

[Code]
procedure InitializeWizard;
var
  Answer: string;
begin
  // Runs after the fragments' own InitializeWizard, so the Tasks page exists.
  if FamilyHidesPage(wpSelectComponents) then
    Answer := 'skip'
  else
    Answer := 'show';
  FamilyAddDocsCheck(FamilyTasksPage());
  if FamilyDocsCheck = nil then
    Answer := Answer + #10 + 'no box'
  else
  begin
    Answer := Answer + #10 + FamilyDocsCheck.Caption;
    if FamilyDocsCheck.Checked then
      Answer := Answer + #10 + 'checked'
    else
      Answer := Answer + #10 + 'unchecked';
    if FamilyDocsCheck.Top > DesktopIconCheck.Top then
      Answer := Answer + #10 + 'below the desktop box'
    else
      Answer := Answer + #10 + 'over the desktop box';
    // Turn it over and leave the page: the selection follows the box.
    FamilyDocsCheck.Checked := not FamilyDocsCheck.Checked;
    FamilyApplyDocsCheck(FamilyDocsPageID);
    if WizardIsComponentSelected('docs') then
      Answer := Answer + #10 + 'docs selected'
    else
      Answer := Answer + #10 + 'docs not selected';
  end;
  SaveStringToFile(ExpandConstant('{{param:PROBE|}}'), Answer, False);
  // Abort in InitializeWizard ends Setup before any page or file.
  Abort;
end;
"""

_DOCS_ROW = 'Name: "docs"; Description: "Documentation (User Guide)"; Types: full custom'


@pytest.fixture(scope="module")
def probes(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    from tests.unit.native.compiled_harness import may_run_real_programs

    if not may_run_real_programs():
        pytest.skip("runs a compiled setup: CI only, or QUILL_RUN_NATIVE_PROGRAMS=1")
    if os.name != "nt":
        pytest.skip("Inno Setup is Windows-only")
    from scripts.build_windows_distribution import find_inno_setup_compiler

    iscc = find_inno_setup_compiler()
    if iscc is None:
        pytest.skip("Inno Setup 7 is not installed")
    root = tmp_path_factory.mktemp("components probe")
    payload = root / "payload"
    payload.mkdir()
    # A CPython patch no runtime has, so nothing installed can match it.
    (payload / "quillville-runtime.json").write_text(
        json.dumps({"python": f"{PYTHON_MAJOR}.999", "build": "2026-12-28T00:00:00Z"}),
        encoding="utf-8",
    )
    (payload / "QuillVilleRuntime.exe").write_bytes(b"not a program")
    for engine, names in {
        "copilot": ("runtime.node", "COPILOT-CLI-LICENSE.txt"),
        "codex": (
            "codex-app-server.exe",
            "codex-code-mode-host.exe",
            "CODEX-LICENSE.txt",
            "CODEX-NOTICE.txt",
        ),
    }.items():
        folder = payload / "tools" / engine
        folder.mkdir(parents=True)
        for file_name in names:
            (folder / file_name).write_bytes(b"stand-in")
    built: dict[str, Path] = {}
    for name, docs in {"with-docs": _DOCS_ROW, "fixed-only": ""}.items():
        script = root / f"probe-{name}.iss"
        script.write_text(
            _PROBE.format(
                runtime=f"{PYTHON_MAJOR}.999",
                payload=payload,
                out=root / "out",
                name=name,
                docs=docs,
                fragment=FRAGMENT,
                family=FAMILY_FRAGMENT,
            ),
            encoding="utf-8",
        )
        done = subprocess.run(
            [str(iscc), "/Q", str(script)], capture_output=True, text=True, timeout=300
        )
        assert done.returncode == 0, done.stdout[-4000:] + done.stderr[-4000:]
        built[name] = root / "out" / f"probe-{name}.exe"
    return built


def _ask(setup: Path, tmp: Path, *args: str) -> list[str]:
    answer = tmp / "answer.txt"
    answer.unlink(missing_ok=True)
    subprocess.run(
        [str(setup), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/PROBE={answer}", *args],
        timeout=120,
        check=False,
    )
    return answer.read_text(encoding="utf-8").split("\n")


def test_a_first_install_skips_the_page_and_offers_the_docs_checked(
    probes: dict[str, Path], tmp_path: Path
) -> None:
    assert _ask(probes["with-docs"], tmp_path) == [
        "skip",
        "Install the d&ocumentation (User Guide)",
        "checked",
        "below the desktop box",
        "docs not selected",
    ]


def test_a_previous_choice_without_docs_starts_unchecked(
    probes: dict[str, Path], tmp_path: Path
) -> None:
    """/COMPONENTS sets the starting selection the way a previous install does."""
    assert _ask(probes["with-docs"], tmp_path, "/COMPONENTS=runtime,main") == [
        "skip",
        "Install the d&ocumentation (User Guide)",
        "unchecked",
        "below the desktop box",
        "docs selected",
    ]


def test_without_an_optional_row_there_is_no_box(probes: dict[str, Path], tmp_path: Path) -> None:
    assert _ask(probes["fixed-only"], tmp_path) == ["skip", "no box"]
