"""The emergency removal tool (tools/QuillRemovalTool.ps1, issue #5101).

Every test runs the real script with Windows PowerShell in a sandbox: the
tool's test hook (``QUILL_REMOVAL_TEST_ROOT`` and
``QUILL_REMOVAL_TEST_REGISTRY``) moves every folder it looks at under a
temporary directory and every registry key under
``HKCU\\Software\\QuillRemovalToolTest\\<random>``, so nothing here can reach
the real machine. Answers are piped to stdin, the way a person types them.

The layouts are the ones the tool exists for: a normal per-user install, an
orphan whose program is gone but whose startup entry still fires (the
reported case), a portable copy, QUILL for All 0.9.x installed for all users,
and the Notepad takeover QUILL Lite leaves behind.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

pytestmark = [
    pytest.mark.skipif(sys.platform != "win32", reason="Windows PowerShell tool"),
    # Each test starts Windows PowerShell at least once; a cold start on a busy
    # runner can take longer than the suite-wide 30 seconds by itself.
    pytest.mark.timeout(300),
]

if sys.platform == "win32":
    import winreg

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "tools" / "QuillRemovalTool.ps1"

RADIO_GUID = "35DAB52F-94BB-475C-BA97-A5059C85B3D1"
CAST_GUID = "316B5D30-E16B-4973-95B6-968F5D897FD7"
WEATHER_GUID = "7B0C2E14-9A3D-4F6B-B1E2-8C5D3A9F0E21"
QUILL_GUID = "6E0A1C52-4A90-4C6E-A8A1-3C2A16E2B7F2"
LITE_GUID = "3F1B6C08-2D47-4A19-9E63-5C7A08B41D22"
UNINSTALL = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
IFEO = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Image File Execution Options\notepad.exe"
FILE_EXTS = r"Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts"


def _powershell() -> str:
    system_root = os.environ.get("SystemRoot", r"C:\Windows")
    candidate = Path(system_root) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    return str(candidate) if candidate.is_file() else "powershell.exe"


class Sandbox:
    """A fake computer: folders under *root*, registry under a private HKCU key."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.reg = rf"Software\QuillRemovalToolTest\{uuid.uuid4().hex}"
        self.user = root / "User"
        self.appdata = self.user / "AppData" / "Roaming"
        self.local = self.user / "AppData" / "Local"
        self.programs = self.local / "Programs"
        self.program_files = root / "Program Files"
        self.desktop = self.user / "Desktop"
        self.downloads = self.user / "Downloads"
        self.documents = self.user / "Documents"
        self.start_menu = self.appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs"
        self.runtime = self.local / "QuillVille" / "Runtime"
        self.family = self.appdata / "Quill"
        for folder in (
            self.desktop,
            self.downloads,
            self.documents,
            root / "Temp",
            root / "Windows",
        ):
            folder.mkdir(parents=True, exist_ok=True)

    # -- registry -------------------------------------------------------------
    def _path(self, hive: str, view: str, path: str) -> str:
        return rf"{self.reg}\{hive}{view}\{path}"

    def set(self, hive: str, view: str, path: str, name: str, value: str) -> None:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, self._path(hive, view, path)) as key:
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)

    def key(self, hive: str, view: str, path: str) -> None:
        winreg.CreateKey(winreg.HKEY_CURRENT_USER, self._path(hive, view, path)).Close()

    def has_key(self, hive: str, view: str, path: str) -> bool:
        try:
            winreg.OpenKey(winreg.HKEY_CURRENT_USER, self._path(hive, view, path)).Close()
        except OSError:
            return False
        return True

    def value(self, hive: str, view: str, path: str, name: str) -> str | None:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self._path(hive, view, path)) as key:
                return str(winreg.QueryValueEx(key, name)[0])
        except OSError:
            return None

    def cleanup(self) -> None:
        def _delete(root: int, path: str) -> None:
            try:
                with winreg.OpenKey(root, path) as key:
                    while True:
                        try:
                            child = winreg.EnumKey(key, 0)
                        except OSError:
                            break
                        _delete(root, rf"{path}\{child}")
            except OSError:
                return
            winreg.DeleteKey(root, path)

        _delete(winreg.HKEY_CURRENT_USER, self.reg)

    # -- layouts --------------------------------------------------------------
    def file(self, path: Path, text: str = "x") -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def runtime_slot(self, slot: str = "3.14") -> Path:
        folder = self.runtime / slot
        self.file(
            folder / "quillville-runtime.json",
            '{"python": "3.14.8", "build": "2026-12-01T00:00:00Z"}',
        )
        self.file(folder / "QuillVilleRuntime.exe")
        self.file(folder / "Lib" / "quill" / "__init__.py")
        return folder

    def install(
        self,
        folder: Path,
        exe: str,
        guid: str,
        *,
        hive: str = "HKCU",
        view: str = "",
        version: str = "4.0.0",
        slot: str | None = "3.14",
        name: str = "",
        key_suffix: str = "}_is1",
    ) -> Path:
        self.file(folder / exe)
        self.file(folder / "unins000.exe")
        ini = f"[app]\nversion={version}\n"
        if slot:
            ini += f"[runtime]\nslot={slot}\n"
        self.file(folder / "quill-app-version.ini", ini)
        key = rf"{UNINSTALL}\{{{guid}{key_suffix}"
        self.set(hive, view, key, "DisplayName", name or exe)
        self.set(hive, view, key, "DisplayVersion", version)
        self.set(hive, view, key, "Publisher", "Community Access")
        self.set(hive, view, key, "InstallLocation", str(folder) + "\\")
        self.set(hive, view, key, "UninstallString", f'"{folder}\\unins000.exe"')
        return folder

    def shortcut(self, link: Path, target: str) -> None:
        link.parent.mkdir(parents=True, exist_ok=True)
        command = (
            "$s = New-Object -ComObject WScript.Shell; "
            f"$l = $s.CreateShortcut('{link}'); $l.TargetPath = '{target}'; $l.Save()"
        )
        subprocess.run([_powershell(), "-NoProfile", "-Command", command], check=True, timeout=60)

    # -- running the tool -----------------------------------------------------
    def run(
        self, *args: str, answers: list[str] | None = None, admin: bool = False
    ) -> subprocess.CompletedProcess[str]:
        env = dict(os.environ)
        env["QUILL_REMOVAL_TEST_ROOT"] = str(self.root)
        env["QUILL_REMOVAL_TEST_REGISTRY"] = self.reg
        env["QUILL_REMOVAL_TEST_ADMIN"] = "1" if admin else "0"
        stdin = "\n".join(answers or []) + "\n"
        return subprocess.run(
            [
                _powershell(),
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(SCRIPT),
                *args,
            ],
            input=stdin,
            capture_output=True,
            text=True,
            env=env,
            timeout=600,
        )


