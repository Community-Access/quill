"""Winamp classic-skin playback keys, as one shared map (#1344).

Every JAWS user who came through Winamp has the main-window letter keys in
muscle memory -- ``Z X C V B`` along the bottom row for previous, play, pause,
stop and next, arrows for seeking. The recordings player had none of them, so
there was nothing for that muscle memory to land on.

This module is the map itself and nothing else: no wx, no dialog, no player.
Surfaces call :func:`resolve_winamp_action` with a normalized key token and the
modifier state and get back an action name, which they dispatch however they
like. Keeping it wx-free means it is testable without a display and adoptable
by the standalone Media Player and Cast without a second implementation.

**Deliberate deviations from Winamp classic**, both documented in
``CONTROL_REFERENCE.md``:

* ``Ctrl+T`` stays What's Playing (Quill Radio's own, more useful meaning);
  the elapsed/remaining toggle moves to plain ``T``, which is otherwise unused.
* Up/Down are list navigation, not volume. That is what Winamp itself does in
  the Playlist Editor, and the recordings list *is* a playlist editor; volume
  keeps Ctrl+Up/Ctrl+Down, which already worked. QUILL Player's **Deck** is
  the one place Up and Down are volume, as on Winamp's main window: it is not
  a list, so nothing is taken from anyone (player.md 3.4). That lives in the
  Deck layer below, which no other surface resolves.

Shuffle (``R``), repeat (``S``) and stop-after-current (``Ctrl+V``) were
deliberately absent at first, because all three describe a play queue and the
recordings player did not have one -- binding them to something that only
pretended to work would have been worse than leaving them unbound. The queue
now exists (:mod:`quill.core.radio.play_queue`), so they are bound.

A surface without a queue simply resolves those three to actions it has no
handler for, which does nothing and passes the key through; the map is shared,
but adopting an action has never been mandatory.
"""

from __future__ import annotations

from typing import Final

#: Transport.
ACTION_PLAY: Final = "play"
ACTION_PAUSE: Final = "pause"
ACTION_STOP: Final = "stop"
ACTION_STOP_FADE: Final = "stop_fade"
ACTION_NEXT: Final = "next"
ACTION_PREVIOUS: Final = "previous"

#: Seeking.
ACTION_BACK_5: Final = "back_5"
ACTION_FORWARD_5: Final = "forward_5"
ACTION_BACK_30: Final = "back_30"
ACTION_FORWARD_30: Final = "forward_30"

#: The play queue (item 12): what plays next, and whether to stop.
ACTION_SHUFFLE: Final = "shuffle"
ACTION_REPEAT: Final = "repeat"
ACTION_STOP_AFTER_CURRENT: Final = "stop_after_current"

#: Position, time, and finding your way around the list.
ACTION_TOGGLE_TIME: Final = "toggle_time"
ACTION_JUMP_TO_TIME: Final = "jump_to_time"
ACTION_JUMP_TO_FILE: Final = "jump_to_file"
ACTION_OPEN: Final = "open"

#: Volume (already wired before #1344; kept here so the map is the whole story).
ACTION_VOLUME_UP: Final = "volume_up"
ACTION_VOLUME_DOWN: Final = "volume_down"

#: ``(key, ctrl, shift, alt) -> action``. Keys are normalized tokens: a single
#: uppercase letter, or one of ``LEFT``/``RIGHT``/``UP``/``DOWN``.
_MAP: Final[dict[tuple[str, bool, bool, bool], str]] = {
    ("X", False, False, False): ACTION_PLAY,
    ("C", False, False, False): ACTION_PAUSE,
    ("V", False, False, False): ACTION_STOP,
    ("V", False, True, False): ACTION_STOP_FADE,
    ("B", False, False, False): ACTION_NEXT,
    ("Z", False, False, False): ACTION_PREVIOUS,
    ("LEFT", False, False, False): ACTION_BACK_5,
    ("RIGHT", False, False, False): ACTION_FORWARD_5,
    ("LEFT", False, True, False): ACTION_BACK_30,
    ("RIGHT", False, True, False): ACTION_FORWARD_30,
    ("R", False, False, False): ACTION_SHUFFLE,
    ("S", False, False, False): ACTION_REPEAT,
    ("V", True, False, False): ACTION_STOP_AFTER_CURRENT,
    ("T", False, False, False): ACTION_TOGGLE_TIME,
    ("J", False, False, False): ACTION_JUMP_TO_FILE,
    ("J", True, False, False): ACTION_JUMP_TO_TIME,
    ("L", False, False, False): ACTION_OPEN,
    ("UP", True, False, False): ACTION_VOLUME_UP,
    ("DOWN", True, False, False): ACTION_VOLUME_DOWN,
}

