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

Repeat (``R``), shuffle (``S``) and stop-after-current (``Ctrl+V``) were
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

#: The readouts, review, jumps and presets every family player answers the
#: same way (Winamp screen reader scripts, part 2, 2026-12-23); run by
#: :mod:`quill.ui.media.family_readouts`. Each says, and changes, nothing else.
ACTION_SAY_ELAPSED: Final = "say_elapsed"
ACTION_SAY_REMAINING: Final = "say_remaining"
ACTION_SAY_LENGTH: Final = "say_length"
ACTION_SAY_PLAY_ORDER: Final = "say_play_order"
ACTION_SAY_TITLE: Final = "say_title"
ACTION_REVIEW_END: Final = "review_end"
ACTION_JUMP_BY: Final = "jump_by"
ACTION_REPEAT_JUMP: Final = "repeat_jump"
#: ``volume_preset_33``, ``_66`` and ``_100``: Alt+Shift+7, 8 and 9.
ACTION_VOLUME_PRESET_PREFIX: Final = "volume_preset_"
#: The sound effects every family player with a filter chain answers
#: (winamp.md part 4): run by :mod:`quill.ui.media.family_sound`.
ACTION_NIGHT_MODE: Final = "night_mode"
ACTION_EFFECTS_OFF: Final = "effects_off"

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
    # R is Repeat and S is Shuffle, as Winamp's classic skin documents them.
    # They were the other way round until 2026-12-23 (owner report); the
    # Player's table in quill/ui/media/winamp_classic_table.py pins them now.
    ("R", False, False, False): ACTION_REPEAT,
    ("S", False, False, False): ACTION_SHUFFLE,
    ("V", True, False, False): ACTION_STOP_AFTER_CURRENT,
    ("T", False, False, False): ACTION_TOGGLE_TIME,
    ("J", False, False, False): ACTION_JUMP_TO_FILE,
    ("J", True, False, False): ACTION_JUMP_TO_TIME,
    ("L", False, False, False): ACTION_OPEN,
    ("UP", True, False, False): ACTION_VOLUME_UP,
    ("DOWN", True, False, False): ACTION_VOLUME_DOWN,
    # The readouts, on Alt+Shift and a number in reading order: free in all
    # three players. The JAWS scripts' Alt+Shift+T, R and S are QUILL Cast's
    # transcript keys (and Alt+Shift+S Radio's Show Hidden), which keep them
    # (rule 2), so those answer in QUILL Player only (_PLAYER_MAP).
    # Alt+Shift+4 is Radio's Scan Band, so the play order is on 5.
    ("1", False, True, True): ACTION_SAY_ELAPSED,
    ("2", False, True, True): ACTION_SAY_REMAINING,
    ("3", False, True, True): ACTION_SAY_LENGTH,
    ("5", False, True, True): ACTION_SAY_PLAY_ORDER,
    # The JAWS scripts' "say the title"; their key is taken in all three.
    ("6", False, True, True): ACTION_SAY_TITLE,
    # The Player's Shift+T (Total length), now in Radio and Cast too.
    ("T", False, True, False): ACTION_SAY_LENGTH,
    # The NVDA add-on's end review; R alone is Repeat, Alt+R the Rewind button.
    ("R", False, True, False): ACTION_REVIEW_END,
    ("J", False, True, True): ACTION_JUMP_BY,
    ("J", False, False, True): ACTION_REPEAT_JUMP,
    # Volume presets, low to high. Ctrl+Alt+comma, the JAWS key, is Cast's
    # Settings for This Podcast (rule 2), so it answers in the Player only.
    ("7", False, True, True): f"{ACTION_VOLUME_PRESET_PREFIX}33",
    ("8", False, True, True): f"{ACTION_VOLUME_PRESET_PREFIX}66",
    ("9", False, True, True): f"{ACTION_VOLUME_PRESET_PREFIX}100",
    # Night mode on N's shifted twin (Alt+Shift+N is Cast's Rename Speakers and
    # Radio's What's New), and Effects off on Alt+Shift+0, zero effects, beside
    # the readouts: both free in all three players.
    ("N", False, True, False): ACTION_NIGHT_MODE,
    ("0", False, True, True): ACTION_EFFECTS_OFF,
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
    ACTION_SAY_ELAPSED: "Say the time elapsed",
    ACTION_SAY_REMAINING: "Say the time left",
    ACTION_SAY_LENGTH: "Say the total length",
    ACTION_SAY_PLAY_ORDER: "Say the play order, changing nothing",
    ACTION_SAY_TITLE: "Say the title of what is playing",
    ACTION_REVIEW_END: "Review the end: the last seconds of the chapter, or of the track",
    ACTION_JUMP_BY: "Jump by an amount you type, such as +5:00 or -30",
    ACTION_REPEAT_JUMP: "Repeat the last jump",
    f"{ACTION_VOLUME_PRESET_PREFIX}33": "Volume 33 percent",
    f"{ACTION_VOLUME_PRESET_PREFIX}66": "Volume 66 percent",
    f"{ACTION_VOLUME_PRESET_PREFIX}100": "Volume 100 percent",
    ACTION_NIGHT_MODE: "Night mode on or off",
    ACTION_EFFECTS_OFF: "Effects off or on, to compare",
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

    Returns ``""`` for anything that is not a letter, a top-row number, one
    of the four arrows, or comma, period or slash, which resolves to no action
    (a number means something only with Alt+Shift).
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
    if 48 <= code <= 57:  # the top-row numbers: Alt+Shift+1 and the rest
        return chr(code)
    return {44: "COMMA", 46: "PERIOD", 47: "SLASH"}.get(code, "")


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
ACTION_PREVIOUS_CHAPTER: Final = "previous_chapter"
ACTION_NEXT_CHAPTER: Final = "next_chapter"
ACTION_BACK_10_TRACKS: Final = "back_10_tracks"
ACTION_FORWARD_10_TRACKS: Final = "forward_10_tracks"
ACTION_OPEN_FOLDER: Final = "open_folder"
#: QUILL Player only (part 2): the commands Radio and Cast have no form of.
ACTION_GO_TO_PLAYING: Final = "go_to_playing"
ACTION_CONTINUE: Final = "continue"
ACTION_SLEEP: Final = "sleep"
ACTION_EQ_SUMMARY: Final = "eq_summary"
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
    # QUILL Cast's and Quill Radio's speed keys, so one habit works in all three.
    ("UP", True, True, False): ACTION_SPEED_UP,
    ("DOWN", True, True, False): ACTION_SPEED_DOWN,
    ("PERIOD", False, False, False): ACTION_SPEED_UP,
    ("COMMA", False, False, False): ACTION_SPEED_DOWN,
    # The JAWS scripts' "playlist cursor to the playing track". Ctrl+Alt+Left
    # and Right stay the chapter keys; nothing here takes them.
    ("DOWN", True, False, True): ACTION_GO_TO_PLAYING,
    # JAWS's F12: play on after a stop-after or a stop marker.
    ("F12", False, False, False): ACTION_CONTINUE,
    ("Z", False, True, True): ACTION_SLEEP,  # Alt+Shift+Z: Z for sleep
    ("E", True, True, False): ACTION_EQ_SUMMARY,  # the JAWS key
    # The JAWS Winamp scripts' own keys, beside the family's Alt+Shift numbers.
    # Their time-left key, Ctrl+Shift+T, is Always on Top here, which keeps it
    # (rule 2), so the time left is on Alt+Shift+R, beside Alt+Shift+T.
    ("T", False, True, True): ACTION_SAY_ELAPSED,
    ("R", False, True, True): ACTION_SAY_REMAINING,
    ("S", False, True, True): ACTION_SAY_PLAY_ORDER,
    ("COMMA", True, False, True): f"{ACTION_VOLUME_PRESET_PREFIX}33",
    ("PERIOD", True, False, True): f"{ACTION_VOLUME_PRESET_PREFIX}66",
    ("SLASH", True, False, True): f"{ACTION_VOLUME_PRESET_PREFIX}100",
}