@pytest.fixture
def box(tmp_path: Path):
    sandbox = Sandbox(tmp_path / "pc")
    yield sandbox
    sandbox.cleanup()


def _radio_installed(box: Sandbox) -> Path:
    box.runtime_slot()
    folder = box.install(
        box.programs / "Quill Radio", "QuillRadio.exe", RADIO_GUID, name="Quill Radio 4.0.0"
    )
    box.set("HKCU", "", RUN, "QuillRadio", f'"{folder}\\QuillRadio.exe" --tray')
    box.file(box.family / "settings.json", "{}")
    box.file(box.family / "radio" / "favourites.json", "[]")
    box.file(box.family / "models" / "big-model.bin", "m" * 2048)
    return folder


def _output(result: subprocess.CompletedProcess[str]) -> str:
    return result.stdout + result.stderr


# -------------------------------------------------------------------------- #
# Detection
# -------------------------------------------------------------------------- #


def test_detects_installed_portable_orphan_and_09x(box: Sandbox) -> None:
    _radio_installed(box)
    # The reported case: Cast uninstalled, its startup entry left behind.
    box.set(
        "HKCU",
        "",
        RUN,
        "QuillCast",
        r'"C:\Users\Nobody\AppData\Local\Programs\QUILL Cast\QuillCast.exe" --tray',
    )
    box.set("HKCU", "", rf"{UNINSTALL}\{{{CAST_GUID}}}_is1", "DisplayName", "QUILL Cast")
    box.set(
        "HKCU",
        "",
        rf"{UNINSTALL}\{{{CAST_GUID}}}_is1",
        "UninstallString",
        r'"C:\gone\unins000.exe"',
    )
    # A portable QUILL Lite in Downloads, one folder down as a zip unpacks.
    portable = box.downloads / "QuillLite-Portable-1.1.2" / "QuillLite"
    box.file(portable / "QuillLite.exe")
    box.file(portable / "data" / "settings.json", "{}")
    # QUILL for All 0.9.0 Beta 2, installed for all users. Its AppId was
    # written {{GUID}} in that script, so the key may carry a doubled brace.
    box.install(
        box.program_files / "QUILL for All",
        "quill.exe",
        QUILL_GUID,
        hive="HKLM",
        view="64",
        version="0.9.0 Beta 2",
        slot=None,
        name="QUILL for All 0.9.0 Beta 2",
        key_suffix="}}_is1",
    )

    result = box.run("-All", "-KeepData", "-DryRun")
    out = _output(result)
    assert result.returncode == 0, out
    assert "Quill Radio, version 4.0.0." in out
    assert "QUILL Cast." in out
    assert "the program it starts is missing" in out
    assert "Its uninstaller is missing" in out
    assert f"Portable copy: {portable}" in out
    assert "QUILL for All, version 0.9.0 Beta 2." in out
    assert "for all users" in out
    assert "Shared QuillVille Runtime 3.14." in out
    assert "Used by: Quill Radio." in out


