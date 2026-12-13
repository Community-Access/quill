"""Enter on a timestamp navigates within the selected podcast."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.notes_render import render_notes
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.notes_reader import NotesReader
from quill.ui.podcasts.main_panel import CastMainPanelMixin


@pytest.mark.parametrize("key", [wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER])
@pytest.mark.parametrize("playing_show,playing_guid", [("x", "g1"), ("y", "g1"), ("y", "g2")])
def test_show_notes_enter_targets_both_subscription_and_episode(key, playing_show, playing_guid):
    episode = PodcastEpisode("g1", "Topic", "", downloaded_path="fixture.mp3")
    show = PodcastShow("y", "Selected podcast", episodes=[episode])
    controller = Mock(state=SimpleNamespace(show_id=playing_show, episode_guid=playing_guid))
    panel = CastMainPanelMixin()
    panel._podcast_library = PodcastLibrary(shows=[show])
    panel._podcast_controller = controller
    panel._selected_episode = lambda: (show, episode)
    panel._announce = Mock()

    reader = NotesReader.__new__(NotesReader)
    reader._on_seek = panel._seek_selected_episode
    reader._spans = render_notes("<p>At 01:20 we discuss this topic.</p>").timestamps
    span = reader._spans[0]
    reader.field = Mock()
    reader.field.GetInsertionPoint.return_value = span.start
    reader.field.GetSelection.return_value = (span.start, span.end)
    enter = Mock()
    enter.GetKeyCode.return_value = key
    reader._on_key(enter)
    enter.Skip.assert_not_called()
    if (playing_show, playing_guid) == (show.id, episode.guid):
        controller.seek.assert_called_once_with(80000)
        controller.play_episode.assert_not_called()
    else:
        controller.seek.assert_not_called()
        controller.play_episode.assert_called_once()
        actual = controller.play_episode.call_args.kwargs
        assert (actual["show_id"], actual["episode_guid"]) == ("y", "g1")
        assert actual["resume_ms"] == 80000
