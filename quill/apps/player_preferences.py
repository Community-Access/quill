"""QUILL Player's Preferences (Ctrl+,): one searchable place to set it up.

The player's settings were scattered (qc.md X-01): three View check marks, a
Sleep Timer submenu, an output-device window, and the Audio tab and player
controls in the main window. Every other app in the family answers Ctrl+,
with Preferences and a *Find a setting* field; this is the player's.

It is honest about what lasts. Compact mode, Magical mode, Always on top and
the sleep timer have always reset when the player closes, so they sit in a
box labelled **This session only** rather than beside the output device,
which is saved. Each row drives the same handler its menu row does, and the
check marks are kept true. Three settings live only here: how long an item
must be to count as a book (player.md 16.4) -- X leaves a playing book alone
and restarts a playing song -- and, since 2.0.0, the keyboard's media keys and
Windows' now-playing card (:mod:`quill.apps.player_media_keys`).

Since 2.0.0 it also holds Shift+V's fade (how long, and whether plain V fades
too) and the **Winamp Keys** box: each key QUILL Player answers differently
from Winamp, with Winamp's way one choice away, and "Use Winamp's keys
wherever they differ" to set them all (:mod:`quill.apps.player_winamp_switches`).

Settings that live in the main window -- speed, volume and the Audio tab --
stay there. The search reaches them through
:data:`quill.core.app_settings_index.PLAYER_SETTINGS`: choose *Skip silence*
and Preferences closes, the Audio tab comes forward (leaving Compact mode if
it was hiding it), focus lands on the checkbox, and you hear where you are.

Split from :mod:`quill.apps.player`, which is at its GATE-11 ceiling.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from quill.apps.player_media_keys import MEDIA_KEYS_KEY, NOW_PLAYING_CARD_KEY, pref_on
from quill.apps.player_winamp_switches import (
    SWITCHES,
    WINAMP_GROUP,
    saved_fade_on_stop,
    saved_fade_seconds,
)
from quill.core.app_settings_index import PLAYER_SETTINGS
from quill.core.settings_finder import SettingEntry, moved_to

__all__ = ["SESSION_GROUP", "go_to_setting", "open_preferences", "toggle_view"]

#: The box every reset-on-close row sits in; short, because it is read on entry.
SESSION_GROUP = "This session only"

#: Sleep Timer choices, in the submenu's order: (label, minutes; -1 = chapter end).
_SLEEP = (("Off", 0), ("15 minutes", 15), ("30 minutes", 30), ("60 minutes", 60))
_SLEEP_CHOICES = (*_SLEEP, ("End of chapter", -1))

#: (menu-id key, current-value reader, handler name) per View toggle.
_TOGGLES = (
    ("compact", lambda host: bool(host._compact), "_on_toggle_compact"),
    ("magical", lambda host: bool(host._magical), "_on_toggle_magical"),
    ("on_top", lambda host: _on_top(host), "_on_toggle_ontop"),
)

#: The box Shift+V's fade settings sit in.
_FADE_GROUP = "Stopping"

#: (setting, handler name) per saved switch -- player_media_keys.py.
_SAVED_SWITCHES = (
    (MEDIA_KEYS_KEY, "_set_media_keys_enabled"),
    (NOW_PLAYING_CARD_KEY, "_set_now_playing_card_enabled"),
)


def _on_top(host: Any) -> bool:
    import wx

    return bool(host.frame.GetWindowStyleFlag() & wx.STAY_ON_TOP)


def _sleep_minutes(host: Any) -> int:
    """The Sleep Timer submenu's checked row, as minutes (0 when none is)."""
    bar = host.frame.GetMenuBar()
    for item_id, minutes in getattr(host, "_sleep_minutes_by_id", {}).items():
        if bar is not None and bar.IsChecked(item_id):
            return int(minutes)
    return 0


