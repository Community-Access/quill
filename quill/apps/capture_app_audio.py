"""Application audio in QUILL Capture: several apps at once (Capture PRD, Audio Sources).

A Filter apps box, then a list with a **Recording** column, in the family's
list pattern rather than check boxes: Space records or leaves out the focused
app, as in Studio's Sound sources, and the row itself says so ("Recorded,
position 2 of 3"). The rows stay where they are (see
:mod:`quill.core.capture_app_list`); the row's menu and Alt+arrows order the
recorded ones (:mod:`quill.apps.capture_app_menu`).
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
    recorded_position,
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
    0: "No app has made sound yet. Play something, then refresh sources.",
    1: "No app is playing now. Choose All apps to see the others.",
    2: "No app is included yet. Choose All apps, then press Space on one.",
}


class CaptureAppAudio:
    """The application audio filter and list."""

    _app_rows: list[AppRow]
    _app_view: list[int]
    _capture_muted: set[str]

    def _build_app_audio(self) -> None:
        """Filter apps and the Sources list on What to Record; the selected
        source's level and track on Mix and Rehearse (Options has the rest)."""
        record = self._page("What to Record")  # type: ignore[attr-defined]
        self._app_rows, self._app_view = [], []
        self._capture_muted = set()
        self._capture_pan = None
        self._build_app_filter(record)  # type: ignore[attr-defined]
        self.app_audio = self._label(  # type: ignore[attr-defined]
            "Sources",
            wx.ListCtrl(record, style=wx.LC_REPORT | wx.LC_SINGLE_SEL),
            "Every app that has made sound and every running screen reader. Press "
            "Space to record the selected one, or to leave it out; the row says "
            "Recorded and its place in the order. Alt+Up and Alt+Down move it, Ctrl+I "
            "says the whole order, and the Applications key opens its menu: level, "
            "track, start muted and stereo position.",
        )
        columns = (("Source", 190), ("Recording", 150), ("Level", 55), ("Track", 65), ("Now", 65))
        for column, (title, width) in enumerate(columns):
            self.app_audio.InsertColumn(column, title, width=dip(record, width))
        self.app_audio.SetMinSize(wx.Size(-1, dip(record, 110)))
        self.app_audio.Bind(wx.EVT_KEY_DOWN, self._app_key)
        self.app_audio.Bind(wx.EVT_LIST_ITEM_SELECTED, lambda _e: self._show_app_level())
        self.app_audio.Bind(wx.EVT_CONTEXT_MENU, self._app_context_menu)  # type: ignore[attr-defined]
        mix = self._page("Mix and Rehearse")  # type: ignore[attr-defined]
        self._showing_app_level = False
        self.app_level = self._label(  # type: ignore[attr-defined]
            "Selected source's level, percent",
            level_control(mix, "Selected source's level, percent", self._app_level_changed),
            "How loud the source selected in Sources is in the recording, from 0 to "
            "200 percent; 100 is as it plays. Arrows change it by 5, Page Up and Page "
            "Down by 10, or type a number. It changes the recording only, never what "
            "you hear.",
        )
        self.app_track = self._label(  # type: ignore[attr-defined]
            "Selected source's track",
            track_control(mix, "Selected source's track", self._app_track_changed),
            "With separate tracks (Preferences, File format), the track this source is "
            "saved on, 1 to 16. Sources with the same number share a track.",
        )

    def _build_app_options(self) -> None:
        options = self._page("Options")  # type: ignore[attr-defined]
        self.system_audio = self._place(wx.CheckBox(options, label="All system audio"))  # type: ignore[attr-defined]
        self.system_audio.SetHelpText(
            "Record playback across Windows, including possible screen-reader speech "
            "and notifications. Leave individual sources out first."
        )
        self.system_audio.Bind(wx.EVT_CHECKBOX, self._choose_system_audio)
        self.app_filter = self._label(  # type: ignore[attr-defined]
            "Show sources",
            wx.Choice(options, choices=list(APP_FILTERS)),
            "All apps lists every source; Playing now, those making sound at the last "
            "refresh; Included, those that will be recorded. Typing recorded in Filter "
            "apps on What to Record does the same.",
        )
        self.app_filter.SetSelection(0)
        self.app_filter.Bind(wx.EVT_CHOICE, lambda _e: self._fill_app_audio())

    def _can_choose_app(self) -> bool:
        return (
            not self._devices_closed
            and not self._busy
            and self._session is None
            and self.app_filter.IsEnabled()
            and not self.system_audio.GetValue()
        )

    def _conflicting_app(self, source: SoundSource) -> bool:
        return any(
            app.process_name.casefold() == source.process_name.casefold()
            and (app.process_path or source.process_path)
            and app.source_id != source.source_id
            for app in self._included_apps()
        )

    def _set_start_muted(self, index: int, muted: bool) -> None:
        """Start this app muted (the row's menu): silent until Space unmutes it."""
        if not self._can_choose_app() or not self._app_rows[index].included:
            return
        ids = self._capture_muted
        (ids.add if muted else ids.discard)(self._app_rows[index].source.source_id)
        self._refresh_app_cells()
        self._say_recording_cell(index)
        self._show_selection()  # type: ignore[attr-defined]

    def _choose_system_audio(self, _event: wx.Event) -> None:
        if self.system_audio.GetValue():
            if self._included_apps() or self._included_reader() is not None:
                self.system_audio.SetValue(False)
                self._announce("Leave out the recorded apps and screen readers first.")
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
        self._capture_muted.intersection_update(s.source_id for s in self._included_apps())
        # Stay on the same app, wherever the refresh left it.
        self._fill_app_audio(next((i for i, r in enumerate(self._app_rows) if r.key == key), None))

    def _fill_app_audio(self, focused: int | None = -1) -> None:
        """Rebuild the view: the only time rows come or go."""
        if focused == -1:
            focused = self._focused_app()
        self._app_view = visible_rows(
            self._app_rows, self.app_filter.GetSelection(), self.app_find.GetValue()
        )
        self.app_audio.DeleteAllItems()
        if not self._app_view:
            self.app_audio.InsertItem(
                0,
                "No app matches the filter. Press Escape in Filter apps to clear it."
                if self.app_find.GetValue().strip()
                else _NOTHING[max(0, self.app_filter.GetSelection())],
            )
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
        if self._app_order_key(event):  # type: ignore[attr-defined]
            return
        if event.GetKeyCode() == wx.WXK_DELETE and not event.HasAnyModifiers():
            index = self._focused_app()
            if index is not None and self._can_choose_app():
                row = self._app_rows[index]
                if row.source.process_path and not row.included:
                    del self._app_rows[index]
                    self._capture_muted.discard(row.source.source_id)
                    self._fill_app_audio(index)
                    self._announce("App file removed from this setup.")
                else:
                    self._announce("Only excluded app file choices can be removed.")
            return
        event.Skip()

    def _cells(self, index: int) -> tuple[str, str, str, str, str]:
        row = self._app_rows[index]
        recording = getattr(self, "_session", None) is not None
        source_id = row.source.source_id
        return row_cells(
            row,
            muted=recording and source_id in getattr(self, "_muted_apps", set()),
            tracks=self._tracks_on(),
            position=recorded_position(self._app_rows, index),
            muted_at_start=not recording and source_id in self._capture_muted,
        )

    def _refresh_app_cells(self) -> None:
        """Rewrite every shown row in place: positions shift when one app changes,
        and the focused row and its selection stay exactly where they were."""
        for position, index in enumerate(self._app_view):
            for column, text in enumerate(self._cells(index)[1:], start=1):
                self.app_audio.SetItem(position, column, text)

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
        if self.system_audio.GetValue() or self._busy:
            return
        if not row.included and self._conflicting_app(source):
            self._announce("Leave out the other selection for this app first.")
            return
        reader = self._included_reader()
        if not row.included and source.kind == "screen_reader" and reader is not None:
            self._announce(
                f"One screen reader is recorded at a time. Leave out {reader.label} first."
            )
            return
        if row.included:
            self._capture_muted.discard(source.source_id)
        if not row.included and not source.track:
            # Included: the next free track, so separate tracks just work.
            mic = self.mic_track.GetValue() if hasattr(self, "mic_track") else 1
            source = replace(source, track=next_track(self._app_rows, mic))
        self._app_rows[index] = AppRow(source, row.playing, not row.included)
        self._show_app_level()
        # Every row's cells change in place (positions shift); the rows stay put.
        self._refresh_app_cells()
        self._say_recording_cell(index)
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
        self._refresh_app_cells()
        self._say_recording_cell(index)

    def _say_recording_cell(self, index: int) -> None:
        """Say the focused row's new Recording cell ("Recorded, 2 of 3", "Not
        recorded", "Muted"). A reader does not speak a changed sub-item of the
        focused row, and this is a state change on the focused control, which
        GATE-13 says to announce; the name is left out, because focus did not move."""
        self._announce(self._cells(index)[1])  # type: ignore[attr-defined]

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
        self._refresh_app_cells()
        self._announce(  # type: ignore[attr-defined]
            "Every app muted. The microphone is still recording."
            if mute
            else "Every app is recording again."
        )

    def _included_apps(self) -> tuple[SoundSource, ...]:
        """The recorded apps, in order; a recorded screen reader is not one."""
        return tuple(s for s in included_sources(self._app_rows) if s.kind != "screen_reader")

    def _included_reader(self) -> SoundSource | None:
        """The screen reader in the Sources list that will be recorded, if any."""
        return next(
            (s for s in included_sources(self._app_rows) if s.kind == "screen_reader"), None
        )

    def _enable_app_audio(self, enabled: bool) -> None:
        live = getattr(self, "_session", None) is not None and not getattr(self, "_busy", False)
        if getattr(self, "_session", None) is None and (
            getattr(self, "_muted_apps", None)
            or getattr(self, "_apps_muted", False)
            or self._capture_muted
        ):
            # A take ended: mutes belonged to it.
            self._muted_apps, self._apps_muted = set(), False
            self._refresh_app_cells()
        self.system_audio.Enable(enabled)
        system = self.system_audio.GetValue()
        enabled = enabled and not system
        self.app_filter.Enable(enabled)
        self.app_find.Enable(enabled or (live and not system))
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
                "muted"
                if app.source_id in getattr(request, "muted_source_ids", ())
                else "included"
                if app.process_path
                else "playing"
                if app.process_id in playing
                else "quiet"
                if running(app.process_id)
                else "not running"
            )
            states.append(SourceState(app.label, state))
        return states
