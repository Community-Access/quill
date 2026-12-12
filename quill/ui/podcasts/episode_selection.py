"""Select All and Invert Selection in an episode list (earshot.md E5).

The episode list has always taken a multiple selection, and the bulk actions
(Add to Queue, Download, Mark as Played, Mark as Unplayed...) read all of it --
but there was no way to select *everything* from the keyboard, so clearing a
400-episode backlog meant Shift+End from the top and hoping. Earshot's recipe
(1.2.5) is the one people reach for: select all, deselect the few to keep,
invert, and act on what is left.

**Keys that belong to the list.** Ctrl+A and Alt+Shift+I are answered only
while the episode list has focus. As menu accelerators they would fire from
Cast's search box too, where Ctrl+A has to mean "select this text". The
context menu shows them, so they are discoverable where the selection is.
Invert is Alt+Shift+I because Ctrl+Shift+I is already the Inbox in Cast.

The count is spoken because a screen reader announces only the focused row's
state; "All 412 episodes selected" is the one fact it cannot know (GATE-13).
"""

from __future__ import annotations

from typing import Any

import wx

from quill.ui.surface_lifetime import window_is_going

__all__ = ["invert_selection", "select_all", "selection_key"]


_BATCH = 512


def _list(host: Any) -> Any:
    return getattr(host, "_episodes", None)


def _count(episodes: Any) -> int:
    return int(episodes.GetItemCount()) if episodes is not None else 0


def _say(count: int, total: int, *, expected: int) -> str:
    if count != expected:
        return (
            f"The selection changed. {count} of {total} episodes selected. Check before continuing."
        )
    if count == total:
        return f"All {total} episode{'' if total == 1 else 's'} selected."
    if count == 0:
        return "No episodes selected."
    return f"{count} of {total} episodes selected."


def _updating(episodes: Any) -> wx.EventBlocker:
    # The native report list can emit a selection event per row, each of
    # which otherwise saves the cursor and schedules the notes pane again.
    return wx.EventBlocker(episodes, wx.EVT_LIST_ITEM_SELECTED.typeId)


def _set(episodes: Any, index: int, on: bool) -> None:
    # -1 applies to every row. Leave the focus bit alone.
    mask = wx.LIST_STATE_SELECTED
    episodes.SetItemState(index, mask if on else 0, mask)


def _refresh_selection(host: Any, episodes: Any) -> int:
    # Refresh the host once from the final selection, including the empty case.
    refresh = getattr(host, "_on_cast_content_selected", None)
    if callable(refresh):
        refresh(wx.ListEvent(wx.EVT_LIST_ITEM_SELECTED.typeId))
    elif callable(getattr(host, "_on_episode_selected", None)):
        host._on_episode_selected(None)
    return int(episodes.GetSelectedItemCount())


def _invert_large(host: Any, episodes: Any, selected: int, total: int) -> None:
    """Handle an arbitrary subset in bounded UI turns, never on a worker."""
    owner = episodes.GetTopLevelParent()
    focused = wx.Window.FindFocus() is episodes
    rows = getattr(host, "_list_rows", None)
    items = getattr(host, "_current_episodes", None)
    # Select or clear in bulk, then adjust only the smaller set of exceptions.
    base = selected <= total // 2
    exceptions: list[int] = []
    position = 0
    resumed = False
    writing = False

    def release(*, restore_focus: bool = True) -> None:
        nonlocal resumed
        if resumed:
            return
        resumed = True
        host._inverting_episodes = False
        if not window_is_going(owner):
            owner.Enable()
            if (
                restore_focus
                and focused
                and not window_is_going(episodes)
                and _list(host) is episodes
            ):
                episodes.SetFocus()

    def advance() -> None:
        nonlocal position, writing
        try:
            if (
                getattr(host, "_cast_closing", False)
                or getattr(host, "_cast_closed", False)
                or _list(host) is not episodes
                or getattr(host, "_list_rows", None) is not rows
                or getattr(host, "_current_episodes", None) is not items
                or window_is_going(owner)
                or window_is_going(episodes)
                or _count(episodes) != total
            ):
                release(restore_focus=False)
                return
            if position < total:
                end = min(position + _BATCH, total)
                exceptions.extend(i for i in range(position, end) if episodes.IsSelected(i) == base)
                position = end
                if position == total:
                    if len(exceptions) != min(selected, total - selected):
                        release()
                        host._announce("The selection changed. Try Invert Selection again.")
                        return
                    writing = True
                    with _updating(episodes):
                        _set(episodes, -1, base)
            else:
                with _updating(episodes):
                    for _ in range(min(_BATCH, len(exceptions))):
                        _set(episodes, exceptions.pop(), not base)
                if not exceptions:
                    writing = False
                    release()
                    count = _refresh_selection(host, episodes)
                    host._announce(_say(count, total, expected=total - selected))
                    return
            wx.CallAfter(advance)
        except Exception:  # noqa: BLE001 - never strand the window on a native list error
            try:
                # A partial bulk selection must never become the target of a
                # later Remove or Download command.
                if writing and not window_is_going(episodes):
                    _set(episodes, -1, False)
            finally:
                release()
            if not window_is_going(owner):
                host._announce("Could not invert the selection. Check the selected episodes.")

    # Keep commands such as Remove Download from acting on an intermediate
    # selection. Only this list's containing window is busy.
    if owner.Disable():
        host._inverting_episodes = True
        advance()


def select_all(host: Any) -> None:
    """Select every row in one native operation."""
    if getattr(host, "_inverting_episodes", False):
        return
    episodes = _list(host)
    total = _count(episodes)
    if not total:
        host._announce("There are no episodes here to select.")
        return
    with _updating(episodes):
        _set(episodes, -1, True)
    count = _refresh_selection(host, episodes)
    host._announce(_say(count, total, expected=total))


def invert_selection(host: Any) -> None:
    """Select what was not selected, and deselect what was."""
    if getattr(host, "_inverting_episodes", False):
        return
    episodes = _list(host)
    total = _count(episodes)
    if not total:
        host._announce("There are no episodes here to select.")
        return
    selected = episodes.GetSelectedItemCount()
    if _BATCH < selected < total:
        _invert_large(host, episodes, selected, total)
        return
    previous = []
    if selected != total:
        index = episodes.GetFirstSelected()
        while index != -1:
            previous.append(index)
            index = episodes.GetNextSelected(index)
    with _updating(episodes):
        _set(episodes, -1, selected != total)
        for index in previous:
            _set(episodes, index, False)
    count = _refresh_selection(host, episodes)
    host._announce(_say(count, total, expected=total - selected))


def selection_key(host: Any, event: Any) -> bool:
    """Ctrl+A and Alt+Shift+I on the focused episode list. True when handled."""
    episodes = _list(host)
    if episodes is None or wx.Window.FindFocus() is not episodes:
        return False
    code = event.GetKeyCode()
    ctrl, alt, shift = event.ControlDown(), event.AltDown(), event.ShiftDown()
    if code == ord("A") and ctrl and not alt and not shift:
        select_all(host)
        return True
    if code == ord("I") and alt and shift and not ctrl:
        invert_selection(host)
        return True
    return False
