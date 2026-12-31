"""Explicit opt-in Explorer selection review; no Player/default/media changes."""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import subprocess
import sys
from pathlib import Path

DIR = Path(__file__).resolve().parent
HELPER = DIR / "QuillPlayerExplorerTest.exe"
CAPTURE = DIR / "manual-selection.txt"
CLSID = "{95EF72AA-93E1-49D3-A70A-0B72C93F1122}"
CLASS_KEY = rf"Software\Classes\CLSID\{CLSID}"
VERB_KEY = r"Software\Classes\AllFilesystemObjects\shell\QuillPlayer.NativeReview"
LABEL = "QUILL Player native multi-select review"


def expected_values() -> dict[str, dict[str, str]]:
    return {
        CLASS_KEY: {"": "QUILL Player disposable native review"},
        CLASS_KEY + r"\LocalServer32": {
            "": subprocess.list2cmdline([str(HELPER), "--test-server", str(CAPTURE)]),
            "ServerExecutable": str(HELPER),
        },
        VERB_KEY: {"MUIVerb": LABEL, "MultiSelectModel": "Player"},
        VERB_KEY + r"\command": {"": "", "DelegateExecute": CLSID},
    }


def verify_hash() -> None:
    manifest = (DIR / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines()
    expected = next(
        (line.split()[0] for line in manifest if line.split() and line.split()[-1] == HELPER.name),
        "",
    )
    actual = hashlib.sha256(HELPER.read_bytes()).hexdigest()
    if not expected or actual != expected.lower():
        raise RuntimeError("Native review executable does not match the artifact checksum")


def notify() -> None:
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)


def enable() -> None:
    import winreg

    verify_hash()
    if CAPTURE.exists():
        raise RuntimeError(
            "Rename or move manual-selection.txt first; reports are never overwritten"
        )
    root = winreg.HKEY_CURRENT_USER
    view = winreg.KEY_WOW64_64KEY
    for path in (CLASS_KEY, VERB_KEY):
        try:
            with winreg.OpenKey(root, path, 0, winreg.KEY_READ | view):
                raise RuntimeError(
                    "Review is already registered or its test key exists; nothing changed"
                )
        except FileNotFoundError:
            pass
    created = []
    try:
        for path, values in expected_values().items():
            with winreg.CreateKeyEx(root, path, 0, winreg.KEY_WRITE | view) as key:
                created.append(path)
                for name, data in values.items():
                    winreg.SetValueEx(key, name, 0, winreg.REG_SZ, data)
    except OSError:
        for path in reversed(created):
            try:
                winreg.DeleteKeyEx(root, path, view)
            except OSError:
                pass
        raise
    notify()
    print(
        "Registered one test-only command. Select multiple local files/folders in Explorer; "
        "Applications or Shift+F10, Show more options on Windows 11, then "
        "QUILL Player native multi-select review. No Player starts."
    )


def disable() -> None:
    import winreg

    root = winreg.HKEY_CURRENT_USER
    view = winreg.KEY_WOW64_64KEY
    keys = expected_values()
    # Verify every exact test value before removing any key. No broad tree deletion.
    for path, values in keys.items():
        with winreg.OpenKey(root, path, 0, winreg.KEY_READ | view) as key:
            for name, expected in values.items():
                actual, kind = winreg.QueryValueEx(key, name)
                if kind != winreg.REG_SZ or actual != expected:
                    raise RuntimeError("Review registration changed; automatic removal refused")
    for path in reversed(keys):
        winreg.DeleteKeyEx(root, path, view)
    notify()
    print("Removed the test-only Explorer verb and COM registration. Report retained locally.")


def show() -> None:
    if not CAPTURE.exists():
        print("No selection report yet. Invoke the native review command from Explorer first.")
        return
    if CAPTURE.is_symlink() or CAPTURE.stat().st_size > 128 * 4097 * 2:
        raise RuntimeError("Invalid local review report")
    paths = CAPTURE.read_bytes().decode("utf-16-le").rstrip("\0").split("\0")
    print(f"Received {len(paths)} selected items, in Explorer's order:")
    for index, path in enumerate(paths, 1):
        print(f"{index}. {path}")


def main() -> int:
    if sys.platform != "win32":
        raise RuntimeError("Native Explorer review requires Windows")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("enable", "show", "disable"))
    args = parser.parse_args()
    {"enable": enable, "show": show, "disable": disable}[args.action]()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
