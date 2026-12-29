"""Quill Inkwell's Clipboard menu, between Abbreviations and Tools.

Clipboard History..., Append Mode (a check item), Speak Clipboard, Clear
Clipboard, Stop Paste in Order, a Clip Slots submenu (store, paste, speak) and
a Clipman submenu. Every row shows its key (the menu-accelerator rule), and
each row that depends on something -- the history being on, Clipman being
installed or running, a Paste in Order run, entries copied in Clipman -- is
dimmed while the menu is open and enabled again when it closes, so its key
reaches the command and the command says why it cannot act
(:mod:`quill.apps.inkwell_list`, IW-UI-4).

The Clip Slots rows ask which slot in a short list ("Choose a Clip Slot")
that says each slot's name or that it is empty.
"""

from __future__ import annotations

from typing import Any

import wx

__all__ = ["CLIP_STATEFUL", "InkwellClipboardMenuMixin", "slot_choices"]

#: attribute name of a menu id -> the test that says whether it can act.
CLIP_STATEFUL: tuple[tuple[str, str], ...] = (
    ("_clip_history_id", "_clip_history_window"),
    ("_clip_append_id", "_clip_available"),
    ("_clip_speak_id", "_clip_available"),
    ("_clip_clear_id", "_clip_available"),
    ("_clip_stop_id", "_clip_run_active"),
    ("_clip_store_slot_id", "_clip_available"),
    ("_clip_paste_slot_id", "_clip_available"),
    ("_clip_speak_slot_id", "_clip_available"),
    ("_clipman_show_id", "_clipman_running"),
    ("_clipman_send_id", "_clipman_installed"),
    ("_clipman_import_id", "_clipman_installed"),
    ("_clipman_entries_id", "_clipman_entries_copied"),
    ("_clipman_pause_id", "_clipman_installed"),
)


def slot_choices(tray: Any, count: int) -> list[str]:
    """One row per clip slot: its number, its name, and its first words or "empty"."""
    from quill.core.clipboard_history.model import preview_words

    rows = []
    for number in range(1, count + 1):
        slot = tray.slot(number)
        name = f"Slot {number}, {slot.label}" if slot.label else f"Slot {number}"
        rows.append(f"{name}: {preview_words(slot.text, 6)}" if slot.text else f"{name}: empty")
    return rows


