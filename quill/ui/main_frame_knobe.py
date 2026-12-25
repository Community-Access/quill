"""QUILL's half of KNOBE document provenance (#4155).

File > Document Provenance, and the two refusals that keep a sealed file from
being written over. The reading, the checking and every sentence are shared
with QUILL Lite (``quill.core.knobe``, ``quill.ui.knobe_provenance``); this
mixin only says how QUILL opens a new untitled document and shows a box.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.knobe import is_knobe_path
from quill.core.knobe.reader import PROVENANCE_TITLE, save_refusal, target_refusal

__all__ = ["KnobeProvenanceMixin"]


class KnobeProvenanceMixin:
    """Document Provenance and the save refusals for a ``.knobe.md``."""

    def document_provenance(self) -> None:
        """File > Document Provenance: the record, and what can be done from it."""
        from quill.ui.knobe_provenance import run_provenance

        host: Any = self
        run_provenance(
            host.frame,
            getattr(host.document, "path", None),
            say=host._set_status,
            open_text=host._power_tools_open_text_in_new_buffer,
            show=host._show_modal_dialog,
        )

    def _refuse_knobe_save(self, path: Path) -> bool:
        """Save on an opened KNOBE: say why, then Save As. True when refused."""
        if not is_knobe_path(path):
            return False
        host: Any = self
        wx = host._wx
        host._show_message_box(
            save_refusal(Path(path).name) + ".", PROVENANCE_TITLE, wx.ICON_INFORMATION | wx.OK
        )
        host.save_file_as()
        return True

    def _refuse_knobe_target(self, target: Path) -> bool:
        """A Save As name ending ``.knobe.md``: refused, with where to go instead."""
        if not is_knobe_path(target):
            return False
        host: Any = self
        wx = host._wx
        host._show_message_box(
            target_refusal("QUILL"), "Format not supported", wx.ICON_INFORMATION | wx.OK
        )
        return True
