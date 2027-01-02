"""The clipboard history's system-wide keys: taken while it is on, given back when not.

* **Only while the history is on.** :meth:`_register_clipboard_keys` releases
  every clipboard key and, when the history is on, registers
  ``service.key_bindings()``: paste recent (Alt+Shift+1 to Alt+Shift+8 by
  default), the clip slots and the rest, each as the person chose it on the
  Keys page of Preferences.
* **The clash check covers the family, not only Windows** (IW-CLIP-6). A key
  QUILL's or QUILL Lite's own keymap binds (QUILL has Alt+Shift+9 and
  Alt+Shift+0) is not registered, because a system-wide key would take it from
  the editor; a key Windows refuses is held by another program. Both are said
  the same generic way -- "another program is already using that key" --
  because Windows never says which program, and guessing would be worse.
* **Ctrl+V only during a run.** Paste in Order holds Ctrl+V system-wide from
  its start until its last entry is pasted (or it is stopped), and append
  mode with clear-after-paste holds it while both are on. It is released for
  the moment of every paste Inkwell makes itself, because the transaction's
  own Ctrl+V has to reach the program.

wx is the frame's; the decisions are in
:mod:`quill.core.clipboard_history.presentation`.
"""

from __future__ import annotations

import sys
from typing import Any

import wx

from quill.core.clipboard_history import commands, presentation
from quill.core.clipboard_history.keys import ANOTHER_PROGRAM, ClashKind, KeyClash

__all__ = ["CTRL_V_HOTKEY_ID", "InkwellClipboardKeysMixin", "hotkey_id_for"]

#: The clipboard commands' hotkey ids: one per command, in the label table's order.
_FIRST_HOTKEY_ID = 0x5200
_COMMAND_IDS: dict[str, int] = {
    command: _FIRST_HOTKEY_ID + index for index, command in enumerate(commands.COMMAND_LABELS)
}
#: Ctrl+V's id while a Paste in Order run (or append mode's clearing) holds it.
CTRL_V_HOTKEY_ID = 0x52F0


def hotkey_id_for(command: str) -> int:
    return _COMMAND_IDS[command]


def _register(frame: Any, hotkey_id: int, chord: str) -> bool:
    """Ask Windows for *chord*; True when it gave it (always True off Windows)."""
    if not sys.platform.startswith("win"):
        return True
    from quill.ui.tray_hotkey import parse_hotkey, register_system_hotkey

    parsed = parse_hotkey(wx, chord)
    if parsed is None:
        return False
    try:
        return bool(register_system_hotkey(frame, hotkey_id, *parsed))
    except Exception:  # noqa: BLE001 - a refused key must never stop the app
        return False


def _release(frame: Any, hotkey_id: int) -> None:
    if not sys.platform.startswith("win"):
        return
    try:
        frame.UnregisterHotKey(hotkey_id)
    except Exception:  # noqa: BLE001 - nothing was held
        pass


