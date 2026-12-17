"""Exercise Delete in Notifications and Add Podcast's normal follow completion."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
import wx

from quill.core import notifications
from quill.core.podcasts import feed_reader, settings_catalog, show_policy
from quill.core.podcasts.models import PodcastEpisode
from quill.core.podcasts.settings_resolver import set_value
from quill.core.podcasts.settings_types import LEVEL_GLOBAL
from quill.core.podcasts.subscriptions import PodcastLibrary, load_library, save_library
from quill.ui import outcome_report
from quill.ui.podcasts.add_podcast_dialog import AddPodcastWindow
from quill.ui.podcasts.places_host import CastPlacesHostMixin


def test_delete_failure_keeps_the_selected_notice_for_retry(tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(notifications, "notifications_path", lambda: tmp_path / "notices.json")
    (notice,) = notifications.add_notification("New episode")
    host = CastPlacesHostMixin()
    host._current_place = "notifications"
    host._podcast_library = PodcastLibrary()
    host._list_selected_data = lambda: ("notice", notice.id)
    event = SimpleNamespace(GetKeyCode=lambda: wx.WXK_DELETE)
    said, refresh = [], []
    host._announce = said.append
    host._refresh_place = lambda *, keep: refresh.append(keep)

    def locked(*_args):
        raise PermissionError("private-path")

    with monkeypatch.context() as patch:
        patch.setattr(notifications, "save_notifications", locked)
        host._on_content_list_key(event)
    assert len(said) == 1 and "could not" in said[0].lower() and "Delete" in said[0]
    assert "private-path" not in said[0] + caplog.text
    assert not refresh and notifications.load_notifications() == [notice]
    host._on_content_list_key(event)
    assert "Notification removed" in said[-1]
    assert refresh == [False] and notifications.load_notifications() == []
    host._on_content_list_key(event)  # a stale selection no longer in the store
    assert "Reopen Notifications" in said[-1]
    assert refresh == [False]


@pytest.mark.parametrize("failed", [False, True])
def test_follow_saves_download_choices_and_reports_any_partial_result(
    tmp_path, monkeypatch, caplog, failed
):
    library = PodcastLibrary()
    for key, value in (("backfill_mode", "newest"), ("backfill_count", 10)):
        set_value(library, settings_catalog.definition(key), value, level=LEVEL_GLOBAL)
    if failed:

        def unavailable(*_args):
            raise ValueError("private-feed-data")

        monkeypatch.setattr(show_policy, "backfill_episodes", unavailable)
    saves, said, labels, outcomes, focus = [], [], [], [], []
    monkeypatch.setattr(
        outcome_report, "report_outcome", lambda _host, _action, text, **_kw: said.append(text)
    )
    monkeypatch.setattr(
        outcome_report, "keep_outcome", lambda _action, text, **kw: outcomes.append((text, kw))
    )
    window = object.__new__(AddPodcastWindow)
    window._library = library

    def save():
        save_library(tmp_path, library)
        saved = load_library(tmp_path, strict=True)
        saves.append(saved.shows[0].episodes[0].mode_override)

    window._on_library_changed = save
    window._announce = said.append
    window._status = SimpleNamespace(SetLabel=labels.append)
    window._url_ctrl = SimpleNamespace(SetValue=lambda _v: None)
    window._return_focus_to_results = focus.append
    episode = PodcastEpisode(guid="one", title="First", audio_url="https://example.invalid/1.mp3")
    info = feed_reader.FeedInfo(title="Show", homepage="", artwork_url="", episodes=[episode])
    window._on_fetch_done("https://example.invalid/feed", info, None)
    assert len(library.shows) == 1 and focus == [None]
    assert len(said) == 1 and "Now following Show" in said[0]
    if failed:
        assert saves == [""]
        assert "Download Episode" in said[0] and labels == said
        assert outcomes[0][0] == said[0] and outcomes[0][1]["partial"]
        assert "backfill" in caplog.text.lower()
        assert "private-feed-data" not in caplog.text + said[0]
    else:
        assert saves == ["download"]
        assert "1 back-catalogue episode" in said[0]
