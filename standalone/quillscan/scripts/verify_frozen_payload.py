"""Fail the build when the frozen QUILL Scan folder lacks a file it loads at run time.

    python verify_frozen_payload.py <dist>/QuillScan

PyInstaller collects what it can see imported, plus what the build script names.
A name it cannot resolve is skipped without an error, so a wrong name ships a
build that starts, shows its window and is missing a whole capability. That is
how a signed 1.0.0 build went out to testing with no screen-reader speech:
``--collect-all prismatoid`` named the package's install name, not ``prism``,
the name it imports as, and its native folder was never copied. Every
announcement fell back to the status text, so F4 seemed to do nothing.

Each entry is a path under ``_internal`` (a glob, because an extension module's
file name carries the Python version) and what the user loses without it.
"""

import sys
from pathlib import Path

REQUIRED = {
    "prism/_native/prism.dll": "screen-reader speech and braille (Prism)",
    "prism/_native/_prism_cffi.pyd": "screen-reader speech and braille (Prism's bridge)",
    "_cffi_backend*.pyd": "screen-reader speech and braille (the bridge's own loader)",
    "pagescan/_native.pyd": "finding scanners and scanning (PageScan)",
    "zxingcpp/zxingcpp*.pyd": "reading barcodes and QR codes on a page (zxing-cpp)",
    "wx/_core*.pyd": "the window itself (wxPython)",
    # Scan starts the sound manager, but without the pack every cue -- the
    # camera shutter, scan done, errors -- played into nothing (2026-12-08).
    "quill/assets/sound_packs/ink/manifest.json": "sound cues (the Ink sound pack)",
    "quill/assets/sound_packs/ink/scan_camera_shutter.wav": "the camera shutter sound",
    "quill/assets/sound_packs/ink/scan_camera_locked.wav": "the camera's lined-up chime",
    "_sounddevice_data/portaudio-binaries/libportaudio64bit.dll": "the camera's guiding tone",
    # Check AI Description describes this picture; without it the command said
    # "its sample picture is missing from this copy" (final testing, 2026-12-09).
    "quill/data/ai_check/shapes.png": "Check AI Description's sample picture",
}


def missing(folder: Path) -> list[str]:
    """One sentence for each required file that is not under *folder*'s ``_internal``."""
    internal = folder / "_internal"
    return [
        f"{relative} is missing: {purpose} would not work."
        for relative, purpose in REQUIRED.items()
        if not any(internal.glob(relative))
    ]


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: verify_frozen_payload.py <frozen QuillScan folder>")
        return 2
    problems = missing(Path(argv[1]))
    for line in problems:
        print(line)
    if not problems:
        print(f"Frozen payload complete: {len(REQUIRED)} required files present.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
