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


def test_the_handover_poll_stops_when_the_frame_is_destroyed(wx_session_app):
    """QUILL Cast's exit crash (0xC0000374): the 500 ms poll was stopped only
    after MainLoop returned, and a tick after the frame went sent its timer
    event to freed memory. The frame's destroy must stop it."""
    from quill.apps.cast_episode_handover import start_poll

    frame = wx.Frame(None)
    try:
        timer = start_poll(SimpleNamespace(frame=frame, _restore_from_tray=lambda: None))
        assert timer.IsRunning()
        event = wx.WindowDestroyEvent(frame)
        event.SetId(frame.GetId())  # as wxWindowBase::SendDestroyEvent sends it
        frame.GetEventHandler().ProcessEvent(event)
        assert not timer.IsRunning()
    finally:
        timer.Stop()
        frame.Destroy()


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

        host._safe_mode = False
        native = "quillcast://episode/v1/apple/gb/52/1001"
        links.open_episode_link(host, link=native + "?other=1")
        assert not pending
        links.open_episode_link(host, link=native)
        assert host._cast_episode_link_window is link
        work, callbacks = pending.pop()
        callbacks["on_success"]("cast-open-episode-link", work())
        assert len(actions) == 2  # Opening a Cast link itself does not play or queue.
        from quill.ui import say_commands

        copied = []
        monkeypatch.setattr(
            say_commands, "set_clipboard_text", lambda text: not copied.append(text)
        )
        _press(link.copy_button)
        assert copied == [native]

    finally:
        link.frame.Destroy()
        parent.Destroy()


def test_protocol_cold_launch_is_verified_before_startup_and_never_resumes_audio(
    monkeypatch, wx_call_after
):
    import sys

    from quill.apps import cast_launch, podcasts
    from quill.core import components, data_location, ipc
    from quill.platform.windows import dpi_awareness
    from quill.stability import logging_config
    from quill.ui import startup_launch

    seen = []
    link = "quillcast://episode/v1/apple/gb/52/1001"

    def frame(**options):
        seen.append(("frame", options))
        return object()

    def apply():
        seen.append("apply")

    monkeypatch.setattr(sys, "argv", ["QUILLCast", "--episode-link", link + "?extra=1"])
    monkeypatch.setattr(podcasts, "PodcastsAppFrame", frame)
    monkeypatch.setattr(data_location, "apply_pending_at_launch", apply)
    assert podcasts.main() == 2
    assert not seen

    monkeypatch.setattr(sys, "argv", ["QUILLCast", "--episode-link", link])
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    monkeypatch.setattr(ipc, "try_claim_primary_instance", lambda **kw: True)
    monkeypatch.setattr(ipc, "release_primary_instance", lambda **kw: seen.append("release"))
    monkeypatch.setattr(cast_launch, "start_poll", lambda _host: None)
    monkeypatch.setattr(components, "register_running_app", lambda *args: None)
    monkeypatch.setattr(dpi_awareness, "enable_dpi_awareness", lambda: seen.append("dpi"))
    monkeypatch.setattr(
        logging_config, "configure_logging", lambda _p: SimpleNamespace(stop=lambda: None)
    )
    monkeypatch.setattr(
        startup_launch, "present_at_launch", lambda *args, **kw: seen.append(("show", kw))
    )
    monkeypatch.setattr(wx, "App", lambda: SimpleNamespace(MainLoop=lambda: seen.append("loop")))
    wx_call_after()
    monkeypatch.setattr(links, "open_episode_link", lambda _host, **kw: seen.append(("open", kw)))
    assert podcasts.main() == 0
    assert seen == [
        "apply",
        "dpi",
        ("frame", {"safe_mode": False, "resume_last_on_launch": False}),
        ("show", {"in_tray": False, "raise_window": False}),
        ("open", {"link": link}),
        "loop",
        "release",
    ]
