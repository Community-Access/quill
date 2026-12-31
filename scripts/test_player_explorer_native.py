"""Windows-hosted native Explorer synthetic COM acceptance (no Player launch)."""

from __future__ import annotations

import argparse
import contextlib
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TEST_CLSID = r"Software\Classes\CLSID\{95EF72AA-93E1-49D3-A70A-0B72C93F1122}"


def run(exe: Path) -> None:
    if sys.platform != "win32":
        raise RuntimeError("This test requires Windows")
    import winreg

    with tempfile.TemporaryDirectory(prefix="quill-explorer-test-") as directory:
        root = Path(directory)
        first = root / "Track 2 with spaces.mp3"
        second = root / "\u97f3\u697d 10.flac"
        for path in (first, second):
            path.write_bytes(b"synthetic path fixture")
        paths = [str(first.resolve()), str(second.resolve()), str(first.resolve())]
        subprocess.run([str(exe), "--self-test", *paths], check=True, timeout=60)
        capture = root / "marshalled-selection.txt"
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, TEST_CLSID):
                raise RuntimeError("Disposable test CLSID already exists; nothing changed")
        except FileNotFoundError:
            pass
        try:
            with winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER, TEST_CLSID + r"\LocalServer32"
            ) as key:
                command = subprocess.list2cmdline([str(exe), "--test-server", str(capture)])
                winreg.SetValueEx(key, "", 0, winreg.REG_SZ, command)
                winreg.SetValueEx(key, "ServerExecutable", 0, winreg.REG_SZ, str(exe))
            # Real COM activation in a separate process; actual marshalled Shell item array.
            subprocess.run([str(exe), "--test-client", *paths], check=True, timeout=60)
            received = capture.read_bytes().decode("utf-16-le").rstrip("\0").split("\0")
            if list(map(os.path.normcase, received)) != list(map(os.path.normcase, paths)):
                raise AssertionError("COM selection changed order or lost a repeated entry")
            capture.unlink()
            too_many = [paths[i % len(paths)] for i in range(129)]
            invalid = subprocess.run(
                [str(exe), "--test-client", *too_many], check=False, timeout=60
            )
            if invalid.returncode == 0 or capture.exists():
                raise AssertionError("Oversized selection was dispatched instead of refused")
        finally:
            # The test server idles out in 1.5 seconds; its CLSID is never installed.
            time.sleep(3)
            with contextlib.suppress(FileNotFoundError):
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, TEST_CLSID + r"\LocalServer32")
            with contextlib.suppress(FileNotFoundError):
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, TEST_CLSID)
    print(
        "PASS: real Shell array, Unicode/space quoting, repeat and order, one COM activation, "
        "duplicate Execute suppression, oversized rejection, cleanup"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    args = parser.parse_args()
    run(args.exe.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
