"""Quill Inkwell's Preferences (Ctrl+,): every setting, in categories, searchable.

Inkwell's settings were all real and all saved, but they lived as check marks
in the Options menu, where nothing could search them and a screen-reader user
had to walk the menu to learn what was there (qc.md X-01). Since 2026-12-28
they live only here, in categories -- General, Expansion, Excluded
Applications, Sound and Speech, Clipboard, Keys
(:mod:`quill.apps.inkwell_preference_pages`, :mod:`quill.apps.inkwell_clipboard_prefs`)
-- and the menus keep commands. The one exception is **Expand in Other
Applications** (Abbreviations, Ctrl+Shift+E): pausing is something people do,
so it is a command as well as a setting, and its check mark is kept true here.

Rows are keyed to :data:`quill.core.app_settings_index.INKWELL_SETTINGS`, so
the search matches the words people use ("tray", "startup", "clipboard"),
not only the label. Split out of :mod:`quill.apps.inkwell` under GATE-11.
"""

from __future__ import annotations

from typing import Any

from quill.apps.inkwell_clipboard_prefs import apply_clipboard_page, build_clipboard_page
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

        if not inkwell_startup.set_start_minimized_at_startup(enabled):
            self._announce("Windows did not allow the start-minimized setting to change.")  # type: ignore[attr-defined]
            return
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


def _start_minimized_row() -> tuple[bool, bool]:
    """``(available, on)`` for Start minimized to the tray when Windows starts.

    Not on offer off Windows or in a portable copy, which must leave nothing
    behind on the computer it visits.
    """
    try:
        from quill.platform.windows import inkwell_startup

        available = bool(inkwell_startup.is_windows() and not inkwell_startup.running_portable())
        return available, bool(available and inkwell_startup.start_minimized_at_startup())
    except Exception:  # noqa: BLE001
        return False, False


def open_preferences(host: Any, category: str = "") -> None:
    """Tools > Preferences (Ctrl+,), on *category* or on the page last open."""
    from quill.apps import inkwell_preference_pages as pages
    from quill.ui import ai_task_notify, app_sounds
    from quill.ui.app_preferences_dialog import PreferencesDialog

    settings = host._settings
    startup = host._launch_at_startup_enabled()
    minimized_available, minimized = _start_minimized_row()
    editors: list[Any] = []
    key_boxes: dict[str, Any] = {}
    clipboard: list[Any] = []
    builders = {
        pages.EXCLUDED: pages.build_excluded(
            list(settings.excluded_processes), host._announce, editors.append
        ),
        pages.KEYS: pages.build_keys(host, key_boxes.__setitem__),
        pages.CLIPBOARD: build_clipboard_page(host, clipboard.append),
    }
    dialog = PreferencesDialog(
        host.frame,
        app_title="Quill Inkwell",
        categories=pages.categories(builders),
        initial_category=category or str(getattr(settings, "preferences_category", "") or ""),
        checkboxes=pages.place(_checkboxes(settings, startup, minimized_available, minimized)),
        choices=pages.place([_time_style_choice(settings)]),
        actions=pages.place([
            app_sounds.preference_action(host, key=app_sounds.SETTING_KEY),
            ai_task_notify.preference_action(host),
        ]),
        announce_cb=host._announce,
        declared=list(INKWELL_SETTINGS),
    )
    _declare_page_controls(dialog, editors, key_boxes)
    dialog.controls_by_key.update(clipboard[0].controls() if clipboard else {})
    result = dialog.show()
    _remember_category(host, str(getattr(dialog, "category", "") or ""))
    if result is None:
        return
    values, choices, _texts = result
    start_windows, start_minimized, start_tray, close_tray, expand, paste, announce, sound = values
    # Each setter that changes something says so; the quiet ones are gathered
    # into one sentence, so a save is never silent and never says a thing twice.
    quiet_changes = 0
    if expand != bool(settings.expansion_enabled):
        host.set_expansion_enabled(expand)
    if start_windows != startup:
        host._set_launch_at_startup(start_windows)
    if minimized_available and start_minimized != minimized:
        host._set_start_minimized_at_windows_startup(start_minimized)
    if paste != (settings.injection_mode == "paste"):
        host._set_injection_mode(paste)
    for name, value in (
        ("start_in_tray", start_tray),
        ("close_to_tray", close_tray),
        ("announce_expansions", announce),
        ("play_expansion_sound", sound),
    ):
        if value != bool(getattr(settings, name)):
            host._set_pref(name, value)
            quiet_changes += 1
    style = _time_style_from(choices)
    if style and style != settings.plain_time_style:
        settings.plain_time_style = style
        host._preference_saver.queue(settings)
        quiet_changes += 1
    if editors and editors[0].names != sorted(settings.excluded_processes):
        settings.excluded_processes = list(editors[0].names)
        host._preference_saver.queue(settings)
        quiet_changes += 1
    quiet_changes += apply_clipboard_page(host, clipboard[0] if clipboard else None)
    _sync_menu(host)
    if quiet_changes:
        host._announce("Preferences saved.")


