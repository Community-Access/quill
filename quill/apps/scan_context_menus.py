"""Keyboard and pointer context menus for QUILL Scan's three work surfaces."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

ContextAction = Callable[[], object | None]
ContextEntry = tuple[str | None, bool, ContextAction | None]


class ScanContextMenuMixin:
    """The scanner, page list and recognized-text Applications-key menus."""

    def _bind_scan_context_menus(self) -> None:
        import wx

        for control, handler in (
            (self.scanners, self.show_scanner_context_menu),
            (self.page_list, self.show_page_context_menu),
            (self.editor, self.show_text_context_menu),
        ):
            control.Bind(wx.EVT_CONTEXT_MENU, handler)
            control.Bind(
                wx.EVT_CHAR_HOOK,
                lambda event, action=handler: self._scan_context_key(event, action),
            )

    def _scan_context_key(self, event: Any, action: Callable[[Any], None]) -> None:
        """Shift+F10 and the Applications key reach the same menu as a pointer."""
        import wx

        key = event.GetKeyCode()
        menu_keys = {
            value
            for name in ("WXK_WINDOWS_MENU", "WXK_MENU")
            if (value := getattr(wx, name, -1)) != -1
        }
        f10 = key == getattr(wx, "WXK_F10", -1)
        if (key in menu_keys) or (
            f10 and event.ShiftDown() and not event.ControlDown() and not event.AltDown()
        ):
            action(None)
            return
        event.Skip()

    def show_scanner_context_menu(self, event: Any) -> None:
        self._show_scan_context_menu(self.scanners, event, self._scanner_context_rows())

    def show_page_context_menu(self, event: Any) -> None:
        self._select_page_from_context_event(event)
        self._show_scan_context_menu(self.page_list, event, self._page_context_rows())

    def show_text_context_menu(self, event: Any) -> None:
        self._show_scan_context_menu(self.editor, event, self._text_context_rows())

    def _scanner_context_rows(self) -> tuple[ContextEntry, ...]:
        selected = self.scanners.GetSelection() >= 0
        scanner_ready = selected and not self.busy
        return (
            (self._context_label("&Refresh scanners", "scan.refresh"), not self.busy, self.refresh),
            (None, True, None),
            ("Set as &default scanner", scanner_ready, self.set_default),
            (
                self._context_label("&Quick scan and read", "scan.quick_scan"),
                scanner_ready,
                lambda: self.scan(True),
            ),
            (
                self._context_label("Scan a&nother page", "scan.next_page"),
                scanner_ready and bool(self.pages),
                self.scan_another_page,
            ),
            (
                self._context_label("Scan &without OCR", "scan.image_only"),
                scanner_ready,
                lambda: self.scan(False),
            ),
            (None, True, None),
            (self._context_label("Report stat&us", "view.report_status"), True, self.report),
        )

    def _page_context_rows(self) -> tuple[ContextEntry, ...]:
        has_page = self.current is not None
        has_pages = bool(self.pages)
        has_text = bool(self.editor.GetLastPosition())
        return (
            (
                self._context_label("F&ocus recognized text", "view.focus_text"),
                has_page,
                self.editor.SetFocus,
            ),
            (
                self._context_label("&Find in all scanned pages", "edit.find_all_pages"),
                has_page,
                self.open_scan_find,
            ),
            (
                self._context_label("Scan &another page", "scan.next_page"),
                has_page and not self.busy and self.scanners.GetSelection() >= 0,
                self.scan_another_page,
            ),
            (
                "Recog&nize current page",
                has_page and not self.busy,
                lambda: self.recognize_page(self.current),
            ),
            (
                self._context_label("Compare OC&R models", "scan.compare_models"),
                has_page and not self.busy,
                self.compare_ocr_models,
            ),
            (
                self._context_label("As&k AI about this page", "scan.ai_page"),
                has_page and not self.busy,
                self.cmd_scan_ai_page,
            ),
            (None, True, None),
            (
                self._context_label("Save page te&xt", "file.save_text"),
                has_text,
                lambda: self.save(False),
            ),
            ("Save page &image...", has_page, lambda: self.save(True)),
            (
                self._context_label("Save scan &session", "file.save_session"),
                has_pages and not self.busy,
                lambda: self.session(True),
            ),
            (
                self._context_label("Save a&ll pages and text", "file.save_all"),
                has_pages and not self.busy,
                self.save_all_pages_and_text,
            ),
        )

    def _text_context_rows(self) -> tuple[ContextEntry, ...]:
        start, end = self.editor.GetSelection()
        has_selection = end > start
        editable = bool(self.editor.IsEditable())
        return (
            (
                self._context_label("&Undo", "edit.undo"),
                editable and self.editor.CanUndo(),
                self.editor.Undo,
            ),
            (
                self._context_label("&Redo", "edit.redo"),
                editable and self.editor.CanRedo(),
                self.editor.Redo,
            ),
            (None, True, None),
            (
                self._context_label("Cu&t", "edit.cut"),
                editable and has_selection,
                self.editor.Cut,
            ),
            (self._context_label("&Copy", "edit.copy"), has_selection, self.editor.Copy),
            (
                self._context_label("&Paste", "edit.paste"),
                editable and self.editor.CanPaste(),
                self.editor.Paste,
            ),
            (
                self._context_label("De&lete", "edit.delete"),
                editable and has_selection,
                self._delete_scan_selection,
            ),
            (
                self._context_label("Select &All", "edit.select_all"),
                bool(self.editor.GetLastPosition()),
                self.editor.SelectAll,
            ),
            (None, True, None),
            (
                self._context_label("&Find in all scanned pages", "edit.find_all_pages"),
                bool(self.pages),
                self.open_scan_find,
            ),
            (
                "Recog&nize current page",
                self.current is not None and not self.busy,
                lambda: self.recognize_page(self.current),
            ),
            (
                self._context_label("Save recognized te&xt", "file.save_text"),
                bool(self.editor.GetLastPosition()),
                lambda: self.save(False),
            ),
            (
                self._context_label("As&k AI about this page", "scan.ai_page"),
                self.current is not None and not self.busy,
                self.cmd_scan_ai_page,
            ),
        )

    def _context_label(self, label: str, command_id: str) -> str:
        render = getattr(self, "_menu_label", None)
        return str(render(label, command_id)) if callable(render) else label

    def _delete_scan_selection(self) -> None:
        start, end = self.editor.GetSelection()
        if end > start:
            self.editor.Remove(start, end)

    def _select_page_from_context_event(self, event: Any) -> None:
        if event is None:
            return
        import wx

        position = event.GetPosition()
        if position == wx.DefaultPosition or (position.x == -1 and position.y == -1):
            return
        try:
            index = int(self.page_list.HitTest(self.page_list.ScreenToClient(position)))
        except (AttributeError, TypeError, ValueError):
            return
        if 0 <= index < len(self.pages):
            self.select_page(index)

    def _show_scan_context_menu(
        self, control: Any, event: Any, entries: tuple[ContextEntry, ...]
    ) -> None:
        import wx

        menu = wx.Menu()
        for label, enabled, action in entries:
            if label is None:
                menu.AppendSeparator()
                continue
            item_id = wx.NewIdRef()
            menu.Append(item_id, label)
            menu.Enable(item_id, enabled)
            menu.Bind(wx.EVT_MENU, lambda _event, callback=action: callback(), id=item_id)
        try:
            self._popup_scan_context_menu(control, menu, event)
        finally:
            menu.Destroy()

    @staticmethod
    def _popup_scan_context_menu(control: Any, menu: Any, event: Any) -> None:
        if event is None:
            control.PopupMenu(menu)
            return
        import wx

        position = event.GetPosition()
        if position == wx.DefaultPosition or (position.x == -1 and position.y == -1):
            control.PopupMenu(menu)
            return
        control.PopupMenu(menu, control.ScreenToClient(position))


__all__ = ["ContextEntry", "ScanContextMenuMixin"]
