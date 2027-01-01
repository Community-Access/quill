from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

from quill.core.podcasts import interface_profiles as profiles
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.podcasts import interface_profiles as ui


def _host(*, upgraded: bool) -> SimpleNamespace:
    library = PodcastLibrary()
    library.settings.view_names = {"podcasts": "My podcasts"} if upgraded else {}
    return SimpleNamespace(
        frame=SimpleNamespace(IsShown=lambda: True),
        _podcast_library=library,
        _cast_menu_mode=lambda: "advanced" if upgraded else "simple",
        _podcast_history=SimpleNamespace(
            onboarding=SimpleNamespace(completed_first_run=upgraded),
            menu_mode="advanced" if upgraded else "simple",
        ),
        _save_podcast_library=Mock(),
        _announce=Mock(),
    )


def test_upgrade_keep_existing_is_one_time_and_preserves_preferences(monkeypatch) -> None:
    host = _host(upgraded=True)
    prompt = Mock(return_value=None)
    monkeypatch.setattr(ui, "_select", prompt)
    # Must never apply a different layout or rebuild menus when keeping current.
    switch = Mock()
    monkeypatch.setattr(ui, "_apply", switch)
    ui.offer_once(host)
    ui.offer_once(host)
    prompt.assert_called_once()
    switch.assert_not_called()
    assert profiles.read(host._podcast_library, "advanced")["offered"]
    assert host._podcast_library.settings.view_names == {"podcasts": "My podcasts"}


def test_new_listener_simple_is_default_even_if_dismissing(monkeypatch) -> None:
    host = _host(upgraded=False)
    monkeypatch.setattr(ui, "_select", lambda *_a, **_kw: None)
    monkeypatch.setattr(
        ui, "_refresh", lambda h, mode: setattr(h._podcast_history, "menu_mode", mode)
    )
    ui.offer_once(host)
    state = profiles.read(host._podcast_library, "simple")
    assert state["active"] == "simple"
    assert state["offered"]
    assert host._podcast_history.menu_mode == "simple"


def test_no_podcasts_but_a_previous_launch_or_menu_choice_is_still_an_upgrade(monkeypatch):
    prompt = Mock(return_value=None)
    switch = Mock()
    monkeypatch.setattr(ui, "_select", prompt)
    monkeypatch.setattr(ui, "_apply", switch)
    host = _host(upgraded=False)
    host._podcast_library.settings.default_launch_view = "queue"
    ui.offer_once(host)
    assert prompt.call_args.kwargs == {"first": True}
    assert host._podcast_library.settings.default_launch_view == "queue"
    assert profiles.read(host._podcast_library, "simple")["active"] == profiles.LEGACY

    host = _host(upgraded=False)
    host._cast_menu_mode = lambda: "advanced"
    host._podcast_history.menu_mode = "advanced"
    ui.offer_once(host)
    assert prompt.call_args.kwargs == {"first": True}
    assert profiles.read(host._podcast_library, "advanced")["active"] == profiles.LEGACY
    switch.assert_not_called()


def test_refresh_buttons_does_not_lay_out_an_unrealized_panel(monkeypatch):
    from quill.ui.podcasts import main_chapter_controls

    host = _host(upgraded=True)
    host._main_panel = Mock()
    host._main_panel.IsShownOnScreen.return_value = False
    host._favorite_toggle_btn = Mock()
    host._unfollow_btn = Mock()
    chapters = Mock()
    monkeypatch.setattr(main_chapter_controls, "refresh_main_chapter_controls", chapters)
    ui.refresh_buttons(host)
    host._favorite_toggle_btn.Show.assert_called_once_with(True)
    host._unfollow_btn.Show.assert_called_once_with(True)
    chapters.assert_called_once_with(host)
    host._main_panel.Layout.assert_not_called()
    host._main_panel.IsShownOnScreen.return_value = True
    ui.refresh_buttons(host)
    host._main_panel.Layout.assert_called_once()


def test_profile_switcher_lists_builtin_and_custom_with_descriptions(monkeypatch) -> None:
    host = _host(upgraded=True)
    state = profiles.read(host._podcast_library, "advanced")
    key = profiles.duplicate(state, "standard", "My Listening")
    state["active"] = key
    captured = []

    def choose(_parent, _title, _question, rows):
        captured.extend(rows)
        return 0

    monkeypatch.setattr(ui, "_choose", choose)
    assert ui._select(host, state) == key
    assert all(
        any(name in row for row in captured)
        for name in ("Simple", "Standard", "Advanced", "My Listening")
    )
    assert "Your own interface" in captured[0]


