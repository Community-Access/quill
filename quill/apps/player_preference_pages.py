"""QUILL Player's Preferences categories, and the hook for adding one.

Jeff (2026-12-24): "player should have multiple categories for settings to
declutter the user interface." Preferences (Ctrl+,) had grown to some forty
rows in one window. It is now a category list on the left and one page beside
it -- the family's pattern (Weather's settings, Capture's Preferences), drawn
by :class:`quill.ui.app_preferences_dialog.PreferenceCategory`:

* **General** -- When closing the window, Show what is playing in Windows, and
  the box of settings that last only until the Player closes (Compact mode, Magical mode, Always on
  top, the sleep timer).
* **Playback** -- the seek, jump and review steps, Speed Steps and Fastest
  Speed, the crossfade, and how stopping fades.
* **Volume** -- how much Up and Down change it, the default volume, and
  whether the Player starts at it.
* **Sound and Effects** -- the output device, App Sounds, and the way to the
  equalizer and the effects (they stay on the main window's Audio and Effects
  pages, where you hear them change as you play) and Restore Sound Defaults.
* **Speech and Feedback** -- what each kind of key says.
* **Keyboard** -- the media keys, Slider Keys, and the Winamp Keys box.

Which row goes where is decided here by its settings-index key
(:func:`category_of`), so :mod:`quill.apps.player_preferences` keeps building
its rows in the order its positional results expect. A page with nothing on
it is never drawn: there are no placeholders.

**Adding a page** (the VST3 Plugins page is the first customer)::

    from quill.apps.player_preference_pages import PlayerCategory, add_category

    def _build(host, page, sizer):
        check = wx.CheckBox(page, label="Use &plugins")
        check.SetHelpText("Use plugins: ...")
        sizer.Add(check, 0, wx.ALL, 8)
        return lambda: save_plugins_on(check.GetValue())  # run on OK only

    add_category(PlayerCategory("Plugins", "Plugins: ...", _build, before=""))

*build* runs while the window is built; whatever it returns is called when OK
is pressed (never on Cancel). Controls it makes are found by Find a setting
like any other, and F1 reads their own ``SetHelpText``. Keep each page's
``&`` letters distinct from each other (GATE-14); the category list owns none.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from quill.apps.player_deck_prefs import CROSSFADE_GROUP, KEYS_GROUP, SAY_GROUP
from quill.apps.player_default_volume import VOLUME_GROUP
from quill.apps.player_winamp_switches import WINAMP_GROUP

__all__ = [
    "CATEGORIES",
    "FADE_GROUP",
    "GENERAL",
    "KEYBOARD",
    "PLAYBACK",
    "SOUND",
    "SOUND_GROUP",
    "SPEECH",
    "SPEED_GROUP",
    "VOLUME",
    "PlayerCategory",
    "add_category",
    "category_of",
    "dialog_categories",
    "last_category",
    "place",
    "remember_category",
]

GENERAL = "General"
PLAYBACK = "Playback"
VOLUME = "Volume"
SOUND = "Sound and Effects"
SPEECH = "Speech and Feedback"
KEYBOARD = "Keyboard"

#: The box Shift+V's fade settings sit in.
FADE_GROUP = "Stopping"
#: The box Speed Steps and Fastest Speed sit in.
SPEED_GROUP = "Speed"
#: The box of ways to the main window's sound pages.
SOUND_GROUP = "Equalizer and effects"

#: (name, what F1 says about the page, its boxes in order), in the list's order.
CATEGORIES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        GENERAL,
        "General: what closing the window does, whether Windows shows what is "
        "playing, and the settings that last only until the Player closes -- "
        "Compact mode, Magical mode, Always on top and the sleep timer.",
        (),
    ),
    (
        PLAYBACK,
        "Playback: how far the seek and jump keys go, what Shift+R reviews, the "
        "speed steps, the crossfade between tracks, and how stopping fades.",
        (KEYS_GROUP, SPEED_GROUP, CROSSFADE_GROUP, FADE_GROUP),
    ),
    (
        VOLUME,
        "Volume: how much Up and Down change it, your default volume, and "
        "whether the Player starts at it.",
        (VOLUME_GROUP,),
    ),
    (
        SOUND,
        "Sound and Effects: the sound card the book plays out of, where the "
        "app's own sounds play, and the way to the equalizer and the effects, "
        "which stay on the main window's Audio and Effects pages so you hear "
        "them change as you play.",
        (SOUND_GROUP,),
    ),
    (
        SPEECH,
        "Speech and Feedback: what each kind of key says when you press it.",
        (SAY_GROUP,),
    ),
    (
        KEYBOARD,
        "Keyboard: the keyboard's media keys, which way the arrows move a "
        "slider, and each key QUILL Player answers differently from Winamp.",
        (WINAMP_GROUP,),
    ),
)

#: Each row's settings-index key, by page. A key listed nowhere goes on
#: General, the first page, so a new row is never lost -- only untidy.
_KEYS: dict[str, tuple[str, ...]] = {
    GENERAL: (
        "player.compact",
        "player.magical",
        "player.on_top",
        "player.sleep",
        "player.now_playing_card",
        "player.close_action",
    ),
    PLAYBACK: (
        "player.seek_step",
        "player.long_jump",
        "player.review_seconds",
        "app.speed_steps",
        "app.fastest_speed",
        "player.crossfade",
        "player.crossfade_seconds",
        "player.crossfade_manual",
        "player.stop_fade_seconds",
        "player.fade_on_stop",
    ),
    VOLUME: ("player.volume_step", "player.default_volume", "player.start_at_default_volume"),
    SOUND: (
        "player.output_device",
        "player.output_recovery",
        "app.sounds",
        "player.to_equalizer",
        "player.to_effects",
        "player.restore_sound",
    ),
    KEYBOARD: ("player.media_keys", "app.slider_keys", "player.winamp_keys"),
}

#: Rows whose box changes with the page: Up and Down's volume step was in the
#: Deck keys box, and now sits with the rest of the volume.
_REGROUPED = {"player.volume_step": VOLUME_GROUP}


@dataclass(frozen=True)
class PlayerCategory:
    """A page another feature adds to the Player's Preferences.

    *build* is called as ``build(host, page, sizer)``; it may return a function
    to run on OK. *before* names the page it goes in front of ("" or a name
    not listed: last). *keys* are settings-index keys of spec rows that should
    land on this page rather than on General.
    """

    name: str
    help_text: str
    build: Callable[[Any, Any, Any], Callable[[], None] | None] | None = None
    before: str = ""
    keys: tuple[str, ...] = field(default=())


#: Pages added by :func:`add_category`, in the order they were added.
_EXTRA: list[PlayerCategory] = []


def add_category(category: PlayerCategory) -> None:
    """Add a page to the Player's Preferences, or replace the one of that name.

    A category named like one of the Player's own pages (Speech and Feedback)
    is not a second page: its *build* runs on that page, after the page's rows.
    """
    _EXTRA[:] = [extra for extra in _EXTRA if extra.name != category.name]
    _EXTRA.append(category)


def category_of(key: str) -> str:
    """The page a row is drawn on, by its settings-index key."""
    if key.startswith("player.say_"):
        return SPEECH
    if key.startswith("player.winamp_"):
        return KEYBOARD
    for name, keys in _KEYS.items():
        if key in keys:
            return name
    for extra in _EXTRA:
        if key in extra.keys:
            return extra.name
    return GENERAL


def place(specs: list[Any]) -> list[Any]:
    """Give each spec its page (and its box, where that moved); order untouched."""
    for spec in specs:
        key = str(getattr(spec, "key", "") or "")
        spec.category = category_of(key)
        if key in _REGROUPED:
            spec.group = _REGROUPED[key]
    return specs


def dialog_categories(host: Any, on_ok: list[Callable[[], None]]) -> list[Any]:
    """The shared dialog's pages: the Player's six, then any added.

    Each added page's save function, if its *build* returns one, is appended
    to *on_ok* as the window is built.
    """
    from quill.ui.app_preferences_dialog import PreferenceCategory

    pages = [PreferenceCategory(name, text, groups=groups) for name, text, groups in CATEGORIES]
    for extra in _EXTRA:
        names = [page.name for page in pages]
        if extra.name in names:  # joins that page: its rows go after the page's own
            page = pages[names.index(extra.name)]
            page.build = _builder(host, extra, on_ok)
            page.help_text = extra.help_text or page.help_text
            continue
        at = names.index(extra.before) if extra.before in names else len(pages)
        pages.insert(
            at, PreferenceCategory(extra.name, extra.help_text, _builder(host, extra, on_ok))
        )
    return pages


def _builder(
    host: Any, extra: PlayerCategory, on_ok: list[Callable[[], None]]
) -> Callable[[Any, Any], None] | None:
    build = extra.build
    if build is None:
        return None

    def _build(page: Any, sizer: Any) -> None:
        save = build(host, page, sizer)
        if callable(save):
            on_ok.append(save)

    return _build


#: Where the page last open is kept, in the Player's own settings file.
_LAST_KEY = "preferences_category"


def last_category() -> str:
    """The page Preferences was on when it last closed ("" the first time)."""
    from quill.apps.player_transport import deck_pref

    return deck_pref(_LAST_KEY)


def remember_category(name: str) -> None:
    """Open on *name* next time. Silent: it is a convenience, not a setting."""
    from quill.apps.player_transport import save_deck_pref

    if name:
        save_deck_pref(_LAST_KEY, name)
