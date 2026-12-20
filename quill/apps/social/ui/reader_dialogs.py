"""Social reader dialogs."""

from __future__ import annotations

import wx

from quill.apps.social.adapters.base import AdapterError
from quill.ui.accessible_group import GroupedRadioBox
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size
from quill.ui.spoken_name import set_spoken_name


class TextReportDialog(wx.Dialog):
    """A read-only, screen-reader-reviewable text report (analytics, summaries).

    Used for any command that produces a block of text the user reviews rather
    than acts on. The text control gets focus so a screen reader lands in the
    content, and the whole report is selectable and copyable.
    """

    def __init__(self, parent, title: str, text: str):
        super().__init__(parent, title=title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        sizer = wx.BoxSizer(wx.VERTICAL)
        ctrl = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2)
        ctrl.SetHelpText("Read the report using the arrow keys.")
        ctrl.SetName(title)
        set_spoken_name(ctrl, title)
        ctrl.SetValue(text)
        sizer.Add(ctrl, 1, wx.EXPAND | wx.ALL, 8)
        sizer.Add(self.CreateButtonSizer(wx.OK), 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        self.SetSizer(sizer)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, escape_id=wx.ID_OK)
        self.SetSize(dip_size(self, 620, 520))
        ctrl.SetFocus()
        ctrl.SetInsertionPoint(0)


class HelpDialog(wx.Dialog):
    """Context help listing every command and its current shortcut (PRD 10.4)."""

    def __init__(self, parent, keymap):
        super().__init__(
            parent, title="QUILL Social Help", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        sizer = wx.BoxSizer(wx.VERTICAL)
        text = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY)
        text.SetHelpText("Review the keyboard commands available in Social.")
        text.SetName("Help")
        set_spoken_name(text, "Help")
        lines = [
            "QUILL Social -- keyboard guide",
            "",
            "Up/Down: previous/next post.",
            "Left/Right: read the previous/next field of the focused post.",
            "Enter: open the focused post in Details.",
            "",
            "Shortcuts (remappable in Preferences):",
        ]
        from quill.apps.social.ui.ai import AI_ROWS

        names = {key: label.replace("&", "") for key, label, _ in AI_ROWS}
        for cmd, chord in sorted(keymap.as_dict().items()):
            lines.append(f"  {names.get(cmd, cmd.replace('_', ' '))}: {chord}")
        lines += [
            "",
            "The demo timeline is a local mock network so you can try every "
            "feature before adding a real account. Use File > Add Account to "
            "connect Mastodon or Bluesky.",
        ]
        text.SetValue("\n".join(lines))
        sizer.Add(text, 1, wx.EXPAND | wx.ALL, 8)
        sizer.Add(self.CreateButtonSizer(wx.OK), 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        self.SetSizer(sizer)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, escape_id=wx.ID_OK)
        self.SetSize(dip_size(self, 560, 520))


def _folder_choice_entries(folders) -> list[tuple[str, str]]:
    """(label, folder_id) options for a folder picker, showing full nesting path.

    The label is the folder's path from the root (``News / Tech / AI``) so a
    screen-reader user can tell nested folders apart. ``(top level)`` comes first.
    """
    by_id = {f.folder_id: f for f in folders}

    def path(folder) -> str:
        parts: list[str] = []
        cur = folder
        seen: set[str] = set()
        while cur is not None and cur.folder_id not in seen:
            seen.add(cur.folder_id)
            parts.append(cur.name or "Folder")
            cur = by_id.get(cur.parent_id)
        return " / ".join(reversed(parts))

    entries = [("(top level)", "")]
    for f in sorted(folders, key=lambda x: path(x).lower()):
        entries.append((path(f), f.folder_id))
    return entries