def test_unrelated_folder_with_a_quill_name_is_left_alone(box: Sandbox) -> None:
    box.file(box.programs / "Quill" / "readme.txt", "someone else's Quill")
    result = box.run("-All", "-RemoveData")
    out = _output(result)
    assert "does not look like QUILL's" in out
    assert (box.programs / "Quill" / "readme.txt").exists()


def test_nothing_found(box: Sandbox) -> None:
    result = box.run()
    assert result.returncode == 0
    assert "Nothing needs removing" in result.stdout


# -------------------------------------------------------------------------- #
# Dry run, log and the allowlist
# -------------------------------------------------------------------------- #


def test_dry_run_changes_nothing_and_writes_the_log(box: Sandbox) -> None:
    folder = _radio_installed(box)
    log = box.root / "logs" / "removal.log"
    result = box.run("-All", "-RemoveData", "-RemoveModels", "-DryRun", "-Log", str(log))
    out = _output(result)
    assert result.returncode == 0, out
    assert "Dry run: nothing was changed." in out
    assert (folder / "QuillRadio.exe").exists()
    assert (box.family / "settings.json").exists()
    assert (box.runtime / "3.14" / "QuillVilleRuntime.exe").exists()
    assert box.value("HKCU", "", RUN, "QuillRadio") is not None
    text = log.read_text(encoding="utf-8")
    assert "Delete the program folder" in text
    assert "Dry run: nothing was changed." in text


def test_whatif_is_a_dry_run(box: Sandbox) -> None:
    folder = _radio_installed(box)
    result = box.run("-All", "-RemoveData", "-WhatIf")
    assert "Dry run: nothing was changed." in result.stdout
    assert (folder / "QuillRadio.exe").exists()


def test_default_log_lands_on_the_desktop(box: Sandbox) -> None:
    _radio_installed(box)
    box.run("-All", "-KeepData")
    logs = list(box.desktop.glob("QuillRemovalTool-*.log"))
    assert len(logs) == 1
    assert "Finished." in logs[0].read_text(encoding="utf-8")


def test_allowlist_refuses_a_custom_data_folder_that_is_a_protected_root(box: Sandbox) -> None:
    # storage-mode.json pointing at Documents must never make Documents a target.
    _radio_installed(box)
    box.file(box.documents / "My letter.docx", "mine")
    box.file(box.documents / "settings.json", "a file of the user's own")
    mode = {"mode": "custom", "path": str(box.documents)}
    box.file(box.family / "storage-mode.json", json.dumps(mode))
    result = box.run("-All", "-RemoveData", "-RemoveModels")
    assert result.returncode in (0, 1), _output(result)
    assert (box.documents / "My letter.docx").exists()
    assert (box.documents / "settings.json").exists()


