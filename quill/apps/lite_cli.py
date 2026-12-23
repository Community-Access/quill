"""QUILL Lite's command line (``quill-lite [--rich | --plain] [--scribe] [file ...]``).

Split out of :mod:`quill.apps.lite` (GATE-11: extract, never rebaseline).
"""

from __future__ import annotations

from pathlib import Path

from quill.core.app_version import installed_version
from quill.core.lite import APP_BUILD, APP_NAME, APP_VERSION
from quill.ui.richedit_editing import PLAIN, RICH

__all__ = ["USAGE", "parse_args"]


def parse_args(argv: list[str]) -> tuple[list[Path], str | None, bool, bool, bool]:
    """``(paths, mode, check, new_instance, scribe)`` from the command line.

    With ``--scribe`` the paths are files to convert with Scribe for Documents
    (Explorer's Send To), not files to open."""
    paths: list[Path] = []
    mode: str | None = None
    check = False
    new_instance = False
    scribe = False
    for arg in argv:
        if arg == "--check":
            check = True
        elif arg == "--rich":
            mode = RICH
        elif arg == "--plain":
            mode = PLAIN
        elif arg == "--new-instance":
            new_instance = True
        elif arg == "--scribe":
            scribe = True
        elif arg in {"-h", "--help", "/?"}:
            print(USAGE)
            raise SystemExit(0)
        else:
            paths.append(Path(arg))
    return paths, mode, check, new_instance, scribe


_SHOWN = installed_version(APP_VERSION, build=APP_BUILD)  # this copy's, not the runtime's

USAGE = f"""{APP_NAME} {_SHOWN} -- a notepad-scale editor built for screen readers.

  quill-lite [--rich | --plain] [file ...]
  quill-lite --scribe file ...

  --rich    open a new rich text window as well as any files named
  --plain   open a new plain text window as well as any files named
  --check   write a diagnostic to the data folder and exit without a window
  --scribe  convert the files with Scribe for Documents, in its one Convert dialog
            (what Explorer's Send To runs), instead of opening them
  --new-instance
            open a second QUILL Lite window with its own document numbering,
            instead of handing the files to the copy that is already running
"""
