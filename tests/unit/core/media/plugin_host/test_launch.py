"""Which interpreter runs the plugin helper, from source and frozen (launch.py)."""

from __future__ import annotations

import importlib.util
import runpy
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from quill.core.media.plugin_host.errors import PluginHostError
from quill.core.media.plugin_host.launch import RUNTIME_STEM, helper_python
from quill.core.media.plugin_host.session import HELPER_MODULE, helper_argv
from quill.stability.safe_subprocess import spawn_subprocess_safely

_LAUNCHER = Path(__file__).resolve().parents[5] / "standalone" / "runtime" / "runtime_launcher.py"
_RUNTIME = r"C:\Users\x\AppData\Local\QuillVille\Runtime\1.0.0\QuillVilleRuntime.exe"


def test_from_source_it_is_this_interpreter() -> None:
    assert helper_python() == sys.executable
    assert helper_argv()[:3] == [sys.executable, "-m", HELPER_MODULE]


@pytest.mark.parametrize(
    "exe",
    [r"C:\py\python.exe", r"D:\QuillPlayer\pythonw.exe", r"C:\Program Files\QUILL\quill.exe"],
)
def test_a_real_cpython_is_used_as_it_is(exe: str) -> None:
    assert helper_python(executable=exe, frozen=False) == exe


def test_the_frozen_shared_runtime_runs_the_helper_itself() -> None:
    assert Path(_RUNTIME).stem.lower() == RUNTIME_STEM
    assert helper_python(executable=_RUNTIME, frozen=True) == _RUNTIME
    assert helper_python(executable=f'"{_RUNTIME}"', frozen=True) == _RUNTIME


def test_a_frozen_single_app_exe_is_refused_not_started_twice() -> None:
    with pytest.raises(PluginHostError, match="QuillRadio.exe"):
        helper_python(executable=r"C:\Apps\QuillRadio.exe", frozen=True)


def test_no_interpreter_at_all_is_refused() -> None:
    with pytest.raises(PluginHostError):
        helper_python(executable="", frozen=False)


def _load_runtime_launcher() -> ModuleType:
    spec = importlib.util.spec_from_file_location("quill_runtime_launcher_plugins", _LAUNCHER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_runtime_launcher_runs_the_helper_module_with_its_arguments(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The frozen route end to end, short of PyInstaller: the argv Player
    builds is what runtime_launcher.py dispatches to runpy as ``__main__``."""
    launcher = _load_runtime_launcher()
    from quill.core import runtime_apps

    monkeypatch.setattr(runtime_apps, "claim_taskbar_identity", lambda _module: False)
    ran: list[tuple[str, str, list[str]]] = []

    def fake_run_module(module: str, run_name: str = "", alter_sys: bool = False) -> Any:
        ran.append((module, run_name, list(sys.argv)))
        return {}

    monkeypatch.setattr(runpy, "run_module", fake_run_module)
    argv = helper_argv(python=_RUNTIME, blocksize=240)
    monkeypatch.setattr(sys, "argv", argv)

    assert launcher.main() == 0
    assert ran == [(HELPER_MODULE, "__main__", [HELPER_MODULE, *argv[3:]])]


def _pythonw() -> Path | None:
    candidate = Path(sys.executable).with_name("pythonw.exe")
    return candidate if candidate.is_file() else None


@pytest.mark.skipif(_pythonw() is None, reason="no pythonw.exe beside this interpreter")
def test_a_console_less_pythonw_child_has_working_pipes() -> None:
    """The portable bundle's interpreter is pythonw.exe: the helper's JSON-line
    pipes still work, because the spawn hands it real ones."""
    pythonw = _pythonw()
    assert pythonw is not None
    code = (
        "import sys; line = sys.stdin.buffer.readline(); "
        "sys.stdout.buffer.write(b'echo ' + line); sys.stdout.buffer.flush()"
    )
    process = spawn_subprocess_safely([str(pythonw), "-c", code])
    out, _err = process.communicate(b'{"cmd": "ping"}\n', timeout=60)
    assert process.returncode == 0
    assert out == b'echo {"cmd": "ping"}\n'
