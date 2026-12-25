"""The slow half of Import, Export and the DAISY export, off the UI thread.

``MainFrame.import_document``, ``export_document`` and ``export_daisy`` ask
their questions (which file, where to, overwrite?) and then hand over to this
mixin, which runs Pandoc or the DAISY writer on the frame's task manager and
finishes on the UI thread (#4706 rows 1 and 22). A long book used to hold the
window frozen for as long as Pandoc took, and a frozen window says nothing to
a screen reader.

Each route says the same things it always said, in the same order:

* **Import**: "Importing <name> via Pandoc...", then the new Markdown tab,
  selected and focused, and "Imported <name> as Markdown." -- or the
  "Pandoc import failed: <why>" box.
* **Export**: "Exporting to <name> via Pandoc...", then the spoken result with
  its folder, then the "open it?" question -- or "Pandoc export failed: <why>".
* **DAISY**: "Exporting the DAISY talking book to <folder>...", then the spoken
  result -- or "DAISY export failed: <why>".

A result for a window that has closed is dropped by the task manager. A result
is *not* dropped because the user moved to another tab while it ran: the file
was written (or the import was asked for), and saying so is the truth.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.ui.background_route import run_off_ui_thread

__all__ = ["PandocRoutesMixin"]


class PandocRoutesMixin:
    """Start-and-finish pairs for the three routes. No commands of its own."""

    # ------------------------------------------------------------- import --

    def _start_pandoc_import(self, source_path: Path, format_name: str) -> None:
        from quill.io import pandoc

        self._set_status(f"Importing {source_path.name} via Pandoc...")  # type: ignore[attr-defined]

        def work() -> Any:
            # Import always brings the file in as Markdown text (the editor's
            # format). The output must be a text writer, not the *input* format
            # -- passing format_name here made Pandoc try to write e.g. docx to
            # stdout ("Cannot write docx output to terminal").
            return pandoc.convert_document_with_pandoc(
                source_path, "markdown", from_format=format_name
            )

        run_off_ui_thread(
            self,
            "pandoc-import",
            work,
            lambda result: self._pandoc_import_finished(source_path, result),
            self._pandoc_import_failed,
        )

    def _pandoc_import_finished(self, source_path: Path, result: Any) -> None:
        from quill.core.document import Document

        document = Document(
            text=result.text,
            path=None,
            modified=True,
            encoding="utf-8",
            line_ending="\n",
        )
        self._create_document_tab(document, select=True)  # type: ignore[attr-defined]
        self._record_recent(source_path)  # type: ignore[attr-defined]
        self._set_status_quiet(f"Imported {source_path.name}")  # type: ignore[attr-defined]
        self._announce(f"Imported {source_path.name} as Markdown.")  # type: ignore[attr-defined]
        # #187: a dialog's close-out can queue a CallAfter that restores focus
        # to the *previous* tab's editor. Queue a correctly-bound one behind it
        # so focus lands on the new editor -- otherwise it never receives its
        # first SetFocus and its content stays visually blank until the user
        # tabs into it.
        call_after = getattr(self._wx, "CallAfter", None)  # type: ignore[attr-defined]
        if callable(call_after) and hasattr(self, "editor"):
            call_after(self.editor.SetFocus)

    def _pandoc_import_failed(self, error: BaseException) -> None:
        wx = self._wx  # type: ignore[attr-defined]
        self._show_message_box(  # type: ignore[attr-defined]
            f"Pandoc import failed: {error}",
            "Import",
            wx.ICON_ERROR | wx.OK,
        )
        self._set_status("Pandoc import failed")  # type: ignore[attr-defined]

    # ------------------------------------------------------------- export --

    def _start_pandoc_export(self, target: Path, format_name: str) -> None:
        from quill.io import pandoc
        from quill.io.export import pandoc_export_input

        # The document that asked, not whichever tab is in front when the
        # worker gets round to it.
        document = self.document  # type: ignore[attr-defined]
        self._set_status(f"Exporting to {target.name} via Pandoc...")  # type: ignore[attr-defined]

        def work() -> None:
            # hard_line_breaks: the editor is line-oriented (one editor line is
            # one paragraph), so bare "gfm" -- where a single newline is a soft
            # wrap -- would join the user's lines into one paragraph in every
            # exported format.
            # A Kindle book, PDF or EPUB: its text, not its file, in a temporary
            # copy removed however the export ends (quill.io.export).
            with pandoc_export_input(document) as source:
                pandoc.convert_file_with_pandoc(
                    source, target, from_format="gfm+hard_line_breaks", to_format=format_name
                )

        run_off_ui_thread(
            self,
            "pandoc-export",
            work,
            lambda _result: self._pandoc_export_finished(target, format_name),
            self._pandoc_export_failed,
        )

    def _pandoc_export_finished(self, target: Path, format_name: str) -> None:
        from quill.ui.single_convert_dialog import prompt_open_in_new_window

        self._record_recent(target)  # type: ignore[attr-defined]
        self._report_written("Export", "Exported", target)  # type: ignore[attr-defined]  # (FUX-04)
        if prompt_open_in_new_window(
            self.frame,  # type: ignore[attr-defined]
            output_path=target.name,
            target_format=format_name,
            show_modal_fn=self._show_modal_dialog,  # type: ignore[attr-defined]
        ):
            self.open_file(path=target)  # type: ignore[attr-defined]
        else:
            self._set_status(f"Exported to {target}")  # type: ignore[attr-defined]

    def _pandoc_export_failed(self, error: BaseException) -> None:
        wx = self._wx  # type: ignore[attr-defined]
        self._show_message_box(  # type: ignore[attr-defined]
            f"Pandoc export failed: {error}",
            "Export",
            wx.ICON_ERROR | wx.OK,
        )
        self._set_status("Pandoc export failed")  # type: ignore[attr-defined]

    # -------------------------------------------------------------- DAISY --

    def _start_daisy_export(self, text: str, book_dir: Path, title: str) -> None:
        from quill.io import daisy

        self._set_status(  # type: ignore[attr-defined]
            f"Exporting the DAISY talking book to {book_dir.name}..."
        )
        run_off_ui_thread(
            self,
            "daisy-export",
            lambda: daisy.write_daisy_textonly(text, book_dir, title=title),
            lambda _result: self._daisy_export_finished(book_dir),
            self._daisy_export_failed,
        )

    def _daisy_export_finished(self, book_dir: Path) -> None:
        from quill.io.daisy import NCC_FILENAME

        self._report_written(  # type: ignore[attr-defined]
            "Export", "Exported the DAISY talking book", book_dir
        )
        self._set_status(  # type: ignore[attr-defined]
            f"Exported DAISY talking book to {book_dir / NCC_FILENAME}"
        )

    def _daisy_export_failed(self, error: BaseException) -> None:
        wx = self._wx  # type: ignore[attr-defined]
        self._show_message_box(  # type: ignore[attr-defined]
            f"DAISY export failed: {error}",
            "Export",
            wx.ICON_ERROR | wx.OK,
        )
        self._set_status("DAISY export failed")  # type: ignore[attr-defined]