class InkwellClipboardMenuMixin:
    """On ``QuillInkwellFrame``: build the Clipboard menu and keep its states true."""

    frame: Any
    _clip_service: Any

    def _append_clipboard_menu(self, menu_bar: Any) -> None:
        menu = wx.Menu()
        bind = self.frame.Bind
        rows = (
            ("_clip_history_id", "Clipboard &History...\tCtrl+H", self.open_clipboard_history),
            ("_clip_append_id", "&Append Mode\tCtrl+Shift+J", self.toggle_append_mode),
            ("_clip_speak_id", "&Speak Clipboard\tCtrl+Shift+S", self.speak_clipboard),
            ("_clip_clear_id", "C&lear Clipboard\tCtrl+Shift+Delete", self.clear_clipboard),
            ("_clip_stop_id", "S&top Paste in Order\tCtrl+Shift+O", self.stop_paste_in_order),
        )
        for attribute, label, handler in rows:
            item_id = wx.NewIdRef()
            setattr(self, attribute, item_id)
            if attribute == "_clip_append_id":
                menu.AppendCheckItem(item_id, label)
            else:
                menu.Append(item_id, label)
            bind(wx.EVT_MENU, lambda _e, h=handler: h(), id=item_id)
        menu.AppendSeparator()
        slots = wx.Menu()
        for attribute, label, action in (
            ("_clip_store_slot_id", "&Store the Clipboard in a Slot...\tCtrl+Shift+F5", "store"),
            ("_clip_paste_slot_id", "&Paste from a Slot...\tCtrl+Shift+F6", "paste"),
            ("_clip_speak_slot_id", "Spea&k a Slot...\tCtrl+Shift+F7", "speak"),
        ):
            item_id = wx.NewIdRef()
            setattr(self, attribute, item_id)
            slots.Append(item_id, label)
            bind(wx.EVT_MENU, lambda _e, a=action: self.choose_slot_and(a), id=item_id)
        menu.AppendSubMenu(slots, "Clip Sl&ots")
        clipman = wx.Menu()
        for attribute, label, handler in (
            ("_clipman_show_id", "&Open Clipman History\tCtrl+Shift+H", self.open_clipman_history),
            (
                "_clipman_send_id",
                "&Send the Clipboard to Clipman\tCtrl+Shift+F12",
                self.send_clipboard_to_clipman,
            ),
            (
                "_clipman_import_id",
                "&Import from Clipman...\tCtrl+Shift+I",
                self.import_from_clipman,
            ),
            (
                "_clipman_entries_id",
                "&Use Copied Clipman Entries...\tCtrl+Shift+U",
                self.use_copied_clipman_entries,
            ),
            (
                "_clipman_pause_id",
                "&Pause Clipman While Inkwell Expands or Pastes\tCtrl+Shift+F9",
                self.toggle_pause_clipman,
            ),
        ):
            item_id = wx.NewIdRef()
            setattr(self, attribute, item_id)
            if attribute == "_clipman_pause_id":
                clipman.AppendCheckItem(item_id, label)
            else:
                clipman.Append(item_id, label)
            bind(wx.EVT_MENU, lambda _e, h=handler: h(), id=item_id)
        menu.AppendSubMenu(clipman, "Cli&pman")
        menu_bar.Append(menu, "&Clipboard")
        self._keep_menu_ids(*(getattr(self, attribute) for attribute, _test in CLIP_STATEFUL))  # type: ignore[attr-defined]
        self._sync_clipboard_checks()

    def _sync_clipboard_checks(self) -> None:
        """Keep Append Mode's and Pause Clipman's check marks true."""
        bar = self.frame.GetMenuBar() if self.frame else None
        service = self._clip_service
        for attribute, on in (
            ("_clip_append_id", service is not None and service.append_mode_on),
            ("_clipman_pause_id", service is not None and service.config.pause_clipman),
        ):
            item_id = getattr(self, attribute, None)
            if bar is not None and item_id is not None and bar.FindItemById(int(item_id)):
                bar.Check(int(item_id), bool(on))

    # -- what can act (while a menu is open) ------------------------------ #

    def _clip_available(self) -> bool:
        return self._clip_service is not None

    def _clip_run_active(self) -> bool:
        return self._clip_service is not None and bool(self._clip_service.paste_in_order_active)

    def _clipman_installed(self) -> bool:
        return self._clip_service is not None and bool(self._clipman_status().installed)  # type: ignore[attr-defined]

    def _clipman_running(self) -> bool:
        return self._clip_service is not None and bool(self._clipman_status().running)  # type: ignore[attr-defined]

    def _clipman_entries_copied(self) -> bool:
        return self._clip_service is not None and bool(self._copied_clipman_entries())  # type: ignore[attr-defined]

    # -- the slots' chooser ------------------------------------------------ #

    def choose_slot_and(self, action: str, text: str | None = None) -> None:
        """Ask which slot, then store into it, paste from it or speak it.

        *text* is what to store (a history entry); None stores the clipboard.
        """
        service = self._clipboard_or_say()  # type: ignore[attr-defined]
        if service is None:
            return
        from quill.core.clipboard_history.config import SLOT_COUNT
        from quill.core.copy_tray import CopyTray

        tray = CopyTray(self._data_dir)  # type: ignore[attr-defined]
        verb = {"store": "store the clipboard in", "paste": "paste from", "speak": "speak"}[action]
        dialog = wx.SingleChoiceDialog(
            self.frame,
            f"Which clip slot do you want to {verb}? These are the same twelve slots as "
            "QUILL's Copy Tray.",
            "Choose a Clip Slot",
            slot_choices(tray, SLOT_COUNT),
        )
        try:
            if self._show_modal_dialog(dialog, "Choose a Clip Slot") != wx.ID_OK:  # type: ignore[attr-defined]
                return
            number = int(dialog.GetSelection()) + 1
        finally:
            dialog.Destroy()
        if action == "store":
            self.store_slot(number, text)  # type: ignore[attr-defined]
        else:
            getattr(self, f"{action}_slot")(number)
