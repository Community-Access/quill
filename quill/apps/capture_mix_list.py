"""Sources being recorded, on QUILL Capture's Mix and Rehearse tab.

The owner, testing under JAWS on 2026-12-14: "we need to show the list of
items being recorded in the list and allow one to adjust each and the track
that they fall on. Also, the microphone volume needs to be able to be adjusted
as well and I do not see a way to do that", then "microphone should also be
able to be positioned" and effects for each source.

* **The list** has one row per source that will be recorded: the microphone
  when Include microphone is on, then each recorded app and screen reader in
  the recorded order. A row reads its whole state
  (:func:`quill.core.capture_mix_rows.row_text`), so arrowing says everything
  and changes nothing.
* **Below it**, Level, Stereo position, Track and Effects… adjust the selected
  row's source; their captions name it ("Level for JAWS, percent") and each
  change rewrites the row in place. Enter on a row goes to its Level; the
  Applications key offers Level, Stereo Position, Track, Effects… and Remove
  from Recording.
* **Microphone level** also sits on What to Record under the microphone
  device, where people look for it. It is the same value as the microphone
  row's Level.

Every value lands where the recorder reads it: an app's level and track on its
row's source, every position in ``_capture_pan``, the microphone's level and
track in ``mic_level`` and ``mic_track``, and effects in
:mod:`quill.core.capture_source_effects` (the microphone's live half is its
saved Microphone sound). ``_request`` carries them all, so recording,
rehearsal and Recording details read the same thing.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import wx

from quill.apps.capture_app_audio import level_control
from quill.core.capture_app_list import AppRow, db_to_percent, percent_to_db
from quill.core.capture_mix_rows import (
    MIXED,
    WHILE_RECORDING,
    MixEntry,
    empty_words,
    row_text,
    track_items,
)
from quill.core.capture_source_effects import (
    SourceEffects,
    dump_effects,
    effects_key,
    load_effects,
)
from quill.core.demo_pan import PanSettings
from quill.core.storage import read_json, write_json_atomic
from quill.ui.pan_keys import PanPositionKeys
from quill.ui.spin_value import spin_value
from quill.ui.spoken_name import set_spoken_name

__all__ = ["CaptureMixList", "TrackNumber"]

_MIC = "microphone"


class TrackNumber:
    """The microphone's track number; the Track choice on Mix and Rehearse sets it."""

    def __init__(self, value: int = 1) -> None:
        self._value = value
        self._enabled = True

    def GetValue(self) -> int:  # noqa: N802 - the spin control's API, which callers use
        return self._value

    def SetValue(self, value: int) -> None:  # noqa: N802
        self._value = int(value)

    def Enable(self, enable: bool = True) -> None:  # noqa: N802
        self._enabled = bool(enable)

    def IsEnabled(self) -> bool:  # noqa: N802
        return self._enabled


