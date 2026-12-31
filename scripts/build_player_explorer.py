"""Build the isolated Player Explorer COM local server, Windows only."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "quill/native/player_explorer"
sys.path.insert(0, str(ROOT))

from scripts.build_native_launcher import find_cmake, find_msvc, msvc_generator  # noqa: E402


def build(out: Path, *, tests: bool = False) -> Path:
    if sys.platform != "win32":
        raise RuntimeError("Player Explorer COM local server requires Windows")
    cmake = find_cmake()
    if not cmake or not find_msvc():
        raise RuntimeError("CMake and Visual Studio C++ toolchain are required")
    env = {key: value for key, value in os.environ.items() if not key.startswith("CMAKE_")}
    with tempfile.TemporaryDirectory(prefix="quill-player-explorer-") as folder:
        target = Path(folder) / "build"
        subprocess.run(
            [
                cmake,
                "-S",
                str(SOURCE),
                "-B",
                str(target),
                "-G",
                msvc_generator(),
                "-A",
                "x64",
                f"-DBUILD_TESTING={'ON' if tests else 'OFF'}",
            ],
            env=env,
            timeout=600,
            check=True,
        )
        subprocess.run(
            [cmake, "--build", str(target), "--config", "Release"],
            env=env,
            timeout=600,
            check=True,
        )
        out.mkdir(parents=True, exist_ok=True)
        names = ["QuillPlayerExplorer.exe"]
        if tests:
            names.append("QuillPlayerExplorerTest.exe")
        for name in names:
            source = target / "Release" / name
            if not source.is_file():
                raise RuntimeError(f"Native build did not produce {name}")
            shutil.copy2(source, out / name)
    return out / "QuillPlayerExplorer.exe"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--tests", action="store_true")
    args = parser.parse_args()
    build(args.out.resolve(), tests=args.tests)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
