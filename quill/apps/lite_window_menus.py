"""QUILL Lite's menu bar, generated from the command table.

Not fifty ``Append`` calls. The bar is built by walking
:data:`quill.core.lite.commands.COMMANDS`, so the keys the menus advertise, the
keys that are bound, and the keys the Keyboard Shortcuts window lists are one
list read three times -- and the uniqueness rules can be asserted against the
table (``tests/unit/core/lite/test_lite_commands.py``) rather than against a
running window.

One row is *hidden* as the document changes: **Insert > Markdown Tag**, which
is on the menu only in a Markdown document, in QUILL as well
(:mod:`quill.ui.markdown_tag_row`, the owner's decision of 2026-10-04 after
"the item for inserting a Markdown tag is unavailable" in rich and plain
documents). Its key stays bound while the row is away, so pressing it elsewhere
says why nothing happened. Insert > HTML Tag is still *dimmed* outside HTML.
Both are refreshed by :meth:`DocumentMenuMixin.sync_menu_state`, from the change
itself, because on an MDI child the menu-open event goes to the shell.

Two menus are rebuilt as the app changes rather than built once:

* **Open Recent**, which skips entries whose file has certainly gone. Skipped
  rather than greyed out: choosing a missing entry could only ever produce a
  "does not exist" prompt, so offering it costs a keystroke and an announcement
  for nothing. File > Recent Documents still lists them, and says so.
* **Window**, which lists every open document *by its own number*, with Alt+1
  to Alt+9 on the first nine and a check mark on the one you are in. With MDI
  this is not a convenience -- an MDI child does not appear in Alt+Tab at all,
  so this list and Ctrl+F6 are the only ways between documents, and they have to
  be complete.

Both are rebuilt in *every* window whenever the set changes
(:meth:`~quill.apps.lite.QuillLiteApp.refresh_all_menus`), because a window
listing a stale set of siblings is worse than one listing none.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import wx

from quill.apps.lite_shell import MAX_NUMBERED
from quill.apps.lite_window_markup import MARKUP_COMMANDS
from quill.apps.lite_window_typing import overwrite_now
from quill.core.github import workbench_menu
from quill.core.lite.commands import SUBMENU_SEP, CommandRow, split_menu
from quill.core.lite.format_kinds import FORMAT_COMMAND_KINDS, applies_to
from quill.core.lite.keymap import default_aliases, resolved_commands
from quill.core.menu_text import escape_mnemonic
from quill.core.wordpress.keys import is_sequence
from quill.ui.dimmed_row_keys import DimmedRowKeys
from quill.ui.markdown_tag_row import HideableMenuRow, markdown_tag_row_shown
from quill.ui.menu_routes import mnemonic_of, with_mnemonic
from quill.ui.richedit_editing import RICH

__all__ = ["DocumentMenuMixin"]


def _quiet_mark(frame: object) -> bool:
    """Whether the App Sounds item should read as checked: sounds on.

    A module function rather than a method, and that is the whole point:
    :meth:`DocumentMenuMixin._sync_check_items` is called unbound against stub
    frames, so a *sibling method* would be exactly the same trap one step along.

    Unchecked when the host cannot answer.
    :meth:`~quill.apps.lite_window_view.DocumentViewCommandsMixin.sound_is_quiet`
    already swallows its own failures; this covers the host not having it at all.
    """
    quiet = getattr(frame, "sound_is_quiet", None)
    return not bool(quiet()) if callable(quiet) else True


def _dictation_mark(frame: object) -> bool:
    """Whether Dictation On should read as checked -- a module function for the
    same reason as :func:`_quiet_mark`, and unchecked when the host cannot say."""
    active = getattr(frame, "dictation_active", None)
    return bool(active()) if callable(active) else False


def _dimmed_keys(frame: Any) -> DimmedRowKeys:
    """The frame's dimmed-row keeper, made on first use (quill.ui.dimmed_row_keys)."""
    keeper = getattr(frame, "_dimmed_row_keys", None)
    if keeper is None:
        keeper = DimmedRowKeys(wx, frame, lambda h: DocumentMenuMixin._dispatch(frame, h))
        frame._dimmed_row_keys = keeper
    return keeper


