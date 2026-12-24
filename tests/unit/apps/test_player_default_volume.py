"""QUILL Player's default volume (owner, 2026-12-24): "we need a key to set a
default volume and allow you to return to it."

Set Default Volume (Ctrl+Alt+Shift+Home) keeps the level, Return to Default
Volume (Ctrl+0) goes back to it, and with none kept it goes to the starting
volume and says so. The level is in the Player's own settings file, so it
outlives the window; Preferences can choose it and open the Player at it.

Speech is caught one level below ``_announce``, so the announcement service
path -- the one braille follows -- is the one under test.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

pytestmark = pytest.mark.usefixtures("closed_machine_doors")


@pytest.fixture
def player(quill_data_dir: Path, wx_session_app: Any, monkeypatch: pytest.MonkeyPatch, request):
    from tests.unit.docs._app_menu_bar import real_app_shell

    with real_app_shell(monkeypatch, request, "quill.apps.player", "QuillMediaPlayerFrame") as app:
        spoken: list[str] = []
        app._speak_announcement = lambda message, **_kw: spoken.append(str(message))
        app.spoken = spoken
        yield app


def _saved_prefs() -> dict[str, Any]:
    from quill.core.paths import app_data_dir
    from quill.ui.media.output_device_apps import MEDIA_PLAYER_PREFS

    return json.loads((app_data_dir() / MEDIA_PLAYER_PREFS).read_text(encoding="utf-8"))


# -- the sentences ---------------------------------------------------------------


def test_the_sentences_say_the_level_in_percent() -> None:
    from quill.core.media import default_volume as dv

    assert dv.set_text(60) == "Default volume set to 60 percent."
    assert dv.returned_text(60) == "Volume 60 percent, your default."
    assert dv.unset_text() == (
        "Volume 100 percent, the starting volume. No default volume is set yet; "
        "Ctrl+Alt+Shift+Home makes the volume you have your default."
    )


@pytest.mark.parametrize(
    ("raw", "value"),
    [("", None), ("-1", None), ("junk", None), ("60", 60), ("0", 0), ("140", 100), ("42.0", 42)],
)
def test_a_saved_default_reads_back_or_is_none(raw: str, value: int | None) -> None:
    from quill.core.media.default_volume import parse_default_volume

    assert parse_default_volume(raw) == value


def test_the_preferences_list_holds_a_level_off_the_grid() -> None:
    from quill.core.media.default_volume import NOT_SET, choice_label, choice_values

    plain = choice_values(None)
    assert plain[0] == NOT_SET and plain[1:] == list(range(5, 101, 5))
    assert choice_values(60) == plain
    odd = choice_values(63)
    assert odd[0] == NOT_SET and 63 in odd and odd[1:] == sorted(odd[1:])
    assert choice_label(NOT_SET) == "Not set (the Player starts at 100 percent)"
    assert choice_label(63) == "63 percent"


def test_the_two_settings_are_reserved_and_declared() -> None:
    from quill.core.app_settings_index import PLAYER_SETTINGS
    from quill.core.media import default_volume as dv
    from quill.core.media.config import MEDIA_DEFAULTS

    assert MEDIA_DEFAULTS[dv.DEFAULT_VOLUME_KEY] == dv.NOT_SET
    assert MEDIA_DEFAULTS[dv.START_AT_DEFAULT_KEY] is False  # off to start with
    keys = {entry.key for entry in PLAYER_SETTINGS}
    assert {"player.default_volume", "player.start_at_default_volume"} <= keys


# -- the keys, in the real window --------------------------------------------------


def test_set_keeps_the_volume_and_says_so(player: Any) -> None:
    player._player.set_volume(60)
    player._on_set_default_volume()
    assert player.spoken[-1] == "Default volume set to 60 percent."
    assert _saved_prefs()["media_default_volume"] == "60"  # on disk: outlives the window


def test_return_goes_back_to_the_default(player: Any) -> None:
    player._player.set_volume(60)
    player._on_set_default_volume()
    player._player.set_volume(25)
    player._on_return_to_default_volume()
    assert player._player.volume() == 60
    assert player.spoken[-1] == "Volume 60 percent, your default."


def test_return_with_no_default_goes_to_the_starting_volume_and_says_so(player: Any) -> None:
    player._player.set_volume(30)
    player._on_return_to_default_volume()
    assert player._player.volume() == 100
    assert player.spoken[-1].startswith("Volume 100 percent, the starting volume.")
    assert "Ctrl+Alt+Shift+Home" in player.spoken[-1]


def test_the_default_survives_a_restart(player: Any) -> None:
    from quill.apps.player_default_volume import kept_default_volume

    player._player.set_volume(45)
    player._on_set_default_volume()
    # What a new window reads: the file, not this window's state.
    assert kept_default_volume() == 45


def test_return_follows_the_say_the_volume_switch(player: Any) -> None:
    from quill.apps.player_transport import save_deck_pref
    from quill.core.media.deck_settings import spoken_key

    player._player.set_volume(70)
    player._on_set_default_volume()
    save_deck_pref(spoken_key("volume"), "off")
    player._player.set_volume(10)
    before = len(player.spoken)
    player._on_return_to_default_volume()
    assert player._player.volume() == 70 and len(player.spoken) == before


def test_start_at_my_default_volume_is_off_until_chosen(player: Any) -> None:
    from quill.apps.player_transport import save_deck_pref
    from quill.core.media import default_volume as dv

    save_deck_pref(dv.DEFAULT_VOLUME_KEY, "40")
    player._player.set_volume(100)
    player._apply_start_volume()
    assert player._player.volume() == 100  # not chosen: the Player starts at 100
    save_deck_pref(dv.START_AT_DEFAULT_KEY, "on")
    before = len(player.spoken)
    player._apply_start_volume()
    assert player._player.volume() == 40 and len(player.spoken) == before  # silent


def test_preferences_rows_choose_and_save_the_default(player: Any) -> None:
    from quill.apps.player_default_volume import (
        apply_preference_rows,
        kept_default_volume,
        preference_rows,
    )
    from quill.core.media.default_volume import choice_values

    choice, check = preference_rows()
    assert choice.options[choice.selected_index].startswith("Not set")
    assert not check.value and choice.help_text.startswith("Default volume:")
    assert check.help_text.startswith("Start at my default volume:")
    apply_preference_rows(choice_values(None).index(75), True)
    assert kept_default_volume() == 75
    choice, check = preference_rows()
    assert choice.options[choice.selected_index] == "75 percent" and check.value
    apply_preference_rows(0, False)  # Not set
    assert kept_default_volume() is None


def test_both_rows_are_on_the_sound_menu(player: Any) -> None:
    bar = player.frame.GetMenuBar()
    sound = bar.GetMenu(bar.FindMenu("Sound"))
    labels = [item.GetItemLabel() for item in sound.GetMenuItems()]
    assert "Set Default V&olume\tCtrl+Alt+Shift+Home" in labels
    assert "&Return to Default Volume\tCtrl+0" in labels


def test_the_deck_leaves_both_keys_to_the_menu() -> None:
    from quill.ui.radio.winamp_keys import player_keymap_rows, resolve_player_action

    for on_deck in (False, True):
        for in_playlist in (False, True):
            where = {"on_deck": on_deck, "in_playlist": in_playlist}
            assert resolve_player_action("0", ctrl=True, **where) is None
            assert resolve_player_action("HOME", ctrl=True, alt=True, shift=True, **where) is None
    keys = dict(player_keymap_rows())
    assert keys["Ctrl+0"] == "Return to your default volume"
    assert keys["Ctrl+Alt+Shift+Home"].startswith("Set Default Volume")
