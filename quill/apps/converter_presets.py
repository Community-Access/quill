"""Save, load and remove named local Converter recipes."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

import wx

from quill.core import converter_presets, converter_settings
from quill.core.audio.formats import is_video_format
from quill.core.audio.presets import preset_choices
from quill.core.storage import StoreUnreadableError
from quill.ui.dialog_contract import apply_modal_ids

_TITLE = "Conversion presets"


def _failure(host: Any, error: Exception) -> None:
    host._show_message_box(f"Could not use the conversion presets: {error}", _TITLE)


def _store(host: Any) -> converter_presets.PresetStore:
    return converter_presets.PresetStore(converter_settings.settings_path().parent)


def save(host: Any) -> None:
    """Save the current conversion choices, without the queue or destination."""
    focus = wx.Window.FindFocus()
    try:
        with wx.TextEntryDialog(
            host.frame,
            "Name this conversion preset. Its format, effects and advanced settings are saved; "
            "the queue and output folder are not.",
            "Save conversion preset",
        ) as dialog:
            apply_modal_ids(dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_CANCEL)
            if host._show_modal_dialog(dialog, "Save conversion preset") != wx.ID_OK:
                return
            name = dialog.GetValue().strip()
    finally:
        if focus:
            focus.SetFocus()
    host._remember()
    try:
        _store(host).save(name, host._settings)
    except (OSError, ValueError, StoreUnreadableError) as error:
        _failure(host, error)
        return
    host._announce(f"Conversion preset {name} saved.")


def _choose(host: Any, title: str) -> converter_presets.SavedPreset | None:
    try:
        presets = _store(host).load()
    except (OSError, ValueError, StoreUnreadableError) as error:
        _failure(host, error)
        return None
    if not presets:
        host._announce("No saved conversion presets. Save your current settings first.")
        return None
    focus = wx.Window.FindFocus()
    try:
        with wx.SingleChoiceDialog(
            host.frame, "Choose a saved conversion preset:", title, [p.name for p in presets]
        ) as dialog:
            apply_modal_ids(dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_CANCEL)
            if host._show_modal_dialog(dialog, title) != wx.ID_OK:
                return None
            index = dialog.GetSelection()
    finally:
        if focus:
            focus.SetFocus()
    return presets[index] if 0 <= index < len(presets) else None


def _restore(host: Any, saved: converter_presets.SavedPreset) -> None:
    settings = converter_settings.ConverterSettings.from_json(saved.settings)
    if settings.fmt not in host._formats:
        raise ValueError(f"{settings.fmt.upper()} output is not available on this computer.")
    kind = "video" if is_video_format(settings.fmt) else "audio"
    preset = settings.video_preset if kind == "video" else settings.audio_preset
    if preset not in dict(preset_choices(kind)):
        raise ValueError("The saved built-in preset is no longer available.")
    if settings.effect not in host._effect_ids or settings.chapters not in host._chapter_ids:
        raise ValueError("The saved effects or chapter choice is no longer available.")
    for field, (control, table) in host._advanced_choices.items():
        selected = str(getattr(settings, field))
        values = [str(value) for value, _label in table]
        if selected not in values:
            raise ValueError(f"The saved {field.replace('_', ' ')} choice is no longer available.")
        if field == "adv_polish" and selected and not control.IsEnabled():
            raise ValueError("The saved broadcast polish engine is not available on this computer.")

    for field in saved.settings:
        setattr(host._settings, field, deepcopy(getattr(settings, field)))
    host._restore_choices()
    for field, (control, table) in host._advanced_choices.items():
        values = [str(value) for value, _label in table]
        control.SetSelection(values.index(str(getattr(settings, field))))
    host._recurse.SetValue(settings.recurse)
    host._remember()


def load(host: Any) -> None:
    selected = _choose(host, "Load conversion preset")
    if selected is None:
        return
    try:
        _restore(host, selected)
    except ValueError as error:
        _failure(host, error)
        return
    host._announce(f"Conversion preset {selected.name} loaded. {host.describe_choices()}.")


def delete(host: Any) -> None:
    selected = _choose(host, "Delete conversion preset")
    if selected is None:
        return
    answer = host._show_message_box(
        f"Delete the saved conversion preset {selected.name}? This does not delete any files.",
        _TITLE,
        wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
    )
    if answer not in (wx.YES, wx.ID_YES):
        return
    try:
        _store(host).delete(selected.name)
    except (OSError, ValueError, StoreUnreadableError) as error:
        _failure(host, error)
        return
    host._announce(f"Conversion preset {selected.name} deleted.")
