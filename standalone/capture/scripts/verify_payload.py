"""Reject incomplete Capture build folders or malformed portable bundles."""

from __future__ import annotations

import struct
import sys
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

REQUIRED = {
    "QuillCapture.exe",
    "LICENSE.txt",
    "THIRD-PARTY-NOTICES.txt",
    "README.txt",
    "tools/ffmpeg/ffmpeg.exe",
    "tools/ffmpeg/ffprobe.exe",
    "tools/ffmpeg/LICENSE.GPLv3.txt",
    "tools/ffmpeg/README-SOURCE.txt",
    *(
        f"docs/{stem}.{ext}"
        for stem in ("userguide", "keyboard-reference", "release-notes")
        for ext in ("md", "html", "epub")
    ),
}


def verify_exe(exe: bytes, name: str) -> None:
    if len(exe) < 64 or exe[:2] != b"MZ":
        raise ValueError(f"{name} is not a Windows executable")
    (header,) = struct.unpack_from("<I", exe, 60)
    if header + 6 > len(exe) or exe[header : header + 6] != b"PE\0\0\x64\x86":
        raise ValueError(f"{name} is not a Windows AMD64 executable")


def _check_names(names: set[str], *, portable: bool) -> None:
    needed = REQUIRED
    if portable:
        needed = needed | {"capture-portable.flag", "data/README.txt"}
        if any(name.startswith("data/") and name != "data/README.txt" for name in names):
            raise ValueError("Portable bundle cannot contain saved profile data")
    elif any(name == "capture-portable.flag" or name.startswith("data/") for name in names):
        raise ValueError("Installer staging contains portable files")
    missing = needed - names
    if missing:
        raise ValueError("Missing payload files: " + ", ".join(sorted(missing)))
    for pattern in ("_prism_cffi.pyd", "windows_capture.pyd", "portaudio.dll"):
        # Wheel suffixes vary (e.g. _prism_cffi.cp313-win_amd64.pyd).
        stem, ext = pattern.rsplit(".", 1)
        if not any(
            stem.casefold() in PurePosixPath(n).name.casefold() and n.casefold().endswith("." + ext)
            for n in names
        ):
            raise ValueError(f"Missing native wheel payload: {pattern}")


def verify(path: Path) -> None:
    if path.is_dir():
        names = {p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file()}
        _check_names(names, portable=False)
        for name in ("QuillCapture.exe", "tools/ffmpeg/ffmpeg.exe", "tools/ffmpeg/ffprobe.exe"):
            with (path / name).open("rb") as f:
                verify_exe(f.read(4096), name)
        return
    with ZipFile(path) as bundle:
        names = set()
        for member in bundle.infolist():
            # Windows ZipInfo.filename normalizes backslashes; validate before
            # accepting that rewritten path or passing it to an extractor.
            name = member.orig_filename
            bits = PurePosixPath(name).parts
            if "\\" in name or ".." in bits or ":" in name or not bits or bits[0] != "QuillCapture":
                raise ValueError(f"Nonstandard or unsafe ZIP path: {name!r}")
            if not member.is_dir():
                relative = name.removeprefix("QuillCapture/")
                if relative in names:
                    raise ValueError(f"Duplicate ZIP path: {name!r}")
                names.add(relative)
        _check_names(names, portable=True)
        if bundle.read("QuillCapture/capture-portable.flag").strip() != b"QUILL Capture Portable":
            raise ValueError("Invalid portable marker")
        for name in ("QuillCapture.exe", "tools/ffmpeg/ffmpeg.exe", "tools/ffmpeg/ffprobe.exe"):
            with bundle.open("QuillCapture/" + name) as f:
                verify_exe(f.read(4096), name)
        bad = bundle.testzip()
        if bad:
            raise ValueError(f"ZIP integrity failed: {bad}")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
    print(f"Package layout verified: {sys.argv[1]}")