def _route_dimmed_keys(frame: Any) -> None:
    """Keep a dimmed row's key reaching its command, which says why it did nothing.

    Windows never fires the key of a disabled menu row, so in a blank (plain)
    document Ctrl+B, the headings and the rest of Format were dead keys -- the
    "no feedback at all" reported on 2026-11-02. A module function for the
    reason :func:`_quiet_mark` is one: the sweep is called unbound against stub
    frames, and a stub that is not a wx window has no table to set.
    """
    if not hasattr(frame, "SetAcceleratorTable"):
        return
    dimmed = {
        handler: item
        for handler, item in getattr(frame, "_menu_items", {}).items()
        if callable(getattr(item, "IsEnabled", None)) and not item.IsEnabled()
    }
    _dimmed_keys(frame).apply(dimmed)


class DocumentMenuMixin:
    """The menu bar of a :class:`~quill.apps.lite_window.DocumentFrame`."""

    def _build_menus(self) -> None:
        """Build the bar from the command table, in table order.

        Only the areas that are switched on: an item removed from
        :func:`~quill.core.lite.commands.visible_commands` loses its menu row
        *and* its accelerator, because a key that still fires for a feature
        somebody has turned off is the feature not being off.

        The key in the label is the *resolved* one
        (:func:`~quill.core.lite.keymap.resolved_commands`), never the literal
        in the table: what the menu advertises is what the accelerator binds,
        whether or not the user has rebound it.

        Two passes, and the reason is a wxMSW rule rather than a preference: a
        ``wx.Menu`` must be **fully populated before** ``AppendSubMenu``
        attaches it, or the rows added afterwards do not appear. So the rows are
        grouped by menu first, and a submenu is built complete at the moment its
        title row is reached in its parent -- which is what lets a submenu sit
        where the table puts it (Matches under Find) rather than always at the
        bottom of the menu.
        """
        menu_bar = wx.MenuBar()
        self._recent_menu = wx.Menu()
        self._check_items = {}
        self._menu_items = {}
        #: Rows that leave their menu in the wrong kind of document, by handler.
        self._hideable_rows: dict[str, HideableMenuRow] = {}
        self._window_menu_items = []
        rows: dict[str, list[CommandRow]] = {}
        top_level: list[str] = []
        # GitHub Workbench Mode moves File's GitHub rows into a GitHub menu after
        # Tools (quill/core/github/workbench_menu.py); per window, off by default.
        workbench = bool(getattr(self, "_github_workbench_mode", False))
        for row in workbench_menu.lite_arrange(
            resolved_commands(self.app.feature_enabled, self.app.keymap),
            workbench=workbench,
            repository=self._github_repository() if workbench else "",
        ):
            rows.setdefault(row[0], []).append(row)
            parent_label, _child = split_menu(row[0])
            if parent_label not in top_level:
                top_level.append(parent_label)
        menus: dict[str, wx.Menu] = {}
        for path in top_level:
            menu = self._fill_menu(wx.Menu(), path, rows)
            # A menu with nothing in it reads to a screen reader as a menu that
            # is broken rather than one that is empty, so it does not go on the
            # bar at all.
            if not menu.GetMenuItemCount():
                continue
            menus[path] = menu
            menu_bar.Append(menu, path)
        self._window_menu = menus["&Window"]
        self._window_menu.AppendSeparator()
        self.SetMenuBar(menu_bar)
        self._apply_alias_accelerators()
        self.refresh_recent_menu()
        self.refresh_window_menu()
        self._sync_check_items()
        self._sync_enabled_items()

    def _fill_menu(self, menu: wx.Menu, path: str, rows: dict[str, list[CommandRow]]) -> wx.Menu:
        """Put *path*'s rows into *menu*, building its submenus as they arrive."""
        titles = submenu_letters(rows.get(path, []))
        for _menu_path, label, key, handler, kind in rows.get(path, []):
            if kind == "sep":
                menu.AppendSeparator()
                continue
            if kind == "readout":
                # The GitHub menu's "Repository: owner/name": a status readout,
                # disabled, which is the one exemption from the key rule.
                menu.Append(wx.ID_ANY, label).Enable(False)
                continue
            if kind == "sub":
                child_path = f"{path}{SUBMENU_SEP}{label}"
                # visible_commands drops a title whose submenu emptied, so a
                # missing child here would be a table typo rather than a
                # switched-off area. Skipped rather than raised: a mistyped
                # title must not take the whole menu bar down with it.
                if child_path in rows:
                    child = self._fill_menu(wx.Menu(), child_path, rows)
                    menu.AppendSubMenu(child, titles.get(label, label))
                continue
            # The tab only when there is a key after it. Every row in the
            # table ships one, but the Keyboard Manager can leave a command
            # unbound -- moving a taken key frees the command that had it --
            # and a label ending in a bare tab is a menu item advertising an
            # accelerator that is not there, which is the exact regression
            # class PRD 8.14's binding/label gate names.
            gate = getattr(self, "_ai_gated_label", None)  # codex.md 10A.8
            if callable(gate):
                label = gate(handler, label)
            # A two-press key (the WordPress keys: "Ctrl+Alt+Shift+Grave, O") goes
            # in brackets: after the tab wx would try to parse it and drop it.
            # The layer, not an accelerator, runs it (lite_window_wordpress.py).
            item = menu.Append(
                wx.ID_ANY,
                (f"{label} ({key})" if is_sequence(key) else f"{label}	{key}") if key else label,
                kind=wx.ITEM_CHECK if kind == "check" else wx.ITEM_NORMAL,
            )
            self.Bind(wx.EVT_MENU, self._dispatch(handler), item)
            self._menu_items[handler] = item
            if handler == "cmd_insert_markdown_tag":
                self._hideable_rows[handler] = HideableMenuRow(menu, item)
            if kind == "check":
                self._check_items[handler] = item
            if handler == "cmd_open":
                menu.AppendSubMenu(self._recent_menu, "Open Recen&t")
        return menu

    def rebuild_menus(self) -> None:
        """Build the bar again, after the feature set changed.

        A whole new ``wx.MenuBar`` rather than an edit of the old one: working
        out which rows to add and remove is the same walk as building it, with
        an extra chance to leave a stale accelerator behind.
        """
        self._build_menus()

    def rebuild_workbench_menus(self) -> None:
        """GitHub Workbench Mode changed: this window's bar, rebuilt the same way."""
        self._build_menus()

    def _apply_alias_accelerators(self) -> None:
        """Bind the shipped second chords, which a menu label cannot carry.

        wx takes an item's accelerator from the text after the tab in its
        label, and a label holds one. So the alias is a real accelerator table
        pointing at the same menu id -- the item fires either way, and the
        label keeps advertising the primary key rather than growing a second
        one nobody asked to read.

        Rebuilt with the bar because the ids are: an alias left pointing at a
        menu item from the previous build is a key that does nothing, which is
        worse than a key that was never offered.
        """
        entries = []
        for handler, chord in default_aliases().items():
            item = self._menu_items.get(handler)
            if item is None:
                continue  # the command's area is switched off; no id to fire
            parsed = wx.AcceleratorEntry()
            if not parsed.FromString(chord):
                # A chord wx cannot parse is not an accelerator, and binding it
                # would advertise a key that silently never fires -- the exact
                # failure the menu-accelerator gate exists to stop.
                continue
            entries.append(
                wx.AcceleratorEntry(parsed.GetFlags(), parsed.GetKeyCode(), item.GetId())
            )
        # A hidden row's key, too. A row off its menu takes its label's key with
        # it, and the key has to keep reaching the command so the command can
        # say why it did nothing -- Ctrl+Alt+I in a rich document.
        for row in getattr(self, "_hideable_rows", {}).values():
            if row.accel is not None and row.accel.GetKeyCode():
                entries.append(
                    wx.AcceleratorEntry(
                        row.accel.GetFlags(), row.accel.GetKeyCode(), row.item.GetId()
                    )
                )
        # The table goes on through the dimmed-row keeper, which moves the key
        # of every dimmed row onto an id no menu carries (quill.ui.dimmed_row_keys).
        _dimmed_keys(self).set_base(entries)
        _route_dimmed_keys(self)

    def _dispatch(self, handler: str) -> Any:
        def run(_event: wx.CommandEvent) -> None:
            # The Read-Only Guard refuses text-changing commands by name.
            self.run_unless_read_only(handler)

        return run

    def _sync_check_items(self) -> None:
        """Make the checkable items agree with the state they mirror.

        Looked up rather than indexed: an item whose area is switched off is not
        on the bar at all, so Check While Typing is simply absent when spelling
        is off. A ``KeyError`` here would take the menu build down with it.
        """
        marks = {
            "cmd_toggle_dark": self.app.settings.theme == "dark",
            "cmd_toggle_wrap": self.app.settings.word_wrap,
            # Per document, not per app: the file-type rule means two windows
            # can honestly disagree about this, and the mark has to read the
            # answer for the document in front of you.
            "cmd_toggle_live_spelling": getattr(self, "_live_spelling", False),
            # F8 extend mode: on while there is an anchor to extend from.
            "cmd_toggle_extend_mode": getattr(self, "_selection_anchor", None) is not None,
            "cmd_toggle_extend_selection_mode": self.extend_selection_active(),
            "cmd_toggle_read_only": bool(getattr(self, "read_only_active", bool)()),
            # Per document too: the control keeps overtype per control.
            "cmd_toggle_overwrite": overwrite_now(self),
            # Checked means Tab types a tab, which is how QUILL Lite starts.
            "cmd_toggle_tab_mode": getattr(self, "_tab_inserts_literal", True),
            # Per app, both of them: the status bar is either on screen or not,
            # and abbreviations either expand or do not, whichever document is
            # in front of you.
            "cmd_toggle_status_bar": getattr(self.app.settings, "show_status_bar", True),
            "cmd_toggle_problems_pane": getattr(self.app.settings, "problems_pane_visible", False),
            # Per window: a switch for now; the setting is only the default.
            "cmd_problems_this_file": not _listing_all_files(self),
            "cmd_problems_all_files": _listing_all_files(self),
            "cmd_toggle_abbreviations": self.app.feature_enabled("abbreviations"),
            # On while *this* document is being dictated into. There is one
            # microphone, so at most one window's mark is ever on.
            "cmd_toggle_dictation": _dictation_mark(self),
            # Quiet mode is *shared with QUILL*, so the mark cannot be cached on
            # this frame: the key pressed in another window -- or in the other
            # editor -- has already changed it by the time this menu opens.
            #
            # Reached for defensively, like every other row here. This mixin is
            # composed onto a host it does not own, ``sound_is_quiet`` lives on a
            # *different* mixin, and one missing method here does not leave the
            # menu bar one item short -- it raises inside the build and takes the
            # whole bar down, which is an app with no menus at all. It took out
            # two test frames the day it was added, and a test frame is only the
            # cheap version of that failure.
            "cmd_toggle_quiet_mode": _quiet_mark(self),
            # This window collecting the clipboard (lite_clipboard_collector).
            "cmd_clipboard_collector": bool(getattr(self, "collector_is_on", lambda: False)()),
            # Both caret cues. Per app rather than per document, like the rest of
            # View: what you want said as you move is a habit, not a property of
            # the file in front of you.
            "cmd_toggle_heading_announcements": bool(
                getattr(self.app.settings, "announce_headings", True)
            ),
            "cmd_toggle_list_announcements": bool(
                getattr(self.app.settings, "announce_lists", True)
            ),
            # Per window: this window's bar is the one that changed.
            "cmd_toggle_github_workbench": bool(getattr(self, "_github_workbench_mode", False)),
        }
        for handler, checked in marks.items():
            item = self._check_items.get(handler)
            if item is not None:
                item.Check(bool(checked))

    def _sync_enabled_items(self) -> None:
        """Grey out the rows this document's markup language cannot support.

        Looked up rather than indexed, for the reason
        :meth:`_sync_check_items` is: a row whose area is switched off is not on
        the bar at all, and a ``KeyError`` here would take the whole menu build
        down with it -- an app with no menus, over a row that was only ever
        going to be dimmed.
        """
        getattr(self, "_sync_wordpress_items", lambda: None)()  # lite_window_wordpress.py
        getattr(self, "_sync_forms_items", lambda: None)()  # lite_window_forms.py
        language = getattr(self, "document_language", None)
        current = language() if callable(language) else "plain"
        rich = self.editor.mode == RICH if hasattr(self, "editor") else False
        shown = markdown_tag_row_shown("rich" if rich else current)
        hideable = getattr(self, "_hideable_rows", {})
        for row in hideable.values():
            row.set_shown(shown)
        for handler, languages in MARKUP_COMMANDS.items():
            item = self._menu_items.get(handler)
            # A row that is off its menu is not dimmed as well: it is not there.
            if item is not None and (handler not in hideable or shown):
                # Rich text disables both: its headings are a point size and its
                # bold is real bold, so a markup tag inserted into one would put
                # literal angle brackets next to text that is already formatted.
                item.Enable(not rich and current in languages)
        # The Format menu, which in a plain text document was thirty-one enabled
        # rows of which sixteen could only refuse ("if in plain text mode,
        # shouldn't the format menu go away?"). Dimmed rather than removed: the
        # menu bar's shape is what a listener navigates by, and Switch Document
        # Mode and Document Language stay live because they are the way out.
        kind = "rich" if rich else current
        for handler in FORMAT_COMMAND_KINDS:
            item = self._menu_items.get(handler)
            if item is not None:
                item.Enable(applies_to(handler, kind))
        _route_dimmed_keys(self)

    def refresh_recent_menu(self) -> None:
        """Rebuild Open Recent: pinned first, then newest, the first nine numbered.

        The list, the order and the wording are QUILL's too
        (:mod:`quill.core.recent_documents`). A file certainly deleted from an
        internal drive is skipped -- choosing it could only produce a "does not
        exist" prompt -- but one on an unplugged USB drive stays. Every row,
        missing or not, is in File > Recent Documents (Alt+Shift+0).
        """
        from quill.core import recent_documents as rd

        for item in list(self._recent_menu.GetMenuItems()):
            self._recent_menu.Delete(item)
        settings = self.app.settings
        pinned = list(getattr(settings, "pinned_recent_files", []))
        recent = rd.menu_paths(settings.recent_files, pinned)[: rd.NUMBERED]
        if not recent:
            placeholder = self._recent_menu.Append(wx.ID_ANY, "No recent files")
            placeholder.Enable(False)
            return
        for index, entry in enumerate(recent, start=1):
            label = rd.menu_label(index, entry, pinned=rd.is_pinned(pinned, entry))
            item = self._recent_menu.Append(wx.ID_ANY, label)
            self.Bind(wx.EVT_MENU, lambda _e, p=entry: self.app.open_path(Path(p)), item)

    def refresh_window_menu(self) -> None:
        """Rebuild the list of open documents, by number.

        The number is the document's own, not its position in the list, so
        "document 3" keeps meaning the same document after document 1 is closed.
        Alt+1 to Alt+9 land on the first nine numbers; past that the list still
        names every document and Ctrl+F6 still walks them all.

        Listed **in number order**, which is not always the order the documents
        were opened in: a closed document's number goes back in the pool, so the
        newest window can be number 2. The numbers are what this menu is written
        in and what Alt+digit presses, so a list that counts 1, 2, 3 down the
        menu is the one a person can follow; open-order would read 1, 3, 2.
        """
        for item_id in self._window_menu_items:
            self._window_menu.Delete(item_id)
        self._window_menu_items = []
        for frame in sorted(self.app.frames, key=lambda f: f.number):
            shown = escape_mnemonic(frame.document_name())
            label = f"{frame.number}: {shown}"
            if frame.number <= MAX_NUMBERED:
                label = f"&{frame.number} {shown}	Alt+{frame.number}"
            item = self._window_menu.Append(wx.ID_ANY, label, kind=wx.ITEM_CHECK)
            item.Check(frame is self)
            self._window_menu_items.append(item.GetId())
            self.Bind(wx.EVT_MENU, lambda _e, f=frame: self.app.focus_frame(f), item)

    def sync_menu_state(self) -> None:
        """Both sweeps: the marks, and the rows this document can support.

        Public, and called from every moment that changes the answer rather
        than from the menu-open event alone -- because on an MDI child the
        menu-open event is not one of those moments. wxMSW merges a child's bar
        into the **parent** frame, which is where ``EVT_MENU_OPEN`` is then
        delivered; a child that bound it and nothing else refreshed once, at
        build time, and never again.

        That is what was reported. A document created plain and switched to
        Markdown with Alt+Shift+F kept every markup row dimmed -- Promote and
        Demote Heading, both section moves, the six headings, Normal Text, the
        Heading Organizer, bold, italic, underline, lists, and both tag pickers
        -- so Alt+Shift+Left and its neighbours were dead keys in a document
        that could have answered every one of them. Worse by ear than by eye: a
        dimmed row's accelerator does not fire and nothing says why.

        The shell forwards the menu-open event here as well
        (:meth:`quill.apps.lite_shell.QuillLiteShell._on_menu_open`), but the
        sweep no longer depends on that arriving: the state is correct the
        instant the document changes, whether or not a menu is ever opened.
        """
        self._sync_check_items()
        self._sync_enabled_items()

    def _on_menu_open(self, event: wx.MenuEvent) -> None:
        self.sync_menu_state()
        event.Skip()


