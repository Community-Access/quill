"""Quill Converter's Preferences (Ctrl+,): the family's door to its settings.

Every other app in the family answers Ctrl+, with a Preferences window whose
first field is *Find a setting*; Converter had neither (qc.md X-01). Most of
what Converter can be set to do is on its main window, in the same place as
the job it shapes, and stays there -- a second copy of the format list in
another window would be two places to set up one conversion. So this window
holds the two app-level switches that until now lived only in menus, the
Auphonic (beta) switch with where Auphonic results are saved and how large an
upload may be (:mod:`quill.apps.converter_auphonic_storage`), and its
search reaches everything else through the declarative index in
:mod:`quill.core.app_settings_index`: choose *Bit rate* and Preferences
closes, Advanced Options is shown if it was hidden, focus lands on Bit rate,
and you hear where it was.

Split from :mod:`quill.apps.converter` (GATE-11: that module is at its cap).
"""

from __future__ import annotations

from typing import Any

from quill.apps import converter_auphonic_storage
from quill.core.app_settings_index import CONVERTER_SETTINGS
from quill.core.settings_finder import SettingEntry, moved_to

__all__ = ["go_to_setting", "open_preferences", "set_auphonic_beta", "set_open_when_done"]

#: Main-window settings -> the attribute holding the control.
_MAIN_CONTROLS = {
    "converter.format": "_format",
    "converter.preset": "_preset",
    "converter.effect": "_effect",
    "converter.chapters": "_chapters",
    "converter.dest_dir": "_dest",
}

#: Settings inside the Custom Effects window, which opens on its own focus.
_EFFECTS_WINDOW = frozenset({"converter.custom_effects", "converter.trim"})


def open_preferences(host: Any) -> None:
    """File > Preferences (Ctrl+,)."""
    from quill.ui import ai_task_notify, app_sounds
    from quill.ui.app_preferences_dialog import PreferenceCheckbox, PreferencesDialog

    settings = host._settings
    window: list[Any] = []  # the dialog, once built, for the Auphonic folder button
    auphonic_choices, auphonic_texts, auphonic_actions = converter_auphonic_storage.rows(
        host, window
    )
    dialog = PreferencesDialog(
        host.frame,
        app_title="Quill Converter",
        checkboxes=[
            PreferenceCheckbox(
                "&Open the output folder when a conversion finishes",
                "Open the output folder when a conversion finishes. The same "
                "switch as Convert, Open Output Folder When Done.",
                bool(settings.open_folder_when_done),
                key="converter.open_folder_when_done",
            ),
            PreferenceCheckbox(
                "&Show Advanced Options in the main window",
                "Show Advanced Options in the main window: bit rate, sample "
                "rate, channels and the rest. The same switch as View, Advanced Options.",
                bool(settings.show_advanced),
                key="converter.show_advanced",
            ),
            PreferenceCheckbox(
                "&Auphonic (beta)",
                "Auphonic (beta): send the queue's sound files to your own "
                "Auphonic account to be post-produced online. Off unless you "
                "check it. Checked, the Convert menu gains Process with Auphonic, "
                "Auphonic Work Waiting, Auphonic Production History and Auphonic "
                "Account, with their keys, straight away. Unchecked, they are "
                "hidden, and your stored token, history and waiting work are kept.",
                bool(settings.auphonic_beta),
                group=converter_auphonic_storage.GROUP,
                key="converter.auphonic_beta",
            ),
        ],
        choices=auphonic_choices,
        texts=auphonic_texts,
        actions=[
            app_sounds.preference_action(host, key=app_sounds.SETTING_KEY),
            ai_task_notify.preference_action(host),
            *auphonic_actions,
        ],
        announce_cb=host._announce,
        declared=[*CONVERTER_SETTINGS, *converter_auphonic_storage.SETTINGS],
        go_elsewhere=lambda entry: go_to_setting(host, entry),
    )
    window.append(dialog)
    result = dialog.show()
    if result is None:
        return
    (open_when_done, show_advanced, auphonic), chosen, typed = result
    # Only what changed is applied, and each change says itself; an OK that
    # changed nothing says nothing, because nothing happened.
    if open_when_done != bool(settings.open_folder_when_done):
        set_open_when_done(host, open_when_done)
        _check_menu(host, "_open_when_done_item", open_when_done)
    if show_advanced != bool(settings.show_advanced):
        host.set_advanced_visible(show_advanced)
        _check_menu(host, "_advanced_item", show_advanced)
        host._announce("Advanced Options shown." if show_advanced else "Advanced Options hidden.")
    if auphonic != bool(settings.auphonic_beta):
        set_auphonic_beta(host, auphonic)
    converter_auphonic_storage.apply(host, chosen, typed)


def set_open_when_done(host: Any, value: bool) -> None:
    """Convert > Open Output Folder When Done (Ctrl+Shift+W), and its Preferences box."""
    host._settings.open_folder_when_done = bool(value)
    host._remember()
    host._announce(
        "The output folder opens when a conversion finishes."
        if value
        else "The output folder no longer opens by itself."
    )


def set_auphonic_beta(host: Any, value: bool) -> None:
    """Preferences, Auphonic (beta): show or hide every Auphonic row at once.

    Only the switch changes. The token in the credential store, Production
    History and the waiting work stay exactly as they were, to be there again
    the moment it is checked.
    """
    from quill.apps.converter_menu import show_auphonic_rows

    host._settings.auphonic_beta = bool(value)
    host._remember()
    show_auphonic_rows(host)
    host._announce(
        "Auphonic is on. Process with Auphonic and its other rows are in the Convert menu."
        if value
        else "Auphonic is off. Its rows are hidden; your token and history are kept."
    )


def _check_menu(host: Any, attribute: str, value: bool) -> None:
    item_id = getattr(host, attribute, None)
    bar = host.frame.GetMenuBar()
    if item_id is not None and bar is not None:
        bar.Check(int(item_id), bool(value))


def go_to_setting(host: Any, entry: SettingEntry) -> None:
    """Carry focus to a setting outside Preferences, then say where it is."""
    if entry.key in _EFFECTS_WINDOW:
        # A window: the reader says its title, and the window focuses itself.
        host._on_custom_effects(None)
        return
    control = _main_window_control(host, entry)
    if control is None:
        return
    if not control.IsEnabled():
        host._announce(f"{entry.label} is unavailable in this build.")
        return
    control.SetFocus()
    host._announce(moved_to(entry))


def _main_window_control(host: Any, entry: SettingEntry) -> Any:
    attribute = _MAIN_CONTROLS.get(entry.key)
    if attribute is not None:
        return getattr(host, attribute, None)
    field = entry.key.removeprefix("converter.")
    if field == "recurse" or field in getattr(host, "_advanced_choices", {}):
        if not host._settings.show_advanced:
            from quill.apps import converter_advanced

            converter_advanced.reveal_for_navigation(host)
        if field == "recurse":
            return host._recurse
        return host._advanced_choices[field][0]
    return None