def test_allowlist_refuses_an_outside_path_in_a_plan(box: Sandbox, tmp_path: Path) -> None:
    # The administrator half re-checks every step it reads from disk.
    outside = tmp_path / "outside"
    victim = box.file(outside / "precious.txt", "keep me")
    plan = box.root / "plan.json"
    step = {
        "Order": 55,
        "Seq": 0,
        "Kind": "DeletePath",
        "Scope": "Machine",
        "Text": "Delete it",
        "Result": "",
        "Path": str(outside),
        "Except": [],
    }
    document = {"Steps": [step], "AllowedRoots": [str(outside)], "Log": ""}
    plan.write_text(json.dumps(document), encoding="utf-8")
    result = box.run("-ExecutePlan", str(plan), admin=True)
    out = _output(result)
    assert victim.exists(), out
    assert "Refused" in out
    assert "Refused" in Path(str(plan) + ".results.json").read_text(encoding="utf-8")


def test_junction_inside_a_product_folder_is_not_followed(box: Sandbox, tmp_path: Path) -> None:
    folder = _radio_installed(box)
    outside = tmp_path / "elsewhere"
    victim = box.file(outside / "keep.txt", "keep me")
    subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(folder / "link"), str(outside)],
        check=True,
        capture_output=True,
    )
    box.run("-All", "-KeepData")
    assert victim.exists()
    assert not folder.exists()


# -------------------------------------------------------------------------- #
# Removal and the data choices
# -------------------------------------------------------------------------- #


def test_all_remove_data_removes_product_leftovers_and_runtime(box: Sandbox) -> None:
    folder = _radio_installed(box)
    box.shortcut(box.start_menu / "Quill Radio" / "Quill Radio.lnk", str(folder / "QuillRadio.exe"))
    box.shortcut(box.desktop / "Quill Radio.lnk", str(folder / "QuillRadio.exe"))
    box.shortcut(box.desktop / "My own thing.lnk", r"C:\Windows\notepad.exe")
    box.set(
        "HKCU",
        "",
        r"Software\Classes\QuillRadio.Media\shell\open\command",
        "",
        f'"{folder}\\QuillRadio.exe" "%1"',
    )
    box.set("HKCU", "", r"Software\Classes\.mp3\OpenWithProgids", "QuillRadio.Media", "")
    box.set("HKCU", "", r"Software\Classes\.mp3\OpenWithProgids", "SomeoneElse.Media", "")
    (box.root / "Tasks").mkdir()
    box.file(box.root / "Tasks" / "QuillRadioScheduledRecordingWake")
    box.file(
        box.root / "credentials.txt",
        "QUILL:assistant:api-key\nquill:radio:acoustid:key\nMicrosoftAccount:user=me\n",
    )
    box.file(box.documents / "Letter.txt", "mine")

    result = box.run("-All", "-RemoveData", "-RemoveModels")
    out = _output(result)
    assert result.returncode == 0, out
    assert not folder.exists()
    assert box.value("HKCU", "", RUN, "QuillRadio") is None
    assert not box.has_key("HKCU", "", rf"{UNINSTALL}\{{{RADIO_GUID}}}_is1")
    assert not (box.start_menu / "Quill Radio").exists()
    assert not (box.desktop / "Quill Radio.lnk").exists()
    assert (box.desktop / "My own thing.lnk").exists()
    assert not box.has_key("HKCU", "", r"Software\Classes\QuillRadio.Media")
    assert (
        box.value("HKCU", "", r"Software\Classes\.mp3\OpenWithProgids", "QuillRadio.Media") is None
    )
    assert (
        box.value("HKCU", "", r"Software\Classes\.mp3\OpenWithProgids", "SomeoneElse.Media") == ""
    )
    assert not (box.root / "Tasks" / "QuillRadioScheduledRecordingWake").exists()
    assert not box.family.exists()
    assert not (box.runtime / "3.14").exists()
    credentials = (box.root / "credentials.txt").read_text(encoding="utf-8")
    assert "QUILL:" not in credentials and "quill:" not in credentials
    assert "MicrosoftAccount:user=me" in credentials
    assert (box.documents / "Letter.txt").exists()
    assert "Finished." in out


def test_keep_data_keeps_settings_and_models(box: Sandbox) -> None:
    folder = _radio_installed(box)
    result = box.run("-All", "-KeepData")
    assert result.returncode == 0, _output(result)
    assert not folder.exists()
    assert (box.family / "settings.json").exists()
    assert (box.family / "models" / "big-model.bin").exists()


