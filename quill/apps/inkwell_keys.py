"""Quill Inkwell's system-wide keys: show/hide, Quick Insert, Expand Word and four more.

Test Expansion Here (IW-SR-1) types a test sentence where you are and says
whether it arrived intact; the Running key (IW-TXT-3) says whether Inkwell is
running and expanding; Copy Path and Copy Web Address (IW-SEL-4) copy the File
Explorer item or the browser address in front.

None is registered until the listener chooses it (questions.md 37b, option 3,
widened 2026-10-05): each old default was a menu key somewhere else in the
family, and a key registered system-wide silently wins over every one of them.
Every one is chosen on the **Keys** page of Preferences (Ctrl+, since
2026-12-28; they were File-menu rows before) through the one shared picker
(``quill/ui/show_hide_key_picker.py``) and refused by the same rules, and each
has a Clear button beside it. Somebody still on the old defaults is moved to
none and told once (``InkwellSettings.take_system_keys``).

Dictate Anywhere's key went with dictation itself on 2026-12-28: QUILL
Transcribe is the family's dictation app.
"""

from __future__ import annotations

import sys
from typing import Any

import wx

from quill.apps.inkwell_location import InkwellLocationMixin

__all__ = ["KEY_ROWS", "SHOW_HIDE", "InkwellKeysMixin"]

#: Hotkey ids for the two system-wide keys this app registers of its own
#: (the tray toggle's id belongs to AppShellFrame).
_QUICK_INSERT_HOTKEY_ID = 0x51A1
_EXPAND_NOW_HOTKEY_ID = 0x51A2
_TEST_EXPANSION_HOTKEY_ID = 0x51A3
_STATE_HOTKEY_ID = 0x51A4
_COPY_PATH_HOTKEY_ID = 0x51A5
_COPY_ADDRESS_HOTKEY_ID = 0x51A6

#: field -> (hotkey id, caption, what it does, its name, handler method).
_KEYS: dict[str, tuple[int, str, str, str, str]] = {
    "quick_insert_hotkey": (
        _QUICK_INSERT_HOTKEY_ID,
        "Quick Insert Key",
        "opens Quill Inkwell's Quick Insert",
        "Quick Insert",
        "open_quick_insert",
    ),
    "expand_now_hotkey": (
        _EXPAND_NOW_HOTKEY_ID,
        "Expand Word Key",
        "expands the word you just typed",
        "Expand Word",
        "expand_now",
    ),
    "test_expansion_hotkey": (
        _TEST_EXPANSION_HOTKEY_ID,
        "Test Expansion Key",
        "types a test sentence where you are and says whether it arrived intact",
        "Test Expansion Here",
        "test_expansion_here",
    ),
    "state_hotkey": (
        _STATE_HOTKEY_ID,
        "Running Key",
        "says whether Quill Inkwell is running and expanding",
        "Is Inkwell Running",
        "say_inkwell_state",
    ),
    # IW-SEL-4: where you are, copied (quill.apps.inkwell_location).
    "copy_path_hotkey": (
        _COPY_PATH_HOTKEY_ID,
        "Copy Path Key",
        "copies the full path of the item focused in File Explorer",
        "Copy Path",
        "copy_focused_path",
    ),
    "copy_address_hotkey": (
        _COPY_ADDRESS_HOTKEY_ID,
        "Copy Web Address Key",
        "copies the web address of the browser in front",
        "Copy Web Address",
        "copy_web_address",
    ),
}

#: The pseudo-field the show and hide key is known by on the Keys page.
SHOW_HIDE = "tray_hotkey"

