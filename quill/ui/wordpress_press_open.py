"""One keyboard list for QuillPress posts, pages and Trash."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.wordpress import site
from quill.core.wordpress.api import WordPressApiError
from quill.ui import wordpress_dialogs as dlg
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button
from quill.ui.dpi import dip_size

PAGE_SIZE = 50


def load_page(
    api: Any, kind: str, status: str, words: str, page: int
) -> tuple[list[site.ItemSummary], bool]:
    params: dict[str, Any] = dict(
        context="edit",
        page=page,
        per_page=PAGE_SIZE,
        orderby="modified",
        order="desc",
        status=status or [key for key, _ in site.STATUSES if key != "trash"],
        _fields="id,type,title,status,modified_gmt,link",
    )
    if words.strip():
        params["search"] = words.strip()
    try:
        reply = api.request("GET", site.kind_route(kind), params=params)
    except WordPressApiError as exc:
        if page > 1 and exc.wp_code == "rest_post_invalid_page_number":
            return [], False
        raise
    if not isinstance(reply.payload, list):
        raise WordPressApiError("The site did not return a list, so try refreshing the search.")
    rows = []
    for row in reply.payload:
        if not isinstance(row, dict) or not row.get("id") or not row.get("status"):
            raise WordPressApiError("A result was incomplete, so refresh the search.")
        rows.append(
            site.ItemSummary(
                int(row["id"]),
                kind,
                site.rendered(row.get("title")) or "(untitled)",
                str(row["status"]),
                str(row.get("modified_gmt", "")),
                str(row.get("link", "")),
            )
        )
    more = page < reply.total_pages if reply.total_pages is not None else len(rows) == PAGE_SIZE
    return rows, more


def change(
    commands: Any,
    profile: Any,
    api: Any,
    row: site.ItemSummary,
    restore: bool,
    finish: Callable[[bool], None],
    parent: Any = None,
) -> None:
    host = commands.host
    if (row.status == "trash") != restore or row.id <= 0:
        host.announce("Choose a trashed item to restore or a current item to move to Trash.")
        finish(False)
        return
    verb = "Restore as Draft" if restore else "Move to Trash"
    if not dlg.confirm(
        parent or host.parent,
        host.show_modal,
        title=verb,
        message=(
            f"Restore '{row.title}' on {profile.name} as a draft?"
            if restore
            else f"Move '{row.title}' on {profile.name} to the Trash?"
        ),
        yes_label=verb,
    ):
        finish(False)
        return

    def work() -> site.Item:
        route = f"{site.kind_route(row.kind)}/{row.id}"
        raw = api.post(route, {"status": "draft"}, context="edit") if restore else api.delete(route)
        expected = "draft" if restore else "trash"
        if not isinstance(raw, dict) or raw.get("id") != row.id or raw.get("status") != expected:
            raise WordPressApiError("The change was not confirmed, so check the site and refresh.")
        return site.item_from_payload(raw, row.kind)

    def done(item: site.Item) -> None:
        copy = commands.local.find(profile.id, row.kind, row.id)
        if copy is not None:
            copy.status = item.status
            if item.modified_gmt:
                copy.base_modified_gmt = item.modified_gmt
            commands.local.save(copy)
        host.announce(
            "Restored as a draft."
            if restore
            else f"'{row.title}' moved to the Trash on {profile.name}."
        )
        finish(True)

    def failed(exc: BaseException) -> None:
        host.announce(
            exc.plain
            if isinstance(exc, WordPressApiError)
            else "Check the site before trying again."
        )
        finish(False)

    host.run_task(f"WordPress: {verb}", work, done, failed)


class OpenDialog(wx.Dialog):
    def __init__(self, commands: Any, profile: Any, api: Any, kinds: list[tuple[str, str]]) -> None:
        super().__init__(
            commands.host.parent,
            title=f"Open from {profile.name}",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.SetHelpText("Filter by type and status, then press Enter on an item to open it.")
        self.commands = commands
        self.profile = profile
        self.api = api
        self.kinds = kinds
        self.statuses = (("", "All except Trash"), *site.STATUSES)
        self.rows: list[site.ItemSummary] = []
        self.selected: site.ItemSummary | None = None
        self.generation = 0
        self.page = 1
        self.busy = False
        self.closed = False
        self.query = ""
        self.more = False
        root = wx.BoxSizer(wx.VERTICAL)
        self.kind = wx.Choice(self, choices=[label for _, label in kinds])
        self.kind.SetHelpText(
            "Choose Posts, Pages or another writing type on this site; the list below shows "
            "only that type."
        )
        self.kind.SetSelection(0)
        dlg.labelled_row(root, self, "&Type:", self.kind)
        self.status = wx.Choice(self, choices=[label for _, label in self.statuses])
        self.status.SetHelpText(
            "Show only items with this status. Choose Trash to find an item to restore as a draft."
        )
        self.status.SetSelection(0)
        dlg.labelled_row(root, self, "&Status:", self.status)
        self.words = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER)
        self.words.SetHelpText(
            "Type words in the title or content and press Enter to search the site."
        )
        dlg.labelled_row(root, self, "&Find:", self.words)
        root.Add(wx.StaticText(self, label="&Items:"), 0, wx.ALL, 4)
        self.items = wx.ListBox(self)
        self.items.SetHelpText(
            "Enter opens, Delete moves to Trash and R restores from Trash after confirmation."
        )
        root.Add(self.items, 1, wx.EXPAND | wx.ALL, 4)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.previous = wx.Button(self, label="&Previous")
        self.previous.SetHelpText("Load the previous page of results.")
        self.next_page = wx.Button(self, label="&Next")
        self.next_page.SetHelpText("Load the next page of results.")
        self.open_button = wx.Button(self, label="&Open")
        self.open_button.SetHelpText("Open the selected document and close the list.")
        self.trash = wx.Button(self, label="&Delete...")
        self.trash.SetHelpText("Ask before moving the selected item to the site's Trash.")
        self.restore = wx.Button(self, label="&Restore...")
        self.restore.SetHelpText("Ask before restoring the selected item as a draft.")
        close = wx.Button(self, wx.ID_CANCEL, "Close")
        close.SetHelpText("Close without opening an item. Escape also closes.")
        bind_close_button(self, close, modeless=False)
        for button in (
            self.previous,
            self.next_page,
            self.open_button,
            self.trash,
            self.restore,
            close,
        ):
            buttons.Add(button, 0, wx.ALL, 4)
        root.Add(buttons, 0, wx.EXPAND)
        self.SetSizer(root)
        self.SetMinSize(dip_size(self, 640, 360))
        self.SetSize(dip_size(self, 740, 480))
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        for control in (self.kind, self.status):
            control.Bind(wx.EVT_CHOICE, lambda _e: self.search())
        self.words.Bind(wx.EVT_TEXT_ENTER, lambda _e: self.search())
        self.previous.Bind(wx.EVT_BUTTON, lambda _e: self.load(self.page - 1))
        self.next_page.Bind(wx.EVT_BUTTON, lambda _e: self.load(self.page + 1))
        self.open_button.Bind(wx.EVT_BUTTON, lambda _e: self.open_one())
        self.trash.Bind(wx.EVT_BUTTON, lambda _e: self.move(False))
        self.restore.Bind(wx.EVT_BUTTON, lambda _e: self.move(True))
        self.items.Bind(wx.EVT_KEY_DOWN, self.on_key)
        self.items.Bind(wx.EVT_LISTBOX_DCLICK, lambda _e: self.open_one())
        self.update_actions()
        wx.CallAfter(self.search)

    def update_actions(self) -> None:
        trash = self.statuses[self.status.GetSelection()][0] == "trash"
        ready = bool(self.rows) and not self.busy
        self.previous.Enable(self.page > 1 and not self.busy)
        self.next_page.Enable(self.more and not self.busy)
        self.open_button.Enable(ready and not trash)
        self.trash.Enable(ready and not trash)
        self.restore.Enable(ready and trash)

    def search(self) -> None:
        if not self.closed and not self.busy:
            self.query = self.words.GetValue()
            self.load(1)

    def load(self, page: int) -> None:
        if self.closed or self.busy or page < 1:
            return
        self.generation += 1
        token = self.generation
        kind = self.kinds[self.kind.GetSelection()][0]
        status = self.statuses[self.status.GetSelection()][0]
        query = self.query
        self.rows = []
        self.items.Clear()
        self.more = False
        self.page = page
        self.update_actions()

        def done(result: tuple[list[site.ItemSummary], bool]) -> None:
            if self.closed or token != self.generation:
                return
            self.rows, self.more = result
            self.items.Set([row.spoken() for row in self.rows])
            if self.rows:
                self.items.SetSelection(0)
                self.items.SetFocus()
            else:
                self.commands.host.announce(
                    "No results on this page. Change the filters or go back."
                )
            self.update_actions()

        def failed(exc: BaseException) -> None:
            if not self.closed and token == self.generation:
                self.commands.host.announce(
                    "Could not load the list, so check the site and search again."
                )

        self.commands.host.run_task(
            "WordPress: open list",
            lambda: load_page(self.api, kind, status, query, page),
            done,
            failed,
        )

    def open_one(self) -> None:
        index = self.items.GetSelection()
        if not self.busy and 0 <= index < len(self.rows) and self.rows[index].status != "trash":
            self.selected = self.rows[index]
            self.EndModal(wx.ID_OK)

    def move(self, restore: bool) -> None:
        index = self.items.GetSelection()
        if self.busy or not 0 <= index < len(self.rows):
            return
        self.busy = True
        self.update_actions()
        for control in (self.kind, self.status, self.words):
            control.Disable()

        def finish(changed: bool) -> None:
            if self.closed:
                return
            self.busy = False
            for control in (self.kind, self.status, self.words):
                control.Enable()
            if changed:
                self.rows.pop(index)
                self.items.Delete(index)
            if self.rows:
                self.items.SetSelection(min(index, len(self.rows) - 1))
            self.update_actions()
            self.items.SetFocus()

        change(self.commands, self.profile, self.api, self.rows[index], restore, finish, self)

    def on_key(self, event: wx.KeyEvent) -> None:
        key = event.GetKeyCode()
        if event.HasAnyModifiers():
            event.Skip()
        elif key in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            self.open_one()
        elif key == wx.WXK_DELETE:
            self.move(False)
        elif key == ord("R") and self.restore.IsEnabled():
            self.move(True)
        else:
            event.Skip()


def show(commands: Any, profile: Any, api: Any, kinds: list[tuple[str, str]]) -> None:
    dialog = OpenDialog(commands, profile, api, kinds)
    try:
        commands.host.show_modal(dialog, "Open Page or Post")
        item = dialog.selected
    finally:
        dialog.closed = True
        dialog.Destroy()
    if item is not None:
        commands.open_item(profile, item.kind, item.id)