class CaptureMixList:
    """Mixed into CaptureFrame: the Sources being recorded list and its controls."""

    _app_rows: list[AppRow]
    _source_effects: dict[str, SourceEffects]

    # -- building -----------------------------------------------------------------

    def _build_mic_level(self) -> None:
        """Microphone level on What to Record, under the microphone device."""
        self.mic_track = TrackNumber(1)
        self.mic_level = self._label(  # type: ignore[attr-defined]
            "Microphone &level, percent",
            lambda page: level_control(page, "Microphone level, percent", self._mic_level_changed),
            "How loud your microphone is in the recording, from 0 to 200 percent; 100 is "
            "as it comes in. Arrows change it by 5, Page Up and Page Down by 10, or type a "
            "number. It is the microphone row's Level on Mix and Rehearse, too, and it "
            "changes the recording, never what you hear.",
        )

    def _build_mix_list(self) -> None:
        """The list and its four controls, at the top of Mix and Rehearse."""
        self._effects_path = self._preset.with_name("capture-source-effects.json")  # type: ignore[attr-defined]
        self._source_effects = load_effects(read_json(self._effects_path, {}))
        self._mix_ids: list[str] = []
        self._mix_loading = False
        label = self._label  # type: ignore[attr-defined]
        self.mix_sources = wx.ListBox(self._caption("&Sources being recorded"), style=wx.LB_SINGLE)  # type: ignore[attr-defined]
        self.mix_sources.SetHelpText(
            "Everything that will be recorded: your microphone, then each recorded app "
            "and screen reader, with its level, stereo position, track and effects. "
            "Arrowing changes nothing. Enter goes to the selected source's Level; the "
            "Applications key opens its menu: Level, Stereo Position, Track, Effects and "
            "Remove from Recording."
        )
        self._labelled(self.mix_sources)  # type: ignore[attr-defined]
        self.mix_level = label(
            "&Level, percent",
            lambda page: level_control(page, "Level, percent", self._mix_level_changed),
            "How loud the selected source is in the recording, from 0 to 200 percent; 100 "
            "is as it plays. Arrows change it by 5, Page Up and Page Down by 10, or type a "
            "number. It changes the recording only, never what you hear.",
        )
        page = self._page(self._here)  # type: ignore[attr-defined]
        caption = wx.StaticText(page, label="Stereo &position, -100 left to 100 right")
        self.mix_pan = wx.SpinCtrl(page, min=-100, max=100, initial=0)
        self.mix_pan.SetHelpText(
            "Where the selected source sits between your ears in the recording: -100 is "
            "full left, 0 the center and 100 full right. Up and Down move it by 1, Page Up "
            "and Page Down by 10, Home is full left and End full right; once the keys rest "
            "the position is said in words."
        )
        self._captioned(caption, self.mix_pan)  # type: ignore[attr-defined]
        self._mix_pan_keys = PanPositionKeys(self.mix_pan, self._announce)  # type: ignore[attr-defined]
        # Page Up, Page Down, Home and End set the box without an event: apply
        # the new position at once, not when the spoken position settles.
        self.mix_pan.Unbind(wx.EVT_CHAR_HOOK)
        self.mix_pan.Bind(wx.EVT_CHAR_HOOK, self._mix_pan_key)
        self.mix_track = wx.Choice(self._caption("&Track"))  # type: ignore[attr-defined]
        self.mix_track.SetHelpText(
            "Which track the selected source is saved on. With one mixed track, everything "
            "is in the mix; choosing a numbered track also saves a file for each track, "
            "beside the recording, with the mixed track kept. Sources on the same number "
            "share a file."
        )
        self._labelled(self.mix_track)  # type: ignore[attr-defined]
        self.mix_effects_btn = self._button(  # type: ignore[attr-defined]
            "&Effects…",
            self._edit_mix_effects,
            "Compression, gate, bass cut and limiter, heard while rehearsing, and "
            "equalization, de-esser, noise reduction, hum removal and loudness, applied "
            "when the recording is saved; for the selected source only.",
        )
        self.mix_sources.Bind(wx.EVT_LISTBOX, lambda _e: self._load_mix_controls())
        self.mix_sources.Bind(wx.EVT_CHAR_HOOK, self._mix_key)
        self.mix_sources.Bind(wx.EVT_CONTEXT_MENU, self._mix_menu)
        self.mix_pan.Bind(wx.EVT_SPINCTRL, lambda _e: self._mix_pan_changed())
        self.mix_pan.Bind(wx.EVT_TEXT, lambda _e: self._mix_pan_changed())
        # A closed choice box fires on every arrow; a track is applied when the
        # choice is settled (list closed, Enter, or leaving the box), so arrowing
        # through the tracks changes nothing on the way.
        self._mix_track_pending = False
        self.mix_track.Bind(wx.EVT_CHOICE, self._mix_track_event)
        self.mix_track.Bind(wx.EVT_COMBOBOX_CLOSEUP, lambda _e: self._mix_track_settled())
        self.mix_track.Bind(wx.EVT_KILL_FOCUS, self._mix_track_left)
        self.mix_track.Bind(wx.EVT_CHAR_HOOK, self._mix_track_key)

    # -- what the list holds --------------------------------------------------------

    def _mix_entries(self) -> list[MixEntry]:
        if self.mode.GetSelection() == 1 or self.system_audio.GetValue():  # type: ignore[attr-defined]
            return []
        entries = []
        if self.mic.GetValue():  # type: ignore[attr-defined]
            entries.append(
                MixEntry(
                    _MIC,
                    "Microphone",
                    _MIC,
                    int(spin_value(self.mic_level)),
                    self._source_pan(_MIC, self.mic_track.GetValue()),
                    self.mic_track.GetValue(),
                    self._effects_for(_MIC, "Microphone"),
                )
            )
        for row in self._app_rows:
            if row.included:
                source = row.source
                entries.append(
                    MixEntry(
                        source.source_id,
                        source.label,
                        source.kind,
                        db_to_percent(source.level_db),
                        self._source_pan(source.source_id, source.track),
                        source.track,
                        self._effects_for(source.source_id, source.label, source),
                    )
                )
        return entries

    def _source_pan(self, source_id: str, track: int) -> int:
        pan: PanSettings | None = getattr(self, "_capture_pan", None)
        if pan is None:
            return 0
        if pan.by_track:
            return pan.tracks.get(track, 0)
        return pan.sources.get(source_id, 0)

    def _key_of(self, source_id: str, label: str, source: Any = None) -> str:
        if source_id == _MIC:
            return _MIC
        return effects_key(source.kind, label, source.process_name) if source else source_id

    def _effects_for(self, source_id: str, label: str, source: Any = None) -> SourceEffects:
        book = getattr(self, "_source_effects", {})
        saved = book.get(self._key_of(source_id, label, source), SourceEffects())
        if source_id == _MIC:
            processing = getattr(self, "_mic_processing", None)
            return SourceEffects.from_processing(processing, saved)
        return saved

    def _with_effects(self, source: Any) -> Any:
        """*source* carrying its effects, for the recorder (used by _request)."""
        if source is None:
            return None
        effects = self._effects_for(source.source_id, source.label, source)
        return replace(source, processing=effects.dynamics(), filters=effects.saved_filters())

    def _mic_filters(self) -> tuple[str, ...]:
        return self._effects_for(_MIC, "Microphone").saved_filters()

    # -- showing ----------------------------------------------------------------------

    def _refresh_mix_list(self, keep: str | None = None) -> None:
        """Rewrite the rows in place; rebuild only when the sources changed."""
        if not hasattr(self, "mix_sources"):
            return
        entries = self._mix_entries()
        tracks = getattr(self, "_capture_tracks", "mix")
        ids = [entry.source_id for entry in entries]
        texts = [row_text(entry, tracks) for entry in entries] or [self._mix_empty_text()]
        chosen = keep or self._mix_selected_id()
        if ids == self._mix_ids and self.mix_sources.GetCount() == len(texts):
            for index, text in enumerate(texts):
                if self.mix_sources.GetString(index) != text:
                    self.mix_sources.SetString(index, text)
            if chosen in ids and self.mix_sources.GetSelection() != ids.index(chosen):
                self.mix_sources.SetSelection(ids.index(chosen))
        else:
            self._mix_ids = ids
            self.mix_sources.Set(texts)
            self.mix_sources.SetSelection(ids.index(chosen) if chosen in ids else 0)
        self._load_mix_controls(entries)

    def _mix_empty_text(self) -> str:
        return empty_words(
            video_only=self.mode.GetSelection() == 1,  # type: ignore[attr-defined]
            system_audio=self.system_audio.GetValue(),  # type: ignore[attr-defined]
        )

    def _mix_selected_id(self) -> str | None:
        index = self.mix_sources.GetSelection() if hasattr(self, "mix_sources") else -1
        return self._mix_ids[index] if 0 <= index < len(self._mix_ids) else None

    def _mix_selected(self, entries: list[MixEntry] | None = None) -> MixEntry | None:
        chosen = self._mix_selected_id()
        return next((e for e in entries or self._mix_entries() if e.source_id == chosen), None)

    def _load_mix_controls(self, entries: list[MixEntry] | None = None) -> None:
        """The controls follow the selected row: values, captions and names."""
        entries = entries if entries is not None else self._mix_entries()
        entry = self._mix_selected(entries)
        name = entry.label if entry else "the selected source"
        shown_name = name.replace("&", "&&")  # an & in a program's name is not an access key
        self._mix_loading = True
        renamed = False
        try:
            for control, before, after in (
                (self.mix_level, "&Level for ", ", percent"),
                (self.mix_pan, "Stereo &position for ", ", -100 left to 100 right"),
                (self.mix_track, "&Track for ", ""),
            ):
                shown = self._captions[control]  # type: ignore[attr-defined]
                caption = before + shown_name + after
                if shown.GetLabel() != caption:
                    # The caption is what names the spin box's edit for the reader.
                    shown.SetLabel(caption)
                    set_spoken_name(control, caption)  # && reads as one &
                    renamed = True
            button = f"&Effects for {shown_name}…"
            if self.mix_effects_btn.GetLabel() != button:
                self.mix_effects_btn.SetLabel(button)
                renamed = True
            # Only a different value is written: rewriting a box being typed in
            # would move its caret. A level is kept in decibels, so a percent is
            # compared as the decibels it makes: 185 stays 185, never 184.
            level = entry.level_percent if entry else 100
            if percent_to_db(int(spin_value(self.mix_level))) != percent_to_db(level):
                self.mix_level.SetValue(level)
            pan = entry.pan if entry else 0
            if int(spin_value(self.mix_pan)) != pan:
                self.mix_pan.SetValue(pan)
            tracks = getattr(self, "_capture_tracks", "mix")
            items = track_items(entry, entries, tracks) if entry else []
            self._mix_track_values = [value for value, _words in items]
            words = [text for _value, text in items]
            current_words = list(self.mix_track.GetItems())
            if len(current_words) == len(words):
                # Same rows: rewrite the wording in place, never rebuild a focused box.
                for index, text in enumerate(words):
                    if current_words[index] != text:
                        self.mix_track.SetString(index, text)
            else:
                self.mix_track.Set(words)
            if entry and not self._mix_track_pending:
                current = MIXED if tracks == "mix" else entry.track
                if current in self._mix_track_values:
                    position = self._mix_track_values.index(current)
                    if self.mix_track.GetSelection() != position:
                        self.mix_track.SetSelection(position)
        finally:
            self._mix_loading = False
        self._enable_mix_controls()
        if renamed:
            self.mix_level.GetParent().Layout()

    def _enable_mix_controls(self) -> None:
        if not hasattr(self, "mix_sources"):
            return
        idle = getattr(self, "_session", None) is None and not getattr(self, "_busy", False)
        has = self._mix_selected_id() is not None
        self.mix_sources.Enable(bool(self._mix_ids) or idle)
        for control in (self.mix_level, self.mix_pan, self.mix_track, self.mix_effects_btn):
            control.Enable(idle and has)

    # -- changing -----------------------------------------------------------------------

    def _mic_level_changed(self, _percent: int = 0) -> None:
        self._show_selection()  # type: ignore[attr-defined]

    def _mix_level_changed(self, percent: int) -> None:
        source_id = self._mix_selected_id()
        if source_id is None or self._mix_loading:
            return
        self._set_source_level(source_id, percent)

    def _set_source_level(self, source_id: str, percent: int) -> None:
        if source_id == _MIC:
            if int(spin_value(self.mic_level)) != percent:
                self.mic_level.SetValue(percent)
        else:
            self._update_row(source_id, level_db=percent_to_db(percent))
        self._changed(source_id)

    def _mix_pan_changed(self) -> None:
        source_id = self._mix_selected_id()
        if source_id is None or self._mix_loading:
            return
        self._set_source_pan(source_id, int(spin_value(self.mix_pan)))

    def _set_source_pan(self, source_id: str, value: int) -> None:
        pan: PanSettings = getattr(self, "_capture_pan", None) or PanSettings()
        if not pan.by_track and pan.sources.get(source_id, 0) == value:
            return
        if pan.by_track:
            # Positions were set per track; from now on each source has its own,
            # starting where its track put it.
            sources = {e.source_id: e.pan for e in self._mix_entries()}
            self._announce("Stereo position is now set for each source.")  # type: ignore[attr-defined]
        else:
            sources = dict(pan.sources)
        sources[source_id] = value
        self._capture_pan = PanSettings(False, sources, dict(pan.tracks))
        self._changed(source_id)

    def _mix_track_event(self, _event: wx.CommandEvent) -> None:
        if self._mix_loading:
            return
        if wx.Window.FindFocus() is self.mix_track:
            self._mix_track_pending = True  # arrowing: wait until it settles
        else:
            self._mix_track_chosen()  # the mouse: chosen and closed at once

    def _mix_track_settled(self) -> None:
        if self._mix_track_pending:
            self._mix_track_chosen()

    def _mix_track_left(self, event: wx.FocusEvent) -> None:
        event.Skip()
        self._mix_track_settled()

    def _mix_track_key(self, event: wx.KeyEvent) -> None:
        enter = event.GetKeyCode() in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER)
        if enter and self._mix_track_pending:
            self._mix_track_chosen()
            return
        event.Skip()

    def _mix_track_chosen(self) -> None:
        self._mix_track_pending = False
        source_id = self._mix_selected_id()
        index = self.mix_track.GetSelection()
        if source_id is None or self._mix_loading or not 0 <= index < len(self._mix_track_values):
            return
        self._set_source_track(source_id, self._mix_track_values[index])

    def _save_tracks(self, tracks: str, words: str) -> None:
        """One mixed track, or both: the same setting as Preferences, Sound tracks."""
        self._capture_tracks = tracks
        try:
            write_json_atomic(
                self._capture_recording_file,  # type: ignore[attr-defined]
                self._capture_recording_settings(),  # type: ignore[attr-defined]
            )
        except OSError:
            pass  # this take still follows it; Preferences can save it later
        self._announce(words)  # type: ignore[attr-defined]
        self._tracks_changed()  # type: ignore[attr-defined]

    def _set_source_track(self, source_id: str, number: int) -> None:
        tracks = getattr(self, "_capture_tracks", "mix")
        if number == MIXED:
            if tracks != "mix":
                self._save_tracks("mix", "Track files are off: every source is in one mixed track.")
            return
        if tracks == "mix":
            self._save_tracks(
                "both",
                "Track files are on: the recording keeps its mixed track and also saves "
                "one file per track.",
            )
        if source_id == _MIC:
            self.mic_track.SetValue(number)
        else:
            self._update_row(source_id, track=number)
        self._changed(source_id)

    def _update_row(self, source_id: str, **changes: Any) -> None:
        for index, row in enumerate(self._app_rows):
            if row.source.source_id == source_id:
                self._app_rows[index] = replace(row, source=replace(row.source, **changes))
                self._refresh_app_cells()  # type: ignore[attr-defined]
                return

    def _changed(self, source_id: str) -> None:
        """Every change goes through _show_selection, which rewrites the rows."""
        self._show_selection()  # type: ignore[attr-defined]

    # -- effects -------------------------------------------------------------------------

    def _edit_mix_effects(self, source_id: str | None = None) -> None:
        from quill.apps.capture_effects import EffectsDialog, effects_title

        entry = self._mix_selected()
        if source_id is not None and (entry is None or entry.source_id != source_id):
            entry = next((e for e in self._mix_entries() if e.source_id == source_id), None)
        if entry is None:
            self._announce("Choose a source to record first.")  # type: ignore[attr-defined]
            return
        back = wx.Window.FindFocus()  # where focus returns: the row, a list, the button
        dialog = EffectsDialog(self.frame, entry.label, entry.effects)  # type: ignore[attr-defined]
        try:
            title = effects_title(entry.label)
            if self._show_modal_dialog(dialog, title) != wx.ID_OK:  # type: ignore[attr-defined]
                return
            chosen = dialog.value()
        finally:
            dialog.Destroy()
            if back is not None and back.IsShown() and back.IsEnabled():
                self._reveal(back)  # type: ignore[attr-defined]
        if chosen == entry.effects:
            return
        self._set_source_effects(entry.source_id, chosen)
        summary = chosen.describe() or "No effects"
        # After focus has landed, so the reader's own words come first.
        wx.CallAfter(self._announce, f"{entry.label}: {summary}.")  # type: ignore[attr-defined]

    def _set_source_effects(self, source_id: str, effects: SourceEffects) -> None:
        row = next((r for r in self._app_rows if r.source.source_id == source_id), None)
        source = row.source if row else None
        label = source.label if source else "Microphone"
        self._source_effects[self._key_of(source_id, label, source)] = effects
        if source_id == _MIC:
            self._apply_mic_effects(effects)
        try:
            write_json_atomic(self._effects_path, dump_effects(self._source_effects))
        except OSError:
            self._set_message("Could not save the effects. They apply until Capture closes.")  # type: ignore[attr-defined]
        self._changed(source_id)

    def _apply_mic_effects(self, effects: SourceEffects) -> None:
        """The microphone's live half is its Microphone sound: change, apply, save."""
        processing = effects.dynamics(self._mic_processing)  # type: ignore[has-type]
        if processing is None:
            processing = replace(
                self._mic_processing,  # type: ignore[has-type]
                compressor=False,
                gate=False,
                high_pass=False,
                limiter=False,
            )
        self._mic_processing = processing
        self._apply_mic_sound_live(processing)  # type: ignore[attr-defined]
        try:
            write_json_atomic(self._mic_sound_path, processing.to_dict())  # type: ignore[attr-defined]
        except OSError:
            pass

    # -- keys and the row menu -----------------------------------------------------------

    def _mix_pan_key(self, event: wx.KeyEvent) -> None:
        self._mix_pan_keys.on_key(event)
        self._mix_pan_changed()

    def _mix_key(self, event: wx.KeyEvent) -> None:
        code = event.GetKeyCode()
        if not event.HasAnyModifiers():
            if code in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
                self._go_to_mix(self.mix_level)
                return
            chosen = self._mix_selected_id()
            if code == wx.WXK_DELETE and chosen is not None:
                self._remove_from_recording(chosen)
                return
        event.Skip()

    def _go_to_mix(self, control: wx.Window) -> None:
        if self._mix_selected_id() is None:
            self._announce(self._mix_empty_text())  # type: ignore[attr-defined]
            return
        if not control.IsEnabled():
            self._announce(WHILE_RECORDING)  # type: ignore[attr-defined]
            return
        self._reveal(control)  # type: ignore[attr-defined]

    def _mix_menu(self, event: wx.ContextMenuEvent) -> None:
        source_id = self._mix_selected_id()
        if source_id is None:
            self._announce(self._mix_empty_text())  # type: ignore[attr-defined]
            return
        menu = wx.Menu()
        idle = self.mix_level.IsEnabled()
        for title, action in (
            ("&Level\tEnter", lambda: self._go_to_mix(self.mix_level)),
            ("Stereo &Position", lambda: self._go_to_mix(self.mix_pan)),
            ("&Track", lambda: self._go_to_mix(self.mix_track)),
            ("&Effects…", lambda: self._edit_mix_effects(source_id)),
            ("", None),
            ("&Remove from Recording\tDelete", lambda: self._remove_from_recording(source_id)),
        ):
            if action is None:
                menu.AppendSeparator()
                continue
            item = menu.Append(wx.ID_ANY, title)
            item.Enable(idle)
            menu.Bind(wx.EVT_MENU, lambda _e, act=action: act(), item)
        position = event.GetPosition()
        if position == wx.DefaultPosition:  # Applications key or Shift+F10: at the list
            position = wx.Point(0, 0)
        else:
            position = self.mix_sources.ScreenToClient(position)
        try:
            self.mix_sources.PopupMenu(menu, position)
        finally:
            menu.Destroy()

    def _remove_from_recording(self, source_id: str) -> None:
        """Leave a source out: the microphone's box, or an app's row on What to Record."""
        if not self.mix_level.IsEnabled():
            self._announce(WHILE_RECORDING)  # type: ignore[attr-defined]
            return
        here = self._mix_ids.index(source_id) if source_id in self._mix_ids else 0
        if source_id == _MIC:
            self.mic.SetValue(False)  # type: ignore[attr-defined]
            self._mic_toggled()  # type: ignore[attr-defined]
            label = "Microphone"
        else:
            index = next(
                (i for i, r in enumerate(self._app_rows) if r.source.source_id == source_id), None
            )
            if index is None or not self._can_choose_app():  # type: ignore[attr-defined]
                return
            row = self._app_rows[index]
            label = row.source.label
            self._capture_muted.discard(source_id)  # type: ignore[attr-defined]
            self._app_rows[index] = AppRow(row.source, row.playing, False)
            self._refresh_app_cells()  # type: ignore[attr-defined]
            self._show_selection()  # type: ignore[attr-defined]
        # The row that took its place, or the one before when it was last.
        rest = [i for i in self._mix_ids if i != source_id]
        self._refresh_mix_list(rest[min(here, len(rest) - 1)] if rest else None)
        self._announce(f"{label} removed from the recording.")  # type: ignore[attr-defined]
        if self.mix_sources.IsShown():
            self.mix_sources.SetFocus()