#: The Keys page's rows, in order: (field, the label of its box, its name in
#: Title Case for the buttons, what it does).
KEY_ROWS: tuple[tuple[str, str, str, str], ...] = (
    (
        SHOW_HIDE,
        "&Show and hide key:",
        "Show and Hide Key",
        "Shows the Quill Inkwell window from any program, and hides it again.",
    ),
    (
        "quick_insert_hotkey",
        "&Quick Insert key:",
        "Quick Insert Key",
        "Opens Quick Insert from any program, to pick an abbreviation and type it "
        "where you were working.",
    ),
    (
        "expand_now_hotkey",
        "&Expand Word key:",
        "Expand Word Key",
        "Expands the word you just typed in any program, without waiting for a "
        "space or punctuation.",
    ),
    (
        "test_expansion_hotkey",
        "&Test Expansion key:",
        "Test Expansion Key",
        "Types a test sentence into the field you are in, reads it back and says "
        "whether it arrived intact, then takes it out again: how to find out a "
        "program needs pasting.",
    ),
    (
        "state_hotkey",
        "Inkwell &Running key:",
        "Running Key",
        "Says and brailles whether Quill Inkwell is running, and whether expansion "
        "is on, paused or off, from any program.",
    ),
    (
        "copy_path_hotkey",
        "Copy &path key:",
        "Copy Path Key",
        "In File Explorer, copies the full path of the focused file or folder, ready "
        "to paste into a message or an Open box.",
    ),
    (
        "copy_address_hotkey",
        "Copy web a&ddress key:",
        "Copy Web Address Key",
        "In a web browser, copies the address of the page you are on.",
    ),
    # IW-CMD-1: one key, then a letter (quill.apps.inkwell_prefix keeps it).
    (
        "prefix_key",
        "In&kwell key:",
        "Inkwell Key",
        "Press it, then a letter, to run an Inkwell command in any program: F1 after "
        "it lists the letters, and pressing it twice types the key itself. Any key or "
        "combination, such as F12 or the grave accent.",
    ),
)


