"""scripts/scribe-check.bat's Python guard (#4704 Row 40).

``where python >/dev/null`` is not a cmd.exe null device: the redirect fails,
errorlevel is 1, and the script told people Python was missing when it was
not. The guard line is run here under cmd.exe exactly as the script has it.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "scribe-check.bat"


def _guard_line() -> str:
    for line in SCRIPT.read_text(encoding="utf-8").splitlines():
        if line.strip().lower().startswith("where python"):
            return line.strip()
    raise AssertionError("scribe-check.bat has no 'where python' guard")


def test_the_guard_redirects_to_cmds_null_device() -> None:
    line = _guard_line()
    assert "/dev/null" not in line
    assert ">nul" in line.lower()


@pytest.mark.skipif(sys.platform != "win32", reason="cmd.exe guard")
def test_the_guard_finds_a_python_that_is_on_path(tmp_path: Path) -> None:
    if shutil.which("python") is None:
        pytest.skip("no python on PATH to find")
    result = subprocess.run(
        [
            "cmd.exe",
            "/d",
            "/c",
            f"{_guard_line()} & if errorlevel 1 (echo level=1) else (echo level=0)",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    # The old redirect failed with "The system cannot find the path specified."
    assert result.stderr.strip() == ""
    assert "level=0" in result.stdout
    assert list(tmp_path.iterdir()) == []