def test_backup_data_zips_to_the_desktop_then_removes(box: Sandbox) -> None:
    import zipfile

    _radio_installed(box)
    result = box.run("-All", "-BackupData")
    assert result.returncode == 0, _output(result)
    zips = list(box.desktop.glob("QUILL-backup-shared-settings-*.zip"))
    assert len(zips) == 1
    names = zipfile.ZipFile(zips[0]).namelist()
    assert "Quill/settings.json" in names
    assert "Quill/radio/favourites.json" in names
    assert not any("big-model" in n for n in names), "models are not backed up"
    assert not (box.family / "settings.json").exists()
    # Models are kept unless asked for.
    assert (box.family / "models" / "big-model.bin").exists()


def _lock_exclusively(path: Path) -> int:
    """Open *path* with no sharing at all, so nothing else can read it."""
    import ctypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateFileW.restype = ctypes.c_void_p
    handle = kernel32.CreateFileW(str(path), 0x80000000, 0, None, 3, 0, None)
    assert handle not in (None, ctypes.c_void_p(-1).value)
    return int(handle)


def test_a_backup_that_fails_keeps_the_data(box: Sandbox) -> None:
    import ctypes

    _radio_installed(box)
    locked = box.file(box.family / "radio" / "in-use.json", "{}")
    handle = _lock_exclusively(locked)
    try:
        result = box.run("-All", "-BackupData")
    finally:
        ctypes.WinDLL("kernel32").CloseHandle(ctypes.c_void_p(handle))
    out = _output(result)
    assert "the backup did not succeed, so this data was kept" in out, out
    assert (box.family / "settings.json").exists()
    assert (box.family / "radio" / "favourites.json").exists()
    assert result.returncode == 1


def test_runtime_is_kept_while_a_kept_product_needs_it(box: Sandbox) -> None:
    _radio_installed(box)
    box.install(
        box.programs / "Quill Weather", "QuillWeather.exe", WEATHER_GUID, name="Quill Weather 3.1.1"
    )
    # Remove Radio: yes. Remove Weather: no. Shared data: keep. Models: keep.
    # Go ahead: yes.
    answers = ["1", "2", "1", "1", "1", "1"]
    result = box.run(answers=answers)
    out = _output(result)
    assert "will be kept, because Quill Weather still needs it" in out, out
    assert (box.runtime / "3.14" / "QuillVilleRuntime.exe").exists()
    assert (box.programs / "Quill Weather" / "QuillWeather.exe").exists()
    assert not (box.programs / "Quill Radio").exists()


def test_portable_copy_keep_data_leaves_its_data_folder(box: Sandbox) -> None:
    portable = box.downloads / "Quill Radio Portable"
    box.file(portable / "QuillRadio.exe")
    box.file(portable / "data" / "settings.json", "{}")
    result = box.run("-All", "-KeepData", "-IncludePortable")
    assert result.returncode == 0, _output(result)
    assert not (portable / "QuillRadio.exe").exists()
    assert (portable / "data" / "settings.json").exists()


def test_portable_copies_are_not_removed_by_all_without_include_portable(box: Sandbox) -> None:
    portable = box.downloads / "Quill Radio Portable"
    box.file(portable / "QuillRadio.exe")
    box.file(portable / "data" / "settings.json", "{}")
    box.run("-All", "-RemoveData")
    assert (portable / "QuillRadio.exe").exists()


def test_all_needs_a_data_choice(box: Sandbox) -> None:
    result = box.run("-All")
    assert result.returncode == 2
    assert "-KeepData, -BackupData or -RemoveData" in result.stdout


# -------------------------------------------------------------------------- #
# Notepad and file types
# -------------------------------------------------------------------------- #


