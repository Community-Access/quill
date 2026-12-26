"""QUILL's half of KNOBE document provenance (#4155).

File > Document Provenance, the two refusals that keep a sealed file from
being written over, and the two QUILL-only authoring commands: File > Export
as KNOBE and File > Save as KNOBE Adaptation (``quill.ui.knobe_export``; the
issue plans authoring for QUILL first, and QUILL Lite may follow, never lead).
The reading, the checking and every sentence are shared
with QUILL Lite (``quill.core.knobe``, ``quill.ui.knobe_provenance``); this
mixin only says how QUILL opens a new untitled document and shows a box.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from quill.core.knobe import is_knobe_path
from quill.core.knobe.reader import PROVENANCE_TITLE, save_refusal, target_refusal

if TYPE_CHECKING:
    from quill.ui.knobe_export import ExportSteps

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

    # -- authoring (QUILL only in the first release) ---------------------------

    def _knobe_steps(self, title: str) -> ExportSteps:
        """The windows of either authoring command, on QUILL's modal path."""
        from quill.ui.knobe_export import ExportSteps
        from quill.ui.knobe_export_dialog import ask_knobe_form, review_knobe

        host: Any = self
        wx = host._wx

        def destination(name: str) -> Path | None:
            with wx.FileDialog(
                host.frame,
                title,
                defaultDir=host._file_dialog_default_dir(),
                defaultFile=name,
                wildcard="KNOBE files (*.knobe.md)|*.knobe.md",
                style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
            ) as dialog:
                if host._show_modal_dialog(dialog, title) != wx.ID_OK:
                    return None
                return Path(dialog.GetPath())

        def confirm(path: Path) -> bool:
            answer = host._show_message_box(
                f"{path.name} already exists. Replace it?",
                title,
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            )
            return bool(answer == wx.YES)

        return ExportSteps(
            ask_form=lambda form, context: ask_knobe_form(
                host.frame, form, context, title=title, show=host._show_modal_dialog
            ),
            ask_destination=destination,
            review=lambda text: review_knobe(
                host.frame, text, title=title, show=host._show_modal_dialog
            ),
            confirm_replace=confirm,
            say=host._set_status,
            error=lambda text: host._show_message_box(text, title, wx.ICON_WARNING | wx.OK),
        )

    def export_knobe(self) -> None:
        """File > Export as KNOBE: this document's text, sealed with its record."""
        from quill.core.knobe.export import EXPORT_TITLE, KnobeForm, default_title
        from quill.ui.knobe_export import ALREADY_A_KNOBE, run_export

        host: Any = self
        path = getattr(host.document, "path", None)
        if path is not None and is_knobe_path(path):
            host._set_status(ALREADY_A_KNOBE)
            return
        text, _caret = host._power_tools_text_cursor()
        fallback = Path(path).stem if path is not None else "Untitled"
        run_export(
            text,
            self._knobe_steps(EXPORT_TITLE),
            form=KnobeForm(title=default_title(text, fallback)),
        )

    def save_knobe_adaptation(self) -> None:
        """File > Save as KNOBE Adaptation: a separate file linked to a verified source.

        On an opened KNOBE, its text opens as an editable copy linked to it; on
        that copy (or on any document, after choosing the source file) the form
        opens with the source's terms above the adaptation's own.
        """
        from quill.core.knobe import read_knobe, source_needs_acknowledgement
        from quill.core.knobe.export import (
            SAVE_ADAPTATION_TITLE,
            form_for_adaptation,
            source_terms_text,
        )
        from quill.ui.knobe_export import (
            AdaptationContext,
            cannot_link,
            copy_for_adaptation,
            run_export,
        )

        host: Any = self
        wx = host._wx
        document = host.document
        path = getattr(document, "path", None)
        links: dict[int, tuple[Any, Path]] = self.__dict__.setdefault("_knobe_links", {})
        linked = links.get(id(document))
        source_path = linked[1] if linked is not None and linked[0] is document else None
        opening_copy = source_path is None and path is not None and is_knobe_path(path)
        if opening_copy:
            source_path = Path(path)
        if source_path is None:
            with wx.FileDialog(
                host.frame,
                "Choose the KNOBE File This Adapts",
                defaultDir=host._file_dialog_default_dir(),
                wildcard="KNOBE files (*.knobe.md)|*.knobe.md",
                style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
            ) as dialog:
                if host._show_modal_dialog(dialog, "Choose the KNOBE File This Adapts") != wx.ID_OK:
                    return
                source_path = Path(dialog.GetPath())
        try:
            opened = read_knobe(source_path)
        except OSError as error:
            host._set_status(f"Could not read {source_path.name}: {error.strerror or error}")
            return
        report = opened.report
        if not report.can_be_parent or opened.whole_file:
            host._show_message_box(
                cannot_link(source_path.name, report),
                SAVE_ADAPTATION_TITLE,
                wx.ICON_INFORMATION | wx.OK,
            )
            return
        if opening_copy:
            host._power_tools_open_text_in_new_buffer(
                opened.text, copy_for_adaptation(source_path.name)
            )
            links[id(host.document)] = (host.document, source_path)
            return
        text, _caret = host._power_tools_text_cursor()
        context = AdaptationContext(
            source_name=source_path.name,
            terms=source_terms_text(report, name=source_path.name),
            caution=source_needs_acknowledgement(report),
        )
        run_export(
            text,
            self._knobe_steps(SAVE_ADAPTATION_TITLE),
            form=form_for_adaptation(report),
            source=report,
            source_path=source_path,
            context=context,
        )