class InkwellClipboardKeysMixin:
    """Register, release and check the clipboard history's keys."""

    frame: Any
    _clip_service: Any
    #: command -> the chord registered for it now.
    _clip_keys: dict[str, str]
    #: The keys that could not be set at the last registration, and why.
    _clip_clashes: list[KeyClash]
    _ctrl_v_held: bool = False

    def _register_clipboard_keys(self) -> list[KeyClash]:
        """Take the keys the history should hold now; the ones that were refused."""
        self._release_clipboard_keys(keep_ctrl_v=True)
        service = self._clip_service
        clashes: list[KeyClash] = []
        if service is None or not service.config.enabled:
            self._clip_clashes = clashes
            return clashes
        for command, chord in service.key_bindings().items():
            label = commands.COMMAND_LABELS.get(command, command)
            if presentation.taken_by_family(chord) or not _register(
                self.frame, hotkey_id_for(command), chord
            ):
                sentence = f"{chord} for {label}: {ANOTHER_PROGRAM}."
                clashes.append(KeyClash(command, chord, ClashKind.ANOTHER_PROGRAM, sentence))
                continue
            self._clip_keys[command] = chord
            self.frame.Bind(
                wx.EVT_HOTKEY,
                lambda _e, c=command: self.run_clipboard_command(c),
                id=hotkey_id_for(command),
            )
        self._clip_clashes = clashes
        return clashes

    def _release_clipboard_keys(self, *, keep_ctrl_v: bool = False) -> None:
        """Give back every clipboard key Inkwell holds (and Ctrl+V unless kept)."""
        held = getattr(self, "_clip_keys", None) or {}
        for command in list(held):
            _release(self.frame, hotkey_id_for(command))
            try:
                self.frame.Unbind(wx.EVT_HOTKEY, id=hotkey_id_for(command))
            except Exception:  # noqa: BLE001
                pass
        self._clip_keys = {}
        if not keep_ctrl_v:
            self._release_ctrl_v()

    def clipboard_key_clashes(self) -> list[KeyClash]:
        """The keys not set at the last registration (the Keys page lists them)."""
        return list(getattr(self, "_clip_clashes", []))

    # -- Ctrl+V ------------------------------------------------------------- #

    def _sync_ctrl_v(self) -> None:
        """Hold Ctrl+V exactly while a run or append mode's clearing needs it."""
        service = self._clip_service
        wanted = service is not None and presentation.ctrl_v_wanted(
            sequence_active=service.paste_in_order_active,
            append_on=service.append_mode_on,
            clear_after_paste=service.config.clear_after_paste,
        )
        if wanted and not self._ctrl_v_held:
            if _register(self.frame, CTRL_V_HOTKEY_ID, "Ctrl+V"):
                self._ctrl_v_held = True
                self.frame.Bind(wx.EVT_HOTKEY, lambda _e: self._on_ctrl_v(), id=CTRL_V_HOTKEY_ID)
            else:
                self._announce(f"Ctrl+V: {ANOTHER_PROGRAM}.")  # type: ignore[attr-defined]
        elif not wanted:
            self._release_ctrl_v()

    def _release_ctrl_v(self) -> None:
        if self._ctrl_v_held:
            _release(self.frame, CTRL_V_HOTKEY_ID)
            self._ctrl_v_held = False

    def _on_ctrl_v(self) -> None:  # the clipboard mixin's
        raise NotImplementedError

    # -- the commands behind the keys -------------------------------------- #

    def run_clipboard_command(self, command: str) -> None:
        """One clipboard command by its id (a key, or the Keys page's test)."""
        if command.startswith("clipboard.paste_recent_"):
            self.paste_recent(int(command.rsplit("_", 1)[1]))  # type: ignore[attr-defined]
        elif command.startswith("clipboard.slot_"):
            action, number = command.removeprefix("clipboard.slot_").split("_")
            getattr(self, f"{action}_slot")(int(number))
        else:
            handler = {
                "clipboard.paste_next_marked": "paste_next_marked",
                "clipboard.speak": "speak_clipboard",
                "clipboard.clear": "clear_clipboard",
                "clipboard.toggle_append": "toggle_append_mode",
            }.get(command)
            if handler is not None:
                getattr(self, handler)()

    # -- choosing a key (Preferences, Keys) -------------------------------- #

    def choose_clipboard_key(self, command: str) -> None:
        """Choose *command*'s key with the family's picker and its checks."""
        from quill.ui.show_hide_key_picker import run_system_key_command

        service = self._clip_service
        if service is None:
            self._announce("The clipboard tools are not available here.")  # type: ignore[attr-defined]
            return
        label = commands.COMMAND_LABELS[command]
        current = commands.key_bindings(service.config, live_only=False).get(command, "")

        def replace(chord: str) -> bool:
            if not service.config.enabled or not chord:
                return True  # registered when the history is turned on
            _release(self.frame, hotkey_id_for(command))
            if presentation.taken_by_family(chord):
                return False
            if _register(self.frame, hotkey_id_for(command), chord):
                _release(self.frame, hotkey_id_for(command))  # registered again below
                return True
            if current:
                _register(self.frame, hotkey_id_for(command), current)
            return False

        def save(chord: str) -> None:
            service.update_config(_with_key(service.config, command, chord))
            self._register_clipboard_keys()

        run_system_key_command(
            self,
            wx,
            app_id="inkwell",
            current=current,
            caption=label,
            purpose=label[:1].lower() + label[1:],
            name=label,
            replace=replace,
            save=save,
            own={
                **self._own_keys(""),  # type: ignore[attr-defined]
                **{
                    f"key to {commands.COMMAND_LABELS[other].lower()}": chord
                    for other, chord in commands.key_bindings(
                        service.config, live_only=False
                    ).items()
                    if other != command
                },
            },
        )

    def clear_clipboard_key(self, command: str) -> None:
        service = self._clip_service
        label = commands.COMMAND_LABELS.get(command, command)
        if service is None:
            return
        if not commands.key_bindings(service.config, live_only=False).get(command):
            self._announce(f"{label} already has no key.")  # type: ignore[attr-defined]
            return
        service.update_config(_with_key(service.config, command, ""))
        self._register_clipboard_keys()
        self._announce(f"{label} has no key now.")  # type: ignore[attr-defined]


def _with_key(config: Any, command: str, chord: str) -> Any:
    """*config* with *command*'s key set to *chord*."""
    if command.startswith("clipboard.paste_recent_"):
        keys = list(config.recent_keys)
        keys[int(command.rsplit("_", 1)[1]) - 1] = chord
        return config.with_changes(recent_keys=tuple(keys))
    if command.startswith("clipboard.slot_"):
        action, number = command.removeprefix("clipboard.slot_").split("_")
        field = f"slot_{action}_keys"
        keys = list(getattr(config, field))
        keys[int(number) - 1] = chord
        return config.with_changes(**{field: tuple(keys)})
    field = {
        "clipboard.paste_next_marked": "paste_next_marked_key",
        "clipboard.speak": "speak_clipboard_key",
        "clipboard.clear": "clear_clipboard_key",
        "clipboard.toggle_append": "append_mode_key",
    }[command]
    return config.with_changes(**{field: chord})
