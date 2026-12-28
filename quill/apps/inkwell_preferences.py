"""Quill Inkwell's Preferences (Ctrl+,): every switch in one window, searchable.

Inkwell's settings were all real and all saved, but they lived as check marks
in the Options menu, where nothing could search them and a screen-reader user
had to walk the menu to learn what was there (qc.md X-01). Every app in the
family answers Ctrl+, with Preferences and a *Find a setting* field; this is
Inkwell's. The menu rows stay -- they are the quick way -- and both routes
change the same saved values, so the check marks are kept true here.

Rows are keyed to :data:`quill.core.app_settings_index.INKWELL_SETTINGS`, so
the search matches the words people use ("tray", "startup", "clipboard"),
not only the label. Split out of :mod:`quill.apps.inkwell` under GATE-11.
"""

from __future__ import annotations

from typing import Any

from quill.core.app_settings_index import INKWELL_SETTINGS

__all__ = ["InkwellStartupMixin", "open_preferences"]


class InkwellStartupMixin:
    """Start with Windows and the Options switches: read and set (moved here under GATE-11)."""

    def _launch_at_startup_enabled(self) -> bool:
        try:
            from quill.platform.windows import inkwell_startup

            return bool(inkwell_startup.is_launch_at_startup_enabled())
        except Exception:  # noqa: BLE001
            return False

    def _set_launch_at_startup(self, enabled: bool) -> None:
        try:
            from quill.platform.windows import inkwell_startup

            inkwell_startup.set_launch_at_startup(enabled)
        except Exception:  # noqa: BLE001
            self._announce("Could not change the Windows startup setting.")  # type: ignore[attr-defined]
            return
        self._announce(  # type: ignore[attr-defined]
            "Quill Inkwell will start with Windows."
            if enabled
            else "Quill Inkwell will not start with Windows."
        )

    def _present_at_launch(self) -> None:
        """Show the window, or come up in the tray: --window beats the saved
        Start Minimized to the Tray option, and --tray is a login launch."""
        from quill.ui.startup_launch import present_at_launch, starts_in_tray

        present_at_launch(
            self,
            "Quill Inkwell",
            in_tray=starts_in_tray(self._settings.start_in_tray),  # type: ignore[attr-defined]
            to_tray=self.toggle_window_to_tray,  # type: ignore[attr-defined]
            say=self._announce,  # type: ignore[attr-defined]
            focus=self._focus_initial_control,  # type: ignore[attr-defined]
        )

    def _set_start_minimized_at_windows_startup(self, enabled: bool) -> None:
        from quill.platform.windows import inkwell_startup

        saved = inkwell_startup.set_start_minimized_at_startup(enabled)
        if not saved:
            menu_bar = self.frame.GetMenuBar()  # type: ignore[attr-defined]
            item_id = getattr(self, "_startup_minimized_item_id", None)
            if menu_bar is not None and item_id is not None:
                menu_bar.Check(int(item_id), inkwell_startup.start_minimized_at_startup())
            self._announce("Windows did not allow the start-minimized setting to change.")  # type: ignore[attr-defined]
            return
        menu_bar = self.frame.GetMenuBar()  # type: ignore[attr-defined]
        item_id = getattr(self, "_startup_minimized_item_id", None)
        if menu_bar is not None and item_id is not None:
            menu_bar.Check(int(item_id), enabled)
        self._announce(  # type: ignore[attr-defined]
            "Quill Inkwell will start minimized to the tray when Windows starts."
            if enabled
            else "Quill Inkwell will start with its window open when Windows starts."
        )

    # The Options menu's switches, saved off the UI path (moved here under GATE-11
    # when File > Back Up and Restore Family Settings arrived in inkwell.py).

    def _set_pref(self, name: str, value: bool) -> None:
        setattr(self._settings, name, value)  # type: ignore[attr-defined]
        self._preference_saver.queue(self._settings)  # type: ignore[attr-defined]

    def _set_injection_mode(self, paste: bool) -> None:
        self._settings.injection_mode = "paste" if paste else "type"  # type: ignore[attr-defined]
        self._preference_saver.queue(self._settings)  # type: ignore[attr-defined]
        self._announce(  # type: ignore[attr-defined]
            "Expansions offer Copy Replacement or Cancel. Nothing is pasted automatically."
            if paste
            else "Expansions are typed; the clipboard is never touched."
        )


