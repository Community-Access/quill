"""The menu rows for QUILL Player's listening aids (Winamp parity, part 2).

Kept out of :mod:`quill.apps.player_menus`, which calls these two builders:

* :func:`append_play_rows` puts, on the Play menu, the **Sleep Timer** submenu
  (built from :data:`quill.apps.player_sleep.SLEEP_CHOICES`, with Alt+Shift+Z's
  list on its first row), a **Time and Play Order** submenu (the readouts, the
  end review, relative jumps, the playing track and Continue) and **Play
  History** (Ctrl+H, Winamp's Recently Played key).
* :func:`append_sound_rows` puts, on the Sound menu, the **Volume Presets**,
  the **Balance** submenu (left, right, centre and Mono), the **Sound
  Effects** submenu (Night mode, Effects off, Remember Sound for This Item and
  Sound Presets; winamp.md part 4) and **Say Equalizer and Effects**
  (Ctrl+Shift+E).

Each row shows the family's key -- the one that also works in Quill Radio and
QUILL Cast -- and also answers the JAWS Winamp scripts' key where the Player
has it free (an extra accelerator, as Ctrl+J is on Go to Position). Every row
runs the same handler its key does, so a menu and a key never disagree.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.apps.player_sleep import CUSTOM, OFF, SLEEP_CHOICES
from quill.ui.radio import winamp_keys as wk

__all__ = [
    "append_bookmark_rows",
    "append_play_rows",
    "append_share_row",
    "append_sound_rows",
]

_ALT_SHIFT = wx.ACCEL_ALT | wx.ACCEL_SHIFT
_CTRL_ALT = wx.ACCEL_CTRL | wx.ACCEL_ALT

#: (label with its key, action, extra accelerator or None); "" is a separator.
_TIME_ROWS: tuple[tuple[str, str, tuple[int, int] | None], ...] = (
    ("Say &Elapsed Time\tAlt+Shift+1", wk.ACTION_SAY_ELAPSED, (_ALT_SHIFT, ord("T"))),
    ("Say Time &Left\tAlt+Shift+2", wk.ACTION_SAY_REMAINING, (_ALT_SHIFT, ord("R"))),
    ("Say Total Len&gth\tAlt+Shift+3", wk.ACTION_SAY_LENGTH, None),
    ("Say Play &Order\tAlt+Shift+5", wk.ACTION_SAY_PLAY_ORDER, (_ALT_SHIFT, ord("S"))),
    ("Say T&itle\tAlt+Shift+6", wk.ACTION_SAY_TITLE, None),
    ("", "", None),
    ("&Review the End\tShift+R", wk.ACTION_REVIEW_END, None),
    ("&Jump By...\tAlt+Shift+J", wk.ACTION_JUMP_BY, None),
    ("Re&peat Last Jump\tAlt+J", wk.ACTION_REPEAT_JUMP, None),
    ("", "", None),
    ("Go to the Playing &Track\tCtrl+Alt+Down", wk.ACTION_GO_TO_PLAYING, None),
    ("&Continue After a Stop\tF12", wk.ACTION_CONTINUE, None),
)

_PRESET_ROWS: tuple[tuple[str, int, int], ...] = (
    ("Volume &33 Percent\tAlt+Shift+7", 33, ord(",")),
    ("Volume &66 Percent\tAlt+Shift+8", 66, ord(".")),
    ("Volume &100 Percent\tAlt+Shift+9", 100, ord("/")),
)


def _row(host: Any, menu: Any, label: str, handler: Any, extra: Any = None) -> Any:
    ref = wx.NewIdRef()
    item = menu.Append(ref, label)
    if extra is not None:
        item.AddExtraAccel(wx.AcceleratorEntry(*extra))
    host.frame.Bind(wx.EVT_MENU, lambda _e: handler(), id=ref)
    host._keep_menu_ids(ref)
    return item


def append_bookmark_rows(host: Any, sync_menu: Any, bookmarks_menu: Any) -> None:
    """Import Bookmarks (File > Bookmarks & Sync) and Remove All Bookmarks."""
    _row(
        host,
        sync_menu,
        "Import Bookmarks from a &File...\tCtrl+Alt+Shift+I",
        host._on_import_bookmarks,
    )
    _row(
        host,
        bookmarks_menu,
        "&Remove All Bookmarks for This Item...\tAlt+Shift+Delete",
        host._on_remove_all_bookmarks,
    )


def append_play_rows(host: Any, play_menu: Any) -> list[Any]:
    """The Sleep Timer and Time and Play Order submenus and Play History.

    Returns the sleep rows' ids, which the caller keeps with its own.
    """
    sleep_menu = wx.Menu()
    _row(host, sleep_menu, "&Choose...\tAlt+Shift+Z", host._on_sleep_key)
    sleep_menu.AppendSeparator()
    refs = []
    host._sleep_minutes_by_id = {}
    for minutes, label in SLEEP_CHOICES:
        if minutes == CUSTOM:
            _row(host, sleep_menu, "C&ustom Minutes...", lambda: host._set_sleep(CUSTOM))
            continue
        ref = wx.NewIdRef()
        refs.append(ref)
        item = sleep_menu.AppendRadioItem(ref, _with_access_letter(label))
        if minutes == OFF:
            item.Check(True)
        host._sleep_minutes_by_id[int(ref)] = minutes
        host.frame.Bind(wx.EVT_MENU, host._on_set_sleep, id=ref)
    play_menu.AppendSubMenu(sleep_menu, "Sleep &Timer")

    time_menu = wx.Menu()
    for label, action, extra in _TIME_ROWS:
        if not label:
            time_menu.AppendSeparator()
            continue
        _row(host, time_menu, label, lambda a=action: host._run_winamp_action(a), extra)
    play_menu.AppendSubMenu(time_menu, "Time and Play &Order")
    _row(host, play_menu, "Play Histor&y...\tCtrl+H", host._on_play_history)
    return refs


def append_share_row(host: Any, play_menu: Any) -> None:
    """Post What's Playing to Mastodon, last on Play, as in Cast and Radio."""
    from quill.ui.share_listening import post_playing_file

    _row(
        host,
        play_menu,
        "Post What's Playing to &Mastodon...\tAlt+Shift+X",
        lambda: post_playing_file(host),
    )