def open_preferences(host: Any) -> None:
    """File > Preferences (Ctrl+,)."""
    from quill.core.media.fade import FADE_SECONDS_CHOICES, fade_seconds_label
    from quill.core.media.player_playlist import BOOK_MINUTES_CHOICES
    from quill.ui import app_sounds, slider_keys, speed_prefs
    from quill.ui.app_preferences_dialog import (
        PreferenceAction,
        PreferenceCheckbox,
        PreferenceChoice,
        PreferencesDialog,
    )

    before = [read(host) for _key, read, _handler in _TOGGLES]
    saved_before = [pref_on(key) for key, _setter in _SAVED_SWITCHES]
    minutes = _sleep_minutes(host)
    book_minutes = host._book_minutes()
    book_values = list(BOOK_MINUTES_CHOICES)
    sleep_values = [value for _label, value in _SLEEP_CHOICES]
    fade_values = list(FADE_SECONDS_CHOICES)
    fade_before, fade_on_stop_before = saved_fade_seconds(), saved_fade_on_stop()
    ways_before = host._winamp_ways()
    all_winamp = len(ways_before) == len(SWITCHES)
    dialog = PreferencesDialog(
        host.frame,
        app_title="QUILL Player",
        actions=[
            PreferenceAction(
                "Audio Output &Device...",
                "Audio Output Device: which sound card the book plays out of. "
                "Saved for next time. Opens now.",
                host._choose_output_device,
                key="player.output_device",
            ),
            app_sounds.preference_action(host, key=app_sounds.SETTING_KEY),
            slider_keys.preference_action(host),
            *speed_prefs.preference_actions(host),
        ],
        checkboxes=[
            PreferenceCheckbox(
                "&Compact mode",
                "Compact mode: hide everything but the player controls. Resets "
                "when the player closes.",
                before[0],
                group=SESSION_GROUP,
                key="player.compact",
            ),
            PreferenceCheckbox(
                "&Magical mode",
                "Magical mode. Resets when the player closes.",
                before[1],
                group=SESSION_GROUP,
                key="player.magical",
            ),
            PreferenceCheckbox(
                "Always on &top",
                "Always on top: keep the player above other windows. Resets when "
                "the player closes.",
                before[2],
                group=SESSION_GROUP,
                key="player.on_top",
            ),
            PreferenceCheckbox(
                "Use the keyboard's media &keys",
                "Use the keyboard's media keys: Play/Pause, Stop, Next and "
                "Previous control the Player from any window, the tray included. "
                "A key another app already holds stays with it. Saved for next time.",
                saved_before[0],
                key="player.media_keys",
            ),
            PreferenceCheckbox(
                "Show what is playing in &Windows",
                "Show what is playing in Windows: the title on the volume flyout "
                "and the lock screen, which the screen reader reads when the "
                "flyout opens. Saved for next time.",
                saved_before[1],
                key="player.now_playing_card",
            ),
            PreferenceCheckbox(
                "Plain V fades out too",
                "Plain V fades out too: V fades out over the same time as Shift+V "
                "before it stops, as Winamp can be set to. Off, V stops at once. "
                "Saved for next time.",
                fade_on_stop_before,
                group=_FADE_GROUP,
                key="player.fade_on_stop",
            ),
            PreferenceCheckbox(
                "Use Winamp's keys wherever they differ",
                "Use Winamp's keys wherever they differ: sets every key in this "
                "box to Winamp's way when you check it, and every one back to "
                "QUILL Player's when you clear it. Undo then moves to "
                "Alt+Backspace and Add Bookmark to Ctrl+Alt+B. Leave it alone to "
                "choose key by key below. Saved for next time.",
                all_winamp,
                group=WINAMP_GROUP,
                key="player.winamp_keys",
            ),
        ],
        choices=[
            PreferenceChoice(
                "&Sleep timer:",
                "Sleep timer: pause after a while, or at the end of the chapter. "
                "Choosing a time starts it when you press OK. Resets when the "
                "player closes.",
                [label for label, _value in _SLEEP_CHOICES],
                sleep_values.index(minutes) if minutes in sleep_values else 0,
                group=SESSION_GROUP,
                key="player.sleep",
            ),
            PreferenceChoice(
                "Treat items longer than this as &books:",
                "Treat items longer than this as books: while a book plays, X "
                "says Already playing instead of starting it again; a shorter "
                "song starts again from the top, as in Winamp. Anything with "
                "chapters, an M4B, a DAISY book or a folder opened as a book is "
                "always a book. Saved for next time.",
                [f"{value} minutes" for value in book_values],
                book_values.index(book_minutes) if book_minutes in book_values else 1,
                key="player.book_minutes",
            ),
            PreferenceChoice(
                "Fade out when stopping with Shift+V:",
                "Fade out when stopping with Shift+V: how long Shift+V takes to "
                "fade the sound out before it stops, as in Winamp. The volume "
                "comes back afterwards, so the next play starts at your level; "
                "any other play, pause, stop, seek or volume key ends the fade "
                "at once. Saved for next time.",
                [fade_seconds_label(value) for value in fade_values],
                fade_values.index(fade_before),
                group=_FADE_GROUP,
                key="player.stop_fade_seconds",
            ),
            *(
                PreferenceChoice(
                    switch.label,
                    switch.help_text,
                    [switch.player_way, switch.winamp_way],
                    1 if switch.name in ways_before else 0,
                    group=WINAMP_GROUP,
                    key=switch.setting,
                    after_checks=True,
                )
                for switch in SWITCHES
            ),
        ],
        announce_cb=host._announce,
        declared=list(PLAYER_SETTINGS),
        go_elsewhere=lambda entry: go_to_setting(host, entry),
    )
    result = dialog.show()
    if result is None:
        return
    checks, (sleep_index, book_index, fade_index, *way_indexes), _texts = result
    # Each handler says what changed, exactly as its menu row does.
    session_checks = checks[: len(_TOGGLES)]
    saved_checks = checks[len(_TOGGLES) : len(_TOGGLES) + len(_SAVED_SWITCHES)]
    fade_on_stop, winamp_all = checks[len(_TOGGLES) + len(_SAVED_SWITCHES) :]
    for (key, _read, handler), old, new in zip(_TOGGLES, before, session_checks, strict=True):
        if new != old:
            _toggle(host, key, handler, new)
    for (_key, setter), old, new in zip(_SAVED_SWITCHES, saved_before, saved_checks, strict=True):
        if new != old:
            getattr(host, setter)(new)
    chosen = sleep_values[max(0, sleep_index)]
    if chosen != minutes:
        _set_sleep(host, chosen)
    new_book = book_values[max(0, book_index)]
    if new_book != book_minutes:
        host._set_book_minutes(new_book)
    host._set_fade_prefs(fade_values[max(0, fade_index)], bool(fade_on_stop))
    host._set_winamp_ways(_chosen_ways(way_indexes, all_winamp, bool(winamp_all)))


