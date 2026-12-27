"""Audiobookshelf Servers: the list of connected servers, for every app in the family.

One window, opened by Quill Radio and Quill Player through their adapters. It
lists each saved server ("Home, signed in as jeff, https://abs.example.org"),
and has Add Server, Sign In Again and Remove. The list is stored once, so what
is changed here is changed for both apps -- and Remove says so.

Delete on the list does what Remove does. Close carries no access key (Escape
already closes it; GATE-14).

wx is imported inside functions; the module is importable without a display.
"""

from __future__ import annotations

from typing import Any

from quill.core.audiobookshelf.servers import SavedServer, ServerStore
from quill.ui.audiobookshelf_connect import AbsUiHost, connect_server, say_later

__all__ = ["manage_servers", "remove_question", "server_row"]

_TITLE = "Audiobookshelf Servers"


def server_row(server: SavedServer) -> str:
    """One row of the list, as the screen reader reads it."""
    state = (
        "sign-in needed"
        if server.sign_in_needed
        else (f"signed in as {server.user_name}" if server.user_name else "signed in")
    )
    return f"{server.name}, {state}, {server.base_url}"


def remove_question(host: AbsUiHost, server: SavedServer) -> str:
    """The confirmation Remove asks, with the unsent places when there are any."""
    from quill.core.audiobookshelf.progress import PendingStore

    text = (
        f"Remove {server.name}? Quill forgets this server and its sign-in on this "
        f"computer, in {host.shared_with}. Nothing on the server changes."
    )
    waiting = sum(1 for p in PendingStore(host.data_dir).load() if p.server_id == server.id)
    if waiting:
        books = "1 book" if waiting == 1 else f"{waiting} books"
        text += f" Progress for {books} not yet sent to it will be forgotten too."
    return text


class ServersDialog:
    def __init__(self, host: AbsUiHost) -> None:
        import wx

        from quill.ui.dpi import dip_size

        self._host = host
        self._servers: list[SavedServer] = []
        self.dialog = wx.Dialog(
            host.parent, title=_TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        dialog = self.dialog
        dialog.SetMinSize(dip_size(dialog, 520, 320))
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(dialog, label="&Servers:"), 0, wx.LEFT | wx.TOP | wx.RIGHT, 10)
        self._list = wx.ListBox(dialog, style=wx.LB_SINGLE)
        self._list.SetHelpText(
            "The Audiobookshelf servers this computer is connected to, in Quill Radio "
            "and Quill Player alike. Press Delete to remove the selected one."
        )
        root.Add(self._list, 1, wx.EXPAND | wx.ALL, 10)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self._add = wx.Button(dialog, wx.ID_ANY, "&Add Server...")
        self._add.SetHelpText("Connects another Audiobookshelf server.")
        self._sign_in = wx.Button(dialog, wx.ID_ANY, "Sign &In Again...")
        self._sign_in.SetHelpText(
            "Signs in to the selected server again, for when its sign-in has expired or "
            "you changed your password or token."
        )
        self._remove = wx.Button(dialog, wx.ID_ANY, "&Remove")
        self._remove.SetHelpText(
            "Forgets the selected server and its sign-in on this computer, in every app "
            "that shares it. Nothing on the server changes."
        )
        close = wx.Button(dialog, wx.ID_CANCEL, "Close")
        close.SetHelpText("Closes this window.")
        for button in (self._add, self._sign_in, self._remove):
            buttons.Add(button, 0, wx.RIGHT, 6)
        buttons.AddStretchSpacer()
        buttons.Add(close)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 10)
        dialog.SetSizer(root)
        self._add.Bind(wx.EVT_BUTTON, lambda _e: self.add())
        self._sign_in.Bind(wx.EVT_BUTTON, lambda _e: self.sign_in_again())
        self._remove.Bind(wx.EVT_BUTTON, lambda _e: self.remove())
        self._list.Bind(wx.EVT_KEY_DOWN, self._on_key)
        from quill.ui.dialog_contract import bind_close_button

        bind_close_button(dialog, close, modeless=False)
        self.refresh()

    # -- the list ----------------------------------------------------------

    def refresh(self, select_id: str = "", near: int = 0) -> None:
        self._servers = ServerStore(self._host.data_dir).load()
        if not self._servers:
            if self.dialog.FindFocus() in (self._remove, self._sign_in):
                self._add.SetFocus()  # before disabling the focused button
            self._list.Set(["No servers yet."])
            self._list.SetSelection(0)
            self._sign_in.Enable(False)
            self._remove.Enable(False)
            return
        self._list.Set([server_row(s) for s in self._servers])
        self._sign_in.Enable(True)
        self._remove.Enable(True)
        index = next((i for i, s in enumerate(self._servers) if s.id == select_id), near)
        self._list.SetSelection(min(max(index, 0), len(self._servers) - 1))

    def selected(self) -> SavedServer | None:
        index = int(self._list.GetSelection())
        if 0 <= index < len(self._servers):
            return self._servers[index]
        return None

    def _on_key(self, event: Any) -> None:
        import wx

        if event.GetKeyCode() in (wx.WXK_DELETE, wx.WXK_NUMPAD_DELETE):
            self.remove()
            return
        event.Skip()

    def _focus_list(self) -> None:
        (self._list if self._servers else self._add).SetFocus()

    # -- actions -------------------------------------------------------------

    def add(self) -> None:
        saved = connect_server(self._host_here())
        self.refresh(saved.id if saved else "")
        self._focus_list()

    def sign_in_again(self) -> None:
        server = self.selected()
        if server is None:
            return
        saved = connect_server(self._host_here(), existing=server)
        self.refresh(saved.id if saved else server.id)
        self._focus_list()

    def remove(self) -> None:
        import wx

        from quill.ui.dialog_contract import show_message_box

        server = self.selected()
        if server is None:
            return
        answer = show_message_box(
            remove_question(self._host, server),
            f"Remove {server.name}",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            self.dialog,
        )
        if answer != wx.YES:
            return
        index = int(self._list.GetSelection())
        remove_server(self._host, server)
        self.refresh(near=index)  # the neighbour, not the top of the list
        self._focus_list()
        say_later(self._host, f"Removed {server.name}.")

    def _host_here(self) -> AbsUiHost:
        from dataclasses import replace

        return replace(self._host, parent=self.dialog)

    def run(self) -> None:
        import wx

        from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog

        apply_modal_ids(
            self.dialog, cancel_id=wx.ID_CANCEL, cancel_label="Close", escape_id=wx.ID_CANCEL
        )
        self.dialog.CentreOnParent()
        self._focus_list()
        try:
            show_modal_dialog(self.dialog, _TITLE, announce=self._host.announce)
        finally:
            self.dialog.Destroy()


def remove_server(host: AbsUiHost, server: SavedServer) -> None:
    """Forget *server*, its sign-in and its unsent places, for every app."""
    from quill.core.audiobookshelf.progress import PendingStore

    ServerStore(host.data_dir).remove(server.id)
    PendingStore(host.data_dir).forget_server(server.id)


def manage_servers(host: AbsUiHost) -> None:
    """Open the Servers window."""
    ServersDialog(host).run()
