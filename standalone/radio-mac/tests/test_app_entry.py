"""The entry points exist, import without wx, and fail honestly.

``python -m quill_radio_mac`` used to die with ``ModuleNotFoundError`` for
``quill_radio_mac.app`` (the module ``pyproject.toml`` and ``__main__`` both
name). These tests pin the contract that replaced it.
"""

from __future__ import annotations

import importlib
import os
import subprocess
import sys
import types
from pathlib import Path

import pytest
from quill_radio_mac import __version__, app

# The folder holding the package, so a child interpreter finds it whatever the cwd.
_ROOT = str(Path(__file__).resolve().parent.parent)
_ENV = {**os.environ, "PYTHONPATH": _ROOT}


def test_app_module_imports_without_wx():
    code = "import sys, quill_radio_mac.app; sys.exit(1 if 'wx' in sys.modules else 0)"
    assert subprocess.run([sys.executable, "-c", code], check=False, env=_ENV).returncode == 0


def test_version_flag_prints_and_succeeds(capsys):
    assert app.main(["--version"]) == 0
    assert __version__ in capsys.readouterr().out


def test_without_a_window_module_it_says_so_and_fails(capsys):
    assert app.main([]) == app.EXIT_NO_UI
    assert "not part of this build" in capsys.readouterr().err


def test_module_entry_point_exits_with_that_status():
    done = subprocess.run(
        [sys.executable, "-m", "quill_radio_mac"],
        capture_output=True,
        text=True,
        check=False,
        env=_ENV,
    )
    assert done.returncode == app.EXIT_NO_UI
    assert "Traceback" not in done.stderr


def test_a_missing_dependency_inside_the_window_is_not_swallowed(monkeypatch):
    def boom(name, *args, **kwargs):
        raise ModuleNotFoundError("No module named 'wx'", name="wx")

    monkeypatch.setattr(importlib, "import_module", boom)
    with pytest.raises(ModuleNotFoundError):
        app.main([])


def test_window_run_status_is_returned(monkeypatch):
    fake = types.SimpleNamespace(run=lambda args: 7)
    monkeypatch.setattr(importlib, "import_module", lambda name: fake)
    assert app.main([]) == 7