def open_preferences(host: Any) -> None:
    """Options > Preferences (Ctrl+,)."""
    from quill.ui import ai_task_notify, app_sounds
    from quill.ui.app_preferences_dialog import (
        PreferenceAction,
        PreferenceCheckbox,
        PreferencesDialog,
    )

    settings = host._settings
    startup = host._launch_at_startup_enabled()
    dialog = PreferencesDialog(
        host.frame,
        app_title="Quill Inkwell",
        checkboxes=[
            PreferenceCheckbox(
                "&Expand in other applications",
                "Expand in other applications. Off pauses expansion everywhere "
                "but QUILL; your abbreviations are kept.",
                bool(settings.expansion_enabled),
                key="inkwell.expansion_enabled",
            ),
            PreferenceCheckbox(
                "Start Quill Inkwell with &Windows",
                "Start Quill Inkwell with Windows, in the tray, so expansion is "
                "ready when you sign in.",
                startup,
                key="inkwell.start_with_windows",
            ),
            PreferenceCheckbox(
                "Start &minimized to the tray",
                "Start minimized to the tray: open with no window, only the tray icon.",
                bool(settings.start_in_tray),
                key="inkwell.start_in_tray",
            ),
            PreferenceCheckbox(
                "&Close button keeps expanding",
                "Close button keeps expanding: closing the window leaves Inkwell "
                "running in the tray. Off, closing exits.",
                bool(settings.close_to_tray),
                key="inkwell.close_to_tray",
            ),
            PreferenceCheckbox(
                "Offer to copy for &pasting",
                "Offer to copy for pasting: choose Copy Replacement to paste it yourself, or "
                "Cancel to leave what you typed and your clipboard unchanged.",
                settings.injection_mode == "paste",
                key="inkwell.paste",
            ),
            PreferenceCheckbox(
                "&Announce every expansion",
                "Announce every expansion with a short spoken confirmation.",
                bool(settings.announce_expansions),
                key="inkwell.announce_expansions",
            ),
        ],
        actions=[
            PreferenceAction(
                "E&xcluded Applications...",
                "Excluded Applications: programs where expansion never runs, on "
                "top of the password managers that are always left alone. Opens now.",
                host.edit_exclusions,
                key="inkwell.excluded_processes",
            ),
            app_sounds.preference_action(host, key=app_sounds.SETTING_KEY),
            ai_task_notify.preference_action(host),
        ],
        announce_cb=host._announce,
        declared=list(INKWELL_SETTINGS),
    )
    result = dialog.show()
    if result is None:
        return
    (expand, start_windows, start_tray, close_tray, paste, announce), _c, _t = result
    # Each setter that changes something says so; the quiet ones are gathered
    # into one sentence, so a save is never silent and never says a thing twice.
    quiet_changes = 0
    if expand != bool(settings.expansion_enabled):
        host.set_expansion_enabled(expand)
    if start_windows != startup:
        host._set_launch_at_startup(start_windows)
    if paste != (settings.injection_mode == "paste"):
        host._set_injection_mode(paste)
    for name, value in (
        ("start_in_tray", start_tray),
        ("close_to_tray", close_tray),
        ("announce_expansions", announce),
    ):
        if value != bool(getattr(settings, name)):
            host._set_pref(name, value)
            quiet_changes += 1
    _sync_menu(host)
    if quiet_changes:
        host._announce("Preferences saved.")


def _sync_menu(host: Any) -> None:
    """Keep the Abbreviations and Options check marks true to the saved values."""
    bar = host.frame.GetMenuBar()
    if bar is None:
        return
    settings = host._settings
    for attribute, value in (
        ("_pause_item_id", settings.expansion_enabled),
        ("_startup_item_id", host._launch_at_startup_enabled()),
        ("_start_tray_item_id", settings.start_in_tray),
        ("_close_tray_item_id", settings.close_to_tray),
        ("_paste_item_id", settings.injection_mode == "paste"),
        ("_announce_item_id", settings.announce_expansions),
    ):
        item_id = getattr(host, attribute, None)
        if item_id is not None:
            bar.Check(int(item_id), bool(value))
