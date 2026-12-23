"""Preferences > Winamp Keys: the keys QUILL Player does differently, Winamp's way.

The classic-skin table (:mod:`quill.ui.media.winamp_classic_table`) lists the
keys the Player deliberately answers differently from Winamp, each with its
reason. Some of those reasons are the family's rules, which a listener who
grew up on Winamp may reasonably not want -- so each of these can be switched
to Winamp's way, one by one, or all at once with "Use Winamp's keys wherever
they differ". The rest cannot, and the table says why (F1 is the family's
help key, Tab must move focus, and so on).

When a switch takes a key from a Player command, the command keeps a key: Undo
moves to Alt+Backspace and Add Bookmark to Ctrl+Alt+B, and their menu rows are
relabelled to say so, so the menu always shows what each key does now. The
other switches only change what a key does in one place (Ctrl+O in the
Playlist, Ctrl+S on the Audio page, Ctrl+A outside the Playlist, Up and Down
on a button), and the command they displace keeps its own key everywhere else.

Also here: Shift+V's fade length, and whether plain V fades too. Everything is
saved in the Player's own small file beside its sound card
(:data:`~quill.ui.media.output_device_apps.MEDIA_PLAYER_PREFS`), under the
names :data:`quill.core.media.config.MEDIA_DEFAULTS` reserves.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Final

from quill.core.media.config import MEDIA_DEFAULTS
from quill.core.media.fade import DEFAULT_FADE_SECONDS, FADE_SECONDS_CHOICES
from quill.ui.media.winamp_classic import EQUALIZER, PLAYLIST, WINDOW

__all__ = [
    "BUTTON",
    "FADE_ON_STOP_KEY",
    "FADE_SECONDS_KEY",
    "SWITCHES",
    "WINAMP_GROUP",
    "PlayerWinampSwitchesMixin",
    "Switch",
    "resolve_switch",
]

#: The Preferences box the switches sit in.
WINAMP_GROUP: Final = "Winamp Keys"

FADE_SECONDS_KEY: Final = "media_stop_fade_seconds"
FADE_ON_STOP_KEY: Final = "media_fade_on_stop"

#: A context beyond winamp_classic's: focus is on a button or a check box.
BUTTON: Final = "button"

#: Where Undo and Add Bookmark go when Ctrl+Z and Ctrl+B are Winamp's.
UNDO_MOVED_TO: Final = "Alt+Backspace"
BOOKMARK_MOVED_TO: Final = "Ctrl+Alt+B"


@dataclass(frozen=True)
class Switch:
    """One key that can do what Winamp does instead of what the Player does."""

    name: str  # short id: the table's ``switch`` and the tests use it
    pref: str  # the saved setting, a MEDIA_DEFAULTS key
    setting: str  # the settings-index key, for Find a setting
    label: str  # the Preferences row
    player_way: str
    winamp_way: str
    help_text: str  # the row's F1 help: what changes, and where the displaced command goes


SWITCHES: Final[tuple[Switch, ...]] = (
    Switch(
        "x_books",
        "media_winamp_x_restarts_books",
        "player.winamp_x",
        "X while a book is playing:",
        "Say Already playing (QUILL Player)",
        "Start it again (Winamp)",
        "X while a book is playing: QUILL Player leaves a playing book alone and "
        "says Already playing; Winamp starts it again from the top. Songs start "
        "again either way. Saved for next time.",
    ),
    Switch(
        "up_down",
        "media_winamp_up_down_volume",
        "player.winamp_up_down",
        "Up and Down on a button or check box:",
        "Move between controls (QUILL Player)",
        "Change the volume (Winamp)",
        "Up and Down on a button or check box: Winamp's Up and Down are the volume "
        "all over its main window. QUILL Player keeps them for moving, and uses "
        "them for the volume on the Deck only. Winamp's way makes them the volume "
        "on buttons and check boxes too; lists, trees, sliders and text still "
        "move. Ctrl+Up and Ctrl+Down are the volume everywhere either way. Saved "
        "for next time.",
    ),
    Switch(
        "ctrl_z",
        "media_winamp_ctrl_z",
        "player.winamp_ctrl_z",
        "Ctrl+Z:",
        "Undo in the Playlist (QUILL Player)",
        "Start of the playlist (Winamp)",
        "Ctrl+Z: QUILL Player's Ctrl+Z undoes the last change to the Playlist, as "
        "Undo does in every Microsoft app. Winamp's plays the first track. Choose "
        f"Winamp's way and Undo moves to {UNDO_MOVED_TO}, which the Playlist menu "
        "then shows. Saved for next time.",
    ),
    Switch(
        "ctrl_b",
        "media_winamp_ctrl_b",
        "player.winamp_ctrl_b",
        "Ctrl+B:",
        "Add Bookmark (QUILL Player)",
        "End of the playlist (Winamp)",
        "Ctrl+B: QUILL Player's Ctrl+B adds a bookmark. Winamp's plays the last "
        f"track. Choose Winamp's way and Add Bookmark moves to {BOOKMARK_MOVED_TO}, "
        "which the Bookmarks menu then shows. Saved for next time.",
    ),
    Switch(
        "ctrl_o",
        "media_winamp_ctrl_o",
        "player.winamp_ctrl_o",
        "Ctrl+O in the Playlist:",
        "Open File (QUILL Player)",
        "Open Playlist (Winamp)",
        "Ctrl+O in the Playlist: Winamp's playlist editor opens a playlist on "
        "Ctrl+O. QUILL Player opens a file there, as everywhere. Winamp's way "
        "changes the Playlist only: Open File keeps Ctrl+O everywhere else, and L. "
        "Open Playlist is also Ctrl+Alt+O. Saved for next time.",
    ),
    Switch(
        "ctrl_s",
        "media_winamp_ctrl_s",
        "player.winamp_ctrl_s",
        "Ctrl+S on the Audio page:",
        "Save Playlist (QUILL Player)",
        "Go to the equalizer preset (Winamp)",
        "Ctrl+S on the Audio page: Winamp's equalizer loads a preset on Ctrl+S. "
        "QUILL Player saves the Playlist there, as everywhere. Winamp's way "
        "changes the Audio page only: Save Playlist keeps Ctrl+S everywhere else. "
        "S on the Audio page goes to the preset either way. Saved for next time.",
    ),
    Switch(
        "ctrl_a",
        "media_winamp_ctrl_a",
        "player.winamp_ctrl_a",
        "Ctrl+A outside the Playlist:",
        "Select All in text (QUILL Player)",
        "Always on Top (Winamp)",
        "Ctrl+A outside the Playlist: Winamp's Ctrl+A keeps its window above the "
        "others. QUILL Player keeps Ctrl+A as Select All. Winamp's way makes "
        "Ctrl+A Always on Top everywhere but the Playlist and text you can type "
        "in, which still select all. Always on Top is also Ctrl+Shift+T. Saved "
        "for next time.",
    ),
)

_BY_NAME: Final = {switch.name: switch for switch in SWITCHES}


def resolve_switch(
    token: str,
    *,
    ctrl: bool = False,
    shift: bool = False,
    alt: bool = False,
    context: str = WINDOW,
    winamp: frozenset[str] = frozenset(),
) -> str | None:
    """The action a switched key runs, or None to leave the key alone.

    *winamp* names the switches set to Winamp's way. X is not here: it is a
    rule inside X's own handler (``_playing_a_book``), not another key.
    """
    chord = (token.upper(), bool(ctrl), bool(shift), bool(alt))
    if "ctrl_z" in winamp and chord == ("Z", True, False, False):
        return "start_of_playlist"
    if "ctrl_b" in winamp and chord == ("B", True, False, False):
        return "end_of_playlist"
    if "ctrl_o" in winamp and chord == ("O", True, False, False) and context == PLAYLIST:
        return "open_playlist"
    if "ctrl_s" in winamp and chord == ("S", True, False, False) and context == EQUALIZER:
        return "eq_presets"
    if "ctrl_a" in winamp and chord == ("A", True, False, False) and context != PLAYLIST:
        return "always_on_top"
    if "up_down" in winamp and context == BUTTON and chord[1:] == (False, False, False):
        return {"UP": "volume_up", "DOWN": "volume_down"}.get(chord[0])
    return None


def _pref(key: str) -> str:
    from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, read_device_pref

    return read_device_pref(MEDIA_PLAYER_PREFS, key).strip().lower()


def _save(key: str, value: str) -> bool:
    from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS, save_device_pref

    return save_device_pref(MEDIA_PLAYER_PREFS, key, value)


def saved_winamp_ways() -> frozenset[str]:
    """The switches saved as Winamp's way."""
    on = set()
    for switch in SWITCHES:
        raw = _pref(switch.pref)
        if raw in ("on", "true", "1") or (not raw and MEDIA_DEFAULTS.get(switch.pref)):
            on.add(switch.name)
    return frozenset(on)


