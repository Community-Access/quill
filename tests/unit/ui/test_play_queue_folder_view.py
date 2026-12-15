"""Real wx TreeCtrl coverage for the separate Queue view/filter preferences."""

from __future__ import annotations

import pytest

from quill.core.podcasts.models import PodcastEpisode, PodcastFolder, PodcastShow, QueueItem
from quill.core.podcasts.models_settings import PodcastSettings
from quill.core.podcasts.queue_view import queue_view_rows
from quill.core.podcasts.subscriptions import PodcastLibrary


def library() -> PodcastLibrary:
    result = PodcastLibrary(
        folders=[
            PodcastFolder("news", "News"),
            PodcastFolder("local", "Local", parent_folder_id="news"),
            PodcastFolder("science", "Science"),
        ],
        shows=[
            PodcastShow(
                id="weather",
                title="Weather Report",
                feed_url="https://example.test/weather",
                folder_id="local",
                episodes=[
                    PodcastEpisode(
                        guid="a", title="Rain tonight", audio_url="https://example.test/a"
                    )
                ],
            ),
            PodcastShow(
                id="astronomy",
                title="Stargazing",
                feed_url="https://example.test/stars",
                folder_id="science",
                episodes=[
                    PodcastEpisode(guid="b", title="The Moon", audio_url="https://example.test/b")
                ],
            ),
            PodcastShow(
                id="talk",
                title="Conversations",
                feed_url="https://example.test/talk",
                episodes=[
                    PodcastEpisode(
                        guid="c", title="Rain stories", audio_url="https://example.test/c"
                    )
                ],
            ),
        ],
        queue=[
            QueueItem(show, guid, added_at="2026-01-01")
            for show, guid in [("astronomy", "b"), ("weather", "a"), ("talk", "c")]
        ],
    )
    result.show_folder_copies = {"weather": ["science"]}
    return result


def test_filtered_projection_keeps_positions_ancestors_and_primary_placement() -> None:
    model = library()
    before = list(model.queue)
    rows = queue_view_rows(model, " rAiN ", folders=True)
    assert [row.index for row in rows] == [1, 2]
    assert [row.folders for row in rows] == [(("news", "News"), ("local", "Local")), ()]
    assert [row.index for row in queue_view_rows(model, "weather report")] == [1]
    assert not queue_view_rows(model, "no results")
    assert model.queue == before


def test_settings_roundtrip_keeps_copy_and_tree_view_independent() -> None:
    default = PodcastSettings.from_dict({})
    assert not default.queue_copy_podcast_folders
    assert default.queue_use_folder_tree
    result = PodcastSettings.from_dict(
        PodcastSettings(queue_copy_podcast_folders=True, queue_use_folder_tree=False).to_dict()
    )
    assert result.queue_copy_podcast_folders and not result.queue_use_folder_tree


def test_native_tree_filter_folder_action_and_flat_fallback() -> None:
    wx = pytest.importorskip("wx")
    if wx.Platform != "__WXMSW__" and not wx.App.IsDisplayAvailable():
        pytest.skip("native wx testing requires a display")
    from quill.ui.podcasts.play_queue_dialog import PlayQueueDialog
    from quill.ui.podcasts.queue_group_commands import move_to_top
    from tests.wx_session import shared_wx_app

    app = shared_wx_app()
    parent = wx.Frame(None)
    model = library()
    model.settings.queue_copy_podcast_folders = True
    dialog = PlayQueueDialog(parent, library=model)
    try:
        dialog.dialog.Show()
        app.Yield()
        view = dialog._queue_view
        assert isinstance(view.tree, wx.TreeCtrl)
        assert view.tree_active()
        before = list(model.queue)
        view.filter.ChangeValue("rain")
        view._filter_changed(None)
        assert set(view.folders) == {"news", "local"}
        assert [index for index, _ in dialog._rows if index is not None] == [1, 2]
        top = next(
            row
            for row, (index, name) in enumerate(dialog._rows)
            if index is None and name == "News"
        )
        dialog._select_only(top)
        assert dialog._heading_group() == ("News", [1])
        move_to_top(dialog)
        assert model.queue == [before[1], before[0], before[2]]
        view._set("queue_use_folder_tree", False)
        assert not view.tree_active()
        assert [index for index, _ in dialog._rows] == [0, 2]
        assert model.settings.queue_copy_podcast_folders
        model.folders.clear()
        view._set("queue_use_folder_tree", True)
        assert not view.tree_active()
        assert model.queue == [before[1], before[0], before[2]]
    finally:
        dialog.dialog.Destroy()
        parent.Destroy()
        app.Yield()


def test_main_queue_filter_preserves_order_and_folder_availability() -> None:
    from quill.ui.podcasts.main_queue_controls import queue_pairs, use_folder_view

    model = library()
    assert not use_folder_view(model)
    model.settings.queue_copy_podcast_folders = True
    assert use_folder_view(model)
    assert [episode.guid for _, episode in queue_pairs(model)] == ["b", "a", "c"]
    assert [episode.guid for _, episode in queue_pairs(model, "rain")] == ["a", "c"]
    assert [item.episode_guid for item in model.queue] == ["b", "a", "c"]
    model.settings.queue_use_folder_tree = False
    assert not use_folder_view(model)
    assert model.settings.queue_copy_podcast_folders
    model.settings.queue_use_folder_tree = True
    model.folders.clear()
    assert not use_folder_view(model)
