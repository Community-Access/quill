"""What the Workbench window does to the selection: copy, open, Properties, menus.

Split out of :mod:`quill.ui.workbench_frame` (GATE-11) so the frame keeps to
arranging panes and routing keys. Every method here runs on the UI thread and
reads the frame's own state (``self.rows``, ``self.current``, ``self.provider``).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from quill.core.workbench.actions import ActionRow
from quill.ui.dialog_contract import show_modal_dialog

__all__ = ["WorkbenchActionsMixin"]


def issue_verdict(frame, command_id):
    """The browser's read-only guard applies even when there is no menu snapshot."""
    if getattr(getattr(frame, "provider", None), "__dict__", {}).get("issue_browser"):
        from quill.core.github.context_menu import Confirm, Verdict
        from quill.ui.github_workbench_issue_tree import row_refusal

        if reason := row_refusal(frame, command_id):
            return Verdict(True, False, reason, Confirm.NONE, "")
    if getattr(frame, "issue_context", None):
        from quill.ui.github_workbench_context import decision

        return decision(frame, command_id)
    return None


def intercept_issue(frame, command_id):
    if getattr(getattr(frame, "provider", None), "__dict__", {}).get("issue_browser"):
        from quill.ui.github_workbench_issue_tree import handle_row, row_refusal

        if reason := row_refusal(frame, command_id):
            frame._say(reason)
            return True
        if handle_row(frame, command_id):
            return True
    if getattr(frame, "issue_context", None):
        from quill.ui.github_workbench_context import intercept

        return intercept(frame, command_id)
    return False


def lettered(label: str, used: set[str]) -> str:
    """*label* with the first access letter not in *used* (which it joins); "&" escaped."""
    plain = label.replace("&", "&&")
    for at, char in enumerate(label):
        low = char.lower()
        if low.isalnum() and low not in used:
            used.add(low)
            spot = len(label[:at].replace("&", "&&"))
            return f"{plain[:spot]}&{plain[spot:]}"
    return plain


