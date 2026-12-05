"""Find in every scanned page, using QUILL's shared search model."""

from __future__ import annotations

from typing import Any

from quill.core.find_model import FindModelError, FindQuery
from quill.core.open_documents_search import (
    OpenDoc,
    find_across,
    find_all_across,
    line_text,
)


class ScanFindMixin:
    """Modeless cross-page Find for QUILL Scan."""

    def _init_scan_find(self) -> None:
        self._scan_find_dialog = None
        self._scan_find_options: dict[str, Any] = {}

    def open_scan_find(self) -> None:
        import wx

        from quill.apps.lite_find_dialogs import FindDialog

        if self._scan_find_dialog is not None:
            try:
                self._scan_find_dialog.Raise()
                return
            except RuntimeError:
                self._scan_find_dialog = None
        start, end = self.editor.GetSelection()
        initial = (
            self.editor.GetRange(start, end)
            if end > start
            else str(self._scan_find_options.get("needle", ""))
        )
        self._scan_find_dialog = FindDialog(
            self,
            initial,
            self.find_in_scanned_pages,
            self.scan_find_count,
        )
        self._scan_find_dialog.Bind(wx.EVT_WINDOW_DESTROY, self._forget_scan_find_dialog)
        self._scan_find_dialog.Show()

    def _forget_scan_find_dialog(self, event: Any) -> None:
        if event.GetEventObject() is self._scan_find_dialog:
            self._scan_find_dialog = None
        event.Skip()

    def find_next_scanned_page(self) -> None:
        if not self._scan_find_options.get("needle"):
            self.open_scan_find()
            return
        self.find_in_scanned_pages(self._scan_find_options, reverse=False)

    def find_previous_scanned_page(self) -> None:
        if not self._scan_find_options.get("needle"):
            self.open_scan_find()
            return
        self.find_in_scanned_pages(self._scan_find_options, reverse=True)

    def _scan_documents(self) -> list[OpenDoc]:
        return [
            OpenDoc(f"Page {index}", page.corrected, editable=False)
            for index, page in enumerate(self.pages, start=1)
        ]

    @staticmethod
    def _scan_query(options: dict[str, Any]) -> FindQuery:
        return FindQuery(
            str(options.get("needle", "")),
            mode=str(options.get("mode", "normal")),  # type: ignore[arg-type]
            case_sensitive=bool(options.get("match_case")),
            whole_word=bool(options.get("whole_word")),
            wrap=True,
        )

    def scan_find_count(self, options: dict[str, Any]) -> str:
        if not str(options.get("needle", "")):
            return ""
        try:
            hits, truncated = find_all_across(self._scan_documents(), self._scan_query(options))
        except FindModelError as error:
            return str(error)
        if not hits:
            return "No matches"
        count = len(hits)
        suffix = " or more" if truncated else ""
        return f"{count}{suffix} match{'es' if count != 1 else ''} in scanned pages"

    def find_in_scanned_pages(self, options: dict[str, Any], reverse: bool = False) -> bool:
        needle = str(options.get("needle", "")).strip()
        if not needle:
            self.say("Type something to find first.")
            return False
        if not self.pages:
            self.say("Scan or open a page before searching.")
            return False
        self._scan_find_options = dict(options)
        current = max(0, self.page_list.GetSelection())
        start, end = self.editor.GetSelection()
        position = start if reverse else end
        try:
            hit = find_across(
                self._scan_documents(),
                self._scan_query(options),
                current=current,
                position=position,
                backwards=reverse,
            )
        except FindModelError as error:
            self.say(str(error))
            return False
        if hit is None:
            self.say(f'No matches for "{needle}" in {len(self.pages)} scanned pages.')
            return False
        self.select_page(hit.doc)
        self.editor.SetSelection(hit.match.start, hit.match.end)
        self.editor.ShowPosition(hit.match.start)
        self.editor.SetFocus()
        text = self.pages[hit.doc].corrected
        prefix = "Wrapped to the start. " if hit.wrapped else ""
        if reverse and hit.wrapped:
            prefix = "Wrapped to the end. "
        self.say(f"{prefix}Page {hit.doc + 1}, line {hit.match.line}: {line_text(text, hit.match)}")
        return True


__all__ = ["ScanFindMixin"]