#: What each action is called when it is announced or written down. Surfaces
#: use this so the spoken word and the documented word are the same word.
ACTION_LABELS: Final[dict[str, str]] = {
    ACTION_PLAY: "Play",
    ACTION_PAUSE: "Pause",
    ACTION_STOP: "Stop",
    ACTION_STOP_FADE: "Stop with fade out",
    ACTION_NEXT: "Next recording",
    ACTION_PREVIOUS: "Previous recording",
    ACTION_BACK_5: "Back 5 seconds",
    ACTION_FORWARD_5: "Forward 5 seconds",
    ACTION_BACK_30: "Back 30 seconds",
    ACTION_FORWARD_30: "Forward 30 seconds",
    ACTION_SHUFFLE: "Shuffle",
    ACTION_REPEAT: "Repeat",
    ACTION_STOP_AFTER_CURRENT: "Stop after the current recording",
    ACTION_TOGGLE_TIME: "Elapsed or remaining time",
    ACTION_JUMP_TO_TIME: "Jump to time",
    ACTION_JUMP_TO_FILE: "Jump to file",
    ACTION_OPEN: "Open",
    ACTION_VOLUME_UP: "Volume up",
    ACTION_VOLUME_DOWN: "Volume down",
}


def resolve_winamp_action(
    key: str, *, ctrl: bool = False, shift: bool = False, alt: bool = False
) -> str | None:
    """The action *key* means with those modifiers, or None when it means nothing.

    *key* is a normalized token: one uppercase letter, or ``LEFT``, ``RIGHT``,
    ``UP``, ``DOWN``. Anything unmapped returns None so the caller passes the
    keystroke straight through -- a letter typed into a text field must never be
    swallowed (the trap #1263 hit).
    """
    return _MAP.get((key.upper(), bool(ctrl), bool(shift), bool(alt)))


def normalize_key_code(code: int, wx: object) -> str:
    """Turn a wx key code into the token :func:`resolve_winamp_action` expects.

    Returns ``""`` for anything that is not a letter or one of the four arrows,
    which resolves to no action.
    """
    arrows = {
        getattr(wx, "WXK_LEFT", -1): "LEFT",
        getattr(wx, "WXK_RIGHT", -2): "RIGHT",
        getattr(wx, "WXK_UP", -3): "UP",
        getattr(wx, "WXK_DOWN", -4): "DOWN",
    }
    if code in arrows:
        return arrows[code]
    if 65 <= code <= 90:  # A-Z as wx reports them from a char hook
        return chr(code)
    if 97 <= code <= 122:  # a-z, defensively
        return chr(code).upper()
    return ""


# -- QUILL Player's Deck layer (player.md sections 3.2 and 4) ------------------
#
# Winamp's main window answered more keys than its playlist editor did: Up and
# Down were volume, the numpad ran the transport, Home went to the start. QUILL
# Player's Deck is that main window, so it resolves this layer first and falls
# back to the shared map above. Quill Radio and QUILL Cast never call
# :func:`resolve_player_action`, so nothing here changes what their keys do.

