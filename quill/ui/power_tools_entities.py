"""Encode All Non-ASCII: convert in the background, write back only if still true.

Split out of ``main_frame_power_tools.py`` (GATE-11) for #4491. The conversion
has run on a background thread since #906, because the per-character loop takes
the better part of a minute on a large document -- which is exactly long enough
to keep typing, or to switch to another tab. The result used to be spliced into
the **snapshot** taken at the start and written over the whole editor, so an
edit made meanwhile was silently undone, and after a tab switch the converted
text of one file landed in another.

Now the result is written only where it belongs: into the editor it came from,
while that editor is still the one in front, over the converted span only, and
only if that span still holds the text that was converted. An edit elsewhere in
the document is kept. Anything else is refused with one sentence and the
document is left exactly as it is.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

__all__ = ["STALE_MESSAGE", "WRONG_TAB_MESSAGE", "encode_all_non_ascii"]

STALE_MESSAGE = (
    "The text changed while it was being converted, so nothing was converted. "
    "Run Encode All Non-ASCII again."
)
WRONG_TAB_MESSAGE = (
    "The document that was being converted is no longer the one in front, so "
    "nothing was converted. Switch back to it and run Encode All Non-ASCII again."
)


def encode_all_non_ascii(host: Any) -> None:
    """Replace every non-ASCII character in the selection (or document) with its entity."""
    from quill.core import encoding_tools
    from quill.core.text_units import native_offset, text_index

    if host._document_is_read_only():
        host._set_status("Document is read-only")
        return
    editor = host.editor
    document = host.document
    text = str(editor.GetValue())
    start, end = (text_index(text, int(position)) for position in editor.GetSelection())
    if start == end:
        start, end = 0, len(text)
    segment = text[start:end]

    def _work(_progress: Callable[[str, int, int], None]) -> str:
        return encoding_tools.encode_non_ascii_to_entities(segment)

    def _done(block: object) -> None:
        converted = str(block)
        if host.editor is not editor or host.document is not document:
            host._announce(WRONG_TAB_MESSAGE)
            return
        current = str(editor.GetValue())
        if current[:start] != text[:start] or current[start:end] != segment:
            # Typing after the span is safe and kept; anything that moved or
            # changed the span itself is not ours to overwrite.
            host._announce(STALE_MESSAGE)
            return
        updated = current[:start] + converted + current[end:]
        host._replace_document_text(updated)
        document.set_text(updated)
        editor.SetSelection(
            native_offset(updated, start), native_offset(updated, start + len(converted))
        )
        # #905: a UTF-8 BOM only makes sense when the file still has
        # multi-byte UTF-8 content. Once every non-ASCII character is an
        # HTML entity, the result is pure ASCII, and saving with
        # "utf-8-sig" would keep writing a three-byte BOM prefix nothing
        # in the file needs anymore.
        if document.encoding == "utf-8-sig" and updated.isascii():
            document.encoding = "utf-8"
        host._set_status("Converted non-ASCII characters to HTML entities")

    host._run_background_task("Converting non-ASCII characters", _work, _done)
