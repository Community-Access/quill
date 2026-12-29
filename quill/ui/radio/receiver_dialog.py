"""Accessible Radio Receiver discovery dialog."""

from __future__ import annotations

from typing import Any

import wx

from quill.core.paths import app_data_dir
from quill.core.radio.receiver_directory_store import (
    load_receiver_directory,
    retain_known_receivers,
    save_receiver_directory,
)
from quill.core.radio.receivers import (
    ReceiverAccess,
    ReceiverCache,
    ReceiverType,
    RemoteReceiver,
    cache_age_text,
    filter_receivers,
    parse_frequency,
    preview_tuning,
)
from quill.core.radio.saved_receivers import merge_saved_receivers, without_saved_receivers
from quill.ui import dpi
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.radio.saved_receiver_commands import add_saved_receiver_controls
from quill.ui.surface_lifetime import surface_tasks


def access_text(access: ReceiverAccess) -> str:
    return {
        ReceiverAccess.UNKNOWN: "access unknown",
        ReceiverAccess.LISTEN_ONLY: "listen only",
        ReceiverAccess.ALLOWED: "guest tuning allowed",
        ReceiverAccess.DENIED: "tuning denied",
    }[access]


def result_label(receiver: RemoteReceiver) -> str:
    location = receiver.location or receiver.country or "location unknown"
    return (
        f"{receiver.name}, {location}, {receiver.receiver_type.value}, "
        f"{access_text(receiver.access)}"
    )


def open_radio_receiver_dialog(
    parent: Any, task_manager: Any, announce: Any, session: Any = None
) -> None:
    """Open the Radio Receiver browser through the shared modal contract."""
    dialog = RadioReceiverDialog(parent, task_manager, announce=announce, session=session)
    try:
        show_modal_dialog(
            dialog,
            "Radio Receivers",
            announce=announce,
        )
    finally:
        dialog.Destroy()


#: The kinds of receiver a person can add by address (all four are in the directory types).
MANUAL_RECEIVER_TYPES = (
    ReceiverType.FM_DX,
    ReceiverType.KIWI_SDR,
    ReceiverType.OPENWEBRX,
    ReceiverType.WEBSDR,
    ReceiverType.UBER_SDR,
    ReceiverType.PHANTOM_SDR,
)