#: The Deck's own actions.
ACTION_PLAY_PAUSE: Final = "play_pause"
ACTION_WHERE_AM_I: Final = "where_am_i"
ACTION_TO_START: Final = "to_start"
ACTION_TO_END: Final = "to_end"
ACTION_TOTAL_LENGTH: Final = "total_length"
ACTION_TIME_AT_SPEED: Final = "time_at_speed"
ACTION_SKIP_BACK: Final = "player_skip_back"
ACTION_SKIP_FORWARD: Final = "player_skip_forward"
ACTION_SHORTER_SKIP: Final = "shorter_skip"
ACTION_LONGER_SKIP: Final = "longer_skip"
ACTION_PREVIOUS_CHAPTER: Final = "previous_chapter"
ACTION_NEXT_CHAPTER: Final = "next_chapter"
ACTION_BACK_10_TRACKS: Final = "back_10_tracks"
ACTION_FORWARD_10_TRACKS: Final = "forward_10_tracks"
ACTION_OPEN_FOLDER: Final = "open_folder"
#: Speed, on the family's scale and Speed Steps (player.md 7).
ACTION_SPEED_UP: Final = "speed_up"
ACTION_SPEED_DOWN: Final = "speed_down"
ACTION_SPEED_NORMAL: Final = "speed_normal"
#: ``percent_0`` to ``percent_90``: the top-row digits, like a video player.
ACTION_PERCENT_PREFIX: Final = "percent_"

#: Keys only the Deck answers, because anywhere else they belong to the
#: control (a list's Up, Down, Home, End, Space and Enter).
_DECK_MAP: Final[dict[tuple[str, bool, bool, bool], str]] = {
    ("UP", False, False, False): ACTION_VOLUME_UP,
    ("DOWN", False, False, False): ACTION_VOLUME_DOWN,
    ("HOME", False, False, False): ACTION_TO_START,
    ("END", False, False, False): ACTION_TO_END,
    ("PAGEUP", False, False, False): ACTION_PREVIOUS,
    ("PAGEDOWN", False, False, False): ACTION_NEXT,
    ("SPACE", False, False, False): ACTION_PLAY_PAUSE,
    ("ENTER", False, False, False): ACTION_WHERE_AM_I,
    ("LEFT", True, False, True): ACTION_PREVIOUS_CHAPTER,
    ("RIGHT", True, False, True): ACTION_NEXT_CHAPTER,
    # Shift+Up and Shift+Down: the speed keys' alias on the Deck only;
    # in a list they extend the selection (rule 5).
    ("UP", False, True, False): ACTION_SPEED_UP,
    ("DOWN", False, True, False): ACTION_SPEED_DOWN,
    ("BACK", False, False, False): ACTION_SPEED_NORMAL,
    **{(str(n), False, False, False): f"{ACTION_PERCENT_PREFIX}{n * 10}" for n in range(10)},
}

#: Winamp's numpad, with Num Lock on: from the Deck and from the Playlist.
_NUMPAD_MAP: Final[dict[str, str]] = {
    "NUM0": ACTION_OPEN,
    "NUM1": ACTION_BACK_10_TRACKS,
    "NUM2": ACTION_VOLUME_DOWN,
    "NUM3": ACTION_FORWARD_10_TRACKS,
    "NUM4": ACTION_PREVIOUS,
    "NUM5": ACTION_PLAY,
    "NUM6": ACTION_NEXT,
    "NUM7": ACTION_BACK_5,
    "NUM8": ACTION_VOLUME_UP,
    "NUM9": ACTION_FORWARD_5,
}

#: Letters QUILL Player adds to the shared map wherever its letters work.
_PLAYER_MAP: Final[dict[tuple[str, bool, bool, bool], str]] = {
    ("L", False, True, False): ACTION_OPEN_FOLDER,
    ("T", False, True, False): ACTION_TOTAL_LENGTH,
    ("T", True, True, False): ACTION_TIME_AT_SPEED,
    ("LEFT", True, False, False): ACTION_SKIP_BACK,
    ("RIGHT", True, False, False): ACTION_SKIP_FORWARD,
    ("[", False, True, False): ACTION_SHORTER_SKIP,
    ("]", False, True, False): ACTION_LONGER_SKIP,
    # QUILL Cast's and Quill Radio's speed keys, so one habit works in all three.
    ("UP", True, True, False): ACTION_SPEED_UP,
    ("DOWN", True, True, False): ACTION_SPEED_DOWN,
    ("PERIOD", False, False, False): ACTION_SPEED_UP,
    ("COMMA", False, False, False): ACTION_SPEED_DOWN,
}

