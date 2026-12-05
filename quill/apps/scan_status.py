"""A visible, focusable QUILL-style status bar for QUILL Scan."""

from __future__ import annotations

from typing import Any

_CELLS: tuple[tuple[str, str, str], ...] = (
    ("message", "Message", "The latest scan, save or recognition outcome. Enter repeats it."),
    ("scanner", "Scanner", "The selected Windows flatbed scanner."),
    (
        "recognition",
        "Recognition",
        "The OCR engine and language that QUILL Scan will use.",
    ),
    (
        "profile",
        "Scan profile",
        "The acquisition source, resolution and color mode.",
    ),
    ("page", "Page", "The selected page and the number of pages in this workspace."),
    ("changes", "Changes", "Whether the current workspace still has unsaved changes."),
)


class ScanStatusMixin:
    """Six native status cells, reachable with F6 and mirrored for JAWS."""

    def _init_scan_status_bar(self) -> None:
        import wx

        from quill.ui.dpi import dip_size
        from quill.ui.status_bar_role import mark_as_status_bar, mark_as_status_cell

        self.status_panel = wx.Panel(self)
        self.status_panel.SetName("Status bar")
        self.status_panel.SetMinSize(dip_size(self.status_panel, -1, 36))
        mark_as_status_bar(wx, self.status_panel)
        row = wx.WrapSizer(wx.HORIZONTAL, wx.REMOVE_LEADING_SPACES)
        self._status_buttons: dict[str, Any] = {}
        self._status_return_focus: Any = None
        for key, label, help_text in _CELLS:
            button = wx.Button(self.status_panel, label=f"{label}: Ready", style=wx.BU_EXACTFIT)
            button.SetName(label)
            button.SetHelpText(help_text)
            mark_as_status_cell(wx, button)
            button.Bind(wx.EVT_BUTTON, lambda _event, cell=key: self._activate_scan_status(cell))
            button.Bind(wx.EVT_KEY_DOWN, lambda event, cell=key: self._scan_status_key(event, cell))
            row.Add(button, 0, wx.ALL, 3)
            self._status_buttons[key] = button
        self.status_panel.SetSizer(row)
        self.status_panel.Bind(wx.EVT_SIZE, self._scan_status_size)
        self.refresh_scan_status()

    def refresh_scan_status(self) -> None:
        from quill.ui.native_status_bar import native_status_text, sync_native_status_bar

        values = self._scan_status_values()
        for key, _label, _help in _CELLS:
            button = self._status_buttons[key]
            shown = values[key]
            if button.GetLabel() != shown:
                button.SetLabel(shown)
        self.status = native_status_text(values[key] for key, _label, _help in _CELLS)
        bar = sync_native_status_bar(self, self.status)
        if bar is not None:
            bar.SetHelpText("Press F6 to enter the focusable status bar. Use arrows between cells.")
        self.status_panel.Layout()
        self._reflow_scan_status()

    def _scan_status_values(self) -> dict[str, str]:
        from quill.io.scanning.models import TESSERACT_ID, model

        language = "English" if self.ocr.language == "eng" else self.ocr.language
        selected = model(self.ocr.engine)
        recognition = selected.short_name if selected is not None else self.ocr.engine
        if self.ocr.engine == TESSERACT_ID:
            recognition = f"Tesseract, {language}"
        page = self.page_list.GetSelection() + 1
        message = str(self.state or "Ready")
        if len(message) > 96:
            message = message[:93].rstrip() + "..."
        return {
            "message": f"Message: {message}",
            "scanner": (f"Scanner: {self.scanners.GetStringSelection() or 'No scanner selected'}"),
            "recognition": f"Recognition: {recognition}",
            "profile": "Scan profile: Flatbed, 300 DPI grayscale",
            "page": f"Page: {page if page else 0} of {len(self.pages)}",
            "changes": f"Changes: {'Unsaved work' if self.unsaved else 'Ready'}",
        }

    def focus_scan_status(self) -> None:
        import wx

        self.refresh_scan_status()
        focused = wx.Window.FindFocus()
        if focused not in self._status_buttons.values():
            self._status_return_focus = focused
        self._status_buttons["message"].SetFocus()

    def _activate_scan_status(self, key: str) -> None:
        self._announce(self._scan_status_values()[key])

    def _scan_status_key(self, event: Any, key: str) -> None:
        import wx

        keys = [cell_key for cell_key, _label, _help in _CELLS]
        index = keys.index(key)
        code = event.GetKeyCode()
        if code in (wx.WXK_LEFT, wx.WXK_UP, wx.WXK_RIGHT, wx.WXK_DOWN, wx.WXK_HOME, wx.WXK_END):
            if code in (wx.WXK_LEFT, wx.WXK_UP):
                index = (index - 1) % len(keys)
            elif code in (wx.WXK_RIGHT, wx.WXK_DOWN):
                index = (index + 1) % len(keys)
            elif code == wx.WXK_HOME:
                index = 0
            else:
                index = len(keys) - 1
            self._status_buttons[keys[index]].SetFocus()
            return
        if code in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            self._activate_scan_status(key)
            return
        if code == wx.WXK_ESCAPE:
            target = self._status_return_focus or self.editor
            if target:
                target.SetFocus()
            return
        event.Skip()

    def _scan_status_size(self, event: Any) -> None:
        event.Skip()
        self._reflow_scan_status()

    def _reflow_scan_status(self) -> None:
        sizer = self.status_panel.GetSizer()
        width = self.status_panel.GetClientSize().width
        if sizer is None or width <= 1:
            return
        sizer.SetDimension(0, 0, width, 300)
        height = (
            max(
                button.GetPosition().y + button.GetSize().height
                for button in self._status_buttons.values()
            )
            + 3
        )
        if self.status_panel.GetMinSize().height != height:
            self.status_panel.SetMinSize((-1, height))
            self.Layout()


__all__ = ["ScanStatusMixin"]