#: What the Deck's actions are called when they are spoken or written down.
DECK_ACTION_LABELS: Final[dict[str, str]] = {
    ACTION_PLAY_PAUSE: "Play or pause",
    ACTION_WHERE_AM_I: "Where am I?",
    ACTION_TO_START: "Start of the item",
    ACTION_TO_END: "End of the item",
    ACTION_TOTAL_LENGTH: "Total length",
    ACTION_PREVIOUS_CHAPTER: "Previous chapter",
    ACTION_NEXT_CHAPTER: "Next chapter",
    ACTION_BACK_10_TRACKS: "Back 10 tracks",
    ACTION_FORWARD_10_TRACKS: "Forward 10 tracks",
    ACTION_OPEN_FOLDER: "Open folder",
    ACTION_GO_TO_PLAYING: "Go to the playing track in the Playlist",
    ACTION_CONTINUE: "Continue with the next track after a stop",
    ACTION_SLEEP: "Sleep timer",
    ACTION_EQ_SUMMARY: "Say the equalizer: the preset and every band",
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
    if code == getattr(wx, "WXK_F12", None):
        return "F12"
    if code == 96:
        return "BACKQUOTE"
    return ""


def player_keymap_rows() -> list[tuple[str, str]]:
    """QUILL Player's whole key map, in documentation order: the Deck, the
    numpad, then the letters it shares with Radio and Cast.

    One source for Help > Winamp Keys and the tests that keep the user guide
    in agreement with it.
    """
    deck = DECK_ACTION_LABELS
    return [
        ("Up / Down", "Volume up / down, by your volume step"),
        ("Left / Right", "Back / forward, by your seek step (5 seconds to start)"),
        ("Ctrl+Left / Ctrl+Right", "Long jump back / forward (5 minutes to start)"),
        ("Home", deck[ACTION_TO_START]),
        ("End", deck[ACTION_TO_END]),
        ("Escape / Ctrl+Alt+P", "Back to the Deck, from anywhere in the window"),
        ("Page Up / Page Down", "Previous / next track"),
        ("0 to 9 (top row)", "Jump to 0, 10, ... 90 percent"),
        ("Space (on the Deck)", deck[ACTION_PLAY_PAUSE]),
        ("Enter (on the Deck)", deck[ACTION_WHERE_AM_I]),
        ("Ctrl+Alt+Left / Ctrl+Alt+Right", "Previous / next chapter"),
        ("Shift+T", deck[ACTION_TOTAL_LENGTH]),
        ("Ctrl+Alt+Down", deck[ACTION_GO_TO_PLAYING]),
        ("Ctrl+V (in the Playlist, on another track)", "Set or clear a stop marker there"),
        ("F12", deck[ACTION_CONTINUE]),
        ("Alt+Shift+Z", deck[ACTION_SLEEP]),
        ("Ctrl+Shift+E", deck[ACTION_EQ_SUMMARY]),
        ("N (on the Audio page)", "Equalizer on or off, keeping the bands"),
        ("Backquote / Shift+Backquote (on the Audio page)", "Volume boost up / down"),
        ("Ctrl+Alt+Shift+Left / Ctrl+Alt+Shift+Right", "Balance left / right"),
        ("Ctrl+Alt+Shift+Down", "Balance to the centre"),
        ("Ctrl+Alt+Shift+M", "Mono on or off"),
        ("Ctrl+Alt+Shift+E", "Remember the sound for this book, show or folder"),
        ("Ctrl+Alt+Shift+P", "Sound presets: save the whole sound under a name, or load one"),
        ("Ctrl+H", "Play History"),
        ("Alt+Shift+T / Alt+Shift+R", "Say the time elapsed / left, as the JAWS scripts do"),
        ("Alt+Shift+S", "Say the play order, as the JAWS scripts do"),
        ("Ctrl+Alt+Comma / Period / Slash", "Volume 33 / 66 / 100 percent"),
        ("Ctrl+0", "Return to your default volume"),
        ("Ctrl+Alt+Shift+Home", "Set Default Volume: keep the volume you have as your default"),
        ("Shift+L", deck[ACTION_OPEN_FOLDER]),
        ("Ctrl+Shift+Up / Ctrl+Shift+Down", "Faster / slower, by your Speed Steps"),
        ("Period / Comma", "Faster / slower"),
        ("Shift+Up / Shift+Down (on the Deck)", "Faster / slower"),
        ("Backspace (on the Deck)", deck[ACTION_SPEED_NORMAL]),
        ("Ctrl+Alt+Shift+Up", "Set Speed: type a speed or a change such as x2 or +20%"),
        ("Numpad 0", ACTION_LABELS[ACTION_OPEN]),
        ("Numpad 1 / Numpad 3", "Back / forward 10 tracks"),
        ("Numpad 4 / Numpad 6", "Previous / next track"),
        ("Numpad 5", ACTION_LABELS[ACTION_PLAY]),
        ("Numpad 7 / Numpad 9", "Back / forward 5 seconds"),
        ("Numpad 8 / Numpad 2", "Volume up / down"),
        ("Numpad decimal", "Jump to file"),
        ("Ctrl+Numpad 0", "Open location"),
        ("Insert", "Open folder; in the Playlist, add a folder"),
        ("L / Shift+L (in the Playlist)", "Add files / add a folder"),
        ("Ctrl+A / Ctrl+I (in the Playlist)", "Select all / invert the selection"),
        ("Ctrl+N", "Clear the Playlist (Ctrl+Z brings it back)"),
        ("Ctrl+T", "Elapsed or remaining time, as T"),
        ("Ctrl+P", "Preferences, as Ctrl+,"),
        ("Ctrl+F4", "Hide the Playlist or the tabs, from inside them"),
        ("1 to 0 / Q to P (on the Audio page)", "Raise / lower equalizer bands 1 to 10"),
        ("S (on the Audio page)", "Go to the equalizer preset"),
        # The shared rows name Radio's recordings; in the Player they are tracks.
        # Left and Right are the Player's own step, in the row above.
        *(
            (key, label.replace("recording", "track"))
            for key, label in keymap_rows()
            if key not in ("Left", "Right", "Shift+T")
        ),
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
        ("R", ACTION_LABELS[ACTION_REPEAT]),
        ("S", ACTION_LABELS[ACTION_SHUFFLE]),
        ("Ctrl+V", ACTION_LABELS[ACTION_STOP_AFTER_CURRENT]),
        ("T", ACTION_LABELS[ACTION_TOGGLE_TIME]),
        ("J", ACTION_LABELS[ACTION_JUMP_TO_FILE]),
        ("Ctrl+J", ACTION_LABELS[ACTION_JUMP_TO_TIME]),
        ("L", ACTION_LABELS[ACTION_OPEN]),
        ("Ctrl+Up", ACTION_LABELS[ACTION_VOLUME_UP]),
        ("Ctrl+Down", ACTION_LABELS[ACTION_VOLUME_DOWN]),
        ("Alt+Shift+1", ACTION_LABELS[ACTION_SAY_ELAPSED]),
        ("Alt+Shift+2", ACTION_LABELS[ACTION_SAY_REMAINING]),
        ("Alt+Shift+3", ACTION_LABELS[ACTION_SAY_LENGTH]),
        ("Shift+T", ACTION_LABELS[ACTION_SAY_LENGTH]),
        ("Alt+Shift+5", ACTION_LABELS[ACTION_SAY_PLAY_ORDER]),
        ("Alt+Shift+6", ACTION_LABELS[ACTION_SAY_TITLE]),
        ("Shift+R", ACTION_LABELS[ACTION_REVIEW_END]),
        ("Alt+Shift+J", ACTION_LABELS[ACTION_JUMP_BY]),
        ("Alt+J", ACTION_LABELS[ACTION_REPEAT_JUMP]),
        ("Alt+Shift+7", ACTION_LABELS[f"{ACTION_VOLUME_PRESET_PREFIX}33"]),
        ("Alt+Shift+8", ACTION_LABELS[f"{ACTION_VOLUME_PRESET_PREFIX}66"]),
        ("Alt+Shift+9", ACTION_LABELS[f"{ACTION_VOLUME_PRESET_PREFIX}100"]),
        ("Shift+N", ACTION_LABELS[ACTION_NIGHT_MODE]),
        ("Alt+Shift+0", ACTION_LABELS[ACTION_EFFECTS_OFF]),
    ]