#: What the Deck's actions are called when they are spoken or written down.
DECK_ACTION_LABELS: Final[dict[str, str]] = {
    ACTION_PLAY_PAUSE: "Play or pause",
    ACTION_WHERE_AM_I: "Where am I?",
    ACTION_TO_START: "Start of the item",
    ACTION_TO_END: "The last 10 seconds",
    ACTION_TOTAL_LENGTH: "Total length",
    ACTION_TIME_AT_SPEED: "Time left at this speed and the sleep timer",
    ACTION_SKIP_BACK: "Skip back by the chosen amount",
    ACTION_SKIP_FORWARD: "Skip forward by the chosen amount",
    ACTION_SHORTER_SKIP: "Shorter skip",
    ACTION_LONGER_SKIP: "Longer skip",
    ACTION_PREVIOUS_CHAPTER: "Previous chapter",
    ACTION_NEXT_CHAPTER: "Next chapter",
    ACTION_BACK_10_TRACKS: "Back 10 tracks",
    ACTION_FORWARD_10_TRACKS: "Forward 10 tracks",
    ACTION_OPEN_FOLDER: "Open folder",
    ACTION_SPEED_UP: "Faster",
    ACTION_SPEED_DOWN: "Slower",
    ACTION_SPEED_NORMAL: "Normal speed",
    **{f"{ACTION_PERCENT_PREFIX}{n * 10}": f"Jump to {n * 10} percent" for n in range(10)},
}


def resolve_player_action(
    key: str,
    *,
    ctrl: bool = False,
    shift: bool = False,
    alt: bool = False,
    on_deck: bool = False,
    in_playlist: bool = False,
) -> str | None:
    """What *key* means in QUILL Player, or None to pass it through.

    The Deck layer first (only *on_deck*), then the numpad (on the Deck or in
    the Playlist), then Player's own letters, then the shared map -- so a key
    the shared map knows means the same thing here as in Radio and Cast.
    *key* is a token from :func:`normalize_player_key_code`.
    """
    token = key.upper()
    chord = (token, bool(ctrl), bool(shift), bool(alt))
    if on_deck and chord in _DECK_MAP:
        return _DECK_MAP[chord]
    if (on_deck or in_playlist) and not (ctrl or shift or alt) and token in _NUMPAD_MAP:
        return _NUMPAD_MAP[token]
    if chord in _PLAYER_MAP:
        return _PLAYER_MAP[chord]
    return resolve_winamp_action(token, ctrl=ctrl, shift=shift, alt=alt)


def normalize_player_key_code(code: int, wx: object) -> str:
    """Like :func:`normalize_key_code`, with the keys only QUILL Player resolves.

    Adds ``HOME``, ``END``, ``PAGEUP``, ``PAGEDOWN``, ``SPACE``, ``ENTER``,
    the top-row digits ``0`` to ``9`` and the numpad's ``NUM0`` to ``NUM9``.
    """
    base = normalize_key_code(code, wx)
    if base:
        return base
    named = {
        "WXK_HOME": "HOME",
        "WXK_END": "END",
        "WXK_PAGEUP": "PAGEUP",
        "WXK_PAGEDOWN": "PAGEDOWN",
        "WXK_SPACE": "SPACE",
        "WXK_RETURN": "ENTER",
        "WXK_NUMPAD_ENTER": "ENTER",
        "WXK_BACK": "BACK",
    }
    for attr, token in named.items():
        if code == getattr(wx, attr, None):
            return token
    for digit in range(10):
        if code == getattr(wx, f"WXK_NUMPAD{digit}", None):
            return f"NUM{digit}"
    if 48 <= code <= 57:  # the top-row digits
        return chr(code)
    if code in (ord("["), ord("{")):
        return "["
    if code in (ord("]"), ord("}")):
        return "]"
    if code == 44:
        return "COMMA"
    if code == 46:
        return "PERIOD"
    return ""