def test_switch_when_origin_place_is_hidden_keeps_audio_and_announces_destination() -> None:
    from quill.core.podcasts import places

    host = _host(upgraded=True)
    host._current_place = "playlists"
    host._content = SimpleNamespace(focus=Mock())
    host._place_label = lambda ident: places.label(host._podcast_library, ident)
    host._podcast_controller = SimpleNamespace(
        state=SimpleNamespace(
            episode_guid="playing",
            audio_device="test-speaker",
            position_seconds=30,
        ),
        stop=Mock(),
    )
    audio = host._podcast_controller.state
    host._visible_places = lambda: places.visible(places.layout_for(host._podcast_library))
    host.show_place = lambda ident, **_kw: setattr(host, "_current_place", ident)
    host._save_podcast_history = Mock()
    host._rebuild_places = Mock()
    host._build_menu_bar = Mock()
    state = profiles.read(host._podcast_library, "advanced")
    ui._apply(host, state, "simple")
    assert host._current_place == "podcasts"
    host._content.focus.assert_called_once()
    assert any("previous place is hidden" in args.args[0] for args in host._announce.call_args_list)
    assert host._podcast_controller.state is audio
    host._podcast_controller.stop.assert_not_called()
    assert (audio.episode_guid, audio.audio_device, audio.position_seconds) == (
        "playing",
        "test-speaker",
        30,
    )


def test_profile_shortcuts_follow_copy_and_switch_not_family_keymap(monkeypatch) -> None:
    host = _host(upgraded=True)
    host.keymap = {
        "podcasts.browse": "Ctrl+Alt+B",
        "app.go_to": "Ctrl+G",
        "podcasts.make_transcript": "Alt+Shift+T",
    }
    original = dict(host.keymap)
    host._cast_menu_mode = lambda: host._podcast_history.menu_mode
    monkeypatch.setattr(
        ui, "_refresh", lambda h, mode: setattr(h._podcast_history, "menu_mode", mode)
    )
    ui._apply(host, profiles.read(host._podcast_library, "advanced"), "simple")
    host.keymap["podcasts.browse"] = "Ctrl+Shift+F12"
    assert ui.save_shortcuts(host)
    state = profiles.read(host._podcast_library, "simple")
    key = profiles.duplicate(state, "simple", "Personal listening")
    ui._apply(host, state, key)
    assert host.keymap["podcasts.browse"] == "Ctrl+Shift+F12"
    ui._apply(host, profiles.read(host._podcast_library, "simple"), "advanced")
    assert host.keymap == original
    ui._apply(host, profiles.read(host._podcast_library, "advanced"), key)
    assert host.keymap["podcasts.browse"] == "Ctrl+Shift+F12"
    assert host.keymap["app.go_to"] == original["app.go_to"]
    assert host.keymap["podcasts.make_transcript"] == original["podcasts.make_transcript"]
    ui._apply(host, profiles.read(host._podcast_library, "simple"), profiles.LEGACY)
    assert host.keymap == original
    assert not ui.save_shortcuts(host)


def _choose_profile(host: SimpleNamespace, key: str, monkeypatch) -> str:
    monkeypatch.setattr(ui, "_refresh", lambda *_a: None)
    host._announce.reset_mock()
    ui._apply(host, profiles.read(host._podcast_library, "simple"), key)
    return host._announce.call_args.args[0]


def test_escaping_the_first_offer_sends_every_podcast_to_the_inbox_and_says_so(monkeypatch):
    host = _host(upgraded=False)
    monkeypatch.setattr(ui, "_select", lambda *_a, **_kw: None)
    monkeypatch.setattr(ui, "_refresh", lambda *_a: None)
    ui.offer_once(host)
    assert host._podcast_library.settings.inbox_mode == "exclude"
    said = host._announce.call_args.args[0]
    assert "every podcast now go to the Inbox" in said
    assert "Preferences, The Inbox" in said


def test_standard_and_advanced_chosen_first_keep_marking(monkeypatch) -> None:
    for key in ("standard", "advanced"):
        host = _host(upgraded=False)
        assert "Inbox" not in _choose_profile(host, key, monkeypatch)
        assert host._podcast_library.settings.inbox_mode == "include"


def test_leaving_simple_does_not_empty_the_inbox(monkeypatch) -> None:
    host = _host(upgraded=False)
    assert "Inbox" in _choose_profile(host, "simple", monkeypatch)
    assert "Inbox" not in _choose_profile(host, "standard", monkeypatch)
    assert host._podcast_library.settings.inbox_mode == "exclude"
    # Coming back changes nothing, so it says nothing about the Inbox.
    assert "Inbox" not in _choose_profile(host, "simple", monkeypatch)
