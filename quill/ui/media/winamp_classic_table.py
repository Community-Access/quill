"""Winamp's classic-skin shortcut list, key by key, against QUILL Player.

Every row is one documented key: what Winamp does, what the Player does, and
whether that is the same, the same with a second key, deliberately different
(with the reason, citing the family rule where one decides it), or nothing
because the Player has no such feature. The user guide prints
:func:`classic_table_markdown`, and ``tests/unit/apps/test_player_winamp_classic.py``
drives every row's *check* against the real window.

**Sources.** Winamp's own list shipped in its help (the About box's "Shortcut
keys" page) and is no longer online. The table follows the copies of it that
are, checked against each other on 2026-12-23:

* https://rahulnagar.blogspot.com/2008/09/winamp-shortcuts-keys.html (the
  classic list, window by window, as Winamp 5 shipped it);
* https://defkey.com/winamp-shortcuts;
* https://tutorialtactic.com/blog/winamp-shortcut-keys/ (the only one with
  Ctrl+Z and Ctrl+B, start and end of the playlist);
* https://docs.webamp.org/docs/features/hotkeys/ (Webamp's reimplementation
  of the classic skin's keys).

Pure data; no wx.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Final

from quill.ui.media.winamp_classic import DECK, EQUALIZER, PLAYLIST, WINDOW

__all__ = ["CLASSIC_KEYS", "SOURCES", "ClassicKey", "classic_table_markdown"]

SOURCES: Final = (
    "https://rahulnagar.blogspot.com/2008/09/winamp-shortcuts-keys.html",
    "https://defkey.com/winamp-shortcuts",
    "https://tutorialtactic.com/blog/winamp-shortcut-keys/",
    "https://docs.webamp.org/docs/features/hotkeys/",
)

# -- the whole classic table ------------------------------------------------------


@dataclass(frozen=True)
class ClassicKey:
    """One documented classic-skin key and what QUILL Player does with it.

    *verdict* is ``same`` (Player does what Winamp does on this key), ``alias``
    (this key and Player's own both do it), ``different`` (deliberately; *note*
    says why) or ``none`` (Player has no such feature).

    A ``different`` row either names a *switch* (Preferences > Winamp Keys can
    give the key Winamp's way) or says why it is *fixed*.

    *check* is how the test proves the Player half: ``("key", token, ctrl,
    shift, alt, context, action)`` for a key the hook resolves, ``("menu",
    label)`` for a menu row whose shown key is *key*, or ``()`` when there is
    nothing to drive.
    """

    window: str
    key: str
    winamp: str
    player: str
    verdict: str
    note: str = ""
    check: tuple[Any, ...] = ()
    #: The Preferences > Winamp Keys switch that gives this key Winamp's way,
    #: and the check for that way (as *check*), from
    #: :mod:`quill.apps.player_winamp_switches`.
    switch: str = ""
    winamp_check: tuple[Any, ...] = ()
    #: Why a ``different`` row cannot be switched to Winamp's way.
    fixed: str = ""


def _k(token: str, action: str, *, ctrl=False, shift=False, alt=False, context=WINDOW):  # type: ignore[no-untyped-def]
    return ("key", token, ctrl, shift, alt, context, action)


def _m(label: str) -> tuple[str, str]:
    return ("menu", label)


_MAIN = "Main window"
_LIST = "Playlist editor"
_EQ = "Equalizer"
_GEN = "Any window"
_GLOBAL = "Global hotkeys"

CLASSIC_KEYS: Final[tuple[ClassicKey, ...]] = (
    # -- main window: playback
    ClassicKey(_MAIN, "Z", "Previous track", "Previous track", "same", check=_m("Previous Track")),
    ClassicKey(
        _MAIN,
        "X",
        "Play, restart, or unpause",
        "Play or unpause; while playing, restart a track",
        "different",
        "A book (an item longer than Preferences' book length) is left playing, "
        "because restarting a ten-hour book by one key is a destructive habit "
        "(rule 4); X says Already playing.",
        _m("Play"),
        switch="x_books",
    ),
    ClassicKey(_MAIN, "C", "Pause or unpause", "Pause or unpause", "same", check=_m("Pause")),
    ClassicKey(_MAIN, "V", "Stop", "Stop", "same", check=_m("Stop")),
    ClassicKey(
        _MAIN,
        "Shift+V",
        "Stop with fade-out",
        "Fade out, then stop",
        "same",
        "Over 2 seconds unless Preferences says otherwise (half a second to 5), "
        "and the volume comes back afterwards, so the next play starts at your "
        "level. Any other play, pause, stop, seek or volume key ends the fade at "
        "once. Preferences can make plain V fade too.",
        _k("V", "stop_fade", shift=True),
    ),
    ClassicKey(
        _MAIN,
        "Ctrl+V",
        "Stop after the current track",
        "Stop after the current track",
        "same",
        check=_m("Stop After Current"),
    ),
    ClassicKey(_MAIN, "B", "Next track", "Next track", "same", check=_m("Next Track")),
    ClassicKey(
        _MAIN, "Left", "Back 5 seconds", "Back 5 seconds", "same", check=_k("LEFT", "back_5")
    ),
    ClassicKey(
        _MAIN,
        "Right",
        "Forward 5 seconds",
        "Forward 5 seconds",
        "same",
        check=_k("RIGHT", "forward_5"),
    ),
    ClassicKey(
        _MAIN,
        "Up",
        "Volume up",
        "Volume up on the Deck; elsewhere Up moves in the list or tree",
        "different",
        "The Deck is the Player's main window, and Up is the volume there. In "
        "the Playlist and the Chapters tree Up moves between rows, as in "
        "Winamp's own playlist editor; Ctrl+Up is the volume everywhere.",
        _k("UP", "volume_up", context=DECK),
        switch="up_down",
        winamp_check=_k("UP", "volume_up", context="button"),
    ),
    ClassicKey(
        _MAIN,
        "Down",
        "Volume down",
        "Volume down on the Deck; elsewhere Down moves in the list or tree",
        "different",
        "As Up: Ctrl+Down is the volume everywhere.",
        _k("DOWN", "volume_down", context=DECK),
        switch="up_down",
        winamp_check=_k("DOWN", "volume_down", context="button"),
    ),
    ClassicKey(_MAIN, "R", "Repeat", "Repeat", "same", check=_m("Repeat: off")),
    ClassicKey(_MAIN, "S", "Shuffle", "Shuffle", "same", check=_m("Shuffle")),
    ClassicKey(_MAIN, "L", "Open or play a file", "Open a file", "same", check=_k("L", "open")),
    ClassicKey(
        _MAIN,
        "Ctrl+L",
        "Open or play a location",
        "Open Location",
        "same",
        check=_m("Open Location..."),
    ),
    ClassicKey(
        _MAIN,
        "Shift+L",
        "Open or play a directory",
        "Open Folder as Book",
        "same",
        check=_m("Open Folder as Book..."),
    ),
    ClassicKey(
        _MAIN,
        "Insert",
        "Open or play a directory",
        "Open Folder as Book (in the Playlist, Add Folder)",
        "same",
        check=_k("INSERT", "open_folder", context=DECK),
    ),
    ClassicKey(_MAIN, "Alt+3", "File info", "File Info", "same", check=_m("File Info...")),
    ClassicKey(
        _MAIN,
        "J",
        "Jump to file",
        "Jump to File",
        "same",
        check=_m("Jump to File..."),
    ),
    ClassicKey(
        _MAIN,
        "Ctrl+J",
        "Jump to time",
        "Go to Position",
        "same",
        "Go to Position is the Player's jump to time; Ctrl+G opens it too.",
        _k("J", "jump_to_time", ctrl=True),
    ),
    ClassicKey(
        _MAIN,
        "Ctrl+T",
        "Elapsed or remaining time",
        "Elapsed or remaining time",
        "alias",
        "T does it too (the family's key for it, as in Quill Radio).",
        _k("T", "toggle_time", ctrl=True),
    ),
    ClassicKey(
        _MAIN,
        "Ctrl+Z",
        "Start of the playlist",
        "Undo (in the Playlist)",
        "different",
        "Ctrl+Z is Microsoft's Undo (rule 1), and the Playlist's edits undo. "
        "Home in the Playlist goes to its first row.",
        _m("Undo"),
        switch="ctrl_z",
        winamp_check=_k("Z", "start_of_playlist", ctrl=True),
    ),
    ClassicKey(
        _MAIN,
        "Ctrl+B",
        "End of the playlist",
        "Add Bookmark",
        "different",
        "Add Bookmark is what a listener in a book does most (rule 3). End in "
        "the Playlist goes to its last row.",
        _m("Add Bookmark"),
        switch="ctrl_b",
        winamp_check=_k("B", "end_of_playlist", ctrl=True),
    ),
    # -- main window: numpad
    ClassicKey(
        _MAIN,
        "Numpad 0",
        "Open or play a file",
        "Open a file",
        "same",
        check=_k("NUM0", "open", context=DECK),
    ),
    ClassicKey(
        _MAIN,
        "Ctrl+Numpad 0",
        "Open or play a location",
        "Open Location",
        "same",
        check=_k("NUM0", "open_location", ctrl=True, context=DECK),
    ),
    ClassicKey(
        _MAIN,
        "Numpad 1",
        "Back 10 tracks",
        "Back 10 tracks",
        "same",
        check=_k("NUM1", "back_10_tracks", context=DECK),
    ),
    ClassicKey(
        _MAIN,
        "Numpad 2",
        "Volume down",
        "Volume down",
        "same",
        check=_k("NUM2", "volume_down", context=DECK),
    ),
    ClassicKey(
        _MAIN,
        "Numpad 3",
        "Forward 10 tracks",
        "Forward 10 tracks",
        "same",
        check=_k("NUM3", "forward_10_tracks", context=DECK),
    ),
    ClassicKey(
        _MAIN,
        "Numpad 4",
        "Previous track",
        "Previous track",
        "same",
        check=_k("NUM4", "previous", context=DECK),
    ),
    ClassicKey(
        _MAIN,
        "Numpad 5",
        "Play, restart, or unpause",
        "Play (as X)",
        "same",
        check=_k("NUM5", "play", context=DECK),
    ),
    ClassicKey(
        _MAIN,
        "Numpad 6",
        "Next track",
        "Next track",
        "same",
        check=_k("NUM6", "next", context=DECK),
    ),
    ClassicKey(
        _MAIN,
        "Numpad 7",
        "Back 5 seconds",
        "Back 5 seconds",
        "same",
        check=_k("NUM7", "back_5", context=DECK),
    ),
    ClassicKey(
        _MAIN,
        "Numpad 8",
        "Volume up",
        "Volume up",
        "same",
        check=_k("NUM8", "volume_up", context=DECK),
    ),
    ClassicKey(
        _MAIN,
        "Numpad 9",
        "Forward 5 seconds",
        "Forward 5 seconds",
        "same",
        check=_k("NUM9", "forward_5", context=DECK),
    ),
    ClassicKey(
        _MAIN,
        "Numpad decimal",
        "Jump to file",
        "Jump to File",
        "same",
        check=_k("NUMDECIMAL", "jump_to_file", context=DECK),
    ),
    # -- playlist editor
    ClassicKey(_LIST, "R", "Repeat", "Repeat", "same", check=_k("R", "repeat", context=PLAYLIST)),
    ClassicKey(
        _LIST, "S", "Shuffle", "Shuffle", "same", check=_k("S", "shuffle", context=PLAYLIST)
    ),
    ClassicKey(
        _LIST, "L", "Add a file", "Add Files", "same", check=_k("L", "add_files", context=PLAYLIST)
    ),
    ClassicKey(
        _LIST,
        "Numpad 0",
        "Add a file",
        "Add Files",
        "same",
        check=_k("NUM0", "add_files", context=PLAYLIST),
    ),
    ClassicKey(
        _LIST,
        "Ctrl+L",
        "Add a location",
        "Open Location (it plays; it is not added)",
        "different",
        "The Playlist holds files and folders only, so a location is opened "
        "and played instead of being added.",
        _m("Open Location..."),
        fixed="the Playlist holds files and folders, so there is no location row to add.",
    ),
    ClassicKey(
        _LIST,
        "Shift+L",
        "Add a directory",
        "Add Folder",
        "same",
        check=_k("L", "add_folder", shift=True, context=PLAYLIST),
    ),
    ClassicKey(_LIST, "Insert", "Add a directory", "Add Folder", "same", check=_m("Add Folder...")),
    ClassicKey(
        _LIST,
        "Ctrl+N",
        "New (clear) playlist",
        "Clear Playlist",
        "alias",
        "Ctrl+Shift+Delete does it too, and Ctrl+Z brings the list back.",
        _k("N", "clear_playlist", ctrl=True, context=PLAYLIST),
    ),
    ClassicKey(
        _LIST,
        "Ctrl+O",
        "Open (load) a playlist",
        "Open File",
        "different",
        "Ctrl+O is Microsoft's Open (rule 1) in every window of the Player; "
        "Open Playlist is Ctrl+Alt+O.",
        _m("Open File..."),
        switch="ctrl_o",
        winamp_check=_k("O", "open_playlist", ctrl=True, context=PLAYLIST),
    ),
    ClassicKey(
        _LIST, "Ctrl+S", "Save the playlist", "Save Playlist", "same", check=_m("Save Playlist...")
    ),
    ClassicKey(_LIST, "Alt+3", "Track info", "File Info", "same", check=_m("File Info...")),
    ClassicKey(
        _LIST,
        "Ctrl+E",
        "Edit the selected file's name",
        "Nothing",
        "none",
        "The Player never renames your files. Item Display Name (Ctrl+Shift+F2) "
        "changes only what the Playlist calls a row.",
    ),
    ClassicKey(
        _LIST,
        "Ctrl+A",
        "Select all",
        "Select all",
        "same",
        check=_k("A", "select_all", ctrl=True, context=PLAYLIST),
    ),
    ClassicKey(
        _LIST,
        "Ctrl+I",
        "Invert the selection",
        "Invert the selection",
        "same",
        check=_k("I", "invert_selection", ctrl=True, context=PLAYLIST),
    ),
    ClassicKey(
        _LIST,
        "Delete",
        "Remove the selected tracks",
        "Remove from Playlist",
        "same",
        check=_m("Remove from Playlist"),
    ),
    ClassicKey(_LIST, "Ctrl+Delete", "Crop (remove the others)", "Nothing", "none"),
    ClassicKey(
        _LIST,
        "Ctrl+Shift+Delete",
        "Clear the playlist",
        "Clear Playlist",
        "same",
        check=_m("Clear Playlist"),
    ),
    ClassicKey(_LIST, "Alt+Delete", "Remove missing files", "Nothing", "none"),
    ClassicKey(_LIST, "Alt+Up", "Move the selection up", "Move Up", "same", check=_m("Move Up")),
    ClassicKey(
        _LIST, "Alt+Down", "Move the selection down", "Move Down", "same", check=_m("Move Down")
    ),
    ClassicKey(_LIST, "Up and Down", "Move the cursor", "Move between rows", "same"),
    ClassicKey(
        _LIST, "Page Up and Page Down", "Move the cursor a page", "Move a page of rows", "same"
    ),
    ClassicKey(_LIST, "Home", "First track", "First row", "same"),
    ClassicKey(_LIST, "End", "Last track", "Last row", "same"),
    ClassicKey(_LIST, "Enter", "Play the selected track", "Play the selected track", "same"),
    ClassicKey(
        _LIST, "Ctrl+Shift+1", "Sort by title", "Sort by title", "same", check=_m("By Title")
    ),
    ClassicKey(
        _LIST,
        "Ctrl+Shift+2",
        "Sort by file name",
        "Sort by file name",
        "same",
        check=_m("By File Name"),
    ),
    ClassicKey(
        _LIST,
        "Ctrl+Shift+3",
        "Sort by path and file name",
        "Sort by folder and file name",
        "same",
        check=_m("By Folder and File Name"),
    ),
    ClassicKey(_LIST, "Ctrl+R", "Reverse the playlist", "Nothing", "none"),
    ClassicKey(
        _LIST,
        "Ctrl+Shift+R",
        "Randomize the playlist",
        "Randomise Order",
        "same",
        check=_m("Randomise Order"),
    ),
    ClassicKey(
        _LIST,
        "Ctrl+F4",
        "Close (hide) the playlist editor",
        "Hide the Playlist, from inside it",
        "same",
        "Alt+E does it too.",
        _k("F4", "close_pane", ctrl=True, context=PLAYLIST),
    ),
    # -- equalizer
    ClassicKey(
        _EQ,
        "1 to 0",
        "Raise bands 1 to 10",
        "On the Audio page: raise bands 1 to 10 by 1 dB",
        "same",
        check=_k("1", "eq_up_0", context=EQUALIZER),
    ),
    ClassicKey(
        _EQ,
        "Q to P",
        "Lower bands 1 to 10",
        "On the Audio page: lower bands 1 to 10 by 1 dB",
        "same",
        check=_k("P", "eq_down_9", context=EQUALIZER),
    ),
    ClassicKey(
        _EQ,
        "` (backquote)",
        "Raise the preamp",
        "Nothing",
        "none",
        "The Player has no preamp; Volume boost on the Audio page is the nearest.",
    ),
    ClassicKey(
        _EQ,
        "Tab",
        "Lower the preamp",
        "Move to the next control",
        "different",
        "Tab moves focus in every Windows window (rule 1).",
        fixed="Tab must move focus for anyone on the keyboard.",
    ),
    ClassicKey(
        _EQ, "N", "Turn the equalizer on or off", "Nothing", "none", "Choose Flat to turn it off."
    ),
    ClassicKey(_EQ, "A", "Equalizer auto-load", "Nothing", "none"),
    ClassicKey(
        _EQ,
        "S",
        "Open the presets menu",
        "Go to the equalizer preset",
        "same",
        check=_k("S", "eq_presets", context=EQUALIZER),
    ),
    ClassicKey(
        _EQ,
        "Ctrl+S",
        "Load a preset",
        "Save Playlist",
        "different",
        "Ctrl+S is Microsoft's Save (rule 1).",
        switch="ctrl_s",
        winamp_check=_k("S", "eq_presets", ctrl=True, context=EQUALIZER),
    ),
    ClassicKey(
        _EQ,
        "Ctrl+F4",
        "Close (hide) the equalizer",
        "Hide the tabs, from inside them",
        "same",
        check=_k("F4", "close_pane", ctrl=True, context=EQUALIZER),
    ),
    # -- any window
    ClassicKey(
        _GEN,
        "F1",
        "Help and the About box",
        "Help for the control you are on",
        "different",
        "F1 answers with the focused control's own help in every family app "
        "(rule 1, and the family's F1 gate).",
        fixed="F1 is the family's help key in every app.",
    ),
    ClassicKey(
        _GEN,
        "Ctrl+F1",
        "About box",
        "Winamp Keys",
        "different",
        "Winamp's About box is where its shortcut list lived; Ctrl+F1 opens "
        "that list directly. About QUILL Player is Ctrl+Alt+A.",
        _m("Winamp Keys..."),
        fixed="the shortcut list is what this key is for here; About keeps Ctrl+Alt+A.",
    ),
    ClassicKey(
        _GEN,
        "Ctrl+A",
        "Always on top",
        "Select all (in the Playlist)",
        "different",
        "Ctrl+A is Microsoft's Select All (rule 1). Always on Top is Ctrl+Shift+T.",
        switch="ctrl_a",
        winamp_check=_k("A", "always_on_top", ctrl=True),
    ),
    ClassicKey(
        _GEN,
        "Ctrl+Alt+A",
        "Always on top for the playlist editor",
        "About QUILL Player",
        "different",
        "One window, so one Always on Top (Ctrl+Shift+T).",
        fixed="the Player has one window, so one Always on Top.",
    ),
    ClassicKey(
        _GEN,
        "Ctrl+W",
        "Windowshade mode",
        "Minimize to Tray",
        "different",
        "Ctrl+W closes a window in Microsoft's apps (rule 1); here it tucks the "
        "Player into the tray and keeps playing. Compact Mode (Ctrl+Alt+K) is "
        "the nearest to windowshade.",
        _m("Minimize to Tray"),
        fixed=(
            "windowshade has nothing to show a screen reader, and Ctrl+W hides "
            "a window in every Microsoft app."
        ),
    ),
    ClassicKey(
        _GEN,
        "Ctrl+D",
        "Double size",
        "Nothing",
        "none",
        "Windows' own scaling and the screen magnifier do this.",
    ),
    ClassicKey(_GEN, "Ctrl+E", "Easy move", "Nothing", "none"),
    ClassicKey(
        _GEN,
        "Alt+W",
        "Show or hide the main window",
        "Nothing",
        "none",
        "The Player is one window and never hides it from itself; Ctrl+Alt+P "
        "goes to the Deck, and the tray icon brings the window back.",
    ),
    ClassicKey(
        _GEN,
        "Alt+E",
        "Show or hide the playlist editor",
        "Show or hide the Playlist",
        "same",
        check=_m("Playlist"),
    ),
    ClassicKey(
        _GEN,
        "Alt+G",
        "Show or hide the equalizer",
        "Equalizer and Effects",
        "same",
        check=_m("Equalizer and Effects"),
    ),
    ClassicKey(_GEN, "Alt+L", "Media library", "Book Library", "same", check=_m("Book Library...")),
    ClassicKey(
        _GEN,
        "Alt+V",
        "Video window",
        "View menu",
        "different",
        "The Player plays sound only; Alt+V is the View menu.",
        fixed="a menu bar letter.",
    ),
    ClassicKey(_GEN, "Alt+T", "Minibrowser (Winamp 2)", "Nothing", "none"),
    ClassicKey(_GEN, "Ctrl+Tab", "Cycle through Winamp's windows", "Move between the tabs", "same"),
    ClassicKey(
        _GEN,
        "Alt+S",
        "Skin selection",
        "Sound menu",
        "different",
        "The Player has no skins; Alt+S is the Sound menu.",
        fixed="a menu bar letter.",
    ),
    ClassicKey(
        _GEN,
        "Ctrl+P",
        "Preferences",
        "Preferences",
        "alias",
        "Ctrl+, is Preferences in every family app and does it too (rule 5).",
        _k("P", "preferences", ctrl=True),
    ),
    ClassicKey(_GEN, "Alt+F", "Main menu", "File menu", "same"),
    ClassicKey(
        _GEN,
        "Alt+M",
        "Minimize",
        "Add Bookmark, on the Bookmarks page",
        "different",
        "Taken by a control on the Bookmarks page (GATE-14); Ctrl+W tucks the Player away.",
        fixed="a control's access key on the Bookmarks page.",
    ),
    ClassicKey(_GEN, "Ctrl+H", "Recently played", "Nothing", "none"),
    ClassicKey(
        _GEN,
        "Ctrl+Alt+N",
        "New Winamp window",
        "Edit Bookmark Note",
        "different",
        "The Player is one window; a second launch hands its file to the first.",
        fixed="the Player is one window.",
    ),
    ClassicKey(
        _GEN,
        "Ctrl+O, Alt+K, Ctrl+K, Ctrl+Shift+K",
        "Visualization",
        "Not visualization",
        "none",
        "The Player has no visualizations; Ctrl+O is Open File and Ctrl+Shift+K the output device.",
    ),
    # -- global hotkeys (off in Winamp until turned on)
    ClassicKey(
        _GLOBAL,
        "Ctrl+Alt+Insert, Home, End, Page Up, Page Down, arrows; Ctrl+Alt+J, Ctrl+Alt+L",
        "Play, pause, stop, track, volume and seek from any program",
        "The keyboard's media keys, from any program",
        "different",
        "Winamp ships these off. The Player takes the media keys instead, and "
        "keeps Ctrl+Alt+Left and Right for chapters and Ctrl+Alt+L for Lyrics "
        "in its own window.",
        fixed="a key held machine-wide is taken from every other program.",
    ),
)


def _cell(text: str) -> str:
    return text.replace("|", "/")


def classic_table_markdown() -> str:
    """The table as the user guide prints it (a test keeps the guide equal to it)."""
    words = {
        "same": "Same",
        "alias": "Same, and a second key",
        "different": "Different",
        "none": "No Player equivalent",
    }
    lines = [
        "| Window | Key | Winamp | QUILL Player | Match | Why | Winamp's way |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in CLASSIC_KEYS:
        if row.switch:
            way = "Can be switched in Preferences > Winamp Keys"
        elif row.fixed:
            way = f"Cannot be switched: {row.fixed}"
        else:
            way = ""
        lines.append(
            f"| {row.window} | {_cell(row.key)} | {_cell(row.winamp)} | {_cell(row.player)} "
            f"| {words[row.verdict]} | {_cell(row.note)} | {_cell(way)} |"
        )
    return "\n".join(lines)
