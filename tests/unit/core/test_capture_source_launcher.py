import os
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[3]


def test_windows_source_shims_use_shared_launcher_and_keep_source_test_data_separate():
    outer = (ROOT / "run-quill-capture.bat").read_text()
    local = (ROOT / "standalone/capture/run-quill-capture.bat").read_text()
    shared = (ROOT / "scripts/run_app.cmd").read_text()
    assert 'set "QUILL_RUN_MODULE=standalone.capture.launcher"' in outer
    assert 'set "QUILL_RUN_MODULE=standalone.capture.source_check"' in outer
    assert r'set "QUILL_DATA_DIR=%USERPROFILE%\quill-capture-dev-data"' in outer
    assert 'set "QUILL_NO_AUTO_DEPS=1"' in outer
    assert r'call "%~dp0scripts\run_app.cmd" %*' in outer
    assert r'call "%~dp0..\..\run-quill-capture.bat" %*' in local
    for launcher in (outer, local, shared):
        assert "DisableDelayedExpansion" in launcher
        assert "exit /b %" in launcher


def test_source_check_finds_both_tools_and_reports_one_missing(tmp_path):
    app_root = tmp_path / "QUILL test ! folder"
    tools = app_root / "tools" / "ffmpeg"
    tools.mkdir(parents=True)
    suffix = ".exe" if os.name == "nt" else ""
    ffmpeg = tools / f"ffmpeg{suffix}"
    ffprobe = tools / f"ffprobe{suffix}"
    ffmpeg.touch()
    ffprobe.touch()
    home = tmp_path / "User home"
    home.mkdir()
    env = {
        **os.environ,
        "QUILL_APP_ROOT": str(app_root),
        "QUILL_DEV_BUILD": "1",
        "QUILL_DATA_DIR": str(home / "quill-capture-dev-data"),
        "PATH": str(tmp_path / "empty-path"),
        "USERPROFILE": str(home),
        "HOME": str(home),
    }

    def run():
        return subprocess.run(
            [sys.executable, "-m", "standalone.capture.source_check", "--check"],
            cwd=ROOT,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )

    ready = run()
    assert ready.returncode == 0, ready.stderr
    assert str(ffmpeg) in ready.stdout and str(ffprobe) in ready.stdout
    assert "No recording or GUI was started" in ready.stdout

    ffprobe.unlink()
    missing = run()
    assert missing.returncode == 1
    assert "ffprobe: not found" in missing.stdout
    assert "Provide both tools on PATH" in missing.stderr


@pytest.mark.skipif(os.name != "nt", reason="requires Windows cmd.exe")
def test_batch_entry_points_choose_requested_python_from_other_directory(tmp_path):
    pytest.importorskip("wx")
    env = {**os.environ, "QUILL_PYTHON": sys.executable}
    for launcher in (
        ROOT / "run-quill-capture.bat",
        ROOT / "standalone/capture/run-quill-capture.bat",
    ):
        result = subprocess.run(
            f'call "{launcher}" --print-python',
            cwd=tmp_path,
            env=env,
            text=True,
            capture_output=True,
            shell=True,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        lines = result.stdout.strip().splitlines()
        assert Path(lines[-1]).samefile(sys.executable)
