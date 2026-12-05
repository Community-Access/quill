"""QUILL Scan's family menus, command registry and shared product surfaces."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.apps.scan_maintenance_menu import ScanMaintenanceMenuMixin
from quill.apps.scan_scribe_menu import ScanScribeMenuMixin
from quill.core.commands import CommandRegistry


class ScanMenuMixin(ScanMaintenanceMenuMixin, ScanScribeMenuMixin):
    """File, Edit, View, Scan, Tools and Help for the standalone scanner."""

    def _build_scan_menu_bar(self) -> None:
        import wx

        self.commands = CommandRegistry()
        self._app_ai_registered = False
        self._app_ai_menu = None
        self.menu_items: dict[str, Any] = {}
        self._menu_command_ids: dict[str, str] = {}
        self._menu_id_refs: list[Any] = []
        self._recent_scan_commands: list[str] = []
        self._scan_menu_open = False
        self._scan_menu_refresh_pending = False
        self.commands.set_run_gate(self._scan_command_allowed)
        self.commands.set_run_listener(self._remember_scan_command)

        bar = wx.MenuBar()
        file_menu = wx.Menu()
        self._add_scan_command(
            file_menu,
            "open",
            "file.open_session",
            "Open Scan Session",
            "&Open scan session...\tCtrl+O",
            lambda: self.session(False),
            "Ctrl+O",
            self._not_busy_reason,
        )
        self._add_scan_command(
            file_menu,
            "session",
            "file.save_session",
            "Save Scan Session",
            "Save scan &session...\tCtrl+Shift+S",
            lambda: self.session(True),
            "Ctrl+Shift+S",
            self._session_save_reason,
        )
        self._add_scan_command(
            file_menu,
            "text",
            "file.save_text",
            "Save Recognized Text",
            "Save recognized &text...\tCtrl+S",
            lambda: self.save(False),
            "Ctrl+S",
            self._text_save_reason,
        )
        self._add_scan_command(
            file_menu,
            "image",
            "file.save_image",
            "Save Page Image",
            "Save page &image...",
            lambda: self.save(True),
            probe=self._page_reason,
        )
        self._add_scan_command(
            file_menu,
            "save_all",
            "file.save_all",
            "Save All Pages and Text",
            "Save all pages and te&xt...\tCtrl+Shift+E",
            self.save_all_pages_and_text,
            "Ctrl+Shift+E",
            self._pages_save_reason,
        )
        file_menu.AppendSeparator()
        self._append_scan_scribe_menu(file_menu, wx)
        file_menu.AppendSeparator()
        self._add_scan_command(
            file_menu,
            "exit",
            "app.exit",
            "Exit QUILL Scan",
            "E&xit",
            self.Close,
        )
        bar.Append(file_menu, "&File")

        edit_menu = wx.Menu()
        self._add_scan_command(
            edit_menu,
            "undo",
            "edit.undo",
            "Undo",
            "&Undo\tCtrl+Z",
            self.editor.Undo,
            "Ctrl+Z",
            lambda: self._edit_action_reason(self.editor.CanUndo),
        )
        self._add_scan_command(
            edit_menu,
            "redo",
            "edit.redo",
            "Redo",
            "&Redo\tCtrl+Y",
            self.editor.Redo,
            "Ctrl+Y",
            lambda: self._edit_action_reason(self.editor.CanRedo),
        )
        edit_menu.AppendSeparator()
        self._add_scan_command(
            edit_menu,
            "cut",
            "edit.cut",
            "Cut",
            "Cu&t\tCtrl+X",
            self.editor.Cut,
            "Ctrl+X",
            self._selection_edit_reason,
        )
        self._add_scan_command(
            edit_menu,
            "copy",
            "edit.copy",
            "Copy",
            "&Copy\tCtrl+C",
            self.editor.Copy,
            "Ctrl+C",
            self._selection_reason,
        )
        self._add_scan_command(
            edit_menu,
            "paste",
            "edit.paste",
            "Paste",
            "&Paste\tCtrl+V",
            self.editor.Paste,
            "Ctrl+V",
            self._paste_reason,
        )
        self._add_scan_command(
            edit_menu,
            "delete",
            "edit.delete",
            "Delete",
            "De&lete\tDel",
            self._delete_scan_selection,
            "Del",
            self._selection_edit_reason,
        )
        edit_menu.AppendSeparator()
        self._add_scan_command(
            edit_menu,
            "select_all",
            "edit.select_all",
            "Select All",
            "Select &All\tCtrl+A",
            self.editor.SelectAll,
            "Ctrl+A",
            self._text_save_reason,
        )
        edit_menu.AppendSeparator()
        self._add_scan_command(
            edit_menu,
            "find",
            "edit.find_all_pages",
            "Find in All Scanned Pages",
            "&Find in All Scanned Pages...\tCtrl+F",
            self.open_scan_find,
            "Ctrl+F",
            self._page_reason,
        )
        self._add_scan_command(
            edit_menu,
            "find_next",
            "edit.find_next",
            "Find Next",
            "Find &Next\tF3",
            self.find_next_scanned_page,
            "F3",
            self._find_reason,
        )
        self._add_scan_command(
            edit_menu,
            "find_previous",
            "edit.find_previous",
            "Find Previous",
            "Find Pre&vious\tShift+F3",
            self.find_previous_scanned_page,
            "Shift+F3",
            self._find_reason,
        )
        bar.Append(edit_menu, "&Edit")

        view_menu = wx.Menu()
        self._add_scan_command(
            view_menu,
            "editor",
            "view.focus_text",
            "Focus Recognized Text",
            "Focus recognized &text\tCtrl+E",
            self.editor.SetFocus,
            "Ctrl+E",
        )
        self._add_scan_command(
            view_menu,
            "status",
            "view.report_status",
            "Report Status",
            "Report stat&us\tF9",
            self.report,
            "F9",
        )
        self._add_scan_command(
            view_menu,
            "focus_status",
            "view.focus_status",
            "Focus Status Bar",
            "Focus &status bar\tF6",
            self.focus_scan_status,
            "F6",
        )
        self._add_scan_command(
            view_menu,
            "repeat_message",
            "view.repeat_message",
            "Repeat Last Message",
            "&Repeat Last Message\tShift+F9",
            self.repeat_last_message,
            "Shift+F9",
        )
        bar.Append(view_menu, "&View")

        scan_menu = wx.Menu()
        self._add_scan_command(
            scan_menu,
            "refresh",
            "scan.refresh",
            "Refresh Scanners",
            "&Refresh scanners\tF4",
            self.refresh,
            "F4",
            self._not_busy_reason,
        )
        self._add_scan_command(
            scan_menu,
            "default",
            "scan.set_default",
            "Set as Default Scanner",
            "Set as &default scanner",
            self.set_default,
            probe=self._scanner_reason,
        )
        scan_menu.AppendSeparator()
        self._add_scan_command(
            scan_menu,
            "scan",
            "scan.quick_scan",
            "Quick Scan and Read",
            "&Quick scan and read\tF5",
            lambda: self.scan(True),
            "F5",
            self._scanner_reason,
        )
        self._add_scan_command(
            scan_menu,
            "raw",
            "scan.image_only",
            "Scan without OCR",
            "Scan &without OCR\tShift+F5",
            lambda: self.scan(False),
            "Shift+F5",
            self._scanner_reason,
        )
        self._add_scan_command(
            scan_menu,
            "continue",
            "scan.next_page",
            "Continue Scanning Another Page",
            "Scan a&nother page\tCtrl+F5",
            self.scan_another_page,
            "Ctrl+F5",
            self._continue_reason,
        )
        scan_menu.AppendSeparator()
        recognition_menu = wx.Menu()
        self._add_scan_command(
            recognition_menu,
            "retry",
            "scan.recognize_current",
            "Recognize Current Page Again",
            "With the &configured engine",
            lambda: self.recognize_page(self.current),
            probe=self._page_busy_reason,
        )
        self._add_scan_command(
            recognition_menu,
            "windows_ocr",
            "scan.recognize_windows",
            "Recognize Current Page with Windows OCR",
            "With &Windows OCR",
            lambda: self.recognize_page(self.current, engine="Windows OCR"),
            probe=self._page_busy_reason,
        )
        self._add_scan_command(
            recognition_menu,
            "tesseract_ocr",
            "scan.recognize_tesseract",
            "Recognize Current Page with Tesseract",
            "With &Tesseract",
            lambda: self.recognize_page(self.current, engine="Tesseract"),
            probe=self._page_busy_reason,
        )
        self._add_scan_command(
            recognition_menu,
            "rapidocr_ocr",
            "scan.recognize_rapidocr",
            "Recognize Current Page with RapidOCR",
            "With Rapid&OCR PP-OCRv6",
            lambda: self.recognize_page(self.current, engine="rapidocr-v6-small"),
            probe=self._page_busy_reason,
        )
        self._add_scan_command(
            recognition_menu,
            "ppocr_onnx",
            "scan.recognize_ppocrv5",
            "Recognize Current Page with PP-OCRv5 ONNX",
            "With PP-OCR&v5 ONNX",
            lambda: self.recognize_page(self.current, engine="ppocrv5-onnx"),
            probe=self._page_busy_reason,
        )
        self._add_scan_command(
            recognition_menu,
            "openvino_ocr",
            "scan.recognize_openvino",
            "Recognize Current Page with PP-OCRv5 OpenVINO",
            "With PP-OCRv5 &OpenVINO",
            lambda: self.recognize_page(self.current, engine="ppocrv5-openvino"),
            probe=self._page_busy_reason,
        )
        self._add_scan_command(
            recognition_menu,
            "docling_ocr",
            "scan.recognize_docling",
            "Recognize Current Page with Granite Docling",
            "With Granite &Docling 258M",
            lambda: self.recognize_page(self.current, engine="granite-docling-258m"),
            probe=self._page_busy_reason,
        )
        recognition_menu.AppendSeparator()
        self._add_scan_command(
            recognition_menu,
            "compare",
            "scan.compare_models",
            "Compare OCR Models",
            "Co&mpare OCR Models...\tCtrl+Alt+M",
            self.compare_ocr_models,
            "Ctrl+Alt+M",
            self._page_busy_reason,
        )
        scan_menu.AppendSubMenu(recognition_menu, "R&ecognize current page")
        scan_menu.AppendSeparator()
        self._add_scan_command(
            scan_menu,
            "cancel",
            "scan.stop",
            "Stop Scan",
            "St&op scan\tEsc",
            self.cancel,
            "Esc",
            self._stop_reason,
        )
        bar.Append(scan_menu, "&Scan")

        tools_menu = wx.Menu()
        self._add_scan_command(
            tools_menu,
            "palette",
            "tools.command_palette",
            "Command Palette",
            "Command &Palette...\tCtrl+Shift+P",
            self.open_command_palette,
            "Ctrl+Shift+P",
        )
        tools_menu.AppendSeparator()
        self._add_scan_command(
            tools_menu,
            "ocr",
            "tools.preferences",
            "Preferences",
            "Pr&eferences...\tCtrl+,",
            self.configure_ocr,
            "Ctrl+,",
            self._not_busy_reason,
        )
        self._add_scan_command(
            tools_menu,
            "get_ocr",
            "tools.get_tesseract",
            "Get Tesseract",
            "&Get Tesseract...\tCtrl+Alt+T",
            lambda: self.check_tesseract(True),
            "Ctrl+Alt+T",
            self._not_busy_reason,
        )
        self._add_scan_command(
            tools_menu,
            "shortcuts",
            "tools.keymap_editor",
            "Keyboard Shortcuts",
            "&Keyboard Shortcuts...\tCtrl+Alt+Shift+Space",
            self.open_keymap_editor,
            "Ctrl+Alt+Shift+Space",
            self._not_busy_reason,
        )
        bar.Append(tools_menu, "&Tools")

        self._append_app_ai_menu(bar)

        self._append_scan_help_menu(bar, wx)

        self.SetMenuBar(bar)
        self.Bind(wx.EVT_MENU_OPEN, self._scan_menu_opened)
        self.Bind(wx.EVT_MENU_CLOSE, self._scan_menu_closed)
        self.refresh_scan_menu_items()

    def _add_scan_command(
        self,
        menu: Any,
        key: str,
        command_id: str,
        title: str,
        label: str,
        handler: Callable[[], object | None],
        keybinding: str = "",
        probe: Callable[[], str] | None = None,
    ) -> Any:
        import wx

        display = self._menu_label(label, command_id)
        if "\t" not in display and keybinding and command_id not in self.keymap:
            display = f"{label.split(chr(9), 1)[0]}\t{keybinding}"
        actual_binding = self._binding_for(command_id)
        if actual_binding is None and command_id not in self.keymap:
            actual_binding = keybinding or None
        self.commands.register(command_id, title, handler, keybinding=actual_binding)
        if probe is not None:
            self.commands.set_command_probe(command_id, probe)
        item_id = wx.NewIdRef()
        self._menu_id_refs.append(item_id)
        menu.Append(item_id, display)
        self.Bind(
            wx.EVT_MENU,
            lambda _event, command=command_id: self.commands.run(command),
            id=item_id,
        )
        item = menu.FindItemById(item_id)
        if item is not None:
            self.menu_items[key] = item
        self._menu_command_ids[key] = command_id
        return item_id

    def _pages_save_reason(self) -> str:
        if self.busy:
            return "Wait for the current scan operation to finish."
        if not self.pages:
            return "Scan or open at least one page first."
        return ""

    def refresh_scan_menu_items(self) -> None:
        if self._scan_menu_open:
            self._scan_menu_refresh_pending = True
            return
        self._scan_menu_refresh_pending = False
        for key, item in self.menu_items.items():
            command_id = self._menu_command_ids[key]
            item.Enable(not bool(self.commands.unavailable_reason(command_id)))

    def _scan_menu_opened(self, event: Any) -> None:
        self._scan_menu_open = True
        event.Skip()

    def _scan_menu_closed(self, event: Any) -> None:
        import wx

        self._scan_menu_open = False
        if self._scan_menu_refresh_pending:
            wx.CallAfter(self.refresh_scan_menu_items)
        event.Skip()

    def _scan_command_allowed(self, command_id: str) -> bool:
        reason = self.commands.unavailable_reason(command_id)
        if not reason:
            return True
        self.say(reason)
        return False

    def _remember_scan_command(self, command_id: str) -> None:
        self._recent_scan_commands.append(command_id)
        self._recent_scan_commands[:] = self._recent_scan_commands[-50:]

    def open_command_palette(self) -> None:
        from quill.ui.palette import CommandPaletteDialog

        palette = CommandPaletteDialog(
            self.frame,
            self.commands,
            announce_fn=self._announce,
        )
        palette.show_modal_and_run()

    def _show_context_help(self) -> None:
        import wx

        from quill.ui import app_context_help

        app_context_help.show_help(wx.Window.FindFocus() or self)

    def repeat_last_message(self) -> None:
        self._announce(self._last_scan_message or "QUILL Scan is ready.")

    def _set_status(self, text: str) -> None:
        self.state = str(text)
        self.update()

    def _not_busy_reason(self) -> str:
        return "Wait for the current QUILL Scan operation to finish." if self.busy else ""

    def _scanner_reason(self) -> str:
        if self.busy:
            return self._not_busy_reason()
        if self.scanners.GetSelection() < 0:
            return "Choose a flatbed scanner first."
        return ""

    def _page_reason(self) -> str:
        return "" if self.current is not None else "Scan or open a page first."

    def _page_busy_reason(self) -> str:
        return self._not_busy_reason() or self._page_reason()

    def _continue_reason(self) -> str:
        return self._scanner_reason() or self._page_reason()

    def _find_reason(self) -> str:
        return self._page_reason()

    def _session_save_reason(self) -> str:
        return self._not_busy_reason() or ("" if self.pages else "Scan or open a page first.")

    def _text_save_reason(self) -> str:
        if self.editor.GetLastPosition():
            return ""
        return "There is no recognized text to use yet."

    def _stop_reason(self) -> str:
        if self.handle is not None or self.ocr_cancel is not None:
            return ""
        return "There is no scan or recognition operation to stop."

    def _selection_reason(self) -> str:
        start, end = self.editor.GetSelection()
        return "" if end > start else "Select some recognized text first."

    def _editable_reason(self) -> str:
        if self.editor.IsEditable():
            return ""
        return "Scan or open a page before editing its text."

    def _selection_edit_reason(self) -> str:
        return self._editable_reason() or self._selection_reason()

    def _paste_reason(self) -> str:
        return self._editable_reason() or (
            "" if self.editor.CanPaste() else "There is nothing to paste."
        )

    def _edit_action_reason(self, available: Callable[[], bool]) -> str:
        return self._editable_reason() or (
            "" if available() else "There is no earlier edit to use."
        )


__all__ = ["ScanMenuMixin"]
