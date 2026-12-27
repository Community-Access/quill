"""The Audiobookshelf Library window: the shared rows as a tree, for apps without one.

Quill Radio puts the Audiobookshelf rows into its own Browse tree; an app
with no browse tree of its own (Quill Player) opens this window instead. The
rows are the same rows (:mod:`quill.core.audiobookshelf.browse`), so a book
reads the same way in both apps.

Arrow keys move, Right opens a folder (loaded on a worker thread the first
time), Enter on a play row (Resume, or a chapter) plays it and closes the window, and Enter
on an action row (Connect, Servers, Sign In Again, Search This Library) does
it. Close carries no access key (Escape already closes it; GATE-14).

wx is imported inside functions; the module is importable without a display.
"""

from __future__ import annotations

from typing import Any

from quill.core.audiobookshelf import browse as abs_browse
from quill.ui.audiobookshelf_connect import AbsUiHost, connect_server

__all__ = ["TITLE", "BrowseWindow", "choose_book"]

TITLE = "Audiobookshelf Library"
_LOADING = "Loading..."
_RETRY = "absbrowseretry"


class BrowseWindow:
    """Returns the play row's id from :meth:`run`, or "" when nothing was chosen."""

    def __init__(self, host: AbsUiHost, *, books_only: bool = False) -> None:
        import wx

        from quill.ui.dpi import dip_size

        self._host = host
        self._books_only = books_only
        self._chosen = ""
        self._open = True
        self.dialog = wx.Dialog(
            host.parent, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        dialog = self.dialog
        dialog.SetMinSize(dip_size(dialog, 560, 440))
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(dialog, label="&Library:"), 0, wx.LEFT | wx.TOP | wx.RIGHT, 10)
        self.tree = wx.TreeCtrl(
            dialog, style=wx.TR_HIDE_ROOT | wx.TR_HAS_BUTTONS | wx.TR_SINGLE | wx.TR_LINES_AT_ROOT
        )
        self.tree.SetHelpText(
            "Your Audiobookshelf libraries. Right opens a folder. Inside a book, the first "
            "row resumes where you left off and the others start at a chapter; Enter plays "
            "it and closes this window. Enter on a row ending in three dots does what it says."
        )
        root.Add(self.tree, 1, wx.EXPAND | wx.ALL, 10)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        play = wx.Button(dialog, wx.ID_ANY, "&Play")
        play.SetHelpText("Plays the highlighted row, the same as Enter.")
        close = wx.Button(dialog, wx.ID_CANCEL, "Close")
        close.SetHelpText("Closes this window without playing anything.")
        buttons.Add(play)
        buttons.AddStretchSpacer()
        buttons.Add(close)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 10)
        dialog.SetSizer(root)
        from quill.ui.dialog_contract import bind_close_button

        bind_close_button(dialog, close, modeless=False)
        self._root = self.tree.AddRoot("Audiobookshelf")
        self.tree.Bind(wx.EVT_TREE_ITEM_EXPANDING, self._on_expanding)
        self.tree.Bind(wx.EVT_TREE_ITEM_ACTIVATED, lambda _e: self.activate())
        play.Bind(wx.EVT_BUTTON, lambda _e: self.activate())
        self.reload()

    # -- loading -------------------------------------------------------------

    def reload(self) -> None:
        """Rebuild from the top (after a connect, a sign-in or a retry)."""
        self.tree.DeleteChildren(self._root)
        self._load(self._root, abs_browse.ROOT_ID, focus=True)

    def _load(self, item: Any, node_id: str, *, focus: bool = False) -> None:
        host = self._host

        def work() -> list[abs_browse.AbsNode]:
            return abs_browse.children(
                node_id, host.data_dir, safe_mode=host.safe_mode, books_only=self._books_only
            )

        def ok(rows: Any) -> None:
            if self._open:
                self._fill(item, list(rows), focus=focus)

        def fail(_error: Any) -> None:
            if self._open:
                self._fill(item, None, focus=focus, node_id=node_id)

        host.submit("abs-browse", work, ok, fail)

    def _fill(
        self,
        item: Any,
        rows: list[abs_browse.AbsNode] | None,
        *,
        focus: bool,
        node_id: str = "",
    ) -> None:
        """Put *rows* under *item*; ``None`` means the load failed (offer a retry)."""
        tree = self.tree
        selected = tree.GetSelection()
        inside = selected.IsOk() and selected != item and tree.GetItemParent(selected) == item
        tree.DeleteChildren(item)
        failed = rows is None
        if failed:
            rows = [abs_browse.AbsNode(_RETRY, "Could not load this. Try Again...", "action")]
        for row in rows:
            label = f"{row.label}, {row.note}" if row.note else row.label
            child = tree.AppendItem(item, label)
            tree.SetItemData(child, {"node_id": row.node_id, "kind": row.kind, "loaded": False})
            if row.kind == abs_browse.FOLDER:
                tree.SetItemData(tree.AppendItem(child, _LOADING), {"kind": "placeholder"})
        data = tree.GetItemData(item) if item != self._root else None
        if isinstance(data, dict):
            data["loaded"] = not failed  # a failed folder tries again when reopened
            if failed:
                data["retry"] = node_id
        if item != self._root and tree.IsExpanded(item) is False:
            tree.Expand(item)
        first, _cookie = tree.GetFirstChild(item)
        if (focus or inside) and first.IsOk():
            tree.SelectItem(first)  # the "Loading..." row it stood on is gone
            tree.SetFocus()
        if focus or item == self._root:
            return
        if len(rows) == 1 and rows[0].kind != abs_browse.FOLDER and rows[0].kind != "play":
            self._host.announce(rows[0].label)  # a lone message says itself, not a count
        elif not rows:
            self._host.announce("Nothing here.")
        else:
            self._host.announce("1 item." if len(rows) == 1 else f"{len(rows)} items.")

    def _on_expanding(self, event: Any) -> None:
        item = event.GetItem()
        data = self.tree.GetItemData(item)
        if isinstance(data, dict) and data.get("kind") == abs_browse.FOLDER:
            if not data.get("loaded"):
                data["loaded"] = True
                self._load(item, str(data.get("node_id", "")))
        event.Skip()

    # -- activating ---------------------------------------------------------------

    def _selected(self) -> tuple[Any, dict[str, Any]]:
        item = self.tree.GetSelection()
        data = self.tree.GetItemData(item) if item.IsOk() else None
        return item, data if isinstance(data, dict) else {}

    def activate(self) -> None:
        import wx

        item, data = self._selected()
        kind = data.get("kind")
        node_id = str(data.get("node_id", ""))
        if node_id == _RETRY:
            parent = self.tree.GetItemParent(item)
            data = self.tree.GetItemData(parent) if parent != self._root else None
            retry = str(data.get("retry", "")) if isinstance(data, dict) else ""
            if retry:
                self._load(parent, retry)
            else:
                self.reload()
        elif kind == abs_browse.FOLDER:
            self.tree.Toggle(item)
        elif kind == abs_browse.PLAY:
            self._chosen = node_id
            self.dialog.EndModal(wx.ID_OK)
        elif kind == abs_browse.ACTION:
            self._action(item, node_id)
        else:
            self._host.announce("Choose a book or a chapter.")

    def _action(self, item: Any, node_id: str) -> None:
        from dataclasses import replace

        from quill.ui.audiobookshelf_servers import manage_servers

        host = replace(self._host, parent=self.dialog)
        kind, args = abs_browse.split_id(node_id)
        if kind == abs_browse.ACTION_CONNECT:
            if connect_server(host) is not None:
                self.reload()
        elif kind == abs_browse.ACTION_SERVERS:
            manage_servers(host)
            self.reload()
        elif kind == "abssignin" and args:
            from quill.core.audiobookshelf.servers import ServerStore

            server = ServerStore(host.data_dir).get(args[0])
            if server is not None and connect_server(host, existing=server) is not None:
                self.reload()
        elif kind in ("absretry", "abssend"):
            self.reload()
        elif kind == "abssearch" and len(args) >= 2:
            self._search(item, args)

    def _search(self, item: Any, args: list[str]) -> None:
        import wx

        with wx.TextEntryDialog(
            self.dialog, "Title, author or narrator:", "Search This Library"
        ) as entry:
            if entry.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            query = entry.GetValue().strip()
        if not query:
            return
        tree = self.tree
        parent = tree.GetItemParent(item)
        child, cookie = tree.GetFirstChild(parent)
        while child.IsOk():  # one results folder per library: the newest search
            following = tree.GetNextChild(parent, cookie)[0]
            data = tree.GetItemData(child)
            if isinstance(data, dict) and str(data.get("node_id", "")).startswith(
                "abssearchresults"
            ):
                tree.Delete(child)
            child = following
        node_id = abs_browse.make_id("abssearchresults", args[0], args[1], query)
        results = tree.InsertItem(parent, item, f'Results for "{query}"')
        tree.SetItemData(results, {"node_id": node_id, "kind": abs_browse.FOLDER, "loaded": True})
        tree.SelectItem(results)
        self._load(results, node_id)

    # -- running --------------------------------------------------------------

    def run(self) -> str:
        import wx

        from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog

        apply_modal_ids(
            self.dialog, cancel_id=wx.ID_CANCEL, cancel_label="Close", escape_id=wx.ID_CANCEL
        )
        self.dialog.CentreOnParent()
        self.tree.SetFocus()
        try:
            show_modal_dialog(self.dialog, TITLE, announce=self._host.announce)
        finally:
            self._open = False
            self.dialog.Destroy()
        return self._chosen


def choose_book(host: AbsUiHost, *, books_only: bool = False) -> str:
    """Open the Library window; the play row chosen, or ""."""
    return BrowseWindow(host, books_only=books_only).run()