class RadioReceiverDialog(wx.Dialog):
    """Browse remote receivers, listen to an FM-DX one, and tune it."""

    def __init__(
        self, parent: Any, task_manager: Any, *, announce: Any, session: Any = None
    ) -> None:
        super().__init__(parent, title="Radio Receivers")
        self._task_manager = surface_tasks(task_manager, lambda: self)
        self._announce = announce
        self._session = session
        self._cache = merge_saved_receivers(app_data_dir(), load_receiver_directory(app_data_dir()))
        self._rows: tuple[RemoteReceiver, ...] = ()
        self._selected: RemoteReceiver | None = None
        self._tuning_preview: Any = None
        panel = wx.Panel(self)
        outer = wx.BoxSizer(wx.VERTICAL)
        panel.SetSizer(outer)

        outer.Add(
            wx.StaticText(panel, label="Search place, country, call sign or receiver"),
            0,
            wx.ALL,
            6,
        )
        self._search = wx.TextCtrl(panel)
        self._search.SetHelpText(
            "Search public receivers by place, city, country, call sign or name."
        )
        outer.Add(self._search, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        filters = wx.BoxSizer(wx.HORIZONTAL)
        filters.Add(wx.StaticText(panel, label="Type"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        self._type = wx.ComboBox(
            panel,
            value="All",
            choices=["All", *(item.value for item in MANUAL_RECEIVER_TYPES)],
            style=wx.CB_DROPDOWN | wx.CB_READONLY,
        )
        self._type.SetHelpText("Filter receiver results by directory type.")
        filters.Add(self._type, 1, wx.EXPAND | wx.RIGHT, 12)
        filters.Add(wx.StaticText(panel, label="Access"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        self._access = wx.ComboBox(
            panel,
            value="All",
            choices=["All", "Unknown", "Listen only", "Guest tuning allowed", "Tuning denied"],
            style=wx.CB_DROPDOWN | wx.CB_READONLY,
        )
        self._access.SetHelpText(
            "Filter results by unknown, listen-only, allowed or denied tuning access."
        )
        filters.Add(self._access, 1, wx.EXPAND)
        outer.Add(filters, 0, wx.EXPAND | wx.ALL, 6)

        outer.Add(wx.StaticText(panel, label="Receivers"), 0, wx.LEFT | wx.RIGHT | wx.TOP, 6)
        self._results = wx.ListBox(panel, choices=[], style=wx.LB_SINGLE)
        self._results.SetHelpText("Highlighted receiver name, location, type and tuning access.")
        outer.Add(self._results, 1, wx.EXPAND | wx.ALL, 6)
        self._count = wx.StaticText(panel, label="No receivers loaded.")
        outer.Add(self._count, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)
        outer.Add(wx.StaticText(panel, label="Operator notes and source"), 0, wx.LEFT | wx.RIGHT, 6)
        self._details = wx.TextCtrl(
            panel,
            style=wx.TE_MULTILINE | wx.TE_READONLY,
            size=dpi.dip_size(panel, 560, 150),
        )
        self._details.SetHelpText(
            "Operator notes, source, website, access, session limits and saved presets."
        )
        outer.Add(self._details, 0, wx.EXPAND | wx.ALL, 6)

        tuning = wx.BoxSizer(wx.HORIZONTAL)
        tuning.Add(
            wx.StaticText(panel, label="Frequency"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6
        )
        self._frequency = wx.TextCtrl(panel)
        self._frequency.SetHelpText(
            "Enter a frequency, then preview and apply it. A shortwave receiver reads a "
            "bare number as kilohertz, an FM receiver as megahertz; add kHz or MHz to say."
        )
        tuning.Add(self._frequency, 1, wx.EXPAND | wx.RIGHT, 12)
        tuning.Add(wx.StaticText(panel, label="Mode"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        self._mode = wx.ComboBox(
            panel,
            value="FM",
            choices=["FM", "AM", "USB", "LSB", "CW", "NFM"],
            style=wx.CB_DROPDOWN | wx.CB_READONLY,
        )
        self._mode.SetHelpText("Choose a receive mode advertised by the selected receiver.")
        tuning.Add(self._mode, 0, wx.EXPAND | wx.RIGHT, 12)
        self._preview_tune = wx.Button(panel, label="Preview")
        self._apply_tune = wx.Button(panel, label="Apply")
        self._save_preset = wx.Button(panel, label="Save Preset")
        self._preview_tune.SetHelpText("Review the frequency without changing current audio.")
        self._apply_tune.SetHelpText(
            "Apply a previously previewed tuning change after permission confirmation."
        )
        self._save_preset.SetHelpText(
            "Save the previewed frequency, mode and filter as a named receiver preset."
        )
        tuning.Add(self._preview_tune, 0, wx.ALL, 3)
        tuning.Add(self._apply_tune, 0, wx.ALL, 3)
        tuning.Add(self._save_preset, 0, wx.ALL, 3)
        outer.Add(tuning, 0, wx.EXPAND | wx.ALL, 6)

        actions = wx.BoxSizer(wx.HORIZONTAL)
        self._refresh = wx.Button(panel, label="Refresh")
        self._manual = wx.Button(panel, label="Add Manual Receiver")
        self._website = wx.Button(panel, label="Open Receiver Website")
        self._refresh.SetHelpText("Refresh public receiver directories.")
        self._manual.SetHelpText(
            "Add a public HTTPS receiver address by hand. You choose whether it is an FM-DX, "
            "KiwiSDR, OpenWebRX, WebSDR, UberSDR or PhantomSDR receiver, "
            "then give its address and a name."
        )
        self._website.SetHelpText(
            "Open the highlighted receiver website in the default browser. "
            "For OpenWebRX, use its own profile controls only with operator permission."
        )
        actions.Add(self._refresh, 0, wx.ALL, 3)
        actions.Add(self._manual, 0, wx.ALL, 3)
        actions.Add(self._website, 0, wx.ALL, 3)
        outer.Add(actions, 0, wx.ALIGN_LEFT | wx.LEFT | wx.RIGHT, 3)
        add_saved_receiver_controls(self, panel, outer)
        self._listen = None
        if session is not None:
            from quill.ui.radio.receiver_listen_controls import ListenControls

            self._listen = ListenControls(self, panel, outer, session, announce)
            self._listen.bind_dial_keys(self._frequency)

        close_button = wx.Button(panel, wx.ID_CANCEL, "Close")
        close_button.SetHelpText("Close the receiver browser. Playback is not changed.")
        button_sizer = wx.StdDialogButtonSizer()
        button_sizer.AddButton(close_button)
        button_sizer.Realize()
        outer.Add(button_sizer, 0, wx.EXPAND | wx.ALL, 6)
        dialog_sizer = wx.BoxSizer(wx.VERTICAL)
        dialog_sizer.Add(panel, 1, wx.EXPAND)
        self.SetSizer(dialog_sizer)

        apply_modal_ids(
            self,
            cancel_id=wx.ID_CANCEL,
            cancel_label="Close",
        )
        self.SetEscapeId(wx.ID_CANCEL)
        self._refresh.Bind(wx.EVT_BUTTON, lambda _event: self.refresh())
        self._manual.Bind(wx.EVT_BUTTON, lambda _event: self._add_manual())
        self._website.Bind(wx.EVT_BUTTON, lambda _event: self._open_website())
        self._preview_tune.Bind(wx.EVT_BUTTON, lambda _event: self._preview_frequency())
        self._apply_tune.Bind(wx.EVT_BUTTON, lambda _event: self._apply_frequency())
        self._save_preset.Bind(wx.EVT_BUTTON, lambda _event: self._save_frequency_preset())
        self._search.Bind(wx.EVT_TEXT, lambda _event: self._apply_filters())
        self._type.Bind(wx.EVT_COMBOBOX, lambda _event: self._apply_filters())
        self._access.Bind(wx.EVT_COMBOBOX, lambda _event: self._apply_filters())
        self._results.Bind(wx.EVT_LISTBOX, lambda _event: self._show_selected())
        self._apply_filters()

    def refresh(self) -> None:
        self._announce("Refreshing public receiver directories...")
        self._refresh.Disable()

        def _work(**_kwargs: object) -> object:
            from quill.io.radio_receivers import fetch_receivers

            return fetch_receivers()

        def _ok(_operation: str, result: object) -> None:
            wx.CallAfter(self._received_refresh, result)

        def _failed(_operation: str, error: BaseException) -> None:
            wx.CallAfter(self._received_error, error)

        try:
            self._task_manager.submit(
                "radio-receiver-directory",
                _work,
                on_success=_ok,
                on_failure=_failed,
            )
        except RuntimeError as error:
            self._received_error(error)

    def _received_refresh(self, result: object) -> None:
        self._refresh.Enable()
        if not isinstance(result, tuple) or len(result) != 2:
            self._received_error(ValueError("The receiver directory returned no reviewable data."))
            return
        cache, _receivers = result
        if isinstance(cache, ReceiverCache):
            self._cache = merge_saved_receivers(
                app_data_dir(), retain_known_receivers(without_saved_receivers(self._cache), cache)
            )
            if self._session is not None:
                self._session.note_receivers(cache.receivers)
            self._apply_filters()
            saved = self._save_directory() if cache.receivers else True
            failed = ", ".join(cache.failed_sources) if cache.failed_sources else ""
            parts = [
                f"{len(self._cache.receivers)} known receiver(s).",
                cache_age_text(self._cache),
            ]
            if not saved:
                parts.append("The directory could not be saved for next time.")
            if failed:
                parts.append(f"Provider failed: {failed}.")
            self._announce(" ".join(parts))

    def _save_directory(self) -> bool:
        try:
            save_receiver_directory(app_data_dir(), without_saved_receivers(self._cache))
        except OSError:
            return False
        return True

    def _received_error(self, error: BaseException) -> None:
        self._refresh.Enable()
        failed = str(error).strip() or "The receiver directory could not be refreshed."
        self._count.SetLabel(f"{failed} Cached data remains available when present.")
        self._announce(f"{failed} Cached data remains available when present.")

    def _access_filter(self) -> str:
        value = self._access.GetValue()
        return {
            "Unknown": "unknown",
            "Listen only": "listen_only",
            "Guest tuning allowed": "allowed",
            "Tuning denied": "denied",
        }.get(value, "")

    def _apply_filters(self) -> None:
        type_value = self._type.GetValue()
        type_filter = "" if type_value == "All" else type_value
        selected_index = self._results.GetSelection()
        old_identity = ""
        if 0 <= selected_index < len(self._rows):
            old_identity = self._rows[selected_index].identity
        rows = filter_receivers(
            self._cache.receivers,
            query=self._search.GetValue(),
            receiver_type=type_filter,
            access=self._access_filter(),
        )
        self._rows = rows
        labels = [result_label(receiver) for receiver in rows]
        self._results.Set(labels)
        if rows:
            new_index = next(
                (index for index, receiver in enumerate(rows) if receiver.identity == old_identity),
                0,
            )
            self._results.SetSelection(new_index)
            self._show_selected()
        else:
            self._selected = None
            self._details.ChangeValue("No matching receiver. Use Refresh or Add Manual Receiver.")
        age = cache_age_text(self._cache)
        count = len(rows)
        noun = "receiver" if count == 1 else "receivers"
        self._count.SetLabel(f"{count} {noun}. {age}")

    def _show_selected(self) -> None:
        index = self._results.GetSelection()
        if index < 0 or index >= len(self._rows):
            self._selected = None
            return
        receiver = self._rows[index]
        if self._selected is None or self._selected.identity != receiver.identity:
            self._tuning_preview = None
        self._selected = receiver
        self._set_mode_choices(receiver)
        native_unverified = (
            receiver.receiver_type
            in (
                ReceiverType.UBER_SDR,
                ReceiverType.PHANTOM_SDR,
            )
            and receiver.bridge_initial is None
        )
        if self._listen is not None:
            self._listen.listen.Enable(not native_unverified)
        from quill.ui.radio.receiver_dialog_details import receiver_details

        self._details.ChangeValue(receiver_details(receiver, app_data_dir(), native_unverified))

    def _set_mode_choices(self, receiver: RemoteReceiver) -> None:
        """Offer the modes the selected receiver's protocol has (Kiwi: AM to narrow FM)."""
        from quill.ui.radio.receiver_listen_controls import mode_choices_for

        choices = mode_choices_for(receiver)
        if tuple(self._mode.GetStrings()) != choices:
            self._mode.Set(list(choices))
            self._mode.SetValue(choices[0])

    def _add_manual(self) -> None:
        kinds = [item.value for item in MANUAL_RECEIVER_TYPES]
        chooser = wx.SingleChoiceDialog(
            self, "Which kind of receiver is it?", "Add Manual Receiver", kinds
        )
        chooser.SetSelection(0)
        try:
            if show_modal_dialog(chooser, "Add Manual Receiver") != wx.ID_OK:
                return
            receiver_type = MANUAL_RECEIVER_TYPES[chooser.GetSelection()]
        finally:
            chooser.Destroy()
        address = wx.TextEntryDialog(
            self,
            "Enter the public HTTPS address of the receiver:",
            "Add Manual Receiver",
        )
        if show_modal_dialog(address, "Add Manual Receiver") != wx.ID_OK:
            address.Destroy()
            return
        value = address.GetValue().strip()
        address.Destroy()
        from quill.core.radio.receivers import public_https_address

        clean = public_https_address(value)
        if not clean:
            self._announce("Enter a public HTTPS receiver address.")
            return
        name_dialog = wx.TextEntryDialog(self, "Enter the receiver name:", "Add Manual Receiver")
        if show_modal_dialog(name_dialog, "Add Manual Receiver") != wx.ID_OK:
            name_dialog.Destroy()
            return
        name = name_dialog.GetValue().strip()
        name_dialog.Destroy()
        if not name:
            self._announce("A receiver name is required.")
            return
        receiver = RemoteReceiver(
            identity=clean.casefold(),
            name=name,
            location="",
            country="",
            receiver_type=receiver_type,
            address=clean,
            website=clean,
            source="Manual public receiver entry",
            access=ReceiverAccess.UNKNOWN,
        )
        if receiver.receiver_type in (ReceiverType.PHANTOM_SDR, ReceiverType.UBER_SDR):
            from quill.ui.radio.receiver_bridge_prompt import prompt_phantom_bridge

            receiver = prompt_phantom_bridge(self, receiver, self._announce)
        receivers = tuple(
            receiver for receiver in self._cache.receivers if receiver.identity != clean.casefold()
        )
        self._cache = ReceiverCache(
            receivers=tuple(sorted(receivers + (receiver,), key=lambda item: item.name.casefold())),
            fetched_at=self._cache.fetched_at,
            failed_sources=self._cache.failed_sources,
        )
        self._apply_filters()
        if self._session is not None:
            self._session.note_receivers((receiver,))
        message = (
            f"Added {name} for one bridge session. Initial frequency is a request only."
            if receiver.bridge_initial is not None
            else f"Added manual receiver {name}. Tuning permission is unknown."
        )
        if not self._save_directory():
            message += " The directory could not be saved for next time."
        self._announce(message)

    def _save_frequency_preset(self) -> None:
        receiver = self._selected
        preview = self._tuning_preview
        if preview is None and receiver is not None and self._listen is not None:
            preview = self._listen.live_preview(receiver)
        if receiver is None or preview is None:
            self._announce("Preview a receiver frequency before saving a preset.")
            return
        if not preview.can_apply:
            self._announce(preview.reason)
            return
        dialog = wx.TextEntryDialog(
            self,
            "Name for this receiver preset:",
            "Save Receiver Preset",
        )
        from quill.ui.dialog_contract import show_modal_dialog

        if show_modal_dialog(dialog, "Save Receiver Preset") != wx.ID_OK:
            dialog.Destroy()
            return
        name = dialog.GetValue().strip()
        dialog.Destroy()
        if not name:
            self._announce("A preset name is required.")
            return
        from quill.core.radio.receiver_presets import (
            StoredReceiverPreset,
            save_preset,
        )

        preset = StoredReceiverPreset(
            receiver_identity=receiver.identity,
            name=name,
            frequency_mhz=preview.frequency_mhz,
            mode=preview.mode,
            filter_hz=preview.filter_hz,
        )
        if save_preset(app_data_dir(), preset):
            self._announce(f"Saved receiver preset {name}.")
        else:
            self._announce("The receiver preset could not be saved.")

    def _preview_frequency(self) -> None:
        receiver = self._selected
        if receiver is None:
            self._announce("Select a receiver first.")
            return
        frequency = parse_frequency(
            self._frequency.GetValue(), default_khz=receiver.receiver_type is ReceiverType.KIWI_SDR
        )
        if frequency is None:
            self._announce("Enter a valid frequency, such as 88.1 MHz or 7100 kHz.")
            return
        if self._listen is not None:
            receiver = self._listen.resolved(receiver)
        preview = preview_tuning(
            receiver,
            frequency,
            mode=self._mode.GetValue(),
        )
        self._tuning_preview = preview
        if preview.can_apply:
            self._announce(f"Preview: {frequency} MHz, {preview.mode}. Nothing has changed.")
        else:
            self._announce(preview.reason)

    def _apply_frequency(self) -> None:
        receiver = self._selected
        preview = self._tuning_preview
        if receiver is None:
            self._announce("Select a receiver first.")
            return
        if self._listen is not None and self._listen.live_for(receiver):
            # Listening: the session tunes, announces once, and keeps the dial.
            frequency = parse_frequency(
                self._frequency.GetValue(),
                default_khz=receiver.receiver_type is ReceiverType.KIWI_SDR,
            )
            if frequency is None:
                self._announce("Enter a valid frequency, such as 88.1 MHz or 7100 kHz.")
                return
            self._listen.apply(frequency, self._mode.GetValue())
            return
        if preview is None or preview.receiver.identity != receiver.identity:
            self._announce("Preview the frequency first.")
            return
        if not preview.can_apply:
            self._announce(preview.reason)
            return
        if receiver.receiver_type is ReceiverType.KIWI_SDR:
            self._announce("Listen to this receiver first. A KiwiSDR is tuned while it plays.")
            return
        if receiver.receiver_type.value != "FM-DX":
            self._announce(
                "Native tuning is not connected for this receiver type. "
                "Open the receiver website to tune with its own controls."
            )
            return

        self._apply_tune.Disable()
        self._announce("Applying the tuned frequency...")

        def _work(**_kwargs: object) -> object:
            from quill.io.radio_receivers import fm_dx_tune

            return fm_dx_tune(receiver.address, preview.frequency_mhz)

        def _ok(_operation: str, state: object) -> None:
            wx.CallAfter(self._tune_confirmed, state)

        def _failed(_operation: str, error: BaseException) -> None:
            wx.CallAfter(self._tune_failed, error)

        try:
            self._task_manager.submit(
                "radio-receiver-tune",
                _work,
                on_success=_ok,
                on_failure=_failed,
            )
        except RuntimeError as error:
            self._tune_failed(error)

    def _tune_confirmed(self, state: object) -> None:
        self._apply_tune.Enable()
        from quill.core.radio.receivers import ReceiverLiveState

        if not isinstance(state, ReceiverLiveState):
            self._tune_failed(ValueError("The receiver did not confirm the tune."))
            return
        station = f", RDS {state.station_name}" if state.station_name else ""
        signal = f", signal {state.signal_dbm} dBm" if state.signal_dbm is not None else ""
        self._announce(
            f"Tuned to {state.frequency_mhz} MHz{station}{signal}. The tuning change was confirmed."
        )

    def _tune_failed(self, error: BaseException) -> None:
        self._apply_tune.Enable()
        message = str(error).strip() or "The tuned frequency was rejected."
        self._announce(message)

    def _open_website(self) -> None:
        receiver = self._selected
        if receiver is None:
            self._announce("Select a receiver first.")
            return
        if not receiver.website:
            self._announce("This receiver has no website address.")
            return
        if wx.LaunchDefaultApplication(receiver.website):
            self._announce(f"Opened {receiver.name} in the default browser.")
        else:
            self._announce("The default browser could not be opened.")