def player_keymap_rows() -> list[tuple[str, str]]:
    """QUILL Player's whole key map, in documentation order: the Deck, the
    numpad, then the letters it shares with Radio and Cast.

    One source for Help > Winamp Keys and the tests that keep the user guide
    in agreement with it.
    """
    deck = DECK_ACTION_LABELS
    return [
        ("Up / Down (on the Deck)", "Volume up / down"),
        ("Home", deck[ACTION_TO_START]),
        ("End", deck[ACTION_TO_END]),
        ("Page Up / Page Down", "Previous / next track"),
        ("0 to 9 (top row)", "Jump to 0, 10, ... 90 percent"),
        ("Space (on the Deck)", deck[ACTION_PLAY_PAUSE]),
        ("Enter (on the Deck)", deck[ACTION_WHERE_AM_I]),
        ("Ctrl+Alt+Left / Ctrl+Alt+Right", "Previous / next chapter"),
        ("Shift+T", deck[ACTION_TOTAL_LENGTH]),
        ("Ctrl+Shift+T", deck[ACTION_TIME_AT_SPEED]),
        ("Ctrl+Left / Ctrl+Right", "Skip back / forward by the chosen amount"),
        ("Shift+[ / Shift+] ({ / })", "Shorter / longer skip, separately for music and books"),
        ("Ctrl+Alt+H / Ctrl+Alt+M", "Go to Chapters / Bookmarks"),
        ("Enter on Chapters", "Play from this chapter"),
        ("Insert / F2 / Delete on Chapters", "Add, rename or remove a chapter"),
        ("Alt+Up / Alt+Down on Chapters", "Move the start by a quarter second"),
        ("Alt+Page Up / Page Down on Chapters", "Move the start by five seconds"),
        ("Ctrl+Z / Ctrl+Y on Chapters", "Undo or redo a chapter edit"),
        ("Ctrl+S on Chapters", "Save chapters in the file or a CUE sheet"),
        ("Ctrl+Alt+W", "Where Am I?"),
        ("Ctrl+Shift+I", "Track Facts, when the plugin is on"),
        ("Ctrl+Shift+E", "Edit tags for the selected tracks"),
        ("[ / ] on the Deck", "Mark clip start / end"),
        ("Alt+[ / Alt+] on the Deck", "Move start earlier / end later by a quarter second"),
        ("P on the Deck", "Preview the clip or return to your place"),
        ("Ctrl+Alt+Shift+M", "Make Clip in a new file"),
        ("Alt+Shift+C", "Clips for the current file"),
        ("Ctrl+Alt+Shift+U", "Forget this item's volume"),
        ("Ctrl+Alt+Shift+T", "Always on Top"),
        ("Ctrl+Alt+Shift+1 through 9", "Quick speeds from 1 to 5 times"),
        ("Ctrl+Alt+Shift+0", "Focus the Speed list"),
        ("Alt+G", "Edit the order, settings and scope of audio effects"),
        ("Ctrl+Alt+Shift+G", "Effects for this item"),
        ("Ctrl+Alt+Shift+Right / Left", "Pitch up / down one semitone when supported"),
        ("Ctrl+Alt+Shift+Down", "Original pitch"),
        ("Ctrl+Alt+Shift+V / M", "Remember / forget volume for this item"),
        ("Ctrl+Alt+Shift+E / K", "Remember / forget speed for this item"),
        ("Ctrl+, or Ctrl+P", "Preferences"),
        ("F1, then F1 again", "Context help, then this keyboard reference"),
        ("Shift+L", deck[ACTION_OPEN_FOLDER]),
        ("Ctrl+Shift+Up / Ctrl+Shift+Down", "Faster / slower, by your Speed Steps"),
        ("Period / Comma", "Faster / slower"),
        ("Shift+Up / Shift+Down (on the Deck)", "Faster / slower"),
        ("Backspace (on the Deck)", deck[ACTION_SPEED_NORMAL]),
        ("Ctrl+Alt+Shift+Up", "Set Speed: type a speed or a change such as x2 or +20%"),
        # The two lists, the Playlist and Up Next (player.md 10).
        ("Space (in a list)", "Select or unselect the focused row"),
        ("/ (in a list)", "Say the selection"),
        ("Q (in a list)", "Queue in Up Next; in Up Next, take it off"),
        ("Shift+Q (in a list)", "Play next; in Up Next, move it to the top"),
        ("Ctrl+Shift+Q", "Go to Up Next"),
        ("Alt+Up / Alt+Down (in a list)", "Move one place"),
        ("Alt+Page Up / Alt+Page Down (in a list)", "Move ten places"),
        ("Alt+Home / Alt+End (in a list)", "Move to the top / bottom"),
        ("M (in a list)", "Move To: a place or part of a title"),
        ("Shift+M (in a list)", "Pick up to move: arrows, then Enter or Escape"),
        ("Ctrl+X, then Ctrl+V or Ctrl+Shift+V (in a list)", "Cut, then paste after / before"),
        ("Ctrl+Shift+Right / Ctrl+Shift+Left (in a list)", "Move to Up Next / the Playlist"),
        ("Ctrl+Z / Ctrl+Y", "Undo / redo a change to either list"),
        ("Numpad 0", ACTION_LABELS[ACTION_OPEN]),
        ("Numpad 1 / Numpad 3", "Back / forward 10 tracks"),
        ("Numpad 4 / Numpad 6", "Previous / next track"),
        ("Numpad 5", ACTION_LABELS[ACTION_PLAY]),
        ("Numpad 7 / Numpad 9", "Back / forward 5 seconds"),
        ("Numpad 8 / Numpad 2", "Volume up / down"),
        # The shared rows name Radio's recordings; in the Player they are tracks.
        *((key, label.replace("recording", "track")) for key, label in keymap_rows()),
    ]