class WorkbenchActionsMixin:
    """Copying, the browser, Properties, the context menus and the address box."""

    _wx: Any
    provider: Any
    frame: Any
    tree: Any
    list: Any
    rows: list[object]
    current: Any
    _editor: Any

    def say_selection(self) -> None:
        self._say(f"{len(self.selected_indices())} of {len(self.rows)} selected")

    def copy_text(self, text: str, *, say_done: bool = True) -> bool:
        """Copy *text*; True when it reached the clipboard.

        A failure is always spoken. A caller that says its own, more specific
        sentence after a good copy passes ``say_done=False`` so the person hears
        one outcome, not "Copied." and then the sentence.
        """
        wx = self._wx
        if not text or not wx.TheClipboard.Open():
            self._say("Could not copy.")
            return False
        try:
            wx.TheClipboard.SetData(wx.TextDataObject(text))
        finally:
            wx.TheClipboard.Close()
        if say_done:
            self._say("Copied.")
        return True

    def copy_link(self) -> None:
        if self.current is not None:
            self.copy_text(self.provider.url(self.current, self.selected_row()))

    def open_in_browser(self) -> None:
        import webbrowser

        from quill.core.url_guard import web_url

        url = self.provider.url(self.current, self.selected_row()) if self.current else ""
        if not url:
            self._say("Could not open this in your browser.")
            return
        # The address is a row's link, so it is the site's or the service's
        # word. Only a plain web page is handed to the system: a file:, a
        # program's own scheme or a UNC path would be opened by whatever
        # Windows has registered for it (#3820 row 12).
        safe = web_url(url)
        if not safe:
            self._say("This row's address is not a web page, so it was not opened.")
            return
        if not webbrowser.open(safe, new=2):
            self._say("Could not open this in your browser.")

    def show_properties(self) -> None:
        """Alt+Enter: the selected rows' sheet, or the tree node's.

        A provider with ``open_properties(ref, rows)`` owns the whole job:
        one row, several rows (one sheet, Mixed values), or no rows when focus
        is in the tree (the node's own object, or the view's options). One
        without it gets the read-only single-row sheet.
        """
        chosen = self.selected_indices()
        opener = getattr(self.provider, "open_properties", None)
        if callable(opener) and self.current is not None:
            in_tree = self._wx.Window.FindFocus() is self.tree
            rows = [] if in_tree else [self.rows[i] for i in chosen]
            opener(self.current, rows)
            return
        on_list = self._wx.Window.FindFocus() is self.list or bool(chosen)
        if not on_list or self.current is None:
            self._say("Properties of a tree node come in a later preview.")
            return
        if len(chosen) > 1:
            self._say("Properties of several rows at once come in a later preview.")
            return
        built = self.provider.properties(self.current, self.rows[chosen[0]]) if chosen else None
        if built is None:
            self._say("This row has no Properties sheet yet.")
            return
        from quill.ui.workbench_properties_dialog import WorkbenchPropertiesDialog

        sheet, values, title = built
        WorkbenchPropertiesDialog(
            self.frame, sheet, values, title=title, copy_text=self.copy_text
        ).show()

    def _popup(self, window: Any, top: Sequence[ActionRow], more: Sequence[ActionRow]) -> None:
        """The context menu: every row with its own letter and its key (item 16)."""
        wx = self._wx
        menu = wx.Menu()
        keys = getattr(self, "_keys", {})

        def fill(target: Any, rows: Sequence[ActionRow], used: set[str]) -> None:
            for row in rows:
                label = lettered(self.toggle_words(row.command_id, row.label), used)  # item 29
                key = keys.get(row.command_id, "")
                able = self.can_run(row.command_id)
                said = row.help if able else f"{self.reason(row.command_id)} {row.help}".strip()
                item = target.Append(wx.ID_ANY, f"{label}\t{key}" if key else label, said)
                item.Enable(able)
                target.Bind(wx.EVT_MENU, lambda _e, c=row.command_id: self.run(c), item)

        used: set[str] = set()
        self.hear_greyed(menu)  # a dimmed row says why when you reach it (item 25)
        fill(menu, top[:-1], used)
        if more:
            sub = wx.Menu()
            self.hear_greyed(sub)
            fill(sub, more, set())
            menu.AppendSubMenu(sub, lettered("More", used))
        self._cell_filters(menu, window, used)
        fill(menu, top[-1:], used)
        try:
            window.PopupMenu(menu)
        finally:
            menu.Destroy()

    def _cell_filters(self, menu: Any, window: Any, used: set[str] | None = None) -> None:
        """Show Only and Hide for each value in the row (section 17.1, way 4)."""
        wx = self._wx
        hook = getattr(self.provider, "cell_rows", None)
        apply = getattr(self.provider, "show_only_cell", None)
        if window is not self.list or not callable(hook) or not callable(apply):
            return
        found = list(hook())[:12]
        if not found:
            return
        taken = used if used is not None else set()
        for title, hide in (("Show Only", False), ("Hide", True)):
            sub = wx.Menu()
            inner: set[str] = set()
            for qualifier, words in found:
                item = sub.Append(wx.ID_ANY, lettered(words, inner), f"{title} {qualifier}")
                sub.Bind(wx.EVT_MENU, lambda _e, q=qualifier, h=hide: apply(q, hide=h), item)
            menu.AppendSubMenu(sub, lettered(title, taken))

    def show_row_menu(self) -> None:
        row = self.selected_row()
        if row is None:
            self.show_node_menu()
            return
        if getattr(self, "issue_context", None):
            from quill.ui.github_workbench_context import popup

            if popup(self):
                return
        self._popup(self.list, *self.row_actions(row))

    def show_node_menu(self) -> None:
        # A provider may give one node a menu of its own (the Practice Site's).
        kind_for = getattr(self.provider, "node_menu_kind", None)
        kind = kind_for(self.current) if callable(kind_for) and self.current else "node"
        self._popup(self.tree, *self.provider.actions.menu_for(kind or "node"))

    def switch_to_editor(self) -> None:
        editor = self._editor
        if editor is None:
            return
        try:
            editor.Raise()
            editor.SetFocus()
        except RuntimeError:
            self._say("The editor that opened this window is closed.")

    def show_help(self) -> None:
        from quill.ui import app_context_help

        app_context_help.show_help(self.frame)

    def open_address(self) -> None:
        wx = self._wx
        with wx.TextEntryDialog(
            self.frame,
            "Repository (owner/name), GitHub link, or an issue number such as #42 here:",
            "Open GitHub Address",
        ) as dialog:
            if show_modal_dialog(dialog, "Open GitHub Address") != wx.ID_OK:
                return
            text = dialog.GetValue()
        # "#42": the provider opens that number in the repository it is in.
        open_number = getattr(self.provider, "open_number", None)
        if callable(open_number) and open_number(text):
            return
        ref = self.provider.add_instance("repository", text)
        if ref is None:
            self._say("That is not a repository name or GitHub link.")
            return
        self.rebuild_tree()
        self.frame.SetTitle(self.provider.window_title(ref.instance))
        self.select(ref)
        self.tree.SetFocus()
        # A link the provider opens itself (a compare link) opens over its repository.
        open_link = getattr(self.provider, "open_link", None)
        if callable(open_link):
            open_link(text)
