"""Real wx TreeCtrl coverage for the separate Queue view/filter preferences."""

from __future__ import annotations

import pytest

from quill.core.podcasts.models import PodcastEpisode, PodcastFolder, PodcastShow, QueueItem
from quill.core.podcasts.queue_view import COPY_FOLDERS, FOLDER_TREE, queue_view_rows
from quill.core.podcasts.subscriptions import PodcastLibrary, load_library, save_library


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


def test_settings_roundtrip_keeps_copy_and_tree_view_independent(tmp_path) -> None:
    model = library()
    model.extra_settings.update({COPY_FOLDERS: True, FOLDER_TREE: False})
    save_library(tmp_path, model)
    result = load_library(tmp_path)
    assert result.extra_settings[COPY_FOLDERS] is True
    assert result.extra_settings[FOLDER_TREE] is False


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
    model.extra_settings[COPY_FOLDERS] = True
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
        view._set(FOLDER_TREE, False)
        assert not view.tree_active()
        assert [index for index, _ in dialog._rows] == [0, 2]
        assert model.extra_settings[COPY_FOLDERS]
        model.folders.clear()
        view._set(FOLDER_TREE, True)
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
    model.extra_settings[COPY_FOLDERS] = True
    assert use_folder_view(model)
    assert [episode.guid for _, episode in queue_pairs(model)] == ["b", "a", "c"]
    assert [episode.guid for _, episode in queue_pairs(model, "rain")] == ["a", "c"]
    assert [item.episode_guid for item in model.queue] == ["b", "a", "c"]
    model.extra_settings[FOLDER_TREE] = False
    assert not use_folder_view(model)
    assert model.extra_settings[COPY_FOLDERS]
    model.extra_settings[FOLDER_TREE] = True
    model.folders.clear()
    assert not use_folder_view(model)


def test_main_queue_controls_are_not_created_until_visible(monkeypatch) -> None:
    from types import SimpleNamespace

    from quill.ui.podcasts import main_queue_controls

    shown = False
    changes = []
    builds = []
    panel = SimpleNamespace(show=changes.append)
    host = SimpleNamespace(
        _current_place="queue",
        _queue_controls_parent=(None, None, None),
        frame=SimpleNamespace(IsShown=lambda: shown),
    )
    monkeypatch.setattr(
        main_queue_controls,
        "MainQueueControls",
        lambda *parts: (builds.append(parts), panel)[1],
    )
    main_queue_controls.show_controls(host, True)
    assert not builds
    shown = True
    host._current_place = "inbox"
    main_queue_controls.show_controls(host, True)
    assert not builds
    host._current_place = "queue"
    main_queue_controls.show_controls(host, True)
    assert len(builds) == 1
    host._current_place = "downloads"
    main_queue_controls.show_controls(host, False)
    assert changes == [False]