class NewFolderDialog(wx.Dialog):
    """Create a manual folder, optionally nested under another (any depth)."""

    def __init__(self, parent, folders):
        super().__init__(parent, title="New Folder")
        self.result_name = ""
        self.result_parent_id = ""
        self._entries = _folder_choice_entries(folders)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(wx.StaticText(self, label="Folder &name:"), 0, wx.LEFT | wx.TOP, 6)
        self.name = wx.TextCtrl(self)
        self.name.SetHelpText("Enter the name to show in the folder list.")
        self.name.SetName("Folder name")
        sizer.Add(self.name, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)
        sizer.Add(wx.StaticText(self, label="Nest &under:"), 0, wx.LEFT | wx.TOP, 6)
        self.parent_choice = wx.Choice(self, choices=[e[0] for e in self._entries])
        self.parent_choice.SetHelpText("Choose where this folder belongs.")
        self.parent_choice.SetName("Parent folder")
        self.parent_choice.SetSelection(0)
        sizer.Add(self.parent_choice, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)
        sizer.Add(self.CreateButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        self.SetSizerAndFit(sizer)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        self.name.SetFocus()
        self.Bind(wx.EVT_BUTTON, self._on_ok, id=wx.ID_OK)

    def _on_ok(self, event) -> None:
        self.result_name = self.name.GetValue().strip()
        idx = self.parent_choice.GetSelection()
        self.result_parent_id = self._entries[idx][1] if idx >= 0 else ""
        if not self.result_name:
            # Don't fail silently -- tell the user why OK didn't close (review #6).
            parent = self.GetParent()
            if parent is not None and hasattr(parent, "announcer"):
                parent.announcer.say("Enter a folder name.", "normal", interrupt=True)
            self.name.SetFocus()
            return  # keep the dialog open until a name is entered
        event.Skip()


class AddFeedDialog(wx.Dialog):
    """Subscribe by feed URL, or paste a site URL and let us discover its feeds.

    Discovery follows the accessible pattern (plan xxx.md 3.10.4): async-style
    search with a reviewable status line, results in a single-select list plus an
    explicit Subscribe (OK) button -- no checkboxes in the list.
    """

    def __init__(self, parent, folders):
        super().__init__(parent, title="Add Feed", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.result_url = ""
        self.result_title = ""
        self.result_site = ""
        self.result_folder_id = ""
        self._candidates: list[tuple[str, str, str, str]] = []
        self._entries = _folder_choice_entries(folders)

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(wx.StaticText(self, label="Feed or site &URL (https):"), 0, wx.LEFT | wx.TOP, 6)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self.url = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER)
        self.url.SetHelpText("Enter the HTTPS address of a site or feed, then choose Find feeds.")
        self.url.SetName("Feed or site URL")
        row.Add(self.url, 1, wx.RIGHT, 6)
        self.find_btn = wx.Button(self, label="&Find feeds")
        self.find_btn.SetHelpText("Look for feeds at the address you entered.")
        row.Add(self.find_btn, 0)
        sizer.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        sizer.Add(wx.StaticText(self, label="Feeds f&ound:"), 0, wx.LEFT | wx.TOP, 6)
        self.results = wx.ListBox(self, style=wx.LB_SINGLE)
        self.results.SetHelpText("Select the feed you want to follow.")
        self.results.SetName("Feeds found")
        sizer.Add(self.results, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        sizer.Add(wx.StaticText(self, label="Add to fo&lder:"), 0, wx.LEFT | wx.TOP, 6)
        self.folder = wx.Choice(self, choices=[e[0] for e in self._entries])
        self.folder.SetHelpText("Choose where to put the new feed.")
        self.folder.SetName("Folder")
        self.folder.SetSelection(0)
        sizer.Add(self.folder, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        self.status = wx.TextCtrl(
            self, style=wx.TE_MULTILINE | wx.TE_READONLY, size=dip_size(self, -1, 48)
        )
        self.status.SetHelpText("Check whether the search found a feed.")
        self.status.SetName("Status")
        set_spoken_name(self.status, "Status")
        sizer.Add(self.status, 0, wx.EXPAND | wx.ALL, 6)

        sizer.Add(self.CreateButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        self.SetSizer(sizer)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        self.SetSize(dip_size(self, 540, 480))
        self.url.SetFocus()

        self.find_btn.Bind(wx.EVT_BUTTON, self._on_find)
        self.url.Bind(wx.EVT_TEXT_ENTER, self._on_find)
        self.Bind(wx.EVT_BUTTON, self._on_ok, id=wx.ID_OK)

    def _set_status(self, text: str) -> None:
        # Speak status too -- a read-only field and the busy cursor are visual
        # only, so discovery must announce progress/results (a11y review #1).
        self.status.SetValue(text)
        parent = self.GetParent()
        if parent is not None and hasattr(parent, "announcer"):
            parent.announcer.say(text, "normal", interrupt=True)

    def _on_find(self, _e) -> None:
        from quill.apps.social.adapters import rss as rss_adapter
        from quill.apps.social.services.feed_discovery import common_feed_paths, discover_feed_links

        url = self.url.GetValue().strip()
        if not url:
            self._set_status("Enter a feed or site URL first.")
            return
        if not url.lower().startswith("http"):
            url = "https://" + url
        self.results.Clear()
        self._candidates = []
        self._set_status("Searching for feeds...")
        wx.BeginBusyCursor()
        wx.SafeYield(self)
        try:
            raw = rss_adapter.default_fetch(url)
        except AdapterError as exc:
            wx.EndBusyCursor()
            self._set_status(f"Could not reach the site: {exc}")
            return
        except Exception as exc:  # noqa: BLE001 - report any fetch failure
            wx.EndBusyCursor()
            self._set_status(f"Error: {exc}")
            return
        cands: list[tuple[str, str, str, str]] = []
        try:
            feed = rss_adapter.parse_feed(raw)
            cands.append(("rss", url, feed.title or url, feed.home_url))
        except AdapterError:
            html = raw.decode("utf-8", "replace")
            for c in discover_feed_links(html, url):
                cands.append((c.kind, c.url, c.title or c.url, url))
            if not cands:
                for c in common_feed_paths(url):
                    cands.append((c.kind, c.url, c.url, url))
        wx.EndBusyCursor()
        self._candidates = cands
        for kind, cand_url, title, _site in cands:
            self.results.Append(f"{title}  [{kind}]  {cand_url}")
        if cands:
            self.results.SetSelection(0)
            self.results.SetFocus()  # take the user to the results (a11y review #2)
            self._set_status(f"Found {len(cands)} feed(s). Choose one and select OK to subscribe.")
        else:
            self._set_status("No feeds found at that address.")

    def _on_ok(self, event) -> None:
        idx = self.results.GetSelection()
        if idx != wx.NOT_FOUND and 0 <= idx < len(self._candidates):
            _kind, cand_url, title, site = self._candidates[idx]
            self.result_url = cand_url
            self.result_title = title
            self.result_site = site or ""
        else:
            url = self.url.GetValue().strip()
            if url and not url.lower().startswith("http"):
                url = "https://" + url
            self.result_url = url
            self.result_title = url
        if not self.result_url:
            self._set_status("Find and choose a feed, or enter a feed URL directly.")
            return
        fidx = self.folder.GetSelection()
        self.result_folder_id = self._entries[fidx][1] if fidx >= 0 else ""
        event.Skip()


class FindDialog(wx.Dialog):
    """Find Text: a phrase plus a forward/backward direction radio (all networks).

    Enter or OK runs the search; F3 / Shift+F3 repeat it from the shell. The
    direction is a real radio group so the choice is spoken and keyboard-operable.
    """

    def __init__(self, parent, query: str, direction: str):
        super().__init__(parent, title="Find Text")
        self.result_query = ""
        self.result_direction = direction or "forward"
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(wx.StaticText(self, label="Find &what:"), 0, wx.ALL, 6)
        self.query = wx.TextCtrl(self, value=query or "", style=wx.TE_PROCESS_ENTER)
        self.query.SetHelpText("Type the words you want to find.")
        self.query.SetName("Find what")
        sizer.Add(self.query, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)
        self.direction = GroupedRadioBox(
            self,
            label="Direction",
            choices=["Forward", "Backward"],
            style=wx.RA_SPECIFY_ROWS,
        )
        self.direction.SetName("Search direction")
        self.direction.SetSelection(0 if (direction or "forward") == "forward" else 1)
        sizer.Add(self.direction, 0, wx.EXPAND | wx.ALL, 6)
        sizer.Add(self.CreateButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        self.SetSizerAndFit(sizer)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        self.query.SetFocus()
        self.query.Bind(wx.EVT_TEXT_ENTER, self._on_enter)
        self.Bind(wx.EVT_BUTTON, self._on_ok, id=wx.ID_OK)

    def _commit(self) -> None:
        self.result_query = self.query.GetValue().strip()
        self.result_direction = "forward" if self.direction.GetSelection() == 0 else "backward"

    def _on_ok(self, event) -> None:
        self._commit()
        event.Skip()

    def _on_enter(self, _event) -> None:
        self._commit()
        self.EndModal(wx.ID_OK)


# Common Mastodon instances offered in the Add Account picker. The field is an
# editable combo box, so this is a convenience list, not a restriction -- type
# any server. Grows over time.
