"""Explicit checkable episode selection; ordinary playback never uses marks."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip, dip_size
from quill.ui.spoken_name import set_spoken_name

Key = tuple[str, str]
TITLE = "Mark Episodes"


@dataclass(frozen=True)
class Row:
    key: Key
    title: str
    show: str


def available(wx: Any) -> bool:
    """Only expose the native control on the tested toolkit/platform."""
    return getattr(wx, "Platform", "") == "__WXMSW__" and tuple(getattr(wx, "VERSION", (0,)))[
        :3
    ] >= (4, 4, 0)


def snapshot(host: Any) -> list[tuple[int, Row]]:
    """Do not promote placeholder, guarded, duplicate, or nonlibrary rows."""
    if getattr(host, "_list_kind", "") != "episodes":
        return []
    if host._episodes.GetItemCount() != len(host._list_rows):
        return []
    result = []
    seen: set[Key] = set()
    for index, (kind, value) in enumerate(host._list_rows):
        if kind != "episode" or index >= len(host._current_episodes):
            continue
        show = host._show_for_selected_episode(index)
        episode = host._current_episodes[index]
        if show is None:
            continue
        key = (show.id, episode.guid)
        if not all(key) or value != "\x00".join(key) or key in seen:
            continue
        actual = host._library.find_show(key[0])
        if actual is not show or actual.find_episode(key[1]) is not episode:
            continue
        seen.add(key)
        result.append((index, Row(key, episode.title or "Untitled", show.title)))
    return result


class Marks:
    """Snapshot identity, not list-row number, is the selection authority."""

    def __init__(self, rows: list[Row], initial: set[Key]) -> None:
        self.rows = tuple(rows)
        self.checked = {row.key for row in rows} & initial

    def visible(self, query: str) -> list[Row]:
        query = query.strip().casefold()
        return [row for row in self.rows if query in f"{row.title} {row.show}".casefold()]

    def update(self, visible: list[Row], checked: set[Key]) -> None:
        keys = {row.key for row in visible}
        self.checked.difference_update(keys)
        self.checked.update(checked & keys)

    def review(self, visible: list[Row]) -> str:
        hidden = len(self.checked - {row.key for row in visible})
        lines = [f"{len(self.checked)} checked; {hidden} hidden by filter."]
        lines.extend(f"{row.title}, {row.show}" for row in self.rows if row.key in self.checked)
        return "\n".join(lines)


_ACTIONS = (
    ("Select checked episodes", ""),
    ("Add to Play Queue", "_on_bulk_queue"),
    ("Add to Playlist...", "_on_bulk_add_to_playlist"),
    ("Download", "_on_bulk_download"),
    ("Copy downloaded files", "podcast_copy_files"),
    ("Copy files to a drive or folder...", "podcast_copy_files_to_folder"),
    ("Mark as Played", "_on_bulk_mark_played"),
    ("Mark as Unplayed", "_on_bulk_mark_unplayed"),
)


def show_picker(
    parent: Any, shows: list[Any], checked_ids: set[str], *, name: str, help_text: str
) -> Any:
    """One native tab stop for choosing a fixed list of podcasts."""
    import wx

    listing = wx.ListCtrl(parent, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
    set_spoken_name(listing, name)
    listing.SetHelpText(help_text)
    if not listing.EnableCheckBoxes(True):
        listing.Destroy()
        return None
    listing.InsertColumn(0, "Podcast", width=dip(parent, 360))
    for index, show in enumerate(shows):
        listing.InsertItem(index, show.title or "Untitled")
        listing.CheckItem(index, show.id in checked_ids)
    return listing


def choose(host: Any, marks: Marks) -> tuple[set[Key], str] | None:
    wx = host._wx
    with wx.Dialog(
        host.frame, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
    ) as dialog:
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(dialog, label="&Filter episodes:"), 0, wx.ALL, 6)
        search = wx.TextCtrl(dialog, name="Filter episodes")
        search.SetHelpText("Filter by episode or podcast name. Hidden checks are retained.")
        root.Add(search, 0, wx.EXPAND | wx.ALL, 6)
        root.Add(wx.StaticText(dialog, label="&Episodes:"), 0, wx.ALL, 6)
        listing = wx.ListCtrl(dialog, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        listing.SetName("Episodes to mark")
        listing.SetHelpText("Arrow through episodes, Space checks or clears a row. Tab moves out.")
        if not listing.EnableCheckBoxes(True):
            host._announce("Native checkable lists are unavailable. Use ordinary selection.")
            return None
        listing.InsertColumn(0, "Episode", width=dip(dialog, 340))
        listing.InsertColumn(1, "Podcast", width=dip(dialog, 220))
        root.Add(listing, 1, wx.EXPAND | wx.ALL, 6)
        tools = wx.BoxSizer(wx.HORIZONTAL)
        all_button = wx.Button(dialog, label="Check &All Shown")
        all_button.SetHelpText("Checks all visible episodes, keeping any hidden checks.")
        clear = wx.Button(dialog, label="C&lear All")
        clear.SetHelpText("Clears every check, including hidden episodes.")
        invert = wx.Button(dialog, label="&Invert Shown")
        invert.SetHelpText("Reverses checks for visible episodes only.")
        for button in (all_button, clear, invert):
            tools.Add(button, 0, wx.RIGHT, 6)
        root.Add(tools, 0, wx.ALL, 6)
        root.Add(wx.StaticText(dialog, label="Checked episodes:"), 0, wx.ALL, 6)
        review = wx.TextCtrl(
            dialog, style=wx.TE_MULTILINE | wx.TE_READONLY, name="Checked episodes"
        )
        review.SetHelpText("Review every checked episode, including filtered-out rows.")
        root.Add(review, 1, wx.EXPAND | wx.ALL, 6)
        actions = [
            (label, method)
            for label, method in _ACTIONS
            if not method or callable(getattr(host, method, None))
        ]
        root.Add(wx.StaticText(dialog, label="Ac&tion:"), 0, wx.ALL, 6)
        action = wx.Choice(dialog, choices=[label for label, _ in actions], name="Action")
        action.SetSelection(0)
        action.SetHelpText("Choose what to do with the checked episodes.")
        root.Add(action, 0, wx.EXPAND | wx.ALL, 6)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        ok = wx.Button(dialog, wx.ID_OK, "Apply")
        ok.SetHelpText("Applies the chosen action to the checked episodes.")
        cancel = wx.Button(dialog, wx.ID_CANCEL, "Cancel")
        cancel.SetHelpText("Closes without changing the selection or library.")
        buttons.Add(ok, 0, wx.RIGHT, 6)
        buttons.Add(cancel)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 6)
        visible: list[Row] = []
        rebuilding = False

        def refresh() -> None:
            review.ChangeValue(marks.review(visible))
            ok.Enable(bool(marks.checked))

        def read_checks(_event: Any) -> None:
            if not rebuilding:
                marks.update(
                    visible, {r.key for i, r in enumerate(visible) if listing.IsItemChecked(i)}
                )
                refresh()

        def refill(_event: Any = None) -> None:
            nonlocal rebuilding, visible
            rebuilding = True
            try:
                visible = marks.visible(search.GetValue())
                listing.DeleteAllItems()
                for i, row in enumerate(visible):
                    listing.InsertItem(i, row.title)
                    listing.SetItem(i, 1, row.show)
                    listing.CheckItem(i, row.key in marks.checked)
            finally:
                rebuilding = False
            refresh()

        def check_all(_event: Any) -> None:
            marks.checked.update(row.key for row in visible)
            refill()
            host._announce(f"{len(marks.checked)} episodes checked.")

        def clear_all(_event: Any) -> None:
            marks.checked.clear()
            refill()
            host._announce(f"{len(marks.checked)} episodes checked.")

        def invert_shown(_event: Any) -> None:
            marks.checked.symmetric_difference_update(row.key for row in visible)
            refill()
            host._announce(f"{len(marks.checked)} episodes checked.")

        listing.Bind(wx.EVT_LIST_ITEM_CHECKED, read_checks)
        listing.Bind(wx.EVT_LIST_ITEM_UNCHECKED, read_checks)
        search.Bind(wx.EVT_TEXT, refill)
        all_button.Bind(wx.EVT_BUTTON, check_all)
        clear.Bind(wx.EVT_BUTTON, clear_all)
        invert.Bind(wx.EVT_BUTTON, invert_shown)
        dialog.SetSizer(root)
        dialog.SetSize(dip_size(dialog, 700, 610))
        apply_modal_ids(dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_CANCEL)
        refill()
        listing.SetFocus()
        if show_modal_dialog(dialog, TITLE, announce=host._announce) != wx.ID_OK:
            return None
        read_checks(None)
        return set(marks.checked), actions[action.GetSelection()][1]


def show(host: Any) -> None:
    if not available(host._wx):
        host._announce("Mark Episodes requires the verified Windows checkable list control.")
        return
    rows = snapshot(host)
    if not rows:
        host._announce("No ordinary library episodes are available to mark here.")
        return
    initial = {row.key for index, row in rows if host._episodes.IsSelected(index)}
    result = choose(host, Marks([row for _, row in rows], initial))
    if result is None:
        return
    checked, method = result
    if not checked:
        return
    # The modeless host may have refreshed while the dialog was open. Only
    # commit if every checked episode still resolves in the current list.
    current = snapshot(host)
    wanted = [(index, row.key) for index, row in current if row.key in checked]
    if {key for _, key in wanted} != checked:
        host._announce("The episode list changed. No action taken; mark episodes again.")
        return
    wx = host._wx
    listing = host._episodes
    mask = wx.LIST_STATE_SELECTED
    try:
        with wx.EventBlocker(listing, wx.EVT_LIST_ITEM_SELECTED.typeId):
            listing.SetItemState(-1, 0, mask)
            for index, _key in wanted:
                listing.SetItemState(index, mask, mask)
    except RuntimeError:
        try:
            listing.SetItemState(-1, 0, mask)
        except RuntimeError:
            pass
        host._announce("Could not select marked episodes. No action taken.")
        return
    listing.SetFocus()
    listing.Focus(wanted[0][0])
    listing.EnsureVisible(wanted[0][0])
    refresh = getattr(host, "_on_cast_content_selected", None)
    if callable(refresh):
        refresh(wx.ListEvent(wx.EVT_LIST_ITEM_SELECTED.typeId))
    actual = {(show.id, ep.guid) for _, show, ep in host._selected_rows()}
    if actual != checked:
        listing.SetItemState(-1, 0, mask)
        host._announce("Selection changed. No action taken.")
        return
    if method:
        getattr(host, method)()
    else:
        host._announce(f"{len(checked)} checked episodes selected.")
