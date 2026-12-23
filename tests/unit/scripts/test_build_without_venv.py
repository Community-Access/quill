"""QUILL Scan and QUILL Capture build on the system Python, never in a venv.

Jeff's rule is system Python only, with no venvs anywhere, build scaffolding
included. The isolation the venv gave (PyInstaller bundles whatever it can
import) now comes from ``python -I -S`` plus one pinned package folder, through
``scripts/isolated_build_python.py``.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
RUNNER = ROOT / "scripts" / "isolated_build_python.py"
SCRIPTS = [
    ROOT / "standalone" / "quillscan" / "scripts" / "build_release.ps1",
    ROOT / "standalone" / "capture" / "scripts" / "build_release.ps1",
]


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: p.parent.parent.name)
def test_the_build_makes_no_venv_and_runs_every_step_isolated(script):
    text = script.read_text(encoding="utf-8")
    code = [line for line in text.splitlines() if not line.lstrip().startswith("#")]
    assert not any("-m venv" in line or "build\\env" in line for line in code)
    builder = next(line for line in code if line.lstrip().startswith("$builder ="))
    assert '& $Python -I -S "$root\\scripts\\isolated_build_python.py" $site @args' in builder
    pins = next(line for line in code if "-m pip install" in line)
    assert pins.lstrip().startswith("& $Python -m pip install")
    assert "--target $site" in pins
    assert '--add-binary", "$site\\prism' in text or '--add-binary "$site\\prism' in text


def _run(folder: Path, *args: str, **kwargs) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    return subprocess.run(
        [sys.executable, "-I", "-S", str(RUNNER), str(folder), *args],
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
        **kwargs,
    )


def test_the_runner_sees_the_folder_and_the_standard_library_only(tmp_path):
    (tmp_path / "pinned_probe.py").write_text("VALUE = 7\n", encoding="utf-8")
    # A folder .pth runs, as it would in a venv's site-packages (pywin32 needs it).
    extra = tmp_path / "extra"
    extra.mkdir()
    (extra / "from_pth.py").write_text("VALUE = 8\n", encoding="utf-8")
    (tmp_path / "probe.pth").write_text("extra\n", encoding="utf-8")
    probe = (
        "import sys, os, pinned_probe, from_pth; "
        "print(pinned_probe.VALUE, from_pth.VALUE); "
        "print(any('site-packages' in p for p in sys.path)); "
        "print('PYTHONPATH' in os.environ)"
    )
    result = _run(tmp_path, "-c", probe)
    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == ["7", "8", "False", "False"]


def test_the_runner_runs_a_script_and_passes_its_exit_code(tmp_path):
    script = tmp_path / "step.py"
    script.write_text("import sys\nprint(sys.argv[1:])\nsys.exit(3)\n", encoding="utf-8")
    result = _run(tmp_path, str(script), "a", "b")
    assert result.returncode == 3
    assert result.stdout.strip() == "['a', 'b']"


def test_the_runner_refuses_to_run_without_isolation(tmp_path):
    result = subprocess.run(
        [sys.executable, str(RUNNER), str(tmp_path), "-c", "pass"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 2
    assert "-I -S" in result.stderr


def test_the_runner_reads_a_script_from_standard_input(tmp_path):
    (tmp_path / "pinned_probe.py").write_text("VALUE = 9\n", encoding="utf-8")
    result = _run(tmp_path, "-", input="import pinned_probe\nprint(pinned_probe.VALUE)\n")
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "9"


def test_the_package_workflow_runs_its_smokes_against_the_pinned_folder():
    workflow = (ROOT / ".github" / "workflows" / "quillscan-package.yml").read_text(
        encoding="utf-8"
    )
    assert "build/env" not in workflow
    assert "scripts/isolated_build_python.py standalone/quillscan/build/site" in workflow
