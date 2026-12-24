"""Winamp's classic-skin keys in QUILL Player: the whole table, and the keys it adds.

QUILL Player is played "on the keys Winamp taught", so
:mod:`quill.ui.media.winamp_classic_table` holds the classic skin's documented
shortcut list, key by key, with what QUILL Player does for each -- the same, a
second key for the same command, deliberately different (with the reason), or
nothing because the Player has no such feature. This module binds the keys the
shared map lacks. ``tests/unit/apps/test_player_winamp_classic.py`` pins every row
against the real window, so a swap like the one the owner found on 2026-12-23
(R was Shuffle and S was Repeat, the reverse of Winamp) fails the build.

* https://rahulnagar.blogspot.com/2008/09/winamp-shortcuts-keys.html (the
  classic list, window by window, as Winamp 5 shipped it);
* https://defkey.com/winamp-shortcuts;
* https://tutorialtactic.com/blog/winamp-shortcut-keys/ (the only one with
  Ctrl+Z and Ctrl+B, start and end of the playlist);
* https://docs.webamp.org/docs/features/hotkeys/ (Webamp's reimplementation
  of the classic skin's keys).

The keys this adds beyond :mod:`quill.ui.radio.winamp_keys` are resolved by
:func:`resolve_classic`, wx-free; :class:`WinampClassicMixin` runs them from
the frame's key hook before the shared map.
"""

from __future__ import annotations

from typing import Any, Final

__all__ = ["WinampClassicMixin", "resolve_classic"]

# -- the keys this module adds --------------------------------------------------

#: Where focus is, as the hook sees it.
WINDOW, DECK, PLAYLIST, EQUALIZER = "window", "deck", "playlist", "equalizer"

_BAND_UP_KEYS: Final = "1234567890"
_BAND_DOWN_KEYS: Final = "QWERTYUIOP"

#: Anywhere in the main window: (token, ctrl, shift, alt) -> action.
_ANYWHERE: Final[dict[tuple[str, bool, bool, bool], str]] = {
    # Winamp's Ctrl+T; plain T (the shared map's key for it) still works.
    ("T", True, False, False): "toggle_time",
    # Winamp's Ctrl+P; Ctrl+, is the family's Preferences key and stays (rule 5).
    ("P", True, False, False): "preferences",
    # Winamp's "New (clear) playlist"; Ctrl+Shift+Delete stays, and Ctrl+Z undoes.
    ("N", True, False, False): "clear_playlist",
    ("NUM0", True, False, False): "open_location",  # Ctrl+L's numpad twin
    ("F4", True, False, False): "close_pane",  # close (hide) the editor you are in
}

#: In the Playlist, Winamp's playlist editor: L adds rather than opens.
_IN_PLAYLIST: Final[dict[tuple[str, bool, bool, bool], str]] = {
    ("L", False, False, False): "add_files",
    ("NUM0", False, False, False): "add_files",
    ("L", False, True, False): "add_folder",
    ("A", True, False, False): "select_all",  # Microsoft's key too (rule 1)
    ("I", True, False, False): "invert_selection",
    ("NUMDECIMAL", False, False, False): "jump_to_file",
}

#: On the Deck and elsewhere outside the Playlist.
_OUTSIDE_PLAYLIST: Final[dict[tuple[str, bool, bool, bool], str]] = {
    ("INSERT", False, False, False): "open_folder",  # Winamp: open or play a directory
}

_ON_DECK: Final[dict[tuple[str, bool, bool, bool], str]] = {
    ("NUMDECIMAL", False, False, False): "jump_to_file",
}


def resolve_classic(
    token: str, *, ctrl: bool = False, shift: bool = False, alt: bool = False, context: str = WINDOW
) -> str | None:
    """The classic key's action in *context*, or None for the shared map to try."""
    chord = (token.upper(), bool(ctrl), bool(shift), bool(alt))
    if context == EQUALIZER and chord[0] == "BACKQUOTE" and not (ctrl or alt):
        return "eq_boost_down" if shift else "eq_boost_up"  # Volume boost, a step
    if context == EQUALIZER and not (ctrl or shift or alt):
        key = chord[0]
        if len(key) == 1 and key in _BAND_UP_KEYS:
            return f"eq_up_{_BAND_UP_KEYS.index(key)}"
        if len(key) == 1 and key in _BAND_DOWN_KEYS:
            return f"eq_down_{_BAND_DOWN_KEYS.index(key)}"
        if key == "S":
            return "eq_presets"
        if key == "N":
            return "eq_toggle"  # the equalizer off, keeping the bands; N again, on
    if chord in _ANYWHERE:
        return _ANYWHERE[chord]
    if context == PLAYLIST:
        return _IN_PLAYLIST.get(chord)
    if context == DECK and chord in _ON_DECK:
        return _ON_DECK[chord]
    return _OUTSIDE_PLAYLIST.get(chord)


# -- in the window ---------------------------------------------------------------


