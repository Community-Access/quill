"""QUILL Lite records faults in its own folder, and keeps handled ones off the console.

On Windows faulthandler reports every structured exception as it is raised --
handled or not -- and labels each one "Windows fatal exception". QUILL Lite used
to leave it on stderr, so a harmless, handled 0x8001010D (a COM refusal raised
and caught inside the process while a screen reader read the editor) printed a
full "fatal" dump to the console of a process that went on working. QUILL has
always sent the same dumps to a file through
``quill.stability.diagnostics.setup_fault_handler``; Lite now uses that helper,
pointed at its own data folder.

Each case runs in a child process: the point is what reaches *that* process's
stderr and its diagnostics folder, and pointing this run's own faulthandler at a
temporary file would hide a crash in the suite itself.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform != "win32", reason="structured exceptions and their dumps are Windows-only"
)

_REPO = Path(__file__).resolve().parents[3]

_PRELUDE = (
    "import ctypes, faulthandler\n"
    "faulthandler.enable(all_threads=True)\n"  # what lite.main() does first
    "from quill.apps import lite\n"
    "lite._record_faults_in_data_folder()\n"
)


def _run(tmp_path: Path, body: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, QUILL_LITE_DATA_DIR=str(tmp_path / "lite"))
    env.pop("QUILL_TEST_SHARD", None)
    return subprocess.run(
        [sys.executable, "-X", "faulthandler=0", "-c", _PRELUDE + body],
        cwd=_REPO,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )


def _fault_log(tmp_path: Path) -> str:
    logs = sorted((tmp_path / "lite" / "diagnostics").glob("quill-faulthandler-*.log"))
    assert logs, "the fault log must be in QUILL Lite's own diagnostics folder"
    return "".join(path.read_text(encoding="utf-8", errors="replace") for path in logs)


def test_a_handled_exception_stays_off_the_console(tmp_path: Path) -> None:
    """The reported dump: 0x8001010D, raised and handled, printed nothing useful."""
    done = _run(
        tmp_path,
        "try:\n"
        "    ctypes.windll.kernel32.RaiseException(0x8001010D, 0, 0, None)\n"
        "except OSError:\n"
        "    pass\n"
        "print('still running')\n",
    )

    assert done.returncode == 0, done.stderr
    assert "still running" in done.stdout
    assert "Windows fatal exception" not in done.stderr, done.stderr
    assert "0x8001010d" in _fault_log(tmp_path).lower()


def test_a_real_crash_is_still_recorded(tmp_path: Path) -> None:
    """Moving the dump must not lose the one that matters."""
    done = _run(tmp_path, "faulthandler._read_null()\n")

    assert done.returncode != 0, "the child was meant to crash"
    assert "access violation" in _fault_log(tmp_path).lower()


def test_lite_main_installs_the_file_handler_before_the_first_window() -> None:
    """Guard the call site: the helper is useless if main() stops calling it."""
    source = (_REPO / "quill" / "apps" / "lite.py").read_text(encoding="utf-8")
    body = source.split("def main() -> int:", 1)[1]
    record = body.index("_record_faults_in_data_folder()")
    assert record < body.index("enable_dpi_awareness()") < body.index("QuillLiteApp("), (
        "faults must go to the file before any window exists"
    )
    helper = source.split("def _record_faults_in_data_folder() -> None:", 1)[1].split(
        "def main() -> int:", 1
    )[0]
    assert 'setup_fault_handler(local_dir() / "diagnostics")' in helper
