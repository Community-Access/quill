"""Quill Inkwell's clipboard history, alongside Clipman (parity.md section 6).

A pure, wx-free core:

* :mod:`.model` -- an entry and the words that describe it;
* :mod:`.config` -- what is kept and on which keys (off by default);
* :mod:`.privacy` -- the copies that are never kept;
* :mod:`.store` -- the history, encrypted at rest through a protector;
* :mod:`.keys` -- chords and the clash check;
* :mod:`.sequence` -- marks and paste in order;
* :mod:`.append` -- append mode, speak and clear the clipboard;
* :mod:`.slots` -- clip slots over the Copy Tray, and paste recent;
* :mod:`.commands` -- the system-wide commands and their keys;
* :mod:`.clipman` -- Clipman's formats and command line, read-only;
* :mod:`.service` -- the one object the UI calls.

The Windows halves are :mod:`quill.platform.windows.clipboard_listener`,
:mod:`quill.platform.windows.clipboard_history_windows` and
:mod:`quill.platform.windows.clipman_bridge`. Clipman stays its own app, and
QUILL's Clip Library, Copy Tray and clipboard collector stay as they are.
"""

from __future__ import annotations

from quill.core.clipboard_history.config import ClipboardHistoryConfig
from quill.core.clipboard_history.model import EntryKind, HistoryEntry
from quill.core.clipboard_history.privacy import CaptureContext, ClipboardCapture, SkipReason
from quill.core.clipboard_history.service import (
    CLIPMAN_QUESTION,
    CaptureOutcome,
    ClipboardHistoryService,
    ClipboardPort,
    PasteOffer,
)

__all__ = [
    "CLIPMAN_QUESTION",
    "CaptureContext",
    "CaptureOutcome",
    "ClipboardCapture",
    "ClipboardHistoryConfig",
    "ClipboardHistoryService",
    "ClipboardPort",
    "EntryKind",
    "HistoryEntry",
    "PasteOffer",
    "SkipReason",
]