class WinampClassicMixin:
    """Runs :func:`resolve_classic` from the frame's key hook."""

    _announce: Any

    def _winamp_classic_context(self) -> str:
        import wx

        focused = wx.Window.FindFocus()
        panel = getattr(self, "_dsp_panel", None)
        if (
            panel is not None
            and focused is not None
            and (focused is panel or panel.IsDescendant(focused))
        ):
            return EQUALIZER
        if self._winamp_in_playlist():  # type: ignore[attr-defined]
            return PLAYLIST
        if self._winamp_on_deck():  # type: ignore[attr-defined]
            return DECK
        return WINDOW

    def _winamp_classic_key(self, code: int, *, ctrl: bool, shift: bool, alt: bool) -> bool:
        """True when *code* was one of the classic keys this module adds, and ran."""
        import wx

        from quill.ui.radio.winamp_keys import normalize_player_key_code

        if code == getattr(wx, "WXK_INSERT", -1):
            token = "INSERT"
        elif code == getattr(wx, "WXK_F4", -1):
            token = "F4"
        elif code == getattr(wx, "WXK_NUMPAD_DECIMAL", -1):
            token = "NUMDECIMAL"
        else:
            token = normalize_player_key_code(code, wx)
        if not token or self._winamp_focus_is_text_entry():  # type: ignore[attr-defined]
            return False
        action = resolve_classic(
            token, ctrl=ctrl, shift=shift, alt=alt, context=self._winamp_classic_context()
        )
        if action is None:
            return False
        self._run_classic_action(action)
        return True

    def _run_classic_action(self, action: str) -> None:
        from quill.ui.radio import winamp_keys as wk

        if action.startswith(("eq_up_", "eq_down_")):
            self._nudge_band(int(action.rsplit("_", 1)[1]), 1 if "_up_" in action else -1)
            return
        host = self._winamp_host_call  # type: ignore[attr-defined]
        handlers = {
            "toggle_time": lambda: self._run_winamp_action(wk.ACTION_TOGGLE_TIME),  # type: ignore[attr-defined]
            "jump_to_file": lambda: self._run_winamp_action(wk.ACTION_JUMP_TO_FILE),  # type: ignore[attr-defined]
            "open_folder": lambda: self._run_winamp_action(wk.ACTION_OPEN_FOLDER),  # type: ignore[attr-defined]
            "preferences": self._classic_preferences,
            "clear_playlist": lambda: host("_on_playlist_clear"),
            "open_location": lambda: host("_on_open_location"),
            "add_files": lambda: host("_on_playlist_add_files"),
            "add_folder": lambda: host("_on_playlist_add_folder"),
            "select_all": lambda: host("_on_playlist_select_all"),
            "invert_selection": self._invert_playlist_selection,
            "eq_presets": self._focus_eq_presets,
            "eq_toggle": lambda: self._eq_say("toggle_equalizer"),
            "eq_boost_up": lambda: self._eq_say("step_boost", 1),
            "eq_boost_down": lambda: self._eq_say("step_boost", -1),
            "close_pane": self._close_pane,
        }
        handlers[action]()

    def _classic_preferences(self) -> None:
        from quill.apps.player_preferences import open_preferences

        open_preferences(self)

    def _invert_playlist_selection(self) -> None:
        view = getattr(self, "_playlist_view", None)
        if view is None:
            return
        chosen = set()
        row = view.GetFirstSelected()
        while row != -1:
            chosen.add(row)
            row = view.GetNextSelected(row)
        rest = [row for row in range(view.GetItemCount()) if row not in chosen]
        view.select_rows(rest)
        self._announce(f"{len(rest)} selected")

    def _nudge_band(self, index: int, step: int) -> None:
        panel = getattr(self, "_dsp_panel", None)
        if panel is None:
            return
        said = panel.nudge_band(index, step)
        if said:
            self._announce(said)

    def _eq_say(self, method: str, *args: int) -> None:
        """Run one of the equalizer page's own keys and say what it changed."""
        panel = getattr(self, "_dsp_panel", None)
        if panel is not None:
            self._announce(getattr(panel, method)(*args))

    def _focus_eq_presets(self) -> None:
        panel = getattr(self, "_dsp_panel", None)
        if panel is not None:
            panel.focus_presets()

    def _close_pane(self) -> None:
        """Ctrl+F4: hide the editor focus is in -- the Playlist, or the tabs."""
        context = self._winamp_classic_context()
        if context == PLAYLIST:
            self._on_toggle_playlist()  # type: ignore[attr-defined]
            return
        if context == EQUALIZER or self._focus_in_tabs():
            self._on_toggle_tabs()  # type: ignore[attr-defined]
            return
        self._announce("Ctrl+F4 hides the Playlist or the tabs, from inside them.")

    def _focus_in_tabs(self) -> bool:
        import wx

        notebook = getattr(self, "_notebook", None)
        focused = wx.Window.FindFocus()
        return bool(
            notebook is not None
            and notebook.IsShown()
            and focused is not None
            and (focused is notebook or notebook.IsDescendant(focused))
        )
