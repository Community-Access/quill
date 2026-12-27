"""Put a prepared file in the original Lite document control, invalidating task leases."""

from __future__ import annotations

from quill.core.lite.open_prepare import PreparedDocument
from quill.ui.richedit_editing import PLAIN, RICH


class DocumentFileCommitMixin:
    def _commit_rich(self, prepared: PreparedDocument) -> None:
        """Hand the already-scanned, sanitised RTF to the TOM."""
        self._check_mode_available(RICH)
        from quill.ui.document_task_target import replace_lite_document

        replace_lite_document(self)
        self._set_mode_internal(RICH)
        self.editor.set_rtf(prepared.rtf)
        self._apply_rich_theme_colour()
        if prepared.blocked:
            self._announce("Removed for safety: " + ", ".join(prepared.blocked))

    def _commit_plain(self, prepared: PreparedDocument) -> None:
        from quill.ui.document_task_target import replace_lite_document

        replace_lite_document(self)
        self.encoding, self.newline = prepared.encoding, prepared.newline
        self._set_mode_internal(PLAIN)
        self.control.ChangeValue(prepared.text)
