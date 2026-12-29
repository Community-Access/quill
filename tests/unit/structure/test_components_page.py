"""No installer shows a listener a checkbox they cannot change without saying why.

A tester found the Select Components page's "Shared QuillVille runtime" row
checked, deaf to Space, and announced by the screen reader as an ordinary
checkbox -- so it sounded broken, and it was there even when the runtime was
already installed. The row is ``Flags: fixed`` on purpose (every app needs the
runtime), so the cure is in what the page says and whether it appears at all:

* a components page on which no row can be changed is skipped, and
* where a row can be changed (the documentation), the runtime row says it is
  always installed, or already installed.

``installer/shared-runtime.iss`` does both for every app that includes it.
QuillVille starts an app's setup with no arguments (``install_handoff.py``), so
its installs and updates meet the same page and are covered by the same code.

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
RUNTIME_PREFIX = "Shared QuillVille runtime"

pytestmark = pytest.mark.timeout(600)


def _scripts() -> list[Path]:
    return sorted([*REPO.glob("standalone/*/installer/*.iss"), *REPO.glob("installer/*.iss")])


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig", errors="replace")


def _with_includes(script: Path) -> str:
    """The script and every file it ``#include``s, one level at a time."""
    seen: set[Path] = set()
    parts: list[str] = []
    pending = [script]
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

_SKIP_RULE = re.compile(
    r"function\s+ShouldSkipPage\w*\(PageID:\s*Integer\):\s*Boolean;.*?wpSelectComponents",
    re.S | re.I,
)


def test_there_are_installers_with_components_to_check() -> None:
    assert len(SCRIPTS_WITH_COMPONENTS) >= 15


@pytest.mark.parametrize("script", SCRIPTS_WITH_COMPONENTS)
def test_no_page_offers_only_rows_nobody_can_change(script: Path) -> None:
    rows = _components(script)
    if all(fixed for _name, _description, fixed in rows):
        assert _SKIP_RULE.search(_with_includes(script)), (
            f"{script.name}: every component is fixed, so its components page holds only "
            "checkboxes nobody can change -- skip it (ShouldSkipPage, wpSelectComponents)"
        )


@pytest.mark.parametrize("script", SCRIPTS_WITH_COMPONENTS)
def test_the_runtime_row_is_relabelled_by_the_shared_fragment(script: Path) -> None:
    runtime = [row for row in _components(script) if row[0] == "runtime"]
    if not runtime:
        return
    (_name, description, fixed) = runtime[0]
    assert fixed, f"{script.name}: the runtime is no longer fixed; revisit this test"
    # The fragment finds the row by its caption, so the caption must start the
    # way the fragment expects, and the fragment must be included.
    assert description.startswith(RUNTIME_PREFIX), (script.name, description)
    assert re.search(r'#include\s+"[^"]*shared-runtime\.iss"', _text(script)), script.name


@pytest.mark.parametrize("script", SCRIPTS_WITH_COMPONENTS)
def test_every_other_fixed_row_says_it_is_required(script: Path) -> None:
    for name, description, fixed in _components(script):
        if fixed and name != "runtime":
            assert "required" in description.lower(), (script.name, name, description)


def test_the_fragment_skips_an_unchangeable_page_and_explains_the_runtime_row() -> None:
    code = _text(FRAGMENT)
    assert "<event('ShouldSkipPage')>" in code
    assert _SKIP_RULE.search(code)
    assert "ItemEnabled[I]" in code
    assert "<event('CurPageChanged')>" in code
    assert f"FamilyRuntimeRowPrefix = '{RUNTIME_PREFIX}'" in code
    assert "always installed, cannot be turned off" in code
    assert "already installed and up to date" in code
    # The already-installed wording is chosen by the very check [Files] uses.
    label = code[code.index("procedure FamilyLabelRuntimeRow") :]
    assert "RuntimeNeedsInstall()" in label[: label.index("end;\n\n")]


# -- the real Pascal, compiled and run --------------------------------------------

_PROBE = """
#define RuntimeVersion "{runtime}"
#define RuntimeSourceDir "{payload}"
#define AppRefId "probe"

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
Name: "custom"; Description: "Custom"; Flags: iscustom

[Components]
Name: "runtime"; Description: "{prefix} (Python)"; Types: full custom; Flags: fixed
Name: "main"; Description: "Probe (required)"; Types: full custom; Flags: fixed
{docs}

#include "{fragment}"

[Code]
procedure InitializeWizard;
var
  I: Integer;
  Answer: string;
begin
  FamilyLabelRuntimeRow();
  if FamilyNoComponentCanChange() then
    Answer := 'skip'
  else
    Answer := 'show';
  for I := 0 to WizardForm.ComponentsList.Items.Count - 1 do
  begin
    Answer := Answer + #10;
    if WizardForm.ComponentsList.ItemEnabled[I] then
      Answer := Answer + 'enabled|'
    else
      Answer := Answer + 'fixed|';
    Answer := Answer + WizardForm.ComponentsList.ItemCaption[I];
  end;
  SaveStringToFile(ExpandConstant('{{param:PROBE|}}'), Answer, False);
  // Abort in InitializeWizard ends Setup before any page or file.
  Abort;
end;
"""

_DOCS_ROW = 'Name: "docs"; Description: "Documentation"; Types: full'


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
    # A CPython patch no runtime has: the setup must decide it needs installing.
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
                prefix=RUNTIME_PREFIX,
                docs=docs,
                fragment=FRAGMENT,
            ),
            encoding="utf-8",
        )
        done = subprocess.run(
            [str(iscc), "/Q", str(script)], capture_output=True, text=True, timeout=300
        )
        assert done.returncode == 0, done.stdout[-4000:] + done.stderr[-4000:]
        built[name] = root / "out" / f"probe-{name}.exe"
    return built


def _ask(setup: Path, tmp: Path) -> list[str]:
    answer = tmp / "answer.txt"
    answer.unlink(missing_ok=True)
    subprocess.run(
        [str(setup), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", f"/PROBE={answer}"],
        timeout=120,
        check=False,
    )
    return answer.read_text(encoding="utf-8").split("\n")


def test_a_page_with_an_optional_row_stays_and_says_the_runtime_is_always_installed(
    probes: dict[str, Path], tmp_path: Path
) -> None:
    verdict, runtime, main, docs = _ask(probes["with-docs"], tmp_path)
    assert verdict == "show"
    assert runtime == (
        "fixed|Shared QuillVille runtime (Python): always installed, cannot be turned off; "
        "reused by every QuillVille app"
    )
    assert main == "fixed|Probe (required)"
    assert docs == "enabled|Documentation"


def test_a_page_of_fixed_rows_only_is_skipped(probes: dict[str, Path], tmp_path: Path) -> None:
    verdict, *rows = _ask(probes["fixed-only"], tmp_path)
    assert verdict == "skip"
    assert [row.split("|")[0] for row in rows] == ["fixed", "fixed"]
