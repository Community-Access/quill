"""Offline handoff from Radio to support and both clipboard routes."""

from unittest.mock import Mock
from urllib.parse import unquote

import pytest

from quill.core.podcasts.feed_reader import FeedInfo
from quill.core.podcasts.models import PodcastEpisode
from quill.core.radio import browse_libraries, row_actions
from quill.core.radio.models import RadioStation
from quill.core.support_message import SupportMessage
from quill.ui import support_dialog
from quill.ui.app_shell import AppShellFrame
from quill.ui.radio import browse_tree_menu


@pytest.mark.parametrize("long_draft", [False, True])
@pytest.mark.parametrize("recording", [False, True])
def test_report_withholds_feed_and_audio_everywhere(monkeypatch, long_draft, recording):
    feed = "https://feeds.invalid/rose/feed?edition=midday"
    audio = "https://audio.invalid/lily/listen?version=studio"
    if recording:
        episode = PodcastEpisode(guid="one", title="Lunch show", audio_url=audio)
        info = FeedInfo("Show", "", "", [episode])
        row = browse_libraries._episode_leaves(info, feed, source="Subscribed Podcasts")[0]
        station = row.station
        assert station.homepage == feed and station.stream_url == audio
    else:
        station = RadioStation("Lunch show", audio, homepage=feed, source="Radio Browser")

    shell = AppShellFrame.__new__(AppShellFrame)
    shell.frame = Mock()
    shell.frame.GetTitle.return_value = f"Quill Radio - {audio}"
    shell._copy_to_clipboard = Mock(return_value=True)
    shell._show_message_box = Mock()
    shell._announce = Mock()
    form = Mock()
    launch = Mock(return_value=long_draft)
    monkeypatch.setattr(support_dialog, "_SupportDialog", form)
    monkeypatch.setattr(support_dialog, "_launch", launch)

    actions = row_actions.actions_for("station", station=station, can_report=True)
    offered = any(action.id == row_actions.REPORT_BAD for action in actions)
    if recording:
        # Browse hides the command for recordings. Exercise the shared callback
        # directly for an episode supplied by another surface (#3555).
        assert not offered
        shell.report_bad_station(station)
    else:
        assert offered
        tree = Mock(_on_report_bad_station=shell.report_bad_station)
        commands = browse_tree_menu._handlers(tree, object(), {"station": station}, "station", [])
        commands[row_actions.REPORT_BAD]()
    form.return_value.show.assert_called_once()
    launch.assert_not_called()
    shell._copy_to_clipboard.assert_not_called()
    prefill = form.call_args.kwargs
    assert prefill["product"] == "Quill Radio"
    assert prefill["prefill_summary"] == "Bad station: Lunch show"
    assert station.source in prefill["prefill_body"]
    draft = SupportMessage(
        product=prefill["product"],
        summary=prefill["prefill_summary"],
        message=prefill["prefill_body"],
        expected="More detail. " * 220 if long_draft else "",
    )
    assert support_dialog.send_by_mail(shell, draft) is long_draft
    shell._copy_to_clipboard.assert_called_once()
    for output in (
        prefill["prefill_body"],
        unquote(launch.call_args.args[0]),
        shell._copy_to_clipboard.call_args.args[0],
    ):
        assert "Lunch show" in output
        for private in (".invalid", "rose", "midday", "lily", "studio"):
            assert private not in output
