"""Application audio in QUILL Capture: several apps at once (Capture PRD, Audio Sources).

A filter (**All apps**, **Playing now**, **Included**) and a list with a
**Recording** column, in the family's list pattern rather than check boxes:
Space includes or leaves out the focused app, as in Studio's Sound sources.
The rows stay where they are (see :mod:`quill.core.capture_app_list`).
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Sequence
from typing import Any

import wx

from quill.core.capture_app_list import (
    APP_FILTERS,
    AppRow,
    included_sources,
    merge_rows,
    row_cells,
    visible_rows,
)
from quill.core.demo_recording import SoundSource
from quill.ui.dpi import dip

__all__ = ["CaptureAppAudio", "CaptureWhatsRecorded"]

_NOTHING = {
    0: "No app has made sound yet. Let it play, then Refresh sources.",
    1: "No app is playing now. Choose All apps to see the others.",
    2: "No app is included yet. Choose All apps, then press Space on one.",
}


class CaptureAppAudio:
    """The application audio filter and list."""

    _app_rows: list[AppRow]
    _app_view: list[int]

    def _build_app_audio(self, panel: wx.Window, label: Callable[..., Any]) -> None:
        self._app_rows, self._app_view = [], []
        self.app_filter = label(
            "Show apps",
            wx.Choice(panel, choices=list(APP_FILTERS)),
            "All apps lists every app that has made sound; Playing now, those making "
            "sound at the last refresh; Included, those that will be recorded.",
        )
        self.app_filter.SetSelection(0)
        self.app_filter.Bind(wx.EVT_CHOICE, lambda _e: self._fill_app_audio())
        self.app_audio = label(
            "Application audio",
            wx.ListCtrl(panel, style=wx.LC_REPORT | wx.LC_SINGLE_SEL),
            "Press Space to include the selected app's sound in the recording, or to "
            "leave it out. Several apps can be included. If an app is not listed, let "
            "it play a sound and refresh.",
        )
        for column, (title, width) in enumerate((("App", 230), ("Recording", 110), ("Now", 80))):
            self.app_audio.InsertColumn(column, title, width=dip(panel, width))
        self.app_audio.SetMinSize(wx.Size(-1, dip(panel, 110)))
        self.app_audio.Bind(wx.EVT_KEY_DOWN, self._app_key)

    def _app_rows_refreshed(self, sources: Sequence[SoundSource], playing: Collection[int]) -> None:
        focused = self._focused_app()
        key = self._app_rows[focused].key if focused is not None else None
        self._app_rows = merge_rows(self._app_rows, sources, playing)
        # Stay on the same app, wherever the refresh left it.
        self._fill_app_audio(next((i for i, r in enumerate(self._app_rows) if r.key == key), None))

    def _fill_app_audio(self, focused: int | None = -1) -> None:
        """Rebuild the view: the only time rows come or go."""
        if focused == -1:
            focused = self._focused_app()
        self._app_view = visible_rows(self._app_rows, self.app_filter.GetSelection())
        self.app_audio.DeleteAllItems()
        if not self._app_view:
            self.app_audio.InsertItem(0, _NOTHING[max(0, self.app_filter.GetSelection())])
        for position, index in enumerate(self._app_view):
            for column, text in enumerate(row_cells(self._app_rows[index])):
                if column == 0:
                    self.app_audio.InsertItem(position, text)
                else:
                    self.app_audio.SetItem(position, column, text)
        keep = self._app_view.index(focused) if focused in self._app_view else 0
        self.app_audio.Select(keep)
        self.app_audio.Focus(keep)
        self._show_selection()  # type: ignore[attr-defined]

    def _focused_app(self) -> int | None:
        """The index into the rows of the app the list is on, if any."""
        position = self.app_audio.GetFirstSelected()
        return self._app_view[position] if 0 <= position < len(self._app_view) else None

    def _app_key(self, event: wx.KeyEvent) -> None:
        if event.GetKeyCode() == wx.WXK_SPACE and not event.HasAnyModifiers():
            self._toggle_app()
            return
        event.Skip()

    def _toggle_app(self) -> None:
        index = self._focused_app()
        if index is None:
            return
        row = self._app_rows[index]
        self._app_rows[index] = AppRow(row.source, row.playing, not row.included)
        position = self._app_view.index(index)
        # The focused row's Recording cell changes in place; the row stays put.
        self.app_audio.SetItem(position, 1, row_cells(self._app_rows[index])[1])
        self._show_selection()  # type: ignore[attr-defined]

    def _included_apps(self) -> tuple[SoundSource, ...]:
        return included_sources(self._app_rows)

    def _enable_app_audio(self, enabled: bool) -> None:
        self.app_filter.Enable(enabled)
        self.app_audio.Enable(enabled)


class CaptureWhatsRecorded:
    """What's Being Recorded? (Alt+Shift+A): the microphone and every included source."""

    def _whats_recorded_label(self) -> str:
        return str(
            self._menu_label("What's &Being Recorded?", "capture.whats_recorded")  # type: ignore[attr-defined]
        )

    def _whats_recorded(self) -> None:
        from quill.core.capture_whats_recorded import describe

        session = getattr(self, "_session", None)
        request = session.request if session is not None else self._request()  # type: ignore[attr-defined]
        reader = request.reader_audio is not None and request.mode != "video"
        if session is not None:
            states = session.source_states()
        else:
            states = self._planned_states(request)
        self._announce(describe(states, recording=session is not None, reader_included=reader))  # type: ignore[attr-defined]

    @staticmethod
    def _planned_states(request: Any) -> list[Any]:
        """Before a take: the microphone, then each included app as it is now."""
        from quill.core.capture_whats_recorded import SourceState

        if request.mode == "video":
            return []
        states = []
        if request.microphone:
            states.append(SourceState(request.microphone_device or "Microphone", "included"))
        try:
            import psutil

            from quill.platform.windows.quick_capture import playing_process_ids

            playing = playing_process_ids()
            running = psutil.pid_exists
        except Exception:  # noqa: BLE001 - without the session list, say what is chosen
            playing, running = frozenset(), lambda _pid: True
        for app in request.application_audio:
            state = (
                "playing"
                if app.process_id in playing
                else "quiet"
                if running(app.process_id)
                else "not running"
            )
            states.append(SourceState(app.label, state))
        return states
