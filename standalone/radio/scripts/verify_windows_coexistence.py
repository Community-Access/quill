"""Disposable installed Cast and Radio check for the local Windows Dev builds.

Invoked only from the hosted upgrade test, after installing and upgrading Radio.
Exercise the same shared runtime with two native launchers, real windows and the
Radio IPC consumer. No stream, user account, publication or audio device required.
"""

from __future__ import annotations

import configparser
import hashlib
import os
import re
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core import ipc, runtime_refs
from quill.core.lineups import ops
from quill.core.lineups.handoff import ACTION, write_request
from quill.core.lineups.store import LineupStore
from quill.core.paths import app_data_dir
from standalone.radio.scripts.verify_windows_upgrade import require_runner, verify

SLOT = "3.14-dev"
CAST = "QuillCast.exe"
RADIO = "QuillRadio.exe"


def cast_setup(version: str) -> Path:
    if not re.fullmatch(r"2[.]0[.]0-dev[.][0-9]{8}[.][0-9]+", version):
        raise ValueError("Expected the local Cast Dev build number")
    folder = Path(__file__).resolve().parents[2] / "cast" / "dist"
    return folder / f"QUILL-Cast-Setup-Shared-{version}.exe"


def digest(file: Path) -> str:
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_slot(folder: Path, version: str) -> None:
    ini = configparser.ConfigParser()
    ini.read(folder / "quill-app-version.ini", encoding="utf-8-sig")
    assert ini["app"]["version"] == version
    assert ini["app"]["channel"] == "dev"
    assert ini["runtime"]["slot"] == SLOT


@dataclass
class Window:
    launcher: subprocess.Popen
    child: Any
    hwnd: int

    def ready(self) -> None:
        import ctypes

        import win32gui
        import win32process

        assert self.launcher.poll() is None and self.child.is_running()
        assert win32process.GetWindowThreadProcessId(self.hwnd)[1] == self.child.pid
        assert win32gui.IsWindowVisible(self.hwnd) and win32gui.IsWindowEnabled(self.hwnd)
        assert not ctypes.windll.user32.IsHungAppWindow(ctypes.c_void_p(self.hwnd))

    def close(self) -> None:
        import win32gui

        self.ready()
        win32gui.PostMessage(self.hwnd, 0x0010, 0, 0)  # WM_CLOSE
        assert self.child.wait(60) == 0
        assert self.launcher.wait(timeout=60) == 0


def launch(exe: Path, runtime: Path) -> Window:
    import psutil
    import win32gui
    import win32process

    require_runner()
    module, title = {
        CAST: ("quill.apps.podcasts", "quill cast"),
        RADIO: ("quill.apps.radio", "quill radio"),
    }[exe.name]
    launcher = subprocess.Popen([str(exe)], env={**os.environ, "QUILL_SAFE_MODE": "1"})
    parent = psutil.Process(launcher.pid)
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        if launcher.poll() is not None:
            raise RuntimeError(f"{exe.name} exited before its window appeared")
        for child in parent.children():
            try:
                if Path(child.exe()) != runtime or module not in child.cmdline():
                    continue
            except psutil.NoSuchProcess:
                continue
            windows = []

            def visit(hwnd, _arg, pid=child.pid, found=windows):
                if (
                    win32process.GetWindowThreadProcessId(hwnd)[1] == pid
                    and not win32gui.GetParent(hwnd)
                    and win32gui.IsWindowVisible(hwnd)
                    and win32gui.IsWindowEnabled(hwnd)
                    and title in win32gui.GetWindowText(hwnd).casefold()
                ):
                    found.append(hwnd)

            win32gui.EnumWindows(visit, None)
            if windows:
                window = Window(launcher, child, windows[0])
                window.ready()
                print(f"{exe.name} opened {module} PID {child.pid} via {runtime}", flush=True)
                return window
        time.sleep(0.5)
    raise RuntimeError(f"No enabled {title} window from its own launcher")


def queue_unavailable(profile: Path, lineup_id: str) -> Path:
    """Use the Cast request format. No station payload or network URL exists."""
    if app_data_dir() != profile:
        raise RuntimeError("The queue must belong to the disposable profile")
    path = write_request(profile, lineup_id, ["station:unavailable"])
    ipc.enqueue_open_request(path, action=ACTION, slot="radio")
    return path