def _notepad_layout(box: Sandbox) -> str:
    gone = r"C:\Users\Nobody\AppData\Local\Programs\QuillLite\QuillLite.exe"
    debugger = f'"{gone}" --notepad'
    box.set("HKLM", "64", IFEO, "UseFilter", "1")
    box.set("HKLM", "64", IFEO, "Debugger", debugger)
    # Windows 11: one subkey per Notepad path, each with FilterFullPath.
    box.set("HKLM", "64", rf"{IFEO}\0", "FilterFullPath", r"C:\Windows\System32\notepad.exe")
    box.set("HKLM", "64", rf"{IFEO}\0", "Debugger", debugger)
    box.set("HKLM", "64", rf"{IFEO}\1", "FilterFullPath", r"C:\Windows\notepad.exe")
    box.set("HKLM", "64", rf"{IFEO}\1", "Debugger", debugger)
    # A Microsoft subkey with no Debugger, and another program's hook.
    box.set(
        "HKLM",
        "64",
        rf"{IFEO}\2",
        "FilterFullPath",
        r"C:\Program Files\WindowsApps\Notepad\notepad.exe",
    )
    box.set("HKLM", "64", rf"{IFEO}\3", "FilterFullPath", r"C:\Windows\SysWOW64\notepad.exe")
    box.set(
        "HKLM",
        "64",
        rf"{IFEO}\3",
        "Debugger",
        r'"C:\Tools\Notepad++\notepad++.exe" -notepadStyleCmdline -z',
    )
    # File types QUILL Lite took over for this user.
    box.set("HKCU", "", rf"{FILE_EXTS}\.txt\UserChoice", "ProgId", "QuillLite.Document")
    box.set("HKCU", "", rf"{FILE_EXTS}\.txt\UserChoice", "Hash", "abc=")
    box.set("HKCU", "", rf"{FILE_EXTS}\.log\UserChoice", "ProgId", "txtfile")
    box.set("HKCU", "", rf"{FILE_EXTS}\.md\OpenWithProgids", "QuillLite.Document", "")
    box.set("HKCU", "", rf"{FILE_EXTS}\.md\OpenWithProgids", "VSCode.md", "")
    box.set("HKCU", "", r"Software\Classes\.txt\OpenWithProgids", "QuillLite.Document", "")
    return debugger


def test_notepad_takeover_is_explained_and_put_back(box: Sandbox) -> None:
    _notepad_layout(box)
    # Notepad: yes. File types: yes. Go ahead: yes.
    result = box.run(answers=["1", "1", "1"], admin=True)
    out = _output(result)
    gone = r"C:\Users\Nobody\AppData\Local\Programs\QuillLite\QuillLite.exe"
    said = f"Notepad is set to open QUILL Lite instead ({gone}, which is no longer installed)."
    assert said in out
    assert "recorded in 3 places" in out
    assert "Checked: Notepad opens Notepad again." in out
    for key in (IFEO, rf"{IFEO}\0", rf"{IFEO}\1"):
        assert box.value("HKLM", "64", key, "Debugger") is None
    # Microsoft's own settings survive, and so does another program's hook.
    assert box.value("HKLM", "64", IFEO, "UseFilter") == "1"
    assert (
        box.value("HKLM", "64", rf"{IFEO}\0", "FilterFullPath")
        == r"C:\Windows\System32\notepad.exe"
    )
    assert box.value("HKLM", "64", rf"{IFEO}\2", "FilterFullPath") is not None
    assert "notepad++" in (box.value("HKLM", "64", rf"{IFEO}\3", "Debugger") or "")
    # File types: the QUILL default is cleared, other choices stay.
    assert not box.has_key("HKCU", "", rf"{FILE_EXTS}\.txt\UserChoice")
    assert box.value("HKCU", "", rf"{FILE_EXTS}\.log\UserChoice", "ProgId") == "txtfile"
    assert box.value("HKCU", "", rf"{FILE_EXTS}\.md\OpenWithProgids", "QuillLite.Document") is None
    assert box.value("HKCU", "", rf"{FILE_EXTS}\.md\OpenWithProgids", "VSCode.md") == ""
    assert (
        box.value("HKCU", "", r"Software\Classes\.txt\OpenWithProgids", "QuillLite.Document")
        is None
    )


def test_notepad_needs_administrator_and_says_so(box: Sandbox) -> None:
    debugger = _notepad_layout(box)
    result = box.run("-All", "-KeepData")
    out = _output(result)
    assert "Skipped: needs administrator rights" in out
    assert "Notepad is still set to open a QUILL product" in out
    assert box.value("HKLM", "64", IFEO, "Debugger") == debugger


def test_notepad_keep_answer_leaves_it(box: Sandbox) -> None:
    debugger = _notepad_layout(box)
    result = box.run(answers=["2", "2", "1"], admin=True)
    out = _output(result)
    assert box.value("HKLM", "64", IFEO, "Debugger") == debugger, out
    assert box.has_key("HKCU", "", rf"{FILE_EXTS}\.txt\UserChoice")