def _chosen_ways(way_indexes: list[int], all_before: bool, all_now: bool) -> frozenset[str]:
    """The switches set to Winamp's way: the one-switch-for-all wins when it moved."""
    if all_now != all_before:
        return frozenset(switch.name for switch in SWITCHES) if all_now else frozenset()
    return frozenset(
        switch.name for switch, index in zip(SWITCHES, way_indexes, strict=True) if index == 1
    )


def toggle_view(host: Any, key: str, handler: str) -> None:
    """Flip a View check mark (Always on Top...) as its menu row would."""
    current = dict((name, read) for name, read, _h in _TOGGLES)[key](host)
    _toggle(host, key, handler, not current)


def _toggle(host: Any, key: str, handler: str, value: bool) -> None:
    item_id = getattr(host, "_view_toggle_ids", {}).get(key)
    bar = host.frame.GetMenuBar()
    if item_id is not None and bar is not None:
        bar.Check(int(item_id), value)
    getattr(host, handler)(SimpleNamespace(IsChecked=lambda: value))


def _set_sleep(host: Any, minutes: int) -> None:
    bar = host.frame.GetMenuBar()
    for item_id, value in host._sleep_minutes_by_id.items():
        if value == minutes:
            if bar is not None:
                bar.Check(item_id, True)
            host._on_set_sleep(SimpleNamespace(GetId=lambda i=item_id: i))
            return


def go_to_setting(host: Any, entry: SettingEntry) -> None:
    """Carry focus to a main-window setting, then say where it is."""
    control = _control(host, entry.key)
    if control is None:
        return
    control.SetFocus()
    host._announce(moved_to(entry))


def _control(host: Any, key: str) -> Any:
    transport = host._player
    if key == "player.speed":
        return getattr(transport, "_rate", None)
    if key == "player.volume":
        return getattr(transport, "_volume", None)
    panel = host._dsp_panel
    control = {
        "player.eq_preset": panel._preset,
        "player.eq_bands": panel._band_sliders[0] if panel._band_sliders else None,
        "player.boost": panel._boost,
        "player.normalize": panel._normalize,
        "player.skip_silence": panel._skip_silence,
    }.get(key)
    if control is None:
        return None
    # Compact mode and the minimal window hide the tabs; the setting must be
    # seen, so they are shown and the Audio page comes forward -- without the
    # page-changed handler saying "Audio" before this says where.
    show = getattr(host, "_show_tabs_for", None)
    if callable(show):
        show(panel)
    return control