def run_pair(cast: Path, radio: Path, runtime: Path, profile: Path, lineup_id: str) -> None:
    first = launch(cast, runtime)
    second = launch(radio, runtime)
    assert first.child.pid != second.child.pid
    first.ready()
    request = queue_unavailable(profile, lineup_id)
    deadline = time.monotonic() + 30
    while request.exists() and time.monotonic() < deadline:
        time.sleep(0.25)
    assert not request.exists(), "Radio failed to consume the unavailable lineup request"
    assert not (profile / "ipc" / "open-requests-radio.jsonl").exists()
    first.ready()
    second.ready()
    print("Both windows open. Radio consumed the synthetic lineup request.", flush=True)
    first.close()
    second.ready()
    second.close()
    verify(profile, "Installed")
    lineup = LineupStore(profile).load().find(lineup_id)
    assert lineup is not None and lineup.name == "Offline coexistence" and not lineup.rows


def wait_for_cast_removal(cast: Path, profile: Path, log: Path) -> None:
    """Inno may hand off removal to a copy. Wait for the post-uninstall hook."""
    deadline = time.monotonic() + 60
    while True:
        refs = runtime_refs.all_refs(profile)
        present = cast.exists()
        if not present and refs.get(SLOT) == ["radio"]:
            print(f"Cast removed. Runtime references: {refs}", flush=True)
            return
        if time.monotonic() >= deadline:
            if log.is_file():
                lines = log.read_text(encoding="utf-8-sig", errors="replace").splitlines()
                print("\n".join(lines[-15:]), flush=True)
            raise AssertionError(f"Cast launcher present={present}, runtime references={refs}")
        time.sleep(0.5)


def check(root: Path, installed: Path, profile: Path, radio_version: str) -> None:
    require_runner()
    if (
        not root.resolve().is_relative_to(Path(os.environ["RUNNER_TEMP"]).resolve())
        or not root.name.startswith("radio-upgrade-")
        or installed != root / "Quill Radio"
        or profile != Path(os.environ["APPDATA"]) / "Quill"
        or app_data_dir() != profile
        or (root / "Quill Cast").exists()
    ):
        raise RuntimeError("Expected the disposable Radio upgrade fixture")
    verify(profile, "Installed")
    cast_version = os.environ["CAST_TEST_BUILD"]
    setup = cast_setup(cast_version)
    runtime_dir = Path(os.environ["LOCALAPPDATA"]) / "QuillVille" / "Runtime" / SLOT
    runtime = runtime_dir / "QuillVilleRuntime.exe"
    staged = Path(__file__).resolve().parents[2] / "runtime" / "dist" / "QuillVilleRuntime"
    expected = digest(staged / runtime.name)
    marker = "quillville-runtime.json"
    check_slot(installed, radio_version)
    assert digest(runtime) == expected
    assert digest(runtime_dir / marker) == digest(staged / marker)
    assert runtime_refs.apps_requiring(profile, SLOT) == ["radio"]
    # Cast's build omits mpv. Installing or removing Cast must leave Radio's
    # existing playback tools intact, even with the same runtime build ID.
    mpv = runtime_dir / "tools" / "mpv" / "libmpv-2.dll"
    mpv_hash = digest(mpv)
    cast_dir = root / "Quill Cast"
    flags = ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"]
    print(f"Local unsigned {setup.name} SHA-256 {digest(setup)}", flush=True)
    subprocess.run([str(setup), *flags, f"/DIR={cast_dir}"], check=True, timeout=300)
    check_slot(cast_dir, cast_version)
    assert digest(runtime) == expected
    assert digest(mpv) == mpv_hash
    assert digest(runtime_dir / marker) == digest(staged / marker)
    assert runtime_refs.apps_requiring(profile, SLOT) == ["cast", "radio"]
    _, created = LineupStore(profile).update(ops.create_lineup("Offline coexistence"))
    assert created.lineup_id
    run_pair(cast_dir / CAST, installed / RADIO, runtime, profile, created.lineup_id)
    print("Restarting Cast and Radio together.", flush=True)
    run_pair(cast_dir / CAST, installed / RADIO, runtime, profile, created.lineup_id)
    check_slot(cast_dir, cast_version)
    print(f"Before Cast removal: {runtime_refs.all_refs(profile)}", flush=True)
    assert runtime_refs.apps_requiring(profile, SLOT) == ["cast", "radio"]
    log = root / "cast-uninstall.log"
    subprocess.run([str(cast_dir / "unins000.exe"), *flags, f"/LOG={log}"], check=True, timeout=180)
    wait_for_cast_removal(cast_dir / CAST, profile, log)
    assert digest(runtime) == expected
    assert digest(runtime_dir / marker) == digest(staged / marker)
    assert digest(mpv) == mpv_hash
    check_slot(installed, radio_version)
    launch(installed / RADIO, runtime).close()
    verify(profile, "Installed")
    assert LineupStore(profile).load().find(created.lineup_id) is not None
    print("Radio, its runtime and the shared profile survived Cast uninstall.", flush=True)
