"""What each failed clipboard step means for an external-text operation.

Extracted from :mod:`quill.platform.windows.text_transaction` (GATE-11): the
table grows with every way the clipboard can refuse, and the transaction should
not carry it.

Windows-only, wx-free.
"""

from __future__ import annotations

from quill.core.external_text import ExternalTextReason, OperationStatus
from quill.platform.windows.clipboard_transaction import ClipboardStatus, PasteWait

__all__ = ["CLIPBOARD_PROBLEMS", "PASTE_WAIT_PROBLEMS"]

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

#: How a wait for the target to take Ctrl+V ended, when it did not see the paste
#: land (#4700 / #3467). None of these is success: the text may or may not be
#: there, so each one says to check it rather than inviting a second paste.
PASTE_WAIT_PROBLEMS: dict[PasteWait, tuple[OperationStatus, ExternalTextReason, str]] = {
    PasteWait.UNCONFIRMED: (
        OperationStatus.NEEDS_REVIEW,
        ExternalTextReason.PASTE_UNCONFIRMED,
        "The paste was not confirmed, so check the text. Your clipboard was put back.",
    ),
    PasteWait.CLIPBOARD_CHANGED: (
        OperationStatus.NEEDS_REVIEW,
        ExternalTextReason.PASTE_UNCONFIRMED,
        "The paste was not confirmed, so check the text. The clipboard changed "
        "meanwhile, and the newer contents were kept.",
    ),
    PasteWait.CANCELLED: (
        OperationStatus.CANCELLED,
        ExternalTextReason.CANCELLED,
        "Cancelled before the paste was confirmed, so check the text. Your clipboard "
        "was put back, unless something newer was copied.",
    ),
}
