"""Application audio in QUILL Capture: several apps at once (Capture PRD, Audio Sources).

A filter (**All apps**, **Playing now**, **Included**) and a list with a
**Recording** column, in the family's list pattern rather than check boxes:
Space includes or leaves out the focused app, as in Studio's Sound sources.
The rows stay where they are (see :mod:`quill.core.capture_app_list`).
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Sequence
from dataclasses import replace
from typing import Any

import wx

from quill.core.capture_app_list import (
    APP_FILTERS,
    LEVEL_PERCENT,
    AppRow,
    db_to_percent,
    included_sources,
    merge_rows,
    next_track,
    percent_to_db,
    row_cells,
    visible_rows,
)
from quill.core.demo_recording import SoundSource
from quill.ui.dpi import dip
from quill.ui.spin_value import spin_value
from quill.ui.spoken_name import set_spoken_name

__all__ = ["CaptureAppAudio", "CaptureWhatsRecorded", "level_control", "track_control"]


def track_control(panel: wx.Window, name: str, on_change: Callable[[int], None]) -> wx.SpinCtrl:
    """A track number, 1 to 16, for separate tracks (quill.core.demo_tracks)."""
    from quill.core.demo_tracks import TRACK_MAX

    spin = wx.SpinCtrl(panel, min=1, max=TRACK_MAX, initial=1)
    set_spoken_name(spin, name)

    def changed(_event: wx.Event) -> None:
        on_change(spin_value(spin))

    spin.Bind(wx.EVT_SPINCTRL, changed)
    spin.Bind(wx.EVT_TEXT, changed)
    return spin


def level_control(panel: wx.Window, name: str, on_change: Callable[[int], None]) -> wx.SpinCtrl:
    """A recording level in percent: arrows step 5, Page Up/Down 10, any value typed.

    It sets how loud the source is in the recording only, never what you hear.
    """
    low, high, step, page = LEVEL_PERCENT
    spin = wx.SpinCtrl(panel, min=low, max=high, initial=100)
    set_spoken_name(spin, name)  # also given by the label before it; never a bare role
    spin.SetIncrement(step)

    def changed(_event: wx.Event) -> None:
        on_change(spin_value(spin))

    def page_keys(event: wx.KeyEvent) -> None:
        code = event.GetKeyCode()
        if code in (wx.WXK_PAGEUP, wx.WXK_PAGEDOWN) and not event.HasAnyModifiers():
            value = spin_value(spin) + (page if code == wx.WXK_PAGEUP else -page)
            spin.SetValue(max(low, min(high, value)))
            changed(event)
            return
        event.Skip()

    spin.Bind(wx.EVT_SPINCTRL, changed)
    spin.Bind(wx.EVT_TEXT, changed)
    spin.Bind(wx.EVT_CHAR_HOOK, page_keys)
    return spin


_NOTHING = {
    0: "No app has made sound yet. Let it play, then Refresh sources.",
    1: "No app is playing now. Choose All apps to see the others.",
    2: "No app is included yet. Choose All apps, then press Space on one.",
}


class CaptureAppAudio:
    """The application audio filter and list."""

    _app_rows: list[AppRow]
    _app_view: list[int]

    def _build_app_audio(
        self, panel: wx.Window, label: Callable[..., Any], place: Callable[..., Any]
    ) -> None:
        self.system_audio = place(wx.CheckBox(panel, label="All system audio"))
        self.system_audio.SetHelpText(
            "Record playback across Windows, including possible screen-reader speech "
            "and notifications. Leave individual apps and screen-reader audio off first."
        )
        self.system_audio.Bind(wx.EVT_CHECKBOX, self._choose_system_audio)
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
        columns = (("App", 190), ("Recording", 95), ("Level", 55), ("Track", 65), ("Now", 65))
        for column, (title, width) in enumerate(columns):
            self.app_audio.InsertColumn(column, title, width=dip(panel, width))
        self.app_audio.SetMinSize(wx.Size(-1, dip(panel, 110)))
        self.app_audio.Bind(wx.EVT_KEY_DOWN, self._app_key)
        self.app_audio.Bind(wx.EVT_LIST_ITEM_SELECTED, lambda _e: self._show_app_level())
        self._showing_app_level = False
        self.app_level = label(
            "Selected app's level, percent",
            level_control(panel, "Selected app's level, percent", self._app_level_changed),
            "How loud the selected app is in the recording, from 0 to 200 percent; 100 "
            "is as it plays. Arrows change it by 5, Page Up and Page Down by 10, or type "
            "a number. It changes the recording only, never what you hear.",
        )
        self.app_track = label(
            "Selected app's track",
            track_control(panel, "Selected app's track", self._app_track_changed),
            "With separate tracks (Preferences, File format), the track this app is "
            "saved on, 1 to 16. Apps with the same number share a track.",
        )

    def _choose_system_audio(self, _event: wx.Event) -> None:
        if self.system_audio.GetValue():
            if self._included_apps() or self.reader_audio.GetSelection() > 0:
                self.system_audio.SetValue(False)
                self._announce("Leave out individual apps and screen-reader audio first.")
                return
            self.system_audio.SetValue(False)  # remain off if confirmation fails
            answer = self._show_message_box(
                "All system audio can record private notifications and everything "
                "your screen reader says, even outside the selected window. "
                "Include all system audio in recordings and rehearsals?",
                "Record all system audio?",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
            )
            self.system_audio.SetValue(answer == wx.YES)
        self._enable_controls()
        self._show_selection()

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
            for column, text in enumerate(self._cells(index)):
                if column == 0:
                    self.app_audio.InsertItem(position, text)
                else:
                    self.app_audio.SetItem(position, column, text)
        keep = self._app_view.index(focused) if focused in self._app_view else 0
        self.app_audio.Select(keep)
        self.app_audio.Focus(keep)
        self._show_app_level()
        self._show_selection()  # type: ignore[attr-defined]

    def _show_app_level(self) -> None:
        """The level box follows the selected app."""
        index = self._focused_app()
        self._showing_app_level = True
        try:
            self.app_level.SetValue(
                db_to_percent(self._app_rows[index].source.level_db) if index is not None else 100
            )
            track = self._app_rows[index].source.track if index is not None else 0
            self.app_track.SetValue(track or 1)
        finally:
            self._showing_app_level = False
        self._enable_app_track()

    def _enable_app_track(self) -> None:
        index = self._focused_app()
        self.app_track.Enable(
            self.app_filter.IsEnabled()
            and self._tracks_on()
            and index is not None
            and self._app_rows[index].included
        )

    def _app_level_changed(self, percent: int) -> None:
        index = self._focused_app()
        if index is None or self._showing_app_level:
            return
        row = self._app_rows[index]
        level = percent_to_db(percent)
        if level == row.source.level_db:
            return
        self._app_rows[index] = replace(row, source=replace(row.source, level_db=level))
        position = self._app_view.index(index)
        self.app_audio.SetItem(position, 2, self._cells(index)[2])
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

    def _cells(self, index: int) -> tuple[str, str, str, str, str]:
        row = self._app_rows[index]
        return row_cells(
            row,
            muted=row.source.source_id in getattr(self, "_muted_apps", set()),
            tracks=self._tracks_on(),
        )

    def _tracks_on(self) -> bool:
        return getattr(self, "_capture_tracks", "mix") != "mix"

    def _tracks_changed(self) -> None:
        """Sound tracks changed in Preferences: the Track column and boxes follow."""
        for position, index in enumerate(self._app_view):
            self.app_audio.SetItem(position, 3, self._cells(index)[3])
        self._enable_controls()  # type: ignore[attr-defined]
        self._show_selection()  # type: ignore[attr-defined]

    def _app_track_changed(self, number: int) -> None:
        index = self._focused_app()
        if index is None or self._showing_app_level:
            return
        row = self._app_rows[index]
        if number == row.source.track:
            return
        self._app_rows[index] = replace(row, source=replace(row.source, track=number))
        self.app_audio.SetItem(self._app_view.index(index), 3, self._cells(index)[3])
        self._show_selection()  # type: ignore[attr-defined]

    def _toggle_app(self) -> None:
        index = self._focused_app()
        if index is None:
            return
        if getattr(self, "_session", None) is not None:
            self._toggle_app_mute(index)  # during a take Space mutes, it cannot add
            return
        row = self._app_rows[index]
        source = row.source
        if not row.included and not source.track:
            # Included: the next free track, so separate tracks just work.
            mic = self.mic_track.GetValue() if hasattr(self, "mic_track") else 1
            source = replace(source, track=next_track(self._app_rows, mic))
        self._app_rows[index] = AppRow(source, row.playing, not row.included)
        position = self._app_view.index(index)
        self.app_audio.SetItem(position, 3, self._cells(index)[3])
        self._show_app_level()
        # The focused row's Recording cell changes in place; the row stays put.
        self.app_audio.SetItem(position, 1, self._cells(index)[1])
        self._show_selection()  # type: ignore[attr-defined]

    def _toggle_app_mute(self, index: int) -> None:
        """Mute or unmute one app in the recording; silence keeps its place."""
        row = self._app_rows[index]
        muted: set[str] = getattr(self, "_muted_apps", set())
        if not row.included:
            self._announce("Only apps in this recording can be muted.")  # type: ignore[attr-defined]
            return
        mute = row.source.source_id not in muted
        if not self._session.mute_source(row.source.source_id, mute):  # type: ignore[attr-defined]
            self._announce(f"{row.source.label} could not be muted.")  # type: ignore[attr-defined]
            return
        (muted.add if mute else muted.discard)(row.source.source_id)
        self._muted_apps = muted
        # The focused row's Recording cell changes in place (Recorded or Muted).
        self.app_audio.SetItem(self._app_view.index(index), 1, self._cells(index)[1])

    def _mute_apps_label(self) -> str:
        return str(self._menu_label("Mute ever&y app", "capture.mute_apps"))  # type: ignore[attr-defined]

    def _mute_all_apps(self) -> None:
        """Mute every app (the PRD's Mute All App Audio): every app, never the microphone."""
        session = getattr(self, "_session", None)
        if session is None:
            self._announce("Mute every app works while recording.")  # type: ignore[attr-defined]
            return
        mute = not getattr(self, "_apps_muted", False)
        if not session.mute_apps(mute):
            self._announce("No app is in this recording.")  # type: ignore[attr-defined]
            return
        self._apps_muted = mute
        if self.system_audio.GetValue():
            self._announce("System audio muted." if mute else "System audio is recording again.")
            return
        self._muted_apps = (
            {row.source.source_id for row in self._app_rows if row.included} if mute else set()
        )
        for position, index in enumerate(self._app_view):
            self.app_audio.SetItem(position, 1, self._cells(index)[1])
        self._announce(  # type: ignore[attr-defined]
            "Every app muted. The microphone is still recording."
            if mute
            else "Every app is recording again."
        )

    def _included_apps(self) -> tuple[SoundSource, ...]:
        return included_sources(self._app_rows)

    def _enable_app_audio(self, enabled: bool) -> None:
        live = getattr(self, "_session", None) is not None and not getattr(self, "_busy", False)
        if getattr(self, "_session", None) is None and (
            getattr(self, "_muted_apps", None) or getattr(self, "_apps_muted", False)
        ):
            # A take ended: mutes belonged to it.
            self._muted_apps, self._apps_muted = set(), False
            for position, index in enumerate(self._app_view):
                self.app_audio.SetItem(position, 1, self._cells(index)[1])
        self.system_audio.Enable(enabled)
        system = self.system_audio.GetValue()
        enabled = enabled and not system
        self.reader_audio.Enable(enabled)
        self.app_filter.Enable(enabled)
        self.app_audio.Enable(enabled or (live and not system))  # during a take, Space mutes an app
        self.app_level.Enable(enabled and self._focused_app() is not None)
        self._enable_app_track()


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
        self._announce(
            describe(
                states,
                recording=session is not None,
                reader_included=reader,
                system_audio=request.system_audio,
            )
        )  # type: ignore[attr-defined]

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
        if request.system_audio:
            states.append(SourceState("All system audio", "included"))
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
