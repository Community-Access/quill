"""The clipboard privacy markers Windows apps put on data that must not be kept.

Password managers, banking apps and QUILL's own clipboard borrow mark what they
put on the clipboard with registered formats that tell clipboard historians "do
not record this". Honouring them is a courtesy every well-behaved clipboard
reader pays; ignoring them turns a research-notes feature into a plaintext
secret logger (#2647) and a temporary borrow into a cloud-synced copy (#2426).

This module is the shared, platform-free half: the format names, the DWORD
payloads and the one rule for reading them. The Windows probe lives in
:mod:`quill.platform.windows.clipboard_privacy`; QUILL Lite gets the same check
because the rule is here.
"""

from __future__ import annotations

from collections.abc import Callable

__all__ = [
    "CAN_INCLUDE_IN_HISTORY",
    "CAN_UPLOAD_TO_CLOUD",
    "EXCLUDE_FROM_MONITOR",
    "PRIVATE_MARKER_PAYLOADS",
    "VIEWER_IGNORE",
    "is_private_clipboard",
]

EXCLUDE_FROM_MONITOR = "ExcludeClipboardContentFromMonitorProcessing"
CAN_INCLUDE_IN_HISTORY = "CanIncludeInClipboardHistory"
CAN_UPLOAD_TO_CLOUD = "CanUploadToCloudClipboard"
VIEWER_IGNORE = "Clipboard Viewer Ignore"

#: What a writer registers to say "private": the format name and the 4-byte
#: payload that goes with it. For the two ``Can...`` formats the value 0 is the
#: refusal; for the other two the format's presence is the whole message.
PRIVATE_MARKER_PAYLOADS: tuple[tuple[str, bytes], ...] = (
    (EXCLUDE_FROM_MONITOR, (1).to_bytes(4, "little")),
    (CAN_INCLUDE_IN_HISTORY, (0).to_bytes(4, "little")),
    (CAN_UPLOAD_TO_CLOUD, (0).to_bytes(4, "little")),
    (VIEWER_IGNORE, (1).to_bytes(4, "little")),
)


def is_private_clipboard(
    has_format: Callable[[str], bool],
    read_dword: Callable[[str], int | None],
) -> bool:
    """Whether the clipboard's owner asked that its content not be recorded.

    *has_format* says whether a registered format is on the clipboard;
    *read_dword* returns that format's DWORD value, or None when it cannot be
    read. Presence of ``ExcludeClipboardContentFromMonitorProcessing`` or
    ``Clipboard Viewer Ignore`` is a request on its own. The ``Can...`` formats
    only refuse when their value is 0 -- a 1 is an explicit yes.
    """
    if has_format(EXCLUDE_FROM_MONITOR) or has_format(VIEWER_IGNORE):
        return True
    for name in (CAN_INCLUDE_IN_HISTORY, CAN_UPLOAD_TO_CLOUD):
        if has_format(name) and read_dword(name) == 0:
            return True
    return False
