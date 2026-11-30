"""What each failed clipboard step means for an external-text operation.

Extracted from :mod:`quill.platform.windows.text_transaction` (GATE-11): the
table grows with every way the clipboard can refuse, and the transaction should
not carry it.

Windows-only, wx-free.
"""

from __future__ import annotations

from quill.core.external_text import ExternalTextReason, OperationStatus
from quill.platform.windows.clipboard_transaction import ClipboardStatus

__all__ = ["CLIPBOARD_PROBLEMS"]

#: Clipboard status -> (operation status, reason, the sentence spoken).
CLIPBOARD_PROBLEMS: dict[ClipboardStatus, tuple[OperationStatus, ExternalTextReason, str]] = {
    ClipboardStatus.UNAVAILABLE: (
        OperationStatus.FAILED,
        ExternalTextReason.ADAPTER_UNAVAILABLE,
        "The clipboard could not be used for this operation.",
    ),
    ClipboardStatus.UNSUPPORTED: (
        OperationStatus.FAILED,
        ExternalTextReason.ADAPTER_UNAVAILABLE,
        "The clipboard holds something that cannot be put back safely, such as a "
        "picture or files, so it was left alone and nothing was pasted.",
    ),
    ClipboardStatus.TOO_LARGE: (
        OperationStatus.FAILED,
        ExternalTextReason.FAILED,
        "The replacement text exceeds the clipboard transaction limit.",
    ),
    ClipboardStatus.CHANGED: (
        OperationStatus.STALE,
        ExternalTextReason.CLIPBOARD_CHANGED,
        "The clipboard changed during the operation; newer contents were preserved.",
    ),
    ClipboardStatus.TIMEOUT: (
        OperationStatus.TIMEOUT,
        ExternalTextReason.TIMEOUT,
        "The clipboard operation exceeded its time limit.",
    ),
    ClipboardStatus.FAILED: (
        OperationStatus.FAILED,
        ExternalTextReason.FAILED,
        "The clipboard operation failed before it completed.",
    ),
}
