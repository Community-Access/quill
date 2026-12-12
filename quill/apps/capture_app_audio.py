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
    waiting_app,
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
    0: "No app has made sound yet. Choose an app file or refresh after playback.",
    1: "No app is playing now. Choose All apps to see the others.",
    2: "No app is included yet. Choose All apps, then press Space on one.",
}


class CaptureAppAudio:
    """The application audio filter and list."""

    _app_rows: list[AppRow]
    _app_view: list[int]
    _capture_muted: set[str]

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
            "leave it out. Use Choose app file to include an app before it starts "
            "or to follow it across restarts. Delete removes an excluded file choice.",
        )
        columns = (("App", 190), ("Recording", 95), ("Level", 55), ("Track", 65), ("Now", 65))
        for column, (title, width) in enumerate(columns):
            self.app_audio.InsertColumn(column, title, width=dip(panel, width))
        self.app_audio.SetMinSize(wx.Size(-1, dip(panel, 110)))
        self.app_audio.Bind(wx.EVT_KEY_DOWN, self._app_key)
        self.app_audio.Bind(wx.EVT_LIST_ITEM_SELECTED, lambda _e: self._show_app_level())
        self.choose_app = place(wx.Button(panel, label="Choose app file…"))
        self.choose_app.SetHelpText(
            "Choose an application before it runs or makes sound. Capture waits if it quits."
        )
        self.choose_app.Bind(wx.EVT_BUTTON, self._choose_app_file)
        self.app_start_muted = place(wx.CheckBox(panel, label="Start selected app muted"))
        self.app_start_muted.SetHelpText(
            "Keep this included app silent in the recording until you unmute it with Space."
        )
        self.app_start_muted.Bind(wx.EVT_CHECKBOX, self._start_muted_changed)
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

    def _choose_app_file(self, _event: wx.Event) -> None:
        if not self._can_choose_app():
            return
        self._app_choice = choice = object()
        title = "Choose app file"
        dialog = wx.FileDialog(
            self.frame,
            title,
            wildcard="Applications (*.exe)|*.exe",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        )
        try:
            if self._show_modal_dialog(dialog, title) != wx.ID_OK:
                return
            path = dialog.GetPath()
        finally:
            dialog.Destroy()

        def current() -> bool:
            return choice is self._app_choice and self._can_choose_app()

        def verify(**_kwargs: Any) -> SoundSource:
            return waiting_app(path)

        def ready(_task: Any, source: SoundSource) -> None:
            if not current():
                return
            if (
                self._show_message_box(
                    f"Include audio from {source.process_path} and its child processes? "
                    "Capture waits for this file and follows it across restarts. "
                    "If several independent copies are running, close the extra copies first.",
                    "Include app audio?",
                    wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                )
                == wx.YES
                and current()
            ):
                self._include_file(source)

        def failed(_task: Any, _error: Any) -> None:
            if current():
                self._announce("Choose a local app file that Capture can verify.")

        self._task_manager.submit("Verify app file", verify, on_success=ready, on_failure=failed)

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

    def _include_file(self, source: SoundSource) -> None:
        if self._conflicting_app(source):
            self._announce("Leave out the other selection for this app first.")
            return
        for index, row in enumerate(self._app_rows):
            if row.source.source_id == source.source_id:
                self._app_rows[index] = replace(row, included=True)
                break
        else:
            # A fresh explicit choice supersedes an excluded old revision.
            # Do not leave a stale file that prevents saving a new preset.
            self._app_rows = [
                item
                for item in self._app_rows
                if item.included or item.source.process_path != source.process_path
            ]
            index = len(self._app_rows)
            track = next_track(self._app_rows, self.mic_track.GetValue())
            self._app_rows.append(AppRow(replace(source, track=track), included=True))
        self.app_filter.SetSelection(0)
        self._fill_app_audio(index)
        self.app_audio.SetFocus()
        self._announce(f"{source.label} included. Capture will wait if the app closes.")

    def _start_muted_changed(self, _event: wx.Event) -> None:
        index = self._focused_app()
        if index is None or not self._can_choose_app() or not self._app_rows[index].included:
            return
        muted = self._capture_muted
        (muted.add if self.app_start_muted.GetValue() else muted.discard)(
            self._app_rows[index].source.source_id
        )
        self.app_audio.SetItem(self._app_view.index(index), 1, self._cells(index)[1])
        self._show_selection()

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
        self._capture_muted.intersection_update(s.source_id for s in self._included_apps())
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
        included = index is not None and self._app_rows[index].included
        self.app_start_muted.Enable(self.app_filter.IsEnabled() and included)
        self.app_start_muted.SetValue(
            index is not None and self._app_rows[index].source.source_id in self._capture_muted
        )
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
        return row_cells(
            row,
            muted=row.source.source_id
            in (
                getattr(self, "_muted_apps", set())
                if getattr(self, "_session", None) is not None
                else self._capture_muted
            ),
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
        if self.system_audio.GetValue() or self._busy:
            return
        if not row.included and self._conflicting_app(source):
            self._announce("Leave out the other selection for this app first.")
            return
        if row.included:
            self._capture_muted.discard(source.source_id)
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
            getattr(self, "_muted_apps", None)
            or getattr(self, "_apps_muted", False)
            or self._capture_muted
        ):
            # A take ended: mutes belonged to it.
            self._muted_apps, self._apps_muted = set(), False
            for position, index in enumerate(self._app_view):
                self.app_audio.SetItem(position, 1, self._cells(index)[1])
        self.system_audio.Enable(enabled)
        system = self.system_audio.GetValue()
        enabled = enabled and not system
        self.reader_audio.Enable(enabled)
        if not enabled:
            self._app_choice = None
        self.app_filter.Enable(enabled)
        self.choose_app.Enable(enabled)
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
