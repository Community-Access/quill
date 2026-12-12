"""#3964. Hosted Windows runner only. No release, credentials or artifact uploads.

Use real builds to test the checked-out apply helper and relaunch through
QuillRadio.exe. The pinned Dev package is a historical test build. This does
not certify an unbuilt candidate, the old in-app download UI or a UAC prompt.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from quill.core import install_edition
from quill.core.self_update import build_apply_update_script, stage_portable_update

OLD = "3.0.4"
BASELINE = "3.0.5-dev.20261208.1"
DEV = os.environ.get("RADIO_TEST_BUILD") or BASELINE
# GitHub asset digests. Do not follow a moving latest release or trust a
# replacement uploaded under the same filename.
PINS = {
    (OLD, False): "9e76182b7577dd6c0dc44d8ca2c34bb2da082d8bb36baac351bcbc4acef1263a",
    (OLD, True): "33f90fa7c22fb50dbd4bb8be52bd3737ed84284f0820306fd9850bdfe359bf29",
    (BASELINE, False): "259b40cb007821f2bad1f2a7c6490279ff6901bb57508f54e6d5073a319a2d3d",
    (BASELINE, True): "cd2cbd60eaf2a98001e71a74a2fd93d3ef26d481b51cffb5530848ac61408b20",
}
LAUNCHER = "QuillRadio.exe"


def asset(root: Path, version: str, portable: bool) -> Path:
    tag = f"quill-radio-v{OLD}" if version == OLD else "dev-builds"
    name = f"Portable-{version}.zip" if portable else f"Setup-Shared-{version}.exe"
    path = root / f"Quill-Radio-{name}"
    if version != OLD and version != BASELINE:
        import re

        if not re.fullmatch(r"3[.]0[.]5-dev[.][0-9]{8}[.][0-9]+", version):
            raise ValueError("Invalid local test build number")
        candidate = Path(__file__).resolve().parents[1] / "dist" / path.name
        with candidate.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        print(f"Local unsigned {candidate.name} SHA-256 {digest}", flush=True)
        return candidate
    url = f"https://github.com/Community-Access/quill/releases/download/{tag}/{path.name}"
    subprocess.run(
        [
            "curl.exe",
            "--fail",
            "--location",
            "--proto",
            "=https",
            "--retry",
            "2",
            "-o",
            str(path),
            url,
        ],
        check=True,
        timeout=480,
    )
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != PINS[version, portable]:
            raise RuntimeError(f"Refusing unverified Radio artifact {path.name}")
    print(f"Verified {path.name}", flush=True)
    return path


def seed(profile: Path, nickname: str) -> None:
    profile.mkdir(parents=True, exist_ok=True)
    station = {
        "name": "Station",
        "stream_url": "https://fixture.invalid/play",
        "station_uuid": "id",
    }
    favorite = {"station": station, "folder": "Jazz", "custom_name": nickname, "volume_percent": 32}
    episode = {
        "guid": "episode-1",
        "title": "Night set",
        "audio_url": "https://fixture.invalid/one",
        "duration_seconds": 600,
        "position_ms": 123000,
    }
    show = {
        "id": "show-1",
        "title": nickname,
        "feed_url": "https://fixture.invalid/feed",
        "episodes": [episode],
    }
    data = {
        "podcasts_library.json": {"shows": [show], "settings": {"check_interval_minutes": 0}},
        "radio_favorites.json": {"folders": ["Jazz"], "favorites": [favorite]},
        "podcast_history.json": {
            "check_updates_on_startup": False,
            "podcast_check_enabled": False,
            "podcast_check_interval_minutes": 0,
            "resume_on_launch": False,
            "close_action": "exit",
            "onboarding": {"completed_first_run": True},
        },
        "radio_history.json": {
            "check_updates_on_startup": False,
            "catalog_enabled": False,
            "catalog_refresh_on_startup": False,
            "catalog_refresh_hours": 0,
            "podcast_refresh_minutes": 0,
            "podcast_refresh_on_launch": False,
            "resume_on_launch": False,
            "onboarding": {"completed_first_run": True},
            "volume_percent": 42,
            "close_action": "exit",
            "favorites_sort": "manual",
        },
    }
    for name, value in data.items():
        with (profile / name).open("x", encoding="utf-8") as out:
            json.dump(value, out)
    with (profile / "saved-place.txt").open("x", encoding="utf-8") as out:
        out.write(nickname)


def verify(profile: Path, nickname: str) -> None:
    station = json.loads((profile / "radio_favorites.json").read_text("utf-8"))["favorites"][0]
    history = json.loads((profile / "radio_history.json").read_text("utf-8"))
    assert station["station"]["station_uuid"] == "id"
    assert station["custom_name"] == nickname and station["folder"] == "Jazz"
    assert station["volume_percent"] == 32
    assert history["volume_percent"] == 42 and history["close_action"] == "exit"
    assert history["favorites_sort"] == "manual"
    assert (profile / "saved-place.txt").read_text("utf-8") == nickname
    library = json.loads((profile / "podcasts_library.json").read_text("utf-8"))
    assert library["settings"]["check_interval_minutes"] == 0
    show = library["shows"][0]
    assert show["id"] == "show-1" and show["title"] == nickname
    assert show["episodes"][0]["guid"] == "episode-1"
    assert show["episodes"][0]["position_ms"] == 123000
    print(
        f"{nickname} station, folder, volumes, manual schedule and resume point verified",
        flush=True,
    )


def close_radio(folder: Path, portable: bool) -> None:
    """Require the correct running app and a real window before requesting close."""
    import psutil
    import win32gui
    import win32process

    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        for proc in psutil.process_iter(["name", "exe", "cmdline"]):
            if proc.info["name"] not in ("QuillVilleRuntime.exe", "pythonw.exe"):
                continue
            if "quill.apps.radio" not in (proc.info["cmdline"] or []):
                continue
            runtime = Path(proc.info["exe"])
            if portable:
                assert runtime == folder / "pythonw.exe", runtime
            else:
                assert runtime.is_relative_to(
                    Path(os.environ["LOCALAPPDATA"]) / "QuillVille" / "Runtime"
                )
            windows = []

            def visit(hwnd, _arg, pid=proc.pid, found=windows):
                if win32process.GetWindowThreadProcessId(hwnd)[
                    1
                ] == pid and win32gui.IsWindowVisible(hwnd):
                    if "quill radio" in win32gui.GetWindowText(
                        hwnd
                    ).lower() and win32gui.IsWindowEnabled(hwnd):
                        found.append(hwnd)

            win32gui.EnumWindows(visit, None)
            if not windows:
                continue
            launcher = proc.parent()
            assert launcher is not None and Path(launcher.exe()) == folder / LAUNCHER
            print(f"Radio window opened via {launcher.exe()} and {runtime}", flush=True)
            win32gui.PostMessage(windows[0], 0x0010, 0, 0)  # WM_CLOSE
            assert proc.wait(60) == 0
            launcher.wait(60)
            return
        time.sleep(1)
    for file in (folder / "data").glob("**/*launch*.log"):
        print(file.name, file.read_text("utf-8", errors="replace")[-1200:], flush=True)
    raise RuntimeError(f"Radio did not open a usable window from {folder}")


def apply(root: Path, folder: Path, source: Path, portable: bool, target: str) -> None:
    exited = subprocess.Popen([sys.executable, "-c", "pass"])
    exited.wait(timeout=15)
    print(f"Applying {target} to {folder.name}", flush=True)
    log = root / f"apply-{portable}-{target}.log"
    helper = root / "apply-update.bat"
    script = build_apply_update_script(
        pid=exited.pid,
        mode="portable" if portable else "installer",
        install_dir=folder,
        exe_path=folder / LAUNCHER,
        log_path=log,
        setup_exe=None if portable else source,
        source_dir=source if portable else None,
        channel="dev" if target == DEV else "stable",
        swap=portable,
        setup_log=log.with_suffix(".setup.log"),
    )
    assert "runas" not in script.lower()
    helper.write_text(script, encoding="utf-8")
    subprocess.run(["cmd.exe", "/c", str(helper)], timeout=360, check=True)
    report = log.read_text("utf-8", errors="replace")
    assert "was not installed" not in report, report
    assert "relaunching" in report, report
    if portable:
        assert "swapped" in report, report
    elif target == DEV:
        assert target in (folder / "quill-app-version.ini").read_text("utf-8-sig")
    close_radio(folder, portable)


def check_edition(folder: Path, setup: Path, archive: Path, *, portable: bool) -> None:
    edition = install_edition.detect(folder)
    assert edition == (install_edition.PORTABLE if portable else install_edition.INSTALLER_FULL)
    choices = [
        file for file in (setup, archive) if install_edition.matches_asset(edition, file.name)
    ]
    assert choices == [archive if portable else setup]
    print(f"{edition} selected {choices[0].name}", flush=True)


def check_interrupted_swap(root: Path, folder: Path, stage: Path) -> None:
    """A recovered profile appears after staging, before the helper starts."""
    require_runner()
    original = (folder / LAUNCHER).read_bytes()
    staged = (stage / LAUNCHER).read_bytes()
    exited = subprocess.Popen([sys.executable, "-c", "pass"])
    exited.wait(timeout=15)
    result = root / "interrupted.json"
    helper = root / "interrupted.bat"
    helper.write_text(
        build_apply_update_script(
            pid=exited.pid,
            mode="portable",
            install_dir=folder,
            exe_path=folder / LAUNCHER,
            log_path=root / "interrupted.log",
            source_dir=stage,
            result_file=result,
            from_version=OLD,
            to_version=DEV,
            swap=True,
        ),
        encoding="utf-8",
    )
    recovery = Path(f"{folder}.previous")
    recovery.mkdir()
    seed(recovery / "data", "Earlier")
    subprocess.run(["cmd.exe", "/c", str(helper)], timeout=120, check=True)
    close_radio(folder, True)
    assert json.loads(result.read_text("utf-8")) == {
        "install_failed": True,
        "version": OLD,
        "failed_version": DEV,
    }
    assert (folder / LAUNCHER).read_bytes() == original
    assert (stage / LAUNCHER).read_bytes() == staged
    verify(folder / "data", "Portable")
    verify(recovery / "data", "Earlier")
    # Preserve the fixture out of the way before retrying the same staged update.
    recovery.rename(root / "recovered")
    print("Interrupted swap kept 3.0.4 and the earlier profile.", flush=True)


def require_runner() -> None:
    if (
        sys.platform != "win32"
        or os.environ.get("GITHUB_ACTIONS") != "true"
        or os.environ.get("RUNNER_OS") != "Windows"
        or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"
        or os.environ.get("GITHUB_REPOSITORY", "").casefold() != "community-access/quill"
        or os.environ.get("QUILL_DATA_DIR")
        or os.environ.get("RADIO_TEST_RUNNER") != "github-hosted"
        or not __debug__
    ):
        raise RuntimeError(
            "Only run on a fresh GitHub-hosted Windows runner with assertions enabled"
        )


def main() -> None:
    require_runner()
    host = Path(os.environ["APPDATA"]) / "Quill"
    if host.exists() or (Path(os.environ["LOCALAPPDATA"]) / "QuillVille").exists():
        raise RuntimeError("This test needs a clean profile")
    root = Path(tempfile.mkdtemp(prefix="radio-upgrade-", dir=os.environ["RUNNER_TEMP"]))
    setup = asset(root, OLD, False)
    update = asset(root, DEV, False)
    installed = root / "Quill Radio"
    seed(host, "Installed")
    flags = ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"]
    subprocess.run([str(setup), *flags, f"/DIR={installed}"], check=True, timeout=300)
    original = (installed / LAUNCHER).read_bytes()
    app = subprocess.Popen([str(installed / LAUNCHER)])
    close_radio(installed, False)
    assert app.wait(timeout=30) == 0
    verify(host, "Installed")
    # A staged download can disappear before the app has finished closing.
    # The actual helper must report failure and relaunch the existing copy.
    gone = subprocess.Popen([sys.executable, "-c", "pass"])
    gone.wait(timeout=15)
    failed = root / "missing.bat"
    result = root / "missing-result.json"
    failed.write_text(
        build_apply_update_script(
            pid=gone.pid,
            mode="installer",
            install_dir=installed,
            exe_path=installed / LAUNCHER,
            log_path=root / "missing.log",
            setup_exe=root / "absent-setup.exe",
            result_file=result,
            from_version=OLD,
            to_version=DEV,
        ),
        encoding="utf-8",
    )
    subprocess.run(["cmd.exe", "/c", str(failed)], timeout=120, check=True)
    close_radio(installed, False)
    assert json.loads(result.read_text("utf-8")) == {
        "install_failed": True,
        "version": OLD,
        "failed_version": DEV,
    }
    assert (installed / LAUNCHER).read_bytes() == original
    verify(host, "Installed")
    print("Missing installer recovered to 3.0.4.", flush=True)
    dev_zip = asset(root, DEV, True)
    check_edition(installed, update, dev_zip, portable=False)
    apply(root, installed, update, False, DEV)
    verify(host, "Installed")
    if DEV != BASELINE:
        from standalone.radio.scripts.verify_windows_coexistence import check

        check(root, installed, host, DEV)
    print("Installed upgrade passed. Checking portable isolation.", flush=True)
    old_zip = asset(root, OLD, True)
    portable = stage_portable_update(old_zip, root / "Portable", exe_name=LAUNCHER)
    # The original 3.0.4 launcher joined its interpreter arguments with bare
    # spaces. Exercise that copy in a compatible location, then explicitly
    # move the updated bundle into a spaced path before rolling back.
    assert " " not in str(portable)
    seed(portable / "data", "Portable")
    app = subprocess.Popen([str(portable / LAUNCHER)])
    close_radio(portable, True)
    assert app.wait(timeout=30) == 0
    for version, archive in ((DEV, dev_zip), (OLD, old_zip)):
        stage = stage_portable_update(archive, root / f"stage-{version}", exe_name=LAUNCHER)
        incoming = (stage / LAUNCHER).read_bytes()
        if version == DEV:
            check_edition(portable, update, dev_zip, portable=True)
            check_interrupted_swap(root, portable, stage)
            verify(host, "Installed")
        else:
            check_edition(portable, setup, old_zip, portable=True)
        apply(root, portable, stage, True, version)
        assert (portable / LAUNCHER).read_bytes() == incoming
        if version == DEV:
            spaced = portable.rename(root / "Radio with spaces")
            app = subprocess.Popen([str(spaced / LAUNCHER)])
            close_radio(spaced, True)
            assert app.wait(timeout=30) == 0
            verify(spaced / "data", "Portable")
            spaced.rename(portable)
            print("Updated portable Radio launched from a spaced path.", flush=True)
        verify(portable / "data", "Portable")
        verify(host, "Installed")
    print("Portable upgrade and return to 3.0.4 passed.", flush=True)
    check_edition(installed, setup, old_zip, portable=False)
    apply(root, installed, setup, False, OLD)
    assert (installed / LAUNCHER).read_bytes() == original
    verify(host, "Installed")
    subprocess.run([str(installed / "unins000.exe"), *flags], check=True, timeout=180)
    assert not (installed / LAUNCHER).exists()
    verify(host, "Installed")
    verify(portable / "data", "Portable")
    verify(root / "recovered" / "data", "Earlier")
    print("Installed return to 3.0.4 and uninstall preserved both profiles.", flush=True)


if __name__ == "__main__":
    main()
