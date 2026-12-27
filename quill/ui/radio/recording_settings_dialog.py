"""Internet Radio > Recording Settings... -- format, quality, destination,
and filename pattern for every stream recording (Record Now and scheduled).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.radio import settings_help
from quill.core.radio.recording import (
    RECORD_FORMAT_LABELS,
    RECORD_FORMATS,
    RecordingSettings,
    format_uses_bitrate,
)
from quill.ui.accessible_group import describe_group
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size
from quill.ui.spin_value import spin_value

_BITRATE_CHOICES = (96, 128, 160, 192, 256, 320)


def open_recording_settings(host: Any) -> None:
    """Recording Settings for Radio's *host*: show, then save what OK chose."""
    from quill.core.paths import app_data_dir
    from quill.core.radio.recording import save_recording_settings

    dialog = RecordingSettingsDialog(
        host.frame,
        settings=host._radio_recording_settings,
        announce_cb=host._announce,
        host=host,  # FUX-11: Test These Settings records what is playing
    )
    updated = dialog.show()
    if updated is None:
        return
    host._radio_recording_settings = updated
    host._radio_scheduler.set_recording_settings(updated)
    save_recording_settings(app_data_dir(), updated)
    host._announce("Recording settings saved.")


class RecordingSettingsDialog:
    """Returns the updated :class:`RecordingSettings`, or ``None`` on Cancel."""

    def __init__(
        self,
        parent: object,
        *,
        settings: RecordingSettings,
        announce_cb: Callable[[str], None] | None = None,
        host: object | None = None,
    ) -> None:
        import wx

        self._wx = wx
        self._announce = announce_cb or (lambda _m: None)
        self._result: RecordingSettings | None = None
        self._exact_optilab = settings.exact_optilab

        self.dialog = wx.Dialog(
            parent,
            title="Recording Settings",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 520, 420))
        root = wx.BoxSizer(wx.VERTICAL)

        grid = wx.FlexGridSizer(cols=2, gap=(6, 8))
        grid.AddGrowableCol(1, 1)

        grid.Add(wx.StaticText(self.dialog, label="&Format:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self._format_choice = wx.Choice(
            self.dialog, choices=[RECORD_FORMAT_LABELS[f] for f in RECORD_FORMATS]
        )
        self._format_choice.SetName(settings_help.HELP["format"])
        self._format_choice.SetHelpText(settings_help.HELP["format"])
        if settings.format in RECORD_FORMATS:
            self._format_choice.SetSelection(RECORD_FORMATS.index(settings.format))
        # Bitrate only applies to the lossy re-encode formats; toggle its row's
        # visibility when the format changes so a Raw stream (or lossless) never
        # shows a meaningless, confusing bitrate control (#1155).
        self._format_choice.Bind(wx.EVT_CHOICE, self._on_format_changed)
        grid.Add(self._format_choice, 1, wx.EXPAND)

        self._bitrate_label = wx.StaticText(self.dialog, label="&Quality (bitrate):")
        grid.Add(self._bitrate_label, 0, wx.ALIGN_CENTER_VERTICAL)
        self._bitrate_choice = wx.Choice(
            self.dialog, choices=[f"{b} kbps" for b in _BITRATE_CHOICES]
        )
        self._bitrate_choice.SetName(settings_help.HELP["bitrate"])
        self._bitrate_choice.SetHelpText(settings_help.HELP["bitrate"])
        closest = min(_BITRATE_CHOICES, key=lambda b: abs(b - settings.bitrate_kbps))
        self._bitrate_choice.SetSelection(_BITRATE_CHOICES.index(closest))
        grid.Add(self._bitrate_choice, 1, wx.EXPAND)

        grid.Add(
            wx.StaticText(self.dialog, label="&Destination folder:"), 0, wx.ALIGN_CENTER_VERTICAL
        )
        dest_row = wx.BoxSizer(wx.HORIZONTAL)
        self._destination_ctrl = wx.TextCtrl(self.dialog, value=settings.destination_root)
        self._destination_ctrl.SetName(settings_help.HELP["folder"])
        self._destination_ctrl.SetHelpText(settings_help.HELP["folder"])
        browse_btn = wx.Button(self.dialog, label="&Browse...")
        browse_btn.SetName(settings_help.HELP["folder_button"])
        browse_btn.SetHelpText(
            "Opens a folder picker to choose where finished recordings are saved, instead of "
            "typing the path."
        )
        dest_row.Add(self._destination_ctrl, 1, wx.EXPAND | wx.RIGHT, 6)
        dest_row.Add(browse_btn, 0)
        grid.Add(dest_row, 1, wx.EXPAND)

        grid.Add(
            wx.StaticText(self.dialog, label="&Temporary folder (while recording):"),
            0,
            wx.ALIGN_CENTER_VERTICAL,
        )
        temp_row = wx.BoxSizer(wx.HORIZONTAL)
        self._temp_dir_ctrl = wx.TextCtrl(self.dialog, value=settings.temp_dir)
        self._temp_dir_ctrl.SetName(settings_help.HELP["temp_folder"])
        self._temp_dir_ctrl.SetHelpText(settings_help.HELP["temp_folder"])
        temp_browse_btn = wx.Button(self.dialog, label="B&rowse...")
        temp_browse_btn.SetName(settings_help.HELP["temp_folder_button"])
        temp_browse_btn.SetHelpText(
            "Opens a folder picker to choose where recordings are written while they run, instead "
            "of typing the path."
        )
        temp_row.Add(self._temp_dir_ctrl, 1, wx.EXPAND | wx.RIGHT, 6)
        temp_row.Add(temp_browse_btn, 0)
        grid.Add(temp_row, 1, wx.EXPAND)

        grid.Add(
            wx.StaticText(self.dialog, label="Filename &pattern:"), 0, wx.ALIGN_CENTER_VERTICAL
        )
        self._pattern_ctrl = wx.TextCtrl(self.dialog, value=settings.filename_pattern)
        self._pattern_ctrl.SetName(settings_help.HELP["filename"])
        self._pattern_ctrl.SetHelpText(settings_help.HELP["filename"])
        grid.Add(self._pattern_ctrl, 1, wx.EXPAND)

        grid.Add(
            wx.StaticText(self.dialog, label="&Maximum recording length (minutes):"),
            0,
            wx.ALIGN_CENTER_VERTICAL,
        )
        self._max_duration_ctrl = wx.SpinCtrl(self.dialog, min=1, max=1440)
        self._max_duration_ctrl.SetValue(settings.max_duration_minutes)
        self._max_duration_ctrl.SetName(settings_help.HELP["max_minutes"])
        self._max_duration_ctrl.SetHelpText(settings_help.HELP["max_minutes"])
        grid.Add(self._max_duration_ctrl, 0)

        grid.Add(
            wx.StaticText(self.dialog, label="Maximum &simultaneous recordings:"),
            0,
            wx.ALIGN_CENTER_VERTICAL,
        )
        self._max_concurrent_ctrl = wx.SpinCtrl(self.dialog, min=0, max=99)
        self._max_concurrent_ctrl.SetValue(max(0, settings.max_concurrent_recordings))
        self._max_concurrent_ctrl.SetName(settings_help.HELP["concurrent"])
        self._max_concurrent_ctrl.SetHelpText(settings_help.HELP["concurrent"])
        grid.Add(self._max_concurrent_ctrl, 0)

        root.Add(grid, 0, wx.EXPAND | wx.ALL, 10)

        reconnect_box = wx.StaticBoxSizer(wx.VERTICAL, self.dialog, "If the connection drops")
        self._reconnect_check = wx.CheckBox(
            reconnect_box.GetStaticBox(), label="Reconnect and &keep recording automatically"
        )
        self._reconnect_check.SetName(settings_help.HELP["reconnect"])
        self._reconnect_check.SetHelpText(settings_help.HELP["reconnect"])
        self._reconnect_check.SetValue(settings.reconnect_enabled)
        reconnect_box.Add(self._reconnect_check, 0, wx.ALL, 6)
        describe_group(reconnect_box, self._reconnect_check)
        reconnect_grid = wx.FlexGridSizer(cols=2, gap=(6, 8))
        reconnect_grid.Add(
            wx.StaticText(reconnect_box.GetStaticBox(), label="Reconnect &attempts:"),
            0,
            wx.ALIGN_CENTER_VERTICAL,
        )
        self._reconnect_attempts_ctrl = wx.SpinCtrl(reconnect_box.GetStaticBox(), min=1, max=99)
        self._reconnect_attempts_ctrl.SetValue(max(1, settings.reconnect_max_attempts))
        self._reconnect_attempts_ctrl.SetName(settings_help.HELP["reconnect_attempts"])
        self._reconnect_attempts_ctrl.SetHelpText(settings_help.HELP["reconnect_attempts"])
        reconnect_grid.Add(self._reconnect_attempts_ctrl, 0)
        reconnect_grid.Add(
            wx.StaticText(reconnect_box.GetStaticBox(), label="Se&conds between attempts:"),
            0,
            wx.ALIGN_CENTER_VERTICAL,
        )
        self._reconnect_wait_ctrl = wx.SpinCtrl(reconnect_box.GetStaticBox(), min=1, max=600)
        self._reconnect_wait_ctrl.SetValue(max(1, settings.reconnect_wait_seconds))
        self._reconnect_wait_ctrl.SetName(settings_help.HELP["reconnect_wait"])
        self._reconnect_wait_ctrl.SetHelpText(settings_help.HELP["reconnect_wait"])
        reconnect_grid.Add(self._reconnect_wait_ctrl, 0)
        reconnect_box.Add(reconnect_grid, 0, wx.LEFT | wx.BOTTOM, 6)
        root.Add(reconnect_box, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        self._apply_enhancements_check = wx.CheckBox(
            self.dialog, label="Apply Sound &Enhancements to recordings"
        )
        self._apply_enhancements_check.SetName(settings_help.HELP["filters"])
        self._apply_enhancements_check.SetHelpText(settings_help.HELP["filters"])
        self._apply_enhancements_check.SetValue(settings.apply_sound_enhancements)
        root.Add(self._apply_enhancements_check, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        self._split_songs_check = wx.CheckBox(
            self.dialog, label="Split the recording at each so&ng change"
        )
        self._split_songs_check.SetHelpText(settings_help.HELP["split_songs"])
        self._split_songs_check.SetValue(settings.split_at_song_changes)
        root.Add(self._split_songs_check, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        # FUX-11: hear 30 seconds of these settings before an hour of them.
        self.test: Any = None
        if host is not None:
            from quill.ui.radio.test_recording_controls import TestRecordingControls

            self.test = TestRecordingControls(
                self.dialog, root, host, self._choice_now, self._announce
            )
            for control in (self._format_choice, self._bitrate_choice):
                control.Bind(wx.EVT_CHOICE, self._on_choice_changed)
            self._apply_enhancements_check.Bind(wx.EVT_CHECKBOX, self._on_choice_changed)

        hint = wx.StaticText(
            self.dialog,
            label=(
                "{station}, {date}, and {time} in the filename pattern are replaced "
                'automatically -- for example, "{station} - {date} {time}" becomes '
                '"WXYZ - 2026-07-14 08-00-00".'
            ),
        )
        hint.Wrap(480)
        root.Add(hint, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        self._status = wx.StaticText(self.dialog, label="")
        self._status.SetName(settings_help.HELP["status"])
        root.Add(self._status, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)

        btn_row = wx.BoxSizer(wx.HORIZONTAL)
        save_btn = wx.Button(self.dialog, wx.ID_OK, "OK")
        save_btn.SetName(settings_help.HELP["save_button"])
        save_btn.SetHelpText(
            "Saves these recording settings. They apply to recordings started from now on; "
            "recordings already made or running are not changed."
        )
        cancel_btn = wx.Button(self.dialog, wx.ID_CANCEL, "Cancel")
        cancel_btn.SetHelpText("Closes without changing how recordings are made.")
        btn_row.AddStretchSpacer()
        btn_row.Add(save_btn, 0, wx.RIGHT, 6)
        btn_row.Add(cancel_btn)
        root.Add(btn_row, 0, wx.EXPAND | wx.ALL, 10)

        self.dialog.SetSizer(root)

        browse_btn.Bind(wx.EVT_BUTTON, self._on_browse)
        temp_browse_btn.Bind(wx.EVT_BUTTON, self._on_browse_temp)
        save_btn.Bind(wx.EVT_BUTTON, self._on_save)

        # Hide the bitrate row now if the initial format doesn't use it.
        self._sync_bitrate_visibility()

    def _current_format(self) -> str:
        index = self._format_choice.GetSelection()
        return RECORD_FORMATS[index] if index >= 0 else "mp3"

    def _sync_bitrate_visibility(self) -> None:
        """Show the bitrate row only for formats that re-encode to a lossy
        codec; hide the label and control for Raw stream and the lossless
        formats, where bitrate does nothing -- keeping it off the screen and
        out of the screen reader's tab order (#1155)."""
        show = format_uses_bitrate(self._current_format())
        self._bitrate_label.Show(show)
        self._bitrate_choice.Show(show)
        self.dialog.Layout()

    def _on_format_changed(self, _event: object) -> None:
        self._sync_bitrate_visibility()
        if self.test is not None:
            self.test.refresh()

    def _on_choice_changed(self, event: Any) -> None:
        if event.GetEventObject() is self._format_choice:
            self._sync_bitrate_visibility()
        self.test.refresh()

    def _choice_now(self) -> tuple[str, int, bool]:
        """The format, bit rate and Sound Enhancements choice in the window now."""
        index = self._bitrate_choice.GetSelection()
        bitrate = _BITRATE_CHOICES[index] if index >= 0 else 192
        return self._current_format(), bitrate, self._apply_enhancements_check.GetValue()

    def show(self) -> RecordingSettings | None:
        self.dialog.CentreOnParent()
        apply_modal_ids(
            self.dialog,
            affirmative_id=self._wx.ID_OK,
            affirmative_label="OK",
            cancel_id=self._wx.ID_CANCEL,
            escape_id=self._wx.ID_CANCEL,
        )
        from quill.ui.dialog_contract import show_modal_dialog

        try:
            answer = show_modal_dialog(self.dialog, "Recording Settings", announce=self._announce)
            return self._result if answer == self._wx.ID_OK else None
        finally:
            self.dialog.Destroy()

    def _on_browse(self, _event: object) -> None:
        wx = self._wx
        with wx.DirDialog(
            self.dialog, "Choose a destination folder"
        ) as dlg:  # dialog_button_contract: exempt
            if dlg.ShowModal() == wx.ID_OK:
                self._destination_ctrl.SetValue(dlg.GetPath())

    def _on_browse_temp(self, _event: object) -> None:
        wx = self._wx
        with wx.DirDialog(
            self.dialog, "Choose a temporary folder"
        ) as dlg:  # dialog_button_contract: exempt
            if dlg.ShowModal() == wx.ID_OK:
                self._temp_dir_ctrl.SetValue(dlg.GetPath())

    def _on_save(self, _event: object) -> None:
        format_index = self._format_choice.GetSelection()
        fmt = RECORD_FORMATS[format_index] if format_index >= 0 else "mp3"
        bitrate_index = self._bitrate_choice.GetSelection()
        bitrate = _BITRATE_CHOICES[bitrate_index] if bitrate_index >= 0 else 192
        pattern = self._pattern_ctrl.GetValue().strip() or "{station} - {date} {time}"
        self._result = RecordingSettings(
            format=fmt,
            bitrate_kbps=bitrate,
            destination_root=self._destination_ctrl.GetValue().strip(),
            temp_dir=self._temp_dir_ctrl.GetValue().strip(),
            filename_pattern=pattern,
            max_duration_minutes=spin_value(self._max_duration_ctrl),
            reconnect_enabled=self._reconnect_check.GetValue(),
            reconnect_max_attempts=spin_value(self._reconnect_attempts_ctrl),
            reconnect_wait_seconds=spin_value(self._reconnect_wait_ctrl),
            apply_sound_enhancements=self._apply_enhancements_check.GetValue(),
            max_concurrent_recordings=spin_value(self._max_concurrent_ctrl),
            split_at_song_changes=self._split_songs_check.GetValue(),
            # Not on this dialog, so carried over rather than reset on save.
            exact_optilab=self._exact_optilab,
        )
        self.dialog.EndModal(self._wx.ID_OK)