def saved_fade_seconds() -> float:
    try:
        seconds = float(_pref(FADE_SECONDS_KEY) or MEDIA_DEFAULTS[FADE_SECONDS_KEY])
    except ValueError:
        return DEFAULT_FADE_SECONDS
    return seconds if seconds in FADE_SECONDS_CHOICES else DEFAULT_FADE_SECONDS


def saved_fade_on_stop() -> bool:
    raw = _pref(FADE_ON_STOP_KEY)
    if raw in ("on", "true", "1"):
        return True
    if raw in ("off", "false", "0"):
        return False
    return bool(MEDIA_DEFAULTS[FADE_ON_STOP_KEY])


def _focus_is_button() -> bool:
    import wx

    focused = wx.Window.FindFocus()
    kinds = tuple(
        kind
        for kind in (getattr(wx, name, None) for name in ("Button", "CheckBox", "ToggleButton"))
        if isinstance(kind, type)
    )
    return focused is not None and isinstance(focused, kinds)


class PlayerWinampSwitchesMixin:
    """Runs the switched keys, relabels the menus, and answers X and Shift+V."""

    _announce: Any
    _player: Any
    frame: Any

    def _winamp_ways(self) -> frozenset[str]:
        ways = getattr(self, "_winamp_ways_cache", None)
        if ways is None:
            ways = self._winamp_ways_cache = saved_winamp_ways()
        return ways

    def _winamp_switch_key(self, code: int, *, ctrl: bool, shift: bool, alt: bool) -> bool:
        """True when *code* was a key Preferences gave to Winamp, and it ran."""
        import wx

        from quill.ui.radio.winamp_keys import normalize_player_key_code

        ways = self._winamp_ways()
        if not ways:
            return False
        token = normalize_player_key_code(code, wx)
        if not token or self._winamp_focus_is_text_entry():  # type: ignore[attr-defined]
            return False
        context = BUTTON if _focus_is_button() else self._winamp_classic_context()  # type: ignore[attr-defined]
        if context == BUTTON and token not in ("UP", "DOWN"):
            context = WINDOW
        action = resolve_switch(
            token, ctrl=ctrl, shift=shift, alt=alt, context=context, winamp=ways
        )
        if action is None:
            return False
        self._run_switch_action(action)
        return True

    def _run_switch_action(self, action: str) -> None:
        if action in ("start_of_playlist", "end_of_playlist"):
            self._play_playlist_end(first=action == "start_of_playlist")
        elif action == "open_playlist":
            self._on_open_playlist(None)  # type: ignore[attr-defined]
        elif action == "eq_presets":
            self._focus_eq_presets()  # type: ignore[attr-defined]
        elif action == "always_on_top":
            from quill.apps.player_preferences import toggle_view

            toggle_view(self, "on_top", "_on_toggle_ontop")
        else:
            self._winamp_volume(up=action == "volume_up")  # type: ignore[attr-defined]

    def _play_playlist_end(self, *, first: bool) -> None:
        """Winamp's Ctrl+Z and Ctrl+B: play the first or the last track."""
        rows = getattr(self, "_playlist", [])
        if not rows:
            self._announce("The Playlist is empty.")
            return
        self._play_row(0 if first else len(rows) - 1)  # type: ignore[attr-defined]

    def _playing_a_book(self) -> bool:
        """X leaves a book alone -- unless Preferences says X is Winamp's."""
        if "x_books" in self._winamp_ways():
            return False
        return bool(super()._playing_a_book())  # type: ignore[misc]

    def _winamp_fade_seconds(self) -> float:
        return saved_fade_seconds()

    def _winamp_fade_on_stop(self) -> bool:
        return saved_fade_on_stop()

    def _undo_chord(self) -> str:
        """The key Undo answers to now, for "Ctrl+Z puts it back"."""
        return UNDO_MOVED_TO if "ctrl_z" in self._winamp_ways() else "Ctrl+Z"

    def _apply_winamp_switch_menus(self) -> None:
        """Relabel Undo and Add Bookmark to the key each answers to now."""
        bar = self.frame.GetMenuBar()
        ids = getattr(self, "_switch_menu_ids", {})
        if bar is None or not ids:
            return
        ways = self._winamp_ways()
        rows = {
            "undo": ("U&ndo", UNDO_MOVED_TO if "ctrl_z" in ways else "Ctrl+Z"),
            "add_bookmark": (
                "Add &Bookmark",
                BOOKMARK_MOVED_TO if "ctrl_b" in ways else "Ctrl+B",
            ),
        }
        for name, (label, key) in rows.items():
            if name in ids:
                bar.SetLabel(int(ids[name]), f"{label}\t{key}")

    def _set_winamp_ways(self, ways: frozenset[str]) -> None:
        """Preferences changed the Winamp Keys: save, relabel, and say what moved."""
        before = self._winamp_ways()
        for switch in SWITCHES:
            if (switch.name in ways) != (switch.name in before):
                _save(switch.pref, "on" if switch.name in ways else "off")
        self._winamp_ways_cache = frozenset(ways)
        self._apply_winamp_switch_menus()
        changed = sorted(ways ^ before, key=[s.name for s in SWITCHES].index)
        if not changed:
            return
        said = [
            f"{_BY_NAME[name].label.rstrip(':')} "
            f"{'Winamp' if name in ways else 'QUILL Player'}'s way"
            for name in changed
        ]
        moved = []
        if "ctrl_z" in changed:
            moved.append(f"Undo is {self._undo_chord()}")
        if "ctrl_b" in changed:
            moved.append(f"Add Bookmark is {BOOKMARK_MOVED_TO if 'ctrl_b' in ways else 'Ctrl+B'}")
        self._announce(". ".join([*said, *moved]) + ".")

    def _set_fade_prefs(self, seconds: float, on_stop: bool) -> None:
        """Preferences changed the fade: save it, and say the new length."""
        from quill.core.media.fade import fade_seconds_label

        if seconds != saved_fade_seconds():
            _save(FADE_SECONDS_KEY, f"{seconds:g}")
            self._announce(f"Shift+V fades out over {fade_seconds_label(seconds).lower()}.")
        if on_stop != saved_fade_on_stop():
            _save(FADE_ON_STOP_KEY, "on" if on_stop else "off")
            self._announce("V fades out too." if on_stop else "V stops at once.")