def parse_time_to_ms(text: str) -> int | None:
    """Parse a Jump To Time entry into milliseconds, or None if it is not a time.

    Accepts what a listener actually types: ``90`` (seconds), ``1:30``,
    ``62:03`` (minutes past the hour mark) and ``1:02:03``. Blank or nonsense
    returns None so the caller can say so rather than silently seeking to zero.

    One parser, not two (11.8): this used to have its own arithmetic, which
    differed from :func:`quill.core.media.timecode.parse_timecode` in what it
    accepted -- so the same string could work in one player and not the other.
    It now delegates, and the None-instead-of-raise contract is the only
    difference that remains.
    """
    from quill.core.media.errors import InvalidTimecodeError
    from quill.core.media.timecode import parse_timecode

    try:
        return parse_timecode(str(text or ""))
    except InvalidTimecodeError:
        return None


def keymap_rows() -> list[tuple[str, str]]:
    """``(keystroke, action label)`` pairs in documentation order.

    One source for the help dialog, the user guide table, and the tests that
    keep the three in agreement.
    """
    return [
        ("X", ACTION_LABELS[ACTION_PLAY]),
        ("C", ACTION_LABELS[ACTION_PAUSE]),
        ("V", ACTION_LABELS[ACTION_STOP]),
        ("Shift+V", ACTION_LABELS[ACTION_STOP_FADE]),
        ("B", ACTION_LABELS[ACTION_NEXT]),
        ("Z", ACTION_LABELS[ACTION_PREVIOUS]),
        ("Left", ACTION_LABELS[ACTION_BACK_5]),
        ("Right", ACTION_LABELS[ACTION_FORWARD_5]),
        ("Shift+Left", ACTION_LABELS[ACTION_BACK_30]),
        ("Shift+Right", ACTION_LABELS[ACTION_FORWARD_30]),
        ("R", ACTION_LABELS[ACTION_SHUFFLE]),
        ("S", ACTION_LABELS[ACTION_REPEAT]),
        ("Ctrl+V", ACTION_LABELS[ACTION_STOP_AFTER_CURRENT]),
        ("T", ACTION_LABELS[ACTION_TOGGLE_TIME]),
        ("J", ACTION_LABELS[ACTION_JUMP_TO_FILE]),
        ("Ctrl+J", ACTION_LABELS[ACTION_JUMP_TO_TIME]),
        ("L", ACTION_LABELS[ACTION_OPEN]),
        ("Ctrl+Up", ACTION_LABELS[ACTION_VOLUME_UP]),
        ("Ctrl+Down", ACTION_LABELS[ACTION_VOLUME_DOWN]),
    ]
