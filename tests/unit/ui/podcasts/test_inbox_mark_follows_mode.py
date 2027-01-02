"""Every place that reads or sets "is this podcast in the Inbox?" follows the mode.

With The Inbox set to "Every podcast except the ones I leave out", the mark on a
podcast means "keep out". These places treated it as "in" whatever the mode, so
the podcast settings box was upside down and a folder's "send to the Inbox" kept
every podcast out.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.core.podcasts.inbox import in_inbox, set_in_inbox
from quill.core.podcasts.models import PodcastEpisode, PodcastSettings, PodcastShow
from quill.core.podcasts.playing_from import INBOX, playing_from
from quill.core.podcasts.subscriptions import PodcastLibrary

MODES = ("include", "exclude")


def _library(mode: str, *, inside: bool) -> tuple[PodcastLibrary, PodcastShow]:
    episode = PodcastEpisode(guid="e", title="One", audio_url="https://a.test/1.mp3")
    show = PodcastShow(id="s", title="Daily", feed_url="https://a.test/f", episodes=[episode])
    library = PodcastLibrary(shows=[show])
    library.settings = PodcastSettings(inbox_mode=mode)
    show.route_to_inbox = inside if mode == "include" else not inside
    return library, show


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("inside", [True, False])
@pytest.mark.parametrize("wanted", [True, False])
def test_setting_membership_does_what_it_says(mode: str, inside: bool, wanted: bool) -> None:
    library, show = _library(mode, inside=inside)
    set_in_inbox(library, show, wanted)
    assert in_inbox(library, show) is wanted


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("inside", [True, False])
def test_playing_from_names_the_inbox_only_when_it_is_there(mode: str, inside: bool) -> None:
    library, show = _library(mode, inside=inside)
    assert (playing_from(library, show) == INBOX) is inside


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("wanted", [True, False])
def test_folder_settings_put_every_podcast_where_the_choice_says(
    mode: str, wanted: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.ui.podcasts import folder_commands, folder_settings_dialog

    library, show = _library(mode, inside=not wanted)
    folder = library.add_folder("News")
    show.folder_id = folder.id
    monkeypatch.setattr(
        folder_settings_dialog,
        "FolderSettingsDialog",
        lambda *_a, **_k: SimpleNamespace(show=lambda: {"route_to_inbox": wanted}),
    )
    host = SimpleNamespace(
        _library=library,
        dialog=None,
        _announce=lambda _text: None,
        _on_library_changed=lambda: None,
    )
    folder_commands.open_folder_settings(host, folder.id)
    assert in_inbox(library, show) is wanted


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("inside", [True, False])
def test_file_to_inbox_folder_is_offered_for_podcasts_that_are_there(
    mode: str, inside: bool
) -> None:
    from quill.ui.podcasts import manager_menus

    library, show = _library(mode, inside=inside)
    assert manager_menus._in_inbox(SimpleNamespace(_library=library), show) is inside


@pytest.mark.parametrize("mode", MODES)
def test_personal_audio_from_a_watched_folder_arrives_in_the_inbox(mode: str) -> None:
    from quill.ui.podcasts import folder_watch

    mixin = next(
        value
        for value in vars(folder_watch).values()
        if isinstance(value, type) and hasattr(value, "_arrivals_follow_through")
    )
    library, show = _library(mode, inside=False)

    class _Stop(Exception):
        pass

    def stop(*_a: object) -> None:
        raise _Stop

    host = SimpleNamespace(
        _podcast_library=library,
        _podcast_history=SimpleNamespace(inbox_personal_audio=True),
        _save_podcast_library=stop,
    )
    with pytest.raises(_Stop):  # everything after the Inbox step is not this test's
        mixin._arrivals_follow_through(
            host, SimpleNamespace(arrivals="queue"), [(show, show.episodes[0])]
        )
    assert in_inbox(library, show)


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("inside", [True, False])
def test_the_podcast_settings_box_reads_and_saves_the_truth(mode: str, inside: bool) -> None:
    wx = pytest.importorskip("wx")
    from quill.ui.podcasts.show_settings_dialog import ShowSettingsWindow
    from tests.wx_session import shared_wx_app

    app = wx.GetApp() or shared_wx_app()
    library, show = _library(mode, inside=inside)
    frame = wx.Frame(None)
    try:
        window = ShowSettingsWindow(
            frame, library=library, show=show, announce_cb=lambda _text: None
        )
        assert window._route_inbox.GetValue() is inside
        window._route_inbox.SetValue(not inside)
        window._on_ok(None)
        assert in_inbox(library, show) is (not inside)
    finally:
        frame.Destroy()
    assert app is not None