def test_notepad_hook_by_module_and_quill_editor(box: Sandbox) -> None:
    box.set(
        "HKLM",
        "64",
        IFEO,
        "Debugger",
        r'"C:\Users\x\AppData\Local\QuillVille\Runtime\3.14\QuillVilleRuntime.exe"'
        " -m quill.apps.lite --notepad",
    )
    box.set("HKLM", "64", rf"{IFEO}\0", "FilterFullPath", r"C:\Windows\System32\notepad.exe")
    box.set(
        "HKLM",
        "64",
        rf"{IFEO}\0",
        "Debugger",
        r'"C:\Program Files\QUILL for All\quill.exe" -m quill --notepad',
    )
    result = box.run("-All", "-KeepData", "-DryRun")
    out = _output(result)
    assert "Notepad is set to open QUILL Lite instead" in out
    assert "Notepad is set to open QUILL for All instead" in out


def test_wrong_answer_repeats_the_question(box: Sandbox) -> None:
    _notepad_layout(box)
    result = box.run(answers=["maybe", "yes", "no", "no"], admin=True)
    out = _output(result)
    assert '"maybe" is not one of the choices' in out
    assert out.count("Put Notepad back, so that Notepad opens Notepad again?") == 2
    assert "Stopped. Nothing was changed." in out


def test_no_answer_stops_safely(box: Sandbox) -> None:
    folder = _radio_installed(box)
    result = box.run(answers=[])
    assert result.returncode == 3
    assert "No answer was given" in result.stdout
    assert (folder / "QuillRadio.exe").exists()


# -------------------------------------------------------------------------- #
# The catalogue matches the installers
# -------------------------------------------------------------------------- #


def test_every_installer_appid_is_in_the_catalogue() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    scripts = sorted(REPO.glob("standalone/*/installer/*.iss")) + [REPO / "installer" / "quill.iss"]
    for script in scripts:
        for guid in re.findall(
            r"^AppId=\{\{([0-9A-Fa-f-]{36})", script.read_text(encoding="utf-8"), re.M
        ):
            if guid.upper().startswith("6D6B0E7C-51A4-4B5E-9E0D-2F8B4C0A913"):
                continue  # the runtime, matched by its stem
            assert guid.upper() in text, (
                f"{script.name}: AppId {guid} is missing from QuillRemovalTool.ps1"
            )


def test_every_startup_value_name_is_in_the_catalogue() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    for module in (REPO / "quill" / "platform" / "windows").glob("*startup.py"):
        for name in re.findall(
            r'^_VALUE_NAME = "([^"]+)"', module.read_text(encoding="utf-8"), re.M
        ):
            assert f"'{name}'" in text, f"{module.name}: Run value {name} is missing"
    for module in ("scheduled_task.py", "recording_wake_task.py"):
        source = (REPO / "quill" / "platform" / "windows" / module).read_text(encoding="utf-8")
        for name in re.findall(r'^_?TASK_NAME = "([^"]+)"', source, re.M):
            assert f"'{name}'" in text, f"{module}: task {name} is missing"


def test_script_is_ascii_for_windows_powershell() -> None:
    # Windows PowerShell 5.1 reads a file without a BOM as ANSI.
    SCRIPT.read_bytes().decode("ascii")


def test_console_wording_has_no_visual_only_cues() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    for banned in ("Clear-Host", "Write-Progress", "-ForegroundColor", "-BackgroundColor", "cls"):
        assert re.search(rf"(?<![\w-]){re.escape(banned)}(?![\w-])", text) is None, banned


def test_test_registry_must_be_the_sandbox_key(box: Sandbox) -> None:
    # The registry hook refuses anything but the test key.
    env = dict(
        os.environ,
        QUILL_REMOVAL_TEST_ROOT=str(box.root),
        QUILL_REMOVAL_TEST_REGISTRY=r"Software\Microsoft",
    )
    result = subprocess.run(
        [
            _powershell(),
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(SCRIPT),
            "-DryRun",
        ],
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
        input="",
    )
    assert result.returncode != 0
    assert "QuillRemovalToolTest" in _output(result)