def _listing_all_files(frame: Any) -> bool:
    """Whether this window's Problems pane lists every open file (stand-ins may lack it)."""
    listing = getattr(frame, "problems_listing_all_files", None)
    return bool(listing()) if callable(listing) else False


def submenu_letters(rows: list[CommandRow]) -> dict[str, str]:
    """A submenu title with no access letter, given one no row beside it holds.

    Tools > WordPress, Tools > Forms and Edit > WordPress have no letter of
    their own name free in QUILL Lite, so a free letter goes in parentheses at
    the end ("WordPress (&Q)"), the Windows convention QUILL's menu pass
    (:func:`quill.ui.menu_routes.with_mnemonic`) uses for the same case. A
    submenu with no free letter at all keeps none rather than a duplicate
    (GATE-14).
    """
    taken = {mnemonic_of(row[1]) for row in rows if row[4] != "sep"} - {""}
    titles: dict[str, str] = {}
    for row in rows:
        label = row[1]
        if row[4] != "sub" or mnemonic_of(label):
            continue
        words = [c.upper() for c in label if c.isalpha()]
        free = next(
            (c for c in [*words, *"ABCDEFGHIJKLMNOPQRSTUVWXYZ"] if c not in taken),
            "",
        )
        if free:
            taken.add(free)
            titles[label] = with_mnemonic(label, free)
    return titles
