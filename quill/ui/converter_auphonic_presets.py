"""Manage personal Auphonic presets from Process with Auphonic.

Every network operation begins only after an action button is pressed. Calls
run on a worker; a closed dialog never receives a late widget update.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.publish import auphonic, auphonic_options
from quill.core.publish.auphonic import Preset, PresetDetails, PresetSettings
from quill.core.publish.auphonic_options import CONVERTER_OUTPUT_FORMATS
from quill.core.publish.auphonic_plan import (
    CUSTOM,
    MULTITRACK,
    QUICK_CLEANUP,
    USE_PRESET,
    AuphonicChoices,
)
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import (
    apply_modal_ids,
    bind_close_button,
    dialog_alive,
    show_modal_dialog,
)
from quill.ui.dpi import dip_size

TITLE = "Manage Personal Auphonic Presets"


class AuphonicPresetsDialog(wx.Dialog):
    """Refresh, inspect and intentionally change personal preset settings."""

    def __init__(
        self,
        parent: wx.Window,
        token: str,
        choices: AuphonicChoices,
        presets: list[Preset],
        *,
        announce: Callable[[str], None],
        show_modal: Callable[[wx.Dialog, str], int] | None = None,
        task_manager: Any | None = None,
    ) -> None:
        super().__init__(
            parent,
            title=TITLE,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
            name="converter.auphonic_presets",
        )
        self._token = token
        self._choices = choices
        self._announce = announce
        self._show_modal = show_modal
        self._task_manager = task_manager
        self._presets = list(presets)
        self._details: dict[str, PresetDetails] = {}
        self._busy = False

        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&Personal presets:"), 0, wx.ALL, 8)
        self._list = wx.ListBox(self, choices=self._labels())
        set_accessible_name(self._list, "Personal Auphonic presets")
        self._list.SetHelpText(
            "Only personal presets are listed. Select one to inspect its summary, "
            "update its processing or outputs, rename it, or delete it. Shared and "
            "Auphonic-provided presets cannot be changed here."
        )
        root.Add(self._list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        self._select_uuid(choices.preset_uuid)

        action_row = wx.BoxSizer(wx.HORIZONTAL)
        self._refresh_btn = self._button(
            "Re&fresh personal presets",
            "Explicitly asks Auphonic for this account's personal preset list. "
            "Opening this window does not make a network request.",
        )
        self._inspect_btn = self._button(
            "&Inspect summary",
            "Explicitly fetches and reads the selected preset's settings summary.",
        )
        action_row.Add(self._refresh_btn, 0, wx.RIGHT, 6)
        action_row.Add(self._inspect_btn, 0)
        root.Add(action_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        root.Add(wx.StaticText(self, label="&Summary:"), 0, wx.LEFT | wx.TOP, 8)
        self._summary = wx.TextCtrl(
            self,
            value="Select Inspect summary to retrieve details. No request has been made.",
            style=wx.TE_MULTILINE | wx.TE_READONLY,
            size=dip_size(self, 440, 130),
            name="converter.auphonic_presets.summary",
        )
        set_accessible_name(self._summary, "Selected preset summary")
        self._summary.SetHelpText(
            "Read-only summary of the selected personal preset. It reports its "
            "processing, output formats, metadata and outgoing-service count when "
            "Auphonic provides them. This workflow leaves outgoing services and "
            "settings not named in an update unchanged."
        )
        root.Add(self._summary, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        root.Add(wx.StaticText(self, label="Preset na&me:"), 0, wx.LEFT | wx.TOP, 8)
        self._name = wx.TextCtrl(self, value="", name="converter.auphonic_presets.name")
        set_accessible_name(self._name, "New or changed preset name")
        self._name.SetHelpText("Name for a new personal preset or for renaming the selected one.")
        root.Add(self._name, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        edit_row = wx.BoxSizer(wx.HORIZONTAL)
        self._create_btn = self._button(
            "&Create from current choices",
            "Creates a new personal preset from the explicit processing and output "
            "choices in Process with Auphonic. It does not upload or start a production.",
        )
        self._update_btn = self._button(
            "&Update from current choices",
            "Shows a confirmation before applying the current explicit processing "
            "and output choices to the selected preset. Other settings, including "
            "outgoing services, are not sent or changed.",
        )
        self._rename_btn = self._button(
            "Re&name selected",
            "Changes only the selected preset's name; Auphonic settings and outgoing "
            "services are not sent or changed.",
        )
        self._delete_btn = self._button(
            "&Delete selected",
            "Permanently deletes the selected personal preset only after a separate "
            "confirmation. The default answer is No.",
        )
        for button in (self._create_btn, self._update_btn, self._rename_btn, self._delete_btn):
            edit_row.Add(button, 0, wx.RIGHT, 6)
        root.Add(edit_row, 0, wx.ALL, 8)

        root.Add(wx.StaticText(self, label="Sta&tus:"), 0, wx.LEFT | wx.TOP, 8)
        self._status = wx.TextCtrl(
            self,
            value=(
                f"{len(self._presets)} personal preset(s) are available locally. "
                "Use Refresh to fetch the current list; no request is made on open."
                if self._presets
                else (
                    "No personal presets loaded. Use Refresh to fetch them; "
                    "no request is made on open."
                )
            ),
            style=wx.TE_READONLY | wx.TE_MULTILINE,
            size=dip_size(self, 440, 42),
            name="converter.auphonic_presets.status",
        )
        set_accessible_name(self._status, "Preset management status")
        self._status.SetHelpText("Most recent preset operation and its result.")
        root.Add(self._status, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        buttons = self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL)
        root.Add(buttons, 0, wx.ALL | wx.EXPAND, 8)
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="Close",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Cancel",
        )
        close_button = self.FindWindow(wx.ID_OK)
        cancel_button = self.FindWindow(wx.ID_CANCEL)
        if close_button is not None:
            close_button.SetHelpText("Close preset management and return to Process with Auphonic.")
            close_button.SetDefault()
            close_button.Bind(wx.EVT_BUTTON, lambda _event: self.EndModal(wx.ID_OK))
        if cancel_button is not None:
            cancel_button.SetHelpText(
                "Close preset management and return without changing choices."
            )
            bind_close_button(self, cancel_button, modeless=False)
        self.SetSizerAndFit(root)
        self.SetMinSize(self.GetSize())
        self.CentreOnParent()

        self._refresh_btn.Bind(wx.EVT_BUTTON, lambda _event: self.refresh_personal())
        self._inspect_btn.Bind(wx.EVT_BUTTON, lambda _event: self.inspect_selected())
        self._create_btn.Bind(wx.EVT_BUTTON, lambda _event: self.create_from_choices())
        self._update_btn.Bind(wx.EVT_BUTTON, lambda _event: self.update_from_choices())
        self._rename_btn.Bind(wx.EVT_BUTTON, lambda _event: self.rename_selected())
        self._delete_btn.Bind(wx.EVT_BUTTON, lambda _event: self.delete_selected())
        self._list.Bind(wx.EVT_LISTBOX, lambda _event: self._selection_changed())
        self._list.SetFocus()

    def _button(self, label: str, help_text: str) -> wx.Button:
        button = wx.Button(self, label=label)
        set_accessible_name(button, label.replace("&", "").replace("...", ""))
        button.SetHelpText(help_text)
        return button

    def _labels(self) -> list[str]:
        return [preset.name or preset.uuid for preset in self._presets]

    def _selected(self) -> Preset | None:
        index = self._list.GetSelection()
        return self._presets[index] if 0 <= index < len(self._presets) else None

    def _select_uuid(self, preset_uuid: str) -> None:
        index = next(
            (i for i, preset in enumerate(self._presets) if preset.uuid == preset_uuid),
            wx.NOT_FOUND,
        )
        self._list.SetSelection(index)

    def _announce_status(self, text: str) -> None:
        if dialog_alive(self):
            self._status.SetValue(text)
        self._announce(text)

    def _selection_changed(self) -> None:
        preset = self._selected()
        details = self._details.get(preset.uuid) if preset is not None else None
        self._summary.SetValue(
            _summary(details)
            if details is not None
            else "Select Inspect summary to retrieve details."
        )

    def _require_token(self) -> str | None:
        token = self._token.strip()
        if token:
            return token
        self._announce_status(
            "Enter an Auphonic API token in Process with Auphonic before managing presets."
        )
        return None

    def _start(
        self,
        action: str,
        operation: Callable[[], Any],
        success: Callable[[Any], str],
        complete: Callable[[Any], None],
    ) -> None:
        if self._busy:
            self._announce_status(
                "A preset request is already in progress. Please wait for its result."
            )
            return
        if self._task_manager is None:
            self._announce_status(
                "The background task service is unavailable; no preset request was made."
            )
            return
        self._busy = True
        self._announce_status(f"{action}...")

        def run(**_kwargs: Any) -> tuple[Any, str]:
            value = operation()
            return value, success(value)

        def finished(_operation_id: str, outcome: tuple[Any, str]) -> None:
            value, message = outcome
            self._finished(value, message, complete, True)

        def failed(_operation_id: str, error: BaseException) -> None:
            message = f"Auphonic could not {action.lower()}: {error}"
            self._finished(None, message, complete, False)

        try:
            self._task_manager.submit(
                "converter-auphonic-preset-management",
                run,
                on_success=finished,
                on_failure=failed,
                safe_to_cancel=False,
            )
        except Exception as error:  # noqa: BLE001 - delivered without logging credentials
            self._busy = False
            self._announce_status(f"Auphonic could not start {action.lower()}: {error}")

    def _finished(
        self,
        value: Any,
        message: str,
        complete: Callable[[Any], None],
        succeeded: bool,
    ) -> None:
        if not dialog_alive(self):
            self._announce(message)
            return
        self._busy = False
        if succeeded:
            complete(value)
        self._announce_status(message)

    def refresh_personal(self) -> None:
        """Fetch only personal presets, on explicit request."""
        token = self._require_token()
        if token is None:
            return
        self._start(
            "Refreshing personal presets",
            lambda: auphonic.list_presets(token),
            lambda presets: f"Loaded {len(presets)} personal Auphonic preset(s).",
            self._refreshed,
        )

    def _refreshed(self, presets: list[Preset]) -> None:
        selected = self._selected()
        wanted = selected.uuid if selected is not None else self._choices.preset_uuid
        self._presets = list(presets)
        self._details.clear()
        self._list.Set(self._labels())
        self._select_uuid(wanted)
        self._selection_changed()

    def inspect_selected(self) -> None:
        token = self._require_token()
        if token is None:
            return
        preset = self._selected()
        if preset is None:
            self._announce_status("Select a personal preset before inspecting its summary.")
            return
        self._start(
            f"Loading the summary for {preset.name or 'the selected preset'}",
            lambda: auphonic.get_preset(token, preset.uuid),
            lambda details: f"Loaded the summary for {details.name or preset.name}.",
            self._inspected,
        )

    def _inspected(self, details: PresetDetails) -> None:
        self._details[details.uuid] = details
        selected = self._selected()
        if selected is not None and selected.uuid == details.uuid:
            self._summary.SetValue(_summary(details))
        else:
            self._selection_changed()

    def create_from_choices(self) -> None:
        token = self._require_token()
        if token is None:
            return
        name = self._name.GetValue()
        if not name.strip():
            self._announce_status("Type a name for the new preset.")
            self._name.SetFocus()
            return
        try:
            settings = _explicit_settings(self._choices)
        except auphonic.AuphonicError as error:
            self._announce_status(str(error))
            return
        source = (
            f" The selected preset {self._choices.preset_label!r} is not copied."
            if self._choices.preset_uuid
            else ""
        )
        prompt = (
            f"Create the personal preset {name.strip()!r} from the processing and output "
            "choices shown in Process with Auphonic? This new preset contains only those "
            "explicit choices; metadata, outgoing services, webhooks, cover images, "
            "intro/outro references, and any underlying preset settings are not copied. "
            "Nothing is uploaded or started." + source
        )
        if not self._confirm("Create this preset?", prompt):
            self._announce_status("Preset creation cancelled; no preset was created.")
            return
        self._start(
            "Creating the preset",
            lambda: auphonic.create_preset(token, name.strip(), settings=settings),
            lambda preset: f"Created personal preset {preset.name}.",
            self._created,
        )

    def _created(self, preset: Preset) -> None:
        self._upsert(preset)
        self._select_uuid(preset.uuid)
        self._summary.SetValue(
            "Created from the explicit processing and output choices. "
            "No metadata, outgoing services, files, or other preset settings were copied."
        )

    def update_from_choices(self) -> None:
        token = self._require_token()
        if token is None:
            return
        preset = self._selected()
        if preset is None:
            self._announce_status("Select a personal preset to update.")
            return
        details = self._details.get(preset.uuid)
        if details is None:
            self._announce_status("Inspect the selected preset before updating it.")
            return
        try:
            settings = _update_settings(details, self._choices)
        except auphonic.AuphonicError as error:
            self._announce_status(str(error))
            return
        changed = ", ".join(settings.as_payload())
        prompt = (
            f"Update {details.name or preset.name!r} with the current choices? This will "
            f"change only: {changed}. Existing algorithm fields are preserved unless the "
            "current processing choices replace their values. Outgoing services and all "
            "settings not listed here are not sent and will remain unchanged."
        )
        if not self._confirm("Update this preset?", prompt):
            self._announce_status("Preset update cancelled; no settings changed.")
            return
        self._start(
            "Updating the preset",
            lambda: auphonic.update_preset(token, preset.uuid, settings=settings),
            lambda updated: f"Updated personal preset {updated.name or preset.name}.",
            self._updated,
        )

    def rename_selected(self) -> None:
        token = self._require_token()
        if token is None:
            return
        preset = self._selected()
        if preset is None:
            self._announce_status("Select a personal preset to rename.")
            return
        name = self._name.GetValue()
        if not name.strip():
            self._announce_status("Type the new preset name.")
            self._name.SetFocus()
            return
        if name.strip() == preset.name:
            self._announce_status("The selected preset already has that name.")
            return
        self._start(
            "Renaming the preset",
            lambda: auphonic.update_preset(token, preset.uuid, name=name.strip()),
            lambda renamed: f"Renamed personal preset to {renamed.name}.",
            self._updated,
        )

    def delete_selected(self) -> None:
        token = self._require_token()
        if token is None:
            return
        preset = self._selected()
        if preset is None:
            self._announce_status("Select a personal preset to delete.")
            return
        if not self._confirm(
            "Delete this preset?",
            f"Permanently delete the personal preset {preset.name!r}? This removes its "
            "saved processing, outputs, metadata, and outgoing-service settings from "
            "Auphonic. This cannot be undone. The safe answer is No.",
            warning=True,
        ):
            self._announce_status("Preset deletion cancelled; nothing was deleted.")
            return
        self._start(
            "Deleting the preset",
            lambda: auphonic.delete_preset(token, preset.uuid),
            lambda _unused: f"Deleted personal preset {preset.name}.",
            lambda _unused: self._deleted(preset.uuid),
        )

    def _confirm(self, title: str, text: str, *, warning: bool = False) -> bool:
        flags = wx.YES_NO | wx.NO_DEFAULT
        if warning:
            flags |= wx.ICON_WARNING
        dialog = wx.MessageDialog(self, text, title, flags)
        try:
            code = (
                self._show_modal(dialog, title)
                if self._show_modal is not None
                else show_modal_dialog(dialog, title, announce=self._announce)
            )
            return code == wx.ID_YES
        finally:
            dialog.Destroy()

    def _upsert(self, preset: Preset) -> None:
        self._presets = [item for item in self._presets if item.uuid != preset.uuid]
        self._presets.append(preset)
        self._list.Set(self._labels())

    def _updated(self, preset: Preset) -> None:
        self._upsert(preset)
        self._details.pop(preset.uuid, None)
        self._select_uuid(preset.uuid)
        self._summary.SetValue("Updated. Inspect summary to verify the saved settings.")

    def _deleted(self, preset_uuid: str) -> None:
        self._details.pop(preset_uuid, None)
        self._presets = [item for item in self._presets if item.uuid != preset_uuid]
        self._list.Set(self._labels())
        self._select_uuid("")
        self._summary.SetValue("The selected preset was deleted.")


def _explicit_settings(choices: AuphonicChoices) -> PresetSettings:
    if choices.mode == MULTITRACK:
        raise auphonic.AuphonicError(
            "Creating a multitrack preset is not supported here because per-track settings "
            "cannot be preserved safely. Choose separate productions."
        )
    if choices.processing == USE_PRESET:
        raise auphonic.AuphonicError(
            "Choose Quick cleanup or Custom processing before creating a preset; "
            "the settings of the selected preset are not copied."
        )
    if choices.output_format not in CONVERTER_OUTPUT_FORMATS:
        raise auphonic.AuphonicError("Choose an explicit output format before creating a preset.")
    if choices.processing == QUICK_CLEANUP:
        algorithms: dict[str, object] = {
            "filtering": True,
            "leveler": True,
            "normloudness": True,
            "denoise": bool(choices.denoise),
        }
    elif choices.processing == CUSTOM:
        algorithms = choices.custom.algorithms(multitrack=False)[0]
    else:
        raise auphonic.AuphonicError("The selected processing choices cannot be saved as a preset.")
    outputs = auphonic_options.outputs(
        choices.output_format,
        choices.second_format,
        choices.transcript,
        chapters=choices.shownotes and choices.transcript,
        bitrate=choices.output_bitrate,
        ending=choices.output_ending,
    )
    return PresetSettings(algorithms=algorithms, output_files=outputs, is_multitrack=False)


def _update_settings(details: PresetDetails, choices: AuphonicChoices) -> PresetSettings:
    fields: dict[str, object] = {}
    if choices.processing != USE_PRESET:
        if details.settings.is_multitrack is not False or choices.mode == MULTITRACK:
            raise auphonic.AuphonicError(
                "Processing can only be updated safely on an inspected singletrack preset. "
                "Multitrack or unknown per-track settings are left unchanged."
            )
        old_algorithms = details.settings.algorithms
        if old_algorithms is None:
            raise auphonic.AuphonicError(
                "Auphonic did not return this preset's complete algorithms; no update was made."
            )
        replacement = _explicit_settings(
            AuphonicChoices(
                mode=choices.mode,
                processing=choices.processing,
                denoise=choices.denoise,
                output_format=choices.output_format or "mp3",
                output_bitrate=choices.output_bitrate,
                output_ending=choices.output_ending,
                custom=choices.custom,
                second_format="",
                transcript=False,
                shownotes=False,
            )
        )
        algorithms = dict(old_algorithms)
        algorithms.update(replacement.algorithms or {})
        fields["algorithms"] = algorithms
    if choices.output_format:
        if choices.output_format not in CONVERTER_OUTPUT_FORMATS:
            raise auphonic.AuphonicError("Choose a supported output format before updating.")
        if details.settings.output_files is None:
            raise auphonic.AuphonicError(
                "Auphonic did not return this preset's current output files; no update was made."
            )
        fields["output_files"] = auphonic_options.outputs(
            choices.output_format,
            choices.second_format,
            choices.transcript,
            chapters=choices.shownotes and choices.transcript,
            bitrate=choices.output_bitrate,
            ending=choices.output_ending,
        )
    if not fields:
        raise auphonic.AuphonicError(
            "Choose explicit processing or output settings before updating this preset."
        )
    return PresetSettings(**fields)


def _summary(details: PresetDetails) -> str:
    settings = details.settings
    mode = (
        "Multitrack"
        if settings.is_multitrack is True
        else "Singletrack"
        if settings.is_multitrack is False
        else "Mode not reported"
    )
    algorithms = (
        "; ".join(f"{key}: {value}" for key, value in sorted(settings.algorithms.items()))
        if settings.algorithms is not None and settings.algorithms
        else "none"
        if settings.algorithms == {}
        else "not reported"
    )
    outputs = (
        "; ".join(
            " ".join(
                part
                for part in (
                    str(output.get("format", "format not reported")),
                    f"{output['bitrate']} kbps" if output.get("bitrate") is not None else "",
                    str(output["ending"]) if output.get("ending") else "",
                )
                if part
            )
            for output in settings.output_files
        )
        if settings.output_files
        else "none"
        if settings.output_files == []
        else "not reported"
    )
    services = (
        f"{len(settings.outgoing_services)} configured (not changed by this workflow)"
        if settings.outgoing_services is not None and settings.outgoing_services
        else "none configured (not changed by this workflow)"
        if settings.outgoing_services == []
        else "not reported; not changed by this workflow"
    )
    metadata = (
        "; ".join(f"{key}: {value}" for key, value in sorted(settings.metadata.items()))
        if settings.metadata is not None and settings.metadata
        else "none"
        if settings.metadata == {}
        else "not reported"
    )
    recognition = (
        "; ".join(f"{key}: {value}" for key, value in sorted(settings.speech_recognition.items()))
        if settings.speech_recognition is not None and settings.speech_recognition
        else "none"
        if settings.speech_recognition == {}
        else "not reported"
    )
    return "\n".join((
        f"Preset: {details.name or '(unnamed)'}",
        f"UUID: {details.uuid}",
        f"Mode: {mode}",
        f"Algorithms: {algorithms}",
        f"Output files: {outputs}",
        f"Metadata: {metadata}",
        f"Speech recognition: {recognition}",
        f"Outgoing services: {services}",
        "",
        "Rename sends only the new name. Update sends only the confirmed algorithm/output "
        "fields; all other fields and outgoing services are left unchanged.",
    ))


def manage_presets(
    parent: wx.Window,
    token: str,
    choices: AuphonicChoices,
    presets: list[Preset],
    *,
    announce: Callable[[str], None],
    show_modal: Callable[[wx.Dialog, str], int] | None = None,
    task_manager: Any | None = None,
) -> list[Preset]:
    """Show the nested manager; no network calls occur until an action is pressed."""
    launcher = wx.Window.FindFocus()
    dialog = AuphonicPresetsDialog(
        parent,
        token,
        choices,
        presets,
        announce=announce,
        show_modal=show_modal,
        task_manager=task_manager,
    )
    try:
        result = (
            show_modal(dialog, TITLE)
            if show_modal is not None
            else show_modal_dialog(dialog, TITLE, announce=announce)
        )
        return (
            list(dialog._presets) if result == wx.ID_OK or result == wx.ID_CANCEL else list(presets)
        )
    finally:
        dialog.Destroy()
        if launcher is not None and launcher:
            launcher.SetFocus()