def _checkboxes(settings: Any, startup: bool, minimized_available: bool, minimized: bool) -> list:
    """The check boxes, in the order :func:`open_preferences` unpacks them."""
    from quill.ui.app_preferences_dialog import PreferenceCheckbox

    return [
        PreferenceCheckbox(
            "Start Quill Inkwell with &Windows",
            "Start Quill Inkwell with Windows, so expansion is ready when you sign in.",
            startup,
            key="inkwell.start_with_windows",
        ),
        PreferenceCheckbox(
            "Start minimized to the tray w&hen Windows starts",
            "Start minimized to the tray when Windows starts: when you sign in, "
            "Quill Inkwell starts with only its tray icon. Not offered in a portable "
            "copy, which changes nothing on the computer it visits.",
            minimized,
            enabled=minimized_available,
            key="inkwell.start_minimized_at_startup",
        ),
        PreferenceCheckbox(
            "Start &minimized to the tray",
            "Start minimized to the tray: whenever Quill Inkwell starts, it opens "
            "with no window, only its tray icon.",
            bool(settings.start_in_tray),
            key="inkwell.start_in_tray",
        ),
        PreferenceCheckbox(
            "&Close button keeps Quill Inkwell running",
            "Close button keeps Quill Inkwell running: closing the window leaves "
            "Inkwell expanding from the tray. Off, closing the window exits. Exit in "
            "the File menu always exits.",
            bool(settings.close_to_tray),
            key="inkwell.close_to_tray",
        ),
        PreferenceCheckbox(
            "&Expand abbreviations in other applications",
            "Expand abbreviations in other applications. Off pauses expansion "
            "everywhere except QUILL's own editor; your abbreviations are kept. Also "
            "Abbreviations, Expand in Other Applications, Ctrl+Shift+E.",
            bool(settings.expansion_enabled),
            key="inkwell.expansion_enabled",
        ),
        PreferenceCheckbox(
            "&Offer a copy to paste instead of typing",
            "Offer a copy to paste instead of typing: after an abbreviation, choose "
            "Copy Replacement and paste it yourself, or Cancel to leave what you "
            "typed and your clipboard as they were. For the few programs that ignore "
            "typed keys. Off, Inkwell types and never touches the clipboard.",
            settings.injection_mode == "paste",
            key="inkwell.paste",
        ),
        PreferenceCheckbox(
            "&Announce every expansion",
            "Announce every expansion: say a short confirmation, such as Expanded "
            "to and the start of the text. Off by default, because the screen "
            "reader usually reads what appeared.",
            bool(settings.announce_expansions),
            key="inkwell.announce_expansions",
        ),
        PreferenceCheckbox(
            "&Play a sound when text expands",
            "Play a sound when text expands: a short, soft sound after each "
            "expansion. An abbreviation set to always or never play a sound keeps "
            "its own choice. On by default.",
            bool(getattr(settings, "play_expansion_sound", True)),
            key="inkwell.play_expansion_sound",
        ),
    ]


#: Plain time code types: each style, as the Expansion page words it.
_TIME_STYLE_LABELS: tuple[tuple[str, str], ...] = (
    ("as_before", "As before (abbreviations 12-hour, snippets 24-hour)"),
    ("12-hour", "12-hour, like 2:30 PM"),
    ("24-hour", "24-hour, like 14:30"),
    ("windows", "Windows time format"),
)


def _time_style_choice(settings: Any) -> Any:
    """The Expansion page's time style: what a bare ${time} code types."""
    from quill.ui.app_preferences_dialog import PreferenceChoice

    styles = [style for style, _label in _TIME_STYLE_LABELS]
    current = str(getattr(settings, "plain_time_style", "as_before") or "as_before")
    return PreferenceChoice(
        "Plain &time code types",
        "Plain time code types: what a time code with no style of its own types, in "
        "abbreviations and snippets alike. As before keeps abbreviations 12-hour, like "
        "2:30 PM, and snippets 24-hour, like 14:30; or choose 12-hour, 24-hour, or the "
        "short time format set in Windows. A time code that names its style keeps it.",
        [label for _style, label in _TIME_STYLE_LABELS],
        styles.index(current) if current in styles else 0,
        key="inkwell.plain_time_style",
    )


def _time_style_from(choices: Any) -> str:
    """The style the choice ended on, or "" when there is no answer."""
    try:
        index = int(list(choices)[0])
    except (IndexError, TypeError, ValueError):
        return ""
    return _TIME_STYLE_LABELS[index][0] if 0 <= index < len(_TIME_STYLE_LABELS) else ""


def _declare_page_controls(dialog: Any, editors: list[Any], key_boxes: dict[str, Any]) -> None:
    """Find a setting reaches the controls the two drawn pages made."""
    if editors:
        dialog.controls_by_key["inkwell.excluded_processes"] = editors[0].list
    for field, box in key_boxes.items():
        dialog.controls_by_key[f"inkwell.{field}"] = box


def _remember_category(host: Any, name: str) -> None:
    """Open on *name* next time. Silent: a convenience, not a setting."""
    settings = host._settings
    if name and name != getattr(settings, "preferences_category", ""):
        settings.preferences_category = name
        host._preference_saver.queue(settings)


def _sync_menu(host: Any) -> None:
    """Keep Abbreviations > Expand in Other Applications true to the saved value."""
    bar = host.frame.GetMenuBar()
    item_id = getattr(host, "_pause_item_id", None)
    if bar is not None and item_id is not None:
        bar.Check(int(item_id), bool(host._settings.expansion_enabled))
