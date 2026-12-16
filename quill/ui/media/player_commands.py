"""Player commands shared by the palette, global keys and tray.

Only the specific transport and report operations below can run unseen.
Every other global key can request a visible confirmation, never an edit.
No method name, item id, argument or callback is read from user settings.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from types import SimpleNamespace
from typing import Any

from quill.ui import menu_palette
from quill.ui.radio import winamp_keys as wk


@dataclass(frozen=True, slots=True)
class PlayerCommand:
    key: str
    path: str
    label: str
    shortcut: str
    invoke: Callable[[], None]
    reason: str
    confirm: bool = False
    enabled: bool = True
    checked: bool | None = None

    def row(self, index: int) -> menu_palette.MenuRow:
        key = f", {self.shortcut}" if self.shortcut else ""
        return menu_palette.MenuRow(
            index,
            self.path,
            self.label + key,
            self.checked is not None,
            bool(self.checked),
            self.enabled,
        )

    @property
    def title(self) -> str:
        return f"{self.label} ({self.path})"


_REPORT = "Only reports current playback."
_PLAY = "Controls listening or playback order without editing a file."
_VIEW = "Changes the listening display or level."
_CONFIRM = "Shows Player and asks before running this command."
# Stable IDs from the same maps as the Deck, excluding open and jump windows.
# Group by the reason a global key may perform this operation in the background.
BACKGROUND = {
    **dict.fromkeys(
        (
            "play",
            "pause",
            "play_pause",
            "stop",
            "stop_fade",
            "previous",
            "next",
            "back_10_tracks",
            "forward_10_tracks",
            "back_5",
            "forward_5",
            "back_30",
            "forward_30",
            "stop_after_current",
            "shuffle",
            "repeat",
            "to_start",
            "to_end",
            "previous_chapter",
            "next_chapter",
            "player_skip_back",
            "player_skip_forward",
            "resume_last",
            *(f"percent_{percent}" for percent in range(0, 100, 10)),
        ),
        _PLAY,
    ),
    **dict.fromkeys(
        (
            "volume_up",
            "volume_down",
            "toggle_time",
            "speed_up",
            "speed_down",
            "speed_normal",
            "mute",
        ),
        _VIEW,
    ),
    **dict.fromkeys(("where_am_i", "total_length", "time_at_speed", "say_playing"), _REPORT),
}

# An accelerator is not a durable ID. A label may have its key reassigned.
_MENU_ACTIONS = {
    "Play": {
        "Play": "play",
        "Pause": "pause",
        "Stop": "stop",
        "Stop with Fade": "stop_fade",
        "Stop After Current": "stop_after_current",
        "Previous Track": "previous",
        "Next Track": "next",
        "Shuffle": "shuffle",
        "Repeat": "repeat",
        "Jump to Time": "jump_to_time",
        "Jump to File": "jump_to_file",
    },
    "File": {"Open File": "open", "Open Folder as Book": "open_folder"},
    "File > Recent": {"Resume the Last Item": "resume_last"},
    "Sound": {
        "Volume Up": "volume_up",
        "Volume Down": "volume_down",
        "Mute or Unmute": "mute",
        "Faster": "speed_up",
        "Slower": "speed_down",
    },
    "Navigation": {
        "Where Am I?": "where_am_i",
        "Time Left at This Speed": "time_at_speed",
        "Skip Back": "player_skip_back",
        "Skip Forward": "player_skip_forward",
        "Previous Chapter": "previous_chapter",
        "Next Chapter": "next_chapter",
    },
    "View": {"Elapsed or Remaining Time": "toggle_time"},
}


# Keys scoped to a control cannot be accelerators on the main window.
_CONTEXT_KEYS = {
    ("File > Clips", "Mark Start"): "[",
    ("File > Clips", "Mark End"): "]",
    ("File > Clips", "Preview Clip"): "P",
    ("Navigation > Chapter Edits", "Insert at Current Position"): "Insert",
    ("Navigation > Chapter Edits", "Rename"): "F2",
    ("Navigation > Chapter Edits", "Delete"): "Delete",
    ("Navigation > Chapter Edits", "Undo"): "Ctrl+Z",
    ("Navigation > Chapter Edits", "Redo"): "Ctrl+Y",
    ("Navigation > Chapter Edits", "Save Chapters"): "Ctrl+S",
}


def _say(host: Any) -> None:
    name, value = host._deck_describe()
    host._announce(f"{name}. {value}." if host._player.has_media() else "Nothing is playing.")


def _extra_actions(host: Any) -> list[PlayerCommand]:
    """Include the commands otherwise available only on a focused control."""

    def action(
        key: str, label: str, chord: str, fn: Callable[[], None], path: str = "Deck"
    ) -> PlayerCommand:
        return PlayerCommand(
            key, path, label, chord, fn, BACKGROUND.get(key, _CONFIRM), key not in BACKGROUND
        )

    result = [
        action("say_playing", "Say What's Playing", "", lambda: _say(host)),
        action(
            "resume_last",
            "Resume the Last Item",
            "Ctrl+Alt+Shift+L",
            lambda: host._resume_last(),
            "File > Recent",
        ),
        action("mute", "Mute or Unmute", "Ctrl+M", lambda: host._player.toggle_mute(), "Sound"),
        action("help", "Context Help", "F1", lambda: host._player_help(), "Help"),
        action(
            "clip_earlier",
            "Mark start a quarter second earlier",
            "Alt+[",
            lambda: host._mark_clip("start", nudge=True),
        ),
        action(
            "clip_later",
            "Mark end a quarter second later",
            "Alt+]",
            lambda: host._mark_clip("end", nudge=True),
        ),
        action(
            "play_chapter",
            "Play from selected chapter",
            "Enter",
            lambda: host._on_chapter_activate(
                SimpleNamespace(GetItem=host._chapter_tree.GetSelection)
            ),
            "Chapters",
        ),
        action(
            "play_bookmark",
            "Play from selected bookmark",
            "Enter",
            lambda: host._on_bookmark_activate(host._bookmarks_list),
            "Bookmarks",
        ),
    ]
    for name, delta, chord in (
        ("earlier", -250, "Alt+Up"),
        ("later", 250, "Alt+Down"),
        ("much_earlier", -5000, "Alt+Page Up"),
        ("much_later", 5000, "Alt+Page Down"),
    ):
        amount = "five seconds" if abs(delta) == 5000 else "a quarter second"
        result.append(
            action(
                "chapter_" + name,
                f"Move chapter {amount} " + ("earlier" if delta < 0 else "later"),
                chord,
                lambda d=delta: host._edit_chapter("move", d),
                "Chapters",
            )
        )
    for key, label, chord in (
        ("play_row", "Play selected row", "Enter"),
        ("row_info", "File Info for selected row", "Alt+3"),
        ("show_folder", "Show in Folder", ""),
        ("row_effects", "Effects for This Item", ""),
        ("row_speed", "Speed for This Item", ""),
        ("cut", "Cut", "Ctrl+X"),
        ("paste_after", "Paste After", "Ctrl+V"),
        ("paste_before", "Paste Before", "Ctrl+Shift+V"),
        ("select_all", "Select All", "Ctrl+A"),
        ("toggle_row", "Toggle selection", "Space"),
        ("say_selection", "Read selection", "/"),
        ("cancel_cut", "Cancel Cut", "Escape"),
    ):
        result.append(
            action(key, label, chord, lambda k=key: _row_action(host, k), "Playlist or Up Next")
        )
    return result


def _row_action(host: Any, key: str) -> None:
    side = host._list_side()
    if side not in ("playlist", "up_next"):
        host._announce("Focus the Playlist or Up Next first.")
        return
    if key in ("row_info", "show_folder") and side != "playlist":
        host._announce("Select a file in the Playlist first.")
        return
    if key == "cancel_cut":
        if not host._cancel_cut():
            host._announce("Nothing is cut.")
        return
    if key.startswith("paste_"):
        host._on_paste(after=key == "paste_after")
        return
    if key == "select_all":
        host._on_list_select_all()
        return
    if key == "toggle_row":
        host._toggle_focused_row(side)
        return
    if key == "say_selection":
        host._say_selection(side)
        return
    rows = host._rows_of(side)
    if not rows:
        host._announce(host._nothing_selected(side))
        return
    row = rows[0]
    if key == "play_row":
        if side == "playlist":
            host._play_row(row)
        else:
            host._play_up_next_row(row)
    elif key == "row_info":
        host._on_row_file_info()
    elif key == "show_folder":
        host._show_row_in_folder(row)
    elif key == "row_effects":
        host._row_effects(side, row)
    elif key == "row_speed":
        host._set_row_speed(side, row)
    elif key == "cut":
        host._on_cut()


def _deck_shortcuts() -> dict[str, str]:
    result = {}
    for mapping in (wk._MAP, wk._PLAYER_MAP, wk._DECK_MAP):
        for (name, ctrl, shift, alt), action in mapping.items():
            key = {"BACK": "Backspace", "PAGEUP": "Page Up", "PAGEDOWN": "Page Down"}.get(
                name, name.title()
            )
            if action not in result:
                result[action] = (
                    ("Ctrl+" if ctrl else "")
                    + ("Alt+" if alt else "")
                    + ("Shift+" if shift else "")
                    + key
                )
    for num, action in wk._NUMPAD_MAP.items():
        result.setdefault(action, "Numpad " + num[-1])
    return result


def _run_menu(host: Any, row: menu_palette.MenuRow) -> None:
    bar = host.frame.GetMenuBar()
    item = bar.FindItemById(row.item_id) if bar else None
    if not item or not item.IsEnabled():
        host._announce(f"{row.label} is unavailable now.")
        return
    # Plugin menus bind on their menu, so a frame-only event would never run.
    if row.path.startswith("Plugins ("):
        import wx

        event = wx.CommandEvent(wx.wxEVT_MENU, row.item_id)
        event.SetEventObject(item.GetMenu())
        if not item.GetMenu().ProcessEvent(event):
            host._announce(f"{row.label} is unavailable now.")
        return
    menu_palette._run(host, row)


def catalogue(host: Any) -> dict[str, PlayerCommand]:
    """Use the current bar. No stale menu references or extension callables."""
    shortcuts = _deck_shortcuts()
    commands = {}
    for key, label in (wk.ACTION_LABELS | wk.DECK_ACTION_LABELS).items():
        commands[key] = PlayerCommand(
            key,
            "Deck",
            label,
            shortcuts[key],
            lambda action=key: host._run_winamp_action(action),
            BACKGROUND.get(key, _CONFIRM),
            key not in BACKGROUND,
        )
    commands.update({action.key: action for action in _extra_actions(host)})
    bar = host.frame.GetMenuBar()
    if not bar:
        return commands
    duplicates = set()
    for row in menu_palette.menu_rows(bar):
        # The Windows menu lists open windows, not stable Player commands.
        if row.path.split(" > ")[0] not in {
            "File",
            "Play",
            "Sound",
            "Playlist",
            "Navigation",
            "View",
            "AI",
            "Help",
            "Plugins (J)",
        }:
            continue
        label = "Repeat" if row.path == "Play" and row.label.startswith("Repeat:") else row.label
        known = _MENU_ACTIONS.get(row.path, {}).get(label)
        item = bar.FindItemById(row.item_id)
        if not item:
            continue
        shortcut = item.GetItemLabel().partition("\t")[2] or _CONTEXT_KEYS.get(
            (row.path, label), ""
        )
        if known:
            base = commands[known]
            handler, reason, confirm = base.invoke, base.reason, base.confirm
            key = known
        else:
            identity = (
                getattr(host, "_player_plugin_keys", {}).get(row.item_id, "")
                if row.path == "Plugins (J)"
                else ""
            )
            signature = f"{row.path}\0{label}\0{identity}"
            key = "ask_" + hashlib.sha256(signature.encode()).hexdigest()[:32]
            if key in commands or key in duplicates:
                # Never let a same-named extension inherit somebody else's key.
                duplicates.add(key)
                commands.pop(key, None)
                continue
            handler = partial(_run_menu, host, row)
            reason, confirm = _CONFIRM, True
        commands[key] = PlayerCommand(
            key,
            row.path,
            row.label,
            shortcut or shortcuts.get(key, ""),
            handler,
            reason,
            confirm,
            row.enabled,
            row.checked if row.checkable else None,
        )
    return commands


def run(host: Any, key: str, *, global_press: bool = False) -> None:
    """Resolve again after the picker and after a global-key confirmation."""
    action = catalogue(host).get(key)
    if not action or not action.enabled:
        host._announce("That Player command is unavailable now.")
        return
    if global_press and action.confirm:
        import wx

        host._restore_from_tray()
        answer = host._show_message_box(
            f"Run {action.title} in Player?",
            "Run Player Command",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        )
        if answer != wx.YES:
            return
        current = catalogue(host).get(key)
        if not current or not current.enabled or current.title != action.title:
            host._announce("The command changed. Choose it again.")
            return
        action = current
    action.invoke()


def open_palette(host: Any) -> None:
    commands = [action for action in catalogue(host).values() if action.label != menu_palette.TITLE]
    rows = [action.row(index) for index, action in enumerate(commands)]

    def activate(owner: Any, row: menu_palette.MenuRow) -> None:
        run(owner, commands[row.item_id].key)

    menu_palette.open_menu_palette(host, rows=rows, activate=activate)
