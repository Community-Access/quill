"""Checkboxes on the Inbox's episode list: review first, then queue the checked ones.

Space checks or unchecks; nothing plays, moves or leaves until the listener chooses
Add Checked to Play Queue (``inbox_checked_queue``). The boxes are the list control's
own (``wx.ListCtrl.EnableCheckBoxes``), so a screen reader reads the state from the
control and Cast adds no speech of its own.

One list shows every place, so the boxes are switched on for the Inbox and off for
everything else (:func:`sync`). Checks are kept by podcast and episode identity, not
row number, so a refresh, a sort, a filter or a visit elsewhere keeps them. They last
until they are acted on, unchecked, or Cast closes; nothing is saved.

The list is virtual, and wx does not tell Windows that a virtual list answers for its
own check state. Without the callback mask set here, sighted users see the boxes and
a screen reader hears nothing.
"""

from __future__ import annotations

from typing import Any

__all__ = [
    "attach",
    "checked_pairs",
    "has_checks",
    "row_checked",
    "showing",
    "sync",
    "toggle",
    "uncheck_all",
]

Key = tuple[str, str]

_LVM_SETCALLBACKMASK = 0x100B
_LVIS_STATEIMAGEMASK = 0xF000
_EVENT_OBJECT_STATECHANGE = 0x800A
_OBJID_CLIENT = -4


def _checks(host: Any) -> set[Key]:
    checks = getattr(host, "_inbox_checks", None)
    if checks is None:
        checks = host._inbox_checks = set()
    return checks


def _user32() -> Any:
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32")
    user32.SendMessageW.argtypes = [
        wintypes.HWND,
        wintypes.UINT,
        wintypes.WPARAM,
        wintypes.LPARAM,
    ]
    user32.SendMessageW.restype = ctypes.c_ssize_t
    user32.NotifyWinEvent.argtypes = [
        wintypes.DWORD,
        wintypes.HWND,
        wintypes.LONG,
        wintypes.LONG,
    ]
    user32.NotifyWinEvent.restype = None
    return user32


def showing(host: Any) -> bool:
    """True while the list is the Inbox's own episodes, so Space checks."""
    return (
        getattr(host, "_current_place", "") == "inbox"
        and getattr(host, "_list_kind", "") == "episodes"
        and getattr(host, "_current_show", None) is None
    )


def sync(host: Any) -> None:
    """Boxes on for the Inbox, off for every other place. Cheap when unchanged."""
    from quill.ui.podcasts.mark_episodes import available

    listing = getattr(host, "_episodes", None)
    if listing is None or not available(getattr(host, "_wx", None)):
        return
    wanted = showing(host)
    try:
        if bool(listing.HasCheckBoxes()) == wanted:
            return
        listing.EnableCheckBoxes(wanted)
        _user32().SendMessageW(
            int(listing.GetHandle()),
            _LVM_SETCALLBACKMASK,
            _LVIS_STATEIMAGEMASK if wanted else 0,
            0,
        )
    except (AttributeError, OSError, RuntimeError, TypeError):
        return  # a stand-in list, or one mid-teardown


def _key_at(host: Any, row: int) -> Key | None:
    rows = getattr(host, "_list_rows", [])
    if not 0 <= row < len(rows) or rows[row][0] != "episode":
        return None
    show_id, _, guid = str(rows[row][1]).partition("\x00")
    return (show_id, guid) if show_id and guid else None


def row_checked(host: Any, row: int) -> bool:
    """What the native list asks while drawing, or when a screen reader reads a row."""
    return showing(host) and _key_at(host, row) in _checks(host)


def is_plain_row(host: Any, row: int) -> bool:
    """An Inbox folder row has no box of its own, so it is not read as one."""
    return showing(host) and _key_at(host, row) is None


def _set_rows(host: Any, rows: list[int], on: bool) -> None:
    checks = _checks(host)
    changed: list[int] = []
    for row in rows:
        key = _key_at(host, row)
        if key is None or (key in checks) == on:
            continue
        (checks.add if on else checks.discard)(key)
        changed.append(row)
    _tell_native(host, changed)


def _tell_native(host: Any, rows: list[int]) -> None:
    """Redraw the rows and raise the event a native checkbox raises."""
    listing = host._episodes
    for row in rows:
        listing.RefreshItem(row)
    try:
        user32, handle = _user32(), int(listing.GetHandle())
        for row in rows:
            user32.NotifyWinEvent(_EVENT_OBJECT_STATECHANGE, handle, _OBJID_CLIENT, row + 1)
    except (AttributeError, OSError, RuntimeError, TypeError):
        return


def toggle(host: Any) -> None:
    """Space: the focused row, or every selected row, all to the same state."""
    from quill.ui.podcasts.mark_episodes import available

    if not available(getattr(host, "_wx", None)):
        host._announce("Checkboxes are not available here. Use Add to Queue on the menu.")
        return
    listing = host._episodes
    rows = []
    row = listing.GetFirstSelected()
    while row != -1:
        rows.append(row)
        row = listing.GetNextSelected(row)
    focused = listing.GetFocusedItem()
    if not rows and focused >= 0:
        rows = [focused]
    rows = [row for row in rows if _key_at(host, row) is not None]
    if not rows:
        host._announce("Only episodes can be checked.")
        return
    lead = focused if focused in rows else rows[0]
    # The focused row goes last, so its state is the last one a screen reader hears.
    rows = [row for row in rows if row != lead] + [lead]
    _set_rows(host, rows, not row_checked(host, lead))


def attach(host: Any, listing: Any) -> None:
    """A mouse click on a box arrives from wx as its own event."""
    import wx

    def clicked(event: Any, on: bool) -> None:
        if showing(host):
            _set_rows(host, [event.GetIndex()], on)
        event.Skip()

    if hasattr(wx, "EVT_LIST_ITEM_CHECKED"):
        listing.Bind(wx.EVT_LIST_ITEM_CHECKED, lambda e: clicked(e, True))
        listing.Bind(wx.EVT_LIST_ITEM_UNCHECKED, lambda e: clicked(e, False))


def checked_pairs(host: Any) -> list[tuple[Any, Any]]:
    """The checked episodes still in the Inbox, in Inbox order."""
    checks = _checks(host)
    if not checks or not getattr(host._podcast_library, "shows", None):
        return []  # nothing checked, or the library is still loading: forget nothing
    from quill.core.podcasts import arrangements
    from quill.core.podcasts.inbox import iter_inbox_pairs
    from quill.core.podcasts.virtual_views import virtual_view_pairs

    library = host._podcast_library
    ordered = arrangements.pairs_for_place(
        library, "inbox", virtual_view_pairs(library, "inbox"), limit=None
    )
    found = {
        (show.id, episode.guid): (show, episode)
        for show, episode in (*ordered, *iter_inbox_pairs(library))
        if (show.id, episode.guid) in checks
    }
    # One that has left the Inbox (played, hidden, removed) is no longer checked.
    checks.intersection_update(found)
    return list(found.values())


def has_checks(host: Any) -> bool:
    return bool(checked_pairs(host))


def drop(host: Any, keys: set[Key]) -> None:
    """Forget these checks: they have been acted on."""
    _checks(host).difference_update(keys)


def uncheck_all(host: Any) -> None:
    count = len(checked_pairs(host))
    if not count:
        host._announce("No episodes are checked.")
        return
    rows = [row for row in range(len(host._list_rows)) if row_checked(host, row)]
    _checks(host).clear()
    if showing(host):
        _tell_native(host, rows)
    host._announce(f"Unchecked {count} episode{'' if count == 1 else 's'}.")
