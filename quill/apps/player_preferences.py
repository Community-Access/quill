"""QUILL Player's Preferences (Ctrl+,): one searchable place to set it up.

The player's settings were scattered (qc.md X-01): three View check marks, a
Sleep Timer submenu, an output-device window, and the Audio tab and player
controls in the main window. Every other app in the family answers Ctrl+,
with Preferences and a *Find a setting* field; this is the player's.

It is honest about what lasts. Compact mode, Magical mode, Always on top and
the sleep timer have always reset when the player closes, so they sit in a
box labelled **This session only** rather than beside the output device,
which is saved. Each row drives the same handler its menu row does, and the
check marks are kept true. Since 1.0.0 the keyboard's media keys and Windows'
now-playing card live only here (:mod:`quill.apps.player_media_keys`), and so
do the Deck's steps, the crossfade and what each kind of key says
(:mod:`quill.apps.player_deck_prefs`).

Since 1.0.0 it also holds Shift+V's fade (how long, and whether plain V fades
too) and the **Winamp Keys** box: each key QUILL Player answers differently
from Winamp, with Winamp's way one choice away, and "Use Winamp's keys
wherever they differ" to set them all (:mod:`quill.apps.player_winamp_switches`).

Settings that live in the main window -- speed, volume and the Audio tab --
stay there. The search reaches them through
:data:`quill.core.app_settings_index.PLAYER_SETTINGS`: choose *Skip silence*
and Preferences closes, the Audio tab comes forward (leaving Compact mode if
it was hiding it), focus lands on the checkbox, and you hear where you are.

Since 2026-12 the window is in categories -- General, Playback, Volume, Sound
and Effects, Speech and Feedback, Keyboard -- with focus starting in Find a
setting (Tab reaches the category list) and Ctrl+Tab between pages; it opens
on the page last open. Which row is on
which page, and the hook a later page (VST3 Plugins) uses, are in
:mod:`quill.apps.player_preference_pages`. Only the layout moved: the rows are
built here in the order they always were, so the positional results did not
change. Sound and Effects also leads to the equalizer and the effects, which
stay in the main window, and runs Restore Sound Defaults.

Split from :mod:`quill.apps.player`, which is at its GATE-11 ceiling.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from quill.apps import player_preference_pages as pages
from quill.apps.player_close import (
    CLOSE_ACTION_LABELS,
    _close_action_index,
    _close_action_value,
    save_close_action,
    saved_close_action,
)
from quill.apps.player_media_keys import MEDIA_KEYS_KEY, NOW_PLAYING_CARD_KEY, pref_on
from quill.apps.player_sleep import CUSTOM, SLEEP_CHOICES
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

#: Sleep Timer choices, in the submenu's order (quill.apps.player_sleep), as
#: (label, minutes); Custom minutes asks a question, so it stays on the menu.
_SLEEP_CHOICES = tuple((label, minutes) for minutes, label in SLEEP_CHOICES if minutes != CUSTOM)

#: (menu-id key, current-value reader, handler name) per View toggle.
_TOGGLES = (
    ("compact", lambda host: bool(host._compact), "_on_toggle_compact"),
    ("magical", lambda host: bool(host._magical), "_on_toggle_magical"),
    ("on_top", lambda host: _on_top(host), "_on_toggle_ontop"),
)

#: The box Shift+V's fade settings sit in.
_FADE_GROUP = pages.FADE_GROUP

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
    bar = host.frame.GetMenuBar() or getattr(host, "_classic_menu", None)
    for item_id, minutes in getattr(host, "_sleep_minutes_by_id", {}).items():
        if bar is not None and bar.IsChecked(item_id):
            return int(minutes)
    return 0


def open_preferences(host: Any) -> None:
    """File > Preferences (Ctrl+,)."""
    from quill.apps import player_speech_prefs  # noqa: F401 - joins Speech and Feedback
    from quill.apps.player_deck_prefs import apply_deck_rows, deck_rows
    from quill.apps.player_default_volume import apply_preference_rows, preference_rows
    from quill.apps.player_output_recovery import choose_policy
    from quill.core.media.fade import FADE_SECONDS_CHOICES, fade_seconds_label
    from quill.ui import ai_task_notify, app_sounds, slider_keys, speed_prefs
    from quill.ui.app_preferences_dialog import (
        PreferenceAction,
        PreferenceCheckbox,
        PreferenceChoice,
        PreferencesDialog,
    )

    before = [read(host) for _key, read, _handler in _TOGGLES]
    saved_before = [pref_on(key) for key, _setter in _SAVED_SWITCHES]
    minutes = _sleep_minutes(host)
    deck = deck_rows()
    default_volume, start_at_default = preference_rows()  # the Volume box
    sleep_values = [value for _label, value in _SLEEP_CHOICES]
    fade_values = list(FADE_SECONDS_CHOICES)
    fade_before, fade_on_stop_before = saved_fade_seconds(), saved_fade_on_stop()
    close_before = saved_close_action()
    ways_before = host._winamp_ways()
    all_winamp = len(ways_before) == len(SWITCHES)
    on_ok: list[Any] = []  # an added page's save, run on OK only
    opened: list[Any] = []  # the dialog, for the buttons that leave it
    dialog = PreferencesDialog(
        host.frame,
        app_title="QUILL Player",
        categories=pages.dialog_categories(host, on_ok),
        initial_category=pages.last_category(),
        actions=pages.place([
            PreferenceAction(
                "Audio Output &Device...",
                "Audio Output Device: which sound card the book plays out of. "
                "Saved for next time. Opens now.",
                host._choose_output_device,
                key="player.output_device",
            ),
            PreferenceAction(
                "Audio Output Reco&very...",
                "Choose whether an unavailable selected device pauses, waits or uses "
                "the system default. Recovery never starts playing without you.",
                lambda: choose_policy(host),
                key="player.output_recovery",
            ),
            _default_player_action(host),
            app_sounds.preference_action(host, key=app_sounds.SETTING_KEY),
            slider_keys.preference_action(host),
            *_grouped(speed_prefs.preference_actions(host), pages.SPEED_GROUP),
            *_sound_routes(host, opened),
            ai_task_notify.preference_action(host),  # #2559
        ]),
        checkboxes=pages.place([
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
            *deck.checkboxes,
            start_at_default,
        ]),
        choices=pages.place([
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
            PreferenceChoice(
                "When c&losing the window:",
                "When closing the window: what Alt+F4 and the title bar's X do. "
                "Exit quits, saving your place. Minimize to Tray keeps playing with "
                "the window in the system tray; the tray icon brings it back. Ask "
                "every time asks while something is playing, and just exits when "
                "nothing is. File > Exit and the tray's Exit always quit. Saved "
                "for next time.",
                list(CLOSE_ACTION_LABELS),
                _close_action_index(close_before),
                key="player.close_action",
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
            *deck.choices,
            default_volume,
        ]),
        announce_cb=host._announce,
        declared=list(PLAYER_SETTINGS),
        go_elsewhere=lambda entry: go_to_setting(host, entry),
    )
    opened.append(dialog)
    result = dialog.show()
    pages.remember_category(str(getattr(dialog, "category", "") or ""))
    if result is None:
        return
    checks, (sleep_index, fade_index, close_index, *rest), _texts = result
    # The Volume box's two rows are last in both lists.
    *checks, start_at_default_on = checks
    *rest, default_volume_index = rest
    way_indexes, deck_indexes = rest[: len(SWITCHES)], rest[len(SWITCHES) :]
    # Each handler says what changed, exactly as its menu row does.
    session_checks = checks[: len(_TOGGLES)]
    saved_checks = checks[len(_TOGGLES) : len(_TOGGLES) + len(_SAVED_SWITCHES)]
    first_deck = len(_TOGGLES) + len(_SAVED_SWITCHES) + 2
    fade_on_stop, winamp_all = checks[first_deck - 2 : first_deck]
    for (key, _read, handler), old, new in zip(_TOGGLES, before, session_checks, strict=True):
        if new != old:
            _toggle(host, key, handler, new)
    for (_key, setter), old, new in zip(_SAVED_SWITCHES, saved_before, saved_checks, strict=True):
        if new != old:
            getattr(host, setter)(new)
    chosen = sleep_values[max(0, sleep_index)]
    if chosen != minutes:
        _set_sleep(host, chosen)
    host._set_fade_prefs(fade_values[max(0, fade_index)], bool(fade_on_stop))
    save_close_action(_close_action_value(close_index))
    host._set_winamp_ways(_chosen_ways(way_indexes, all_winamp, bool(winamp_all)))
    apply_deck_rows(host, list(checks[first_deck:]), list(deck_indexes))
    apply_preference_rows(default_volume_index, bool(start_at_default_on))
    for save in on_ok:
        save()


def _grouped(specs: list[Any], group: str) -> list[Any]:
    for spec in specs:
        spec.group = group
    return specs


def _sound_routes(host: Any, opened: list[Any]) -> list[Any]:
    """Sound and Effects' ways to the main window's Audio and Effects pages.

    The equalizer and the effects stay in the main window, where each change
    is heard as it is made; these close Preferences (keeping what was changed
    here, as Find a setting does) and put focus on the page.
    """
    from quill.ui.app_preferences_dialog import PreferenceAction

    entries = {entry.key: entry for entry in PLAYER_SETTINGS}

    def leave_for(key: str) -> Any:
        return lambda: opened[0].leave_for(entries[key]) if opened else None

    return [
        PreferenceAction(
            "&Equalizer on the Audio Page...",
            "Equalizer on the Audio Page: closes Preferences, keeping what you "
            "changed here, and goes to the equalizer preset on the main window's "
            "Audio page -- the ten bands, Volume boost, Normalize and Skip "
            "silence are beside it.",
            leave_for("player.eq_preset"),
            group=pages.SOUND_GROUP,
            key="player.to_equalizer",
        ),
        PreferenceAction(
            "Sound Effects on the Effects &Page...",
            "Sound Effects on the Effects Page: closes Preferences, keeping what "
            "you changed here, and goes to the main window's Effects page -- "
            "Night mode, Voice clarity, the compressor and the rest.",
            leave_for("player.effects"),
            group=pages.SOUND_GROUP,
            key="player.to_effects",
        ),
        PreferenceAction(
            "&Restore Sound Defaults",
            "Restore Sound Defaults (Ctrl+Alt+Shift+0): the equalizer flat, Volume "
            "boost, Normalize, Skip silence and every effect off, now. Volume, "
            "Balance and Mono stay, and what is remembered for a book is kept.",
            lambda: host._on_restore_sound_defaults(),
            group=pages.SOUND_GROUP,
            key="player.restore_sound",
        ),
    ]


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
    bar = host.frame.GetMenuBar() or getattr(host, "_classic_menu", None)
    if item_id is not None and bar is not None:
        bar.Check(int(item_id), value)
    getattr(host, handler)(SimpleNamespace(IsChecked=lambda: value))


def _set_sleep(host: Any, minutes: int) -> None:
    bar = host.frame.GetMenuBar() or getattr(host, "_classic_menu", None)
    for item_id, value in host._sleep_minutes_by_id.items():
        if value == minutes:
            if bar is not None:
                bar.Check(item_id, True)
            host._on_set_sleep(SimpleNamespace(GetId=lambda i=item_id: i))
            return


def go_to_setting(host: Any, entry: SettingEntry) -> None:
    """Carry focus to a main-window setting, then say where it is."""
    if getattr(host, "_classic_active", False):
        if entry.key in ("player.eq_preset", "player.eq_bands", "player.boost"):
            from quill.core.media.player_classic_commands import EQ

            if EQ not in host._classic_windows:
                host._toggle_classic_window(EQ)
            else:
                host._focus_classic_window(EQ)
        else:
            host._announce(
                "Restore normal layout to open this control; playback keys remain available."
            )
        return
    control = _control(host, entry.key)
    if control is None:
        return
    control.SetFocus()
    host._announce(moved_to(entry))


def _first_control(host: Any, panel: Any) -> Any:
    """The Effects page's first control, with the page shown."""
    if panel is None:
        return None
    show = getattr(host, "_show_tabs_for", None)
    if callable(show):
        show(panel)
    return next((c for c in panel.GetChildren() if c.IsEnabled() and c.AcceptsFocus()), None)


def _control(host: Any, key: str) -> Any:
    transport = host._player
    if key == "player.speed":
        return getattr(transport, "_rate", None)
    if key == "player.volume":
        return getattr(transport, "_volume", None)
    if key == "player.effects":
        return _first_control(host, getattr(host, "_effects_panel", None))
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


def _default_player_action(host: Any) -> Any:
    from quill.apps.player_windows_defaults import open_windows_defaults
    from quill.ui.app_preferences_dialog import PreferenceAction

    return PreferenceAction(
        "Set as Default Media Player...",
        "Open Windows Default apps; choose QUILL Player for each supported file type. "
        "Nothing changes automatically. Install Player if it is not listed.",
        lambda: open_windows_defaults(host),
        key="player.windows_default",
    )
