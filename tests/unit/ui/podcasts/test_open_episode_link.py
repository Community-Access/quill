"""Open the same Cast command the menu uses; no network or actual playback."""

from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")

from quill.apps.podcasts_routes import CastPlaceRoutesMixin  # noqa: E402
from quill.core.podcasts.models import PodcastEpisode  # noqa: E402
from quill.ui.podcasts import episode_link_window as links  # noqa: E402


def _press(button):
    event = wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId())
    button.GetEventHandler().ProcessEvent(event)


def test_open_exact_link_requires_a_separate_play_or_queue_choice(wx_session_app, monkeypatch):
    parent = wx.Frame(None)
    said, pending, actions = [], [], []
    host = SimpleNamespace(
        frame=parent, _safe_mode=False, _announce=said.append, _task_manager=None
    )
    monkeypatch.setattr(
        links,
        "surface_tasks",
        lambda *_: SimpleNamespace(submit=lambda name, work, **kw: pending.append((work, kw))),
    )
    episode = PodcastEpisode(guid="one", title="The exact episode", audio_url="https://a.test/1")
    monkeypatch.setattr(
        links,
        "resolve_episode",
        lambda row, country, **kw: (
            ("https://a.test/feed", "Show", episode)
            if (row.episode_id, row.show_id, country) == ("1001", "52", "gb")
            else None
        ),
    )
    monkeypatch.setattr(
        links,
        "act_on_browse_episode",
        lambda _host, feed, title, item, *, enqueue, say: actions.append((feed, item, enqueue)),
    )
    CastPlaceRoutesMixin.open_cast_episode_link(host)
    link = host._cast_episode_link_window
    try:
        link.url.ChangeValue("https://podcasts.apple.com/gb/podcast/id52")
        _press(link.open_button)
        assert not pending and not actions
        assert not link.play_button.IsEnabled()

        link.url.ChangeValue("https://podcasts.apple.com/gb/podcast/id52?i=1001")
        _press(link.open_button)
        work, callbacks = pending.pop()
        callbacks["on_success"]("cast-open-episode-link", work())
        assert not actions
        assert link.play_button.IsEnabled() and link.queue_button.IsEnabled()
        _press(link.play_button)
        _press(link.queue_button)
        assert actions == [
            ("https://a.test/feed", episode, False),
            ("https://a.test/feed", episode, True),
        ]

        _press(link.open_button)
        work, callbacks = pending.pop()
        link.frame.Hide()
        callbacks["on_success"]("cast-open-episode-link", work())
        assert not link.play_button.IsEnabled()
        assert len(actions) == 2

        host._safe_mode = True
        CastPlaceRoutesMixin.open_cast_episode_link(host)
        assert host._cast_episode_link_window is link
        link.url.ChangeValue("https://podcasts.apple.com/gb/podcast/id52?i=1001")
        _press(link.open_button)
        assert not pending
        assert said[-1] == "Opening episode links is unavailable in Safe Mode."
    finally:
        link.frame.Destroy()
        parent.Destroy()
