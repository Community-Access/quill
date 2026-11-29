"""Command-line and GUI entry point for Quill Radio for Mac.

``python -m quill_radio_mac`` and the ``quill-radio-mac`` console and GUI
scripts declared in ``pyproject.toml`` all land in :func:`main`. Before
2026-11 this module did not exist, so every one of those entry points died
with ``ModuleNotFoundError`` before printing anything.

Honest status: the window itself (``quill_radio_mac.ui.frame``: the
wxPython frame, the mpv engine and the dialogs, tasks 7 to 10 of
``docs/superpowers/plans/2026-07-16-quill-radio-mac.md``) was never
captured into this tree, and cannot be written or verified without a Mac.
:func:`main` therefore launches the window when that module exists and
otherwise says plainly that it does not, and exits non-zero, rather than
crashing with a traceback or pretending to start.

Threading contract: runs on the process's main thread. Importing this
module performs no IO and never imports wx; the window module is imported
inside :func:`main`, so the wx-free import contract of the package holds
(``python -c "import quill_radio_mac.app"`` works without wxPython).

macOS notes: the GUI must be started from the main thread for AppKit to
accept the process as an application, which ``main`` satisfies as long as
it is called from the interpreter's entry point.
"""

from __future__ import annotations

import importlib
import sys
from collections.abc import Sequence

from quill_radio_mac import APP_DISPLAY_NAME, __version__

#: Exit status when the interface is not available in this build.
EXIT_NO_UI = 2

_FRAME_MODULE = "quill_radio_mac.ui.frame"

NO_UI_MESSAGE = (
    f"{APP_DISPLAY_NAME} {__version__}: the window is not part of this build yet. "
    "Only the core library (stations, favorites, history, recording, schedules) "
    "is present, so there is nothing to start. See the README in "
    "standalone/radio-mac for what exists."
)


def main(argv: Sequence[str] | None = None) -> int:
    """Run the app and return a process exit status.

    ``--version`` prints the version and returns 0 without touching wx.
    Anything else starts the window, or returns :data:`EXIT_NO_UI` with an
    explanation on stderr when the window module is not in this build.
    """
    args = list(sys.argv[1:] if argv is None else argv)
    if "--version" in args:
        print(f"{APP_DISPLAY_NAME} {__version__}")
        return 0

    try:
        frame_module = importlib.import_module(_FRAME_MODULE)
    except ModuleNotFoundError as exc:
        # Only the window module (or its package) being absent means "no UI
        # yet". A missing dependency inside it (wx, pyobjc) is a real fault
        # the user and the developer both need to see.
        if exc.name in {_FRAME_MODULE, _FRAME_MODULE.rpartition(".")[0]}:
            print(NO_UI_MESSAGE, file=sys.stderr)
            return EXIT_NO_UI
        raise
    run = getattr(frame_module, "run", None)
    if run is None:
        print(NO_UI_MESSAGE, file=sys.stderr)
        return EXIT_NO_UI
    status = run(args)
    return 0 if status is None else int(status)