def append_sound_rows(host: Any, sound_menu: Any) -> None:
    """Volume Presets, Balance, Sound Effects and Say Equalizer and Effects."""
    presets = wx.Menu()
    for label, percent, jaws in _PRESET_ROWS:
        action = f"{wk.ACTION_VOLUME_PRESET_PREFIX}{percent}"
        _row(
            host,
            presets,
            label,
            lambda a=action: host._run_winamp_action(a),
            (_CTRL_ALT, jaws),
        )
    sound_menu.AppendSubMenu(presets, "Volume &Presets")
    balance = wx.Menu()
    _row(host, balance, "Balance &Left\tCtrl+Alt+Shift+Left", lambda: host._balance_step(-1))
    _row(host, balance, "Balance &Right\tCtrl+Alt+Shift+Right", lambda: host._balance_step(1))
    _row(
        host,
        balance,
        "One Percent L&eft\tCtrl+Alt+Shift+PgUp",
        lambda: host._balance_step(-1, fine=True),
    )
    _row(
        host,
        balance,
        "One Percent Ri&ght\tCtrl+Alt+Shift+PgDn",
        lambda: host._balance_step(1, fine=True),
    )
    _row(host, balance, "&Centre\tCtrl+Alt+Shift+Down", host._balance_centre)
    _row(host, balance, "&Mono On or Off\tCtrl+Alt+Shift+M", host._mono_toggle)
    sound_menu.AppendSubMenu(balance, "&Balance")
    effects = wx.Menu()
    for label, handler in (
        # Shift+N and Alt+Shift+0 are the family's keys: the same in Radio and Cast.
        ("&Night Mode On or Off\tShift+N", lambda: host._run_winamp_action(wk.ACTION_NIGHT_MODE)),
        (
            "Effects &Off, to Compare\tAlt+Shift+0",
            lambda: host._run_winamp_action(wk.ACTION_EFFECTS_OFF),
        ),
        ("&Remember Sound for This Item...\tCtrl+Alt+Shift+E", host._on_remember_sound),
        ("Sound &Presets...\tCtrl+Alt+Shift+P", host._on_sound_presets),
        # Ctrl+Alt+Shift+0 beside Alt+Shift+0 (Effects off): free in the Player.
        ("Restore Sound &Defaults\tCtrl+Alt+Shift+0", host._on_restore_sound_defaults),
    ):
        _row(host, effects, label, handler)
    sound_menu.AppendSubMenu(effects, "Sound Effe&cts")
    _row(
        host,
        sound_menu,
        "Say E&qualizer and Effects\tCtrl+Shift+E",
        lambda: host._run_winamp_action(wk.ACTION_EQ_SUMMARY),
    )


_LETTERS = {
    "Off": "&Off",
    "15 minutes": "&15 minutes",
    "30 minutes": "&30 minutes",
    "45 minutes": "&45 minutes",
    "60 minutes": "6&0 minutes",
    "90 minutes": "&90 minutes",
    "End of this chapter": "End of This C&hapter",
    "End of this track": "End of This Trac&k",
}


def _with_access_letter(label: str) -> str:
    return _LETTERS.get(label, label)
