"""QUILL Player answers the keyboard's media keys, and both settings count.

``media_global_media_keys`` and ``media_smtc`` sat in the media config with
nothing reading them, while the user guide said the media keys did nothing.
These tests drive the real window with its machine-wide doors closed
(``closed_machine_doors``: RegisterHotKey answers True and registers nothing),
so no test here touches the system-wide hotkey table and none needs the
``machine_global`` mark.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

pytestmark = pytest.mark.usefixtures("closed_machine_doors")

from quill.apps import player_media_keys as pmk  # noqa: E402
from quill.ui.media import now_playing_apps  # noqa: E402


@pytest.fixture
def player(quill_data_dir: Path, wx_session_app: Any, monkeypatch: pytest.MonkeyPatch, request):
    from tests.unit.docs._app_menu_bar import real_app_shell

    monkeypatch.setattr(sys, "platform", "win32")  # the key door is Windows-only
    with real_app_shell(monkeypatch, request, "quill.apps.player", "QuillMediaPlayerFrame") as app:
        said: list[str] = []
        app._announce = lambda message, **_kw: said.append(str(message))
        app.said = said
        yield app


def test_the_window_claims_the_four_media_keys_at_launch(player: Any) -> None:
    assert len(player._media_key_ids) == 4


def test_each_media_key_runs_the_winamp_command_it_matches(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    ran: list[str] = []
    monkeypatch.setattr(player, "_winamp_pause", lambda: ran.append("pause"))
    monkeypatch.setattr(player, "_winamp_stop", lambda: ran.append("stop"))
    monkeypatch.setattr(player, "_winamp_step", lambda step: ran.append(f"step {step}"))
    handlers = player._media_key_handlers()
    for action in ("play_pause", "stop", "next", "previous"):
        handlers[action]()
    assert ran == ["pause", "stop", "step 1", "step -1"]


def test_a_media_key_with_nothing_open_says_so(player: Any) -> None:
    player._media_key_handlers()["play_pause"]()
    assert player.said[-1] == "Nothing is playing."


def test_turning_the_media_keys_off_releases_them_and_is_remembered(player: Any) -> None:
    player._set_media_keys_enabled(False)
    assert player._media_key_ids == []
    assert pmk.pref_on(pmk.MEDIA_KEYS_KEY) is False
    assert player.said[-1] == "The keyboard's media keys are left to other apps."
    player._set_media_keys_enabled(True)
    assert len(player._media_key_ids) == 4
    assert pmk.pref_on(pmk.MEDIA_KEYS_KEY) is True


def test_a_launch_with_the_media_keys_off_claims_none(
    quill_data_dir: Path, wx_session_app: Any, monkeypatch: pytest.MonkeyPatch, request
) -> None:
    from tests.unit.docs._app_menu_bar import real_app_shell

    monkeypatch.setattr(sys, "platform", "win32")
    pmk.save_pref(pmk.MEDIA_KEYS_KEY, False)
    with real_app_shell(monkeypatch, request, "quill.apps.player", "QuillMediaPlayerFrame") as app:
        assert getattr(app, "_media_key_ids", []) == []


def test_both_settings_default_to_on_as_the_media_config_says(quill_data_dir: Path) -> None:
    assert pmk.pref_on(pmk.MEDIA_KEYS_KEY) is True
    assert pmk.pref_on(pmk.NOW_PLAYING_CARD_KEY) is True


def test_the_now_playing_card_follows_its_setting(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    shown: list[str] = []
    cleared: list[object] = []
    monkeypatch.setattr(
        now_playing_apps, "update_now_playing", lambda _e, **kw: shown.append(kw["title"]) or True
    )
    monkeypatch.setattr(now_playing_apps, "clear_now_playing", lambda e: cleared.append(e) or True)
    assert now_playing_apps.refresh_player_card(player, title="Dracula") is True
    player._set_now_playing_card_enabled(False)
    assert cleared, "turning the card off takes down what is on it"
    assert now_playing_apps.refresh_player_card(player, title="Emma") is False
    assert shown == ["Dracula"]
    assert player.said[-1] == "Windows no longer shows what QUILL Player is playing."


def test_preferences_offers_both_switches_and_runs_their_handlers(
    player: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.apps import player_preferences
    from quill.ui import app_preferences_dialog

    seen: dict[str, Any] = {}

    class _Dialog:
        def __init__(self, _parent: Any, **kwargs: Any) -> None:
            seen.update(kwargs)

        def show(self) -> Any:
            checks = [box.value for box in seen["checkboxes"]]
            keys = [box.key for box in seen["checkboxes"]]
            checks[keys.index("player.media_keys")] = False
            checks[keys.index("player.now_playing_card")] = False
            # Sleep off, books at the second length; the rest as they were.
            choices = [choice.selected_index for choice in seen["choices"]]
            return checks, [0, 1, *choices[2:]], []

    monkeypatch.setattr(app_preferences_dialog, "PreferencesDialog", _Dialog)
    ran: list[tuple[str, bool]] = []
    monkeypatch.setattr(player, "_set_media_keys_enabled", lambda on: ran.append(("keys", on)))
    monkeypatch.setattr(
        player, "_set_now_playing_card_enabled", lambda on: ran.append(("card", on))
    )
    player_preferences.open_preferences(player)
    keys = [box.key for box in seen["checkboxes"]]
    assert "player.media_keys" in keys and "player.now_playing_card" in keys
    declared = {entry.key for entry in seen["declared"]}
    assert {"player.media_keys", "player.now_playing_card"} <= declared
    assert ran == [("keys", False), ("card", False)]