class InkwellKeysMixin(InkwellLocationMixin):
    """On ``QuillInkwellFrame``: register, choose, clear and keep the keys."""

    _settings: Any
    _data_dir: Any
    frame: Any
    #: hotkey id -> the key registered under it now ("" for none).
    _inkwell_keys: dict[int, str]

    def _start_inkwell_keys(self) -> None:
        """At launch: migrate, register what was chosen, and say the once-only
        sentence if this launch moved somebody off the old defaults."""
        from quill.core.show_hide_keys import has_run_before

        try:
            ran_before = has_run_before(self._data_dir, "inkwell")
            chord, notice = self._settings.take_system_keys(self._data_dir, ran_before=ran_before)
        except Exception:  # noqa: BLE001 - a key must never stop the app opening
            chord, notice = self._settings.tray_hotkey, ""
        self._begin_show_hide_key(chord, notice)  # type: ignore[attr-defined]
        for field, (hotkey_id, _caption, _does, _name, handler) in _KEYS.items():
            self.frame.Bind(wx.EVT_HOTKEY, lambda _e, h=handler: getattr(self, h)(), id=hotkey_id)
            if getattr(self._settings, field):
                self._replace_global_hotkey(hotkey_id, getattr(self._settings, field))

    def say_inkwell_state(self) -> None:
        """The Running key (IW-TXT-3): "Quill Inkwell is running, expansion on"."""
        from quill.core.expansion.running_state import running_sentence

        self._announce(running_sentence(**self._running_facts()))  # type: ignore[attr-defined]

    def _running_facts(self) -> dict[str, bool]:
        """What the status line and the Running key both say, as facts."""
        hook = getattr(self, "_hook", None)
        return {
            "safe_mode": bool(getattr(self, "_safe_mode", False)),
            "enabled": bool(self._settings.expansion_enabled),
            "hook_installed": hook is not None and bool(getattr(hook, "installed", False)),
        }

    def _replace_global_hotkey(self, hotkey_id: int, chord: str) -> bool:
        """Swap the key registered under *hotkey_id* for *chord* ("" for none).

        False, with the old key back in place, when Windows will not give it --
        another program owns it, which is said rather than appearing to work.
        Failing to register must never stop the app from starting.
        """
        if not hasattr(self, "_inkwell_keys"):
            self._inkwell_keys = {}
        old = self._inkwell_keys.get(hotkey_id, "")
        if old:
            self._register_or_release(hotkey_id, "")
        if self._register_or_release(hotkey_id, chord):
            self._inkwell_keys[hotkey_id] = chord
            return True
        self._set_status(f"{chord} is already in use by another program.")  # type: ignore[attr-defined]
        if old:
            self._register_or_release(hotkey_id, old)
        return False

    def _register_or_release(self, hotkey_id: int, chord: str) -> bool:
        if not sys.platform.startswith("win"):
            return True
        try:
            if not chord:
                self.frame.UnregisterHotKey(hotkey_id)
                self._inkwell_keys[hotkey_id] = ""
                return True
            from quill.ui.tray_hotkey import parse_hotkey, register_system_hotkey

            parsed = parse_hotkey(wx, chord)
            return parsed is not None and register_system_hotkey(self.frame, hotkey_id, *parsed)
        except Exception:  # noqa: BLE001 - a denied key must never block startup
            return False

    def _own_keys(self, except_field: str) -> dict[str, str]:
        """Inkwell's other system-wide keys, which a new one may not equal."""
        keys: dict[str, str] = {}
        if except_field != SHOW_HIDE:
            keys["show and hide key"] = str(getattr(self, "_show_hide_key", "") or "")
        for field, (_id, caption, _does, _name, _handler) in _KEYS.items():
            if field != except_field:
                keys[caption.replace(" Key", " key")] = str(getattr(self._settings, field))
        return keys

    def inkwell_key(self, field: str) -> str:
        """The key chosen for *field* now ("" for none)."""
        if field == SHOW_HIDE:
            return str(getattr(self, "_show_hide_key", "") or "")
        return str(getattr(self._settings, field, "") or "")

    def choose_inkwell_key(self, field: str) -> None:
        """Choose one of the keys with the shared picker (Preferences, Keys)."""
        from quill.core.expansion.settings import save_settings
        from quill.ui.show_hide_key_picker import run_show_hide_key_command, run_system_key_command

        if field == SHOW_HIDE:
            run_show_hide_key_command(
                self, wx, app_id="inkwell", save=self._save_tray_hotkey, own=self._own_keys(field)
            )
            return
        hotkey_id, caption, does, name, _handler = _KEYS[field]

        def save(chord: str) -> None:
            setattr(self._settings, field, chord)
            save_settings(self._data_dir, self._settings)

        run_system_key_command(
            self,
            wx,
            app_id="inkwell",
            current=str(getattr(self._settings, field)),
            caption=caption,
            purpose=does,
            name=name,
            replace=lambda chord: self._replace_global_hotkey(hotkey_id, chord),
            save=save,
            own=self._own_keys(field),
        )

    def clear_inkwell_key(self, field: str) -> None:
        """Take a key away (Preferences, Keys, Clear). Says so, or that it had none."""
        from quill.core.expansion.settings import save_settings

        if field == SHOW_HIDE:
            if not self.inkwell_key(field):
                self._announce("Quill Inkwell already has no show and hide key.")  # type: ignore[attr-defined]
                return
            self._replace_tray_hotkey("")  # type: ignore[attr-defined]
            self._save_tray_hotkey("")
            self._announce("Quill Inkwell has no show and hide key now.")  # type: ignore[attr-defined]
            return
        hotkey_id, _caption, _does, name, _handler = _KEYS[field]
        if not self.inkwell_key(field):
            self._announce(f"{name} already has no key.")  # type: ignore[attr-defined]
            return
        self._replace_global_hotkey(hotkey_id, "")
        setattr(self._settings, field, "")
        save_settings(self._data_dir, self._settings)
        self._announce(f"{name} has no key now.")  # type: ignore[attr-defined]

    def _save_tray_hotkey(self, chord: str) -> None:
        from quill.core.expansion.settings import save_settings

        self._settings.tray_hotkey = chord
        save_settings(self._data_dir, self._settings)
