"""Apply the latest Manage Favorites filter after typing pauses or focus moves."""

from __future__ import annotations

from typing import Any

from quill.ui.surface_lifetime import stop_timer_on_destroy, window_is_going


class FavoritesFilter:
    """One timer per window. Only a listener's edit should speak a result count."""

    def __init__(self, dialog: Any) -> None:
        self._dialog = dialog
        self._pending = False
        wx = dialog._wx
        self._timer = wx.Timer(dialog._win)
        dialog._win.Bind(wx.EVT_TIMER, self._settled, self._timer)
        stop_timer_on_destroy(dialog._win, self._timer)
        dialog._search_ctrl.Bind(wx.EVT_TEXT, self._edited)
        dialog._search_ctrl.Bind(wx.EVT_KILL_FOCUS, self._leaving)

    def _edited(self, _event: Any) -> None:
        self._pending = True
        if not self._timer.StartOnce(250):
            self._apply()

    def _settled(self, _event: Any) -> None:
        # A queued timer event can arrive after the next edit restarted it.
        if not window_is_going(self._dialog._win) and not self._timer.IsRunning():
            self._apply()

    def _leaving(self, event: Any) -> None:
        # Tab must land on the current query's rows even after fast typing.
        event.Skip()
        if not window_is_going(self._dialog._win):
            self._apply()

    def cancel(self) -> None:
        if self._pending:
            self._pending = False
            self._timer.Stop()

    def _apply(self) -> None:
        if self._pending:
            status = self._dialog._refresh_tree()
            self._dialog._announce(status)


def result_count(count: int, query: str) -> str:
    if not count:
        return f"No matches for {query}"
    noun = "match" if count == 1 else "matches"
    return f"{count} {noun} for {query}"


def totals(count: int, folders: int) -> str:
    stations = "favorite" if count == 1 else "favorites"
    places = "folder" if folders == 1 else "folders"
    return f"{count} {stations}, {folders} {places}"
