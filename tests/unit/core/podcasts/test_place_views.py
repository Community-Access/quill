from types import SimpleNamespace

from quill.core.podcasts.place_views import KEY, PlaceView, save, state


def test_places_keep_independent_preferences():
    library = SimpleNamespace(extra_settings={})
    save(library, "inbox", PlaceView(False, False))
    assert state(library, "inbox") == PlaceView(False, False)
    assert state(library, "downloads") == PlaceView()
    save(library, "inbox", PlaceView())
    assert KEY not in library.extra_settings


def test_preserves_unknown_future_fields():
    library = SimpleNamespace(extra_settings={KEY: {"inbox": {"future": "keep"}}})
    save(library, "inbox", PlaceView(False))
    assert library.extra_settings[KEY]["inbox"] == {"future": "keep", "counts": False}
    save(library, "inbox", PlaceView())
    assert library.extra_settings[KEY]["inbox"] == {"future": "keep"}


def test_malformed_preferences_use_defaults():
    library = SimpleNamespace(extra_settings={KEY: {"inbox": {"counts": "false", "positions": 0}}})
    assert state(library, "inbox") == PlaceView()


def test_view_filters_and_sorts_before_row_limit():
    from quill.core.podcasts.arrangements import pairs_for_place
    from quill.core.podcasts.models import PodcastEpisode, PodcastShow
    from quill.core.podcasts.subscriptions import PodcastLibrary

    library = PodcastLibrary()
    a = PodcastShow(id="a", title="First")
    b = PodcastShow(id="b", title="Second")
    rows = [
        (a, PodcastEpisode(guid="1", title="Zulu", audio_url="a")),
        (b, PodcastEpisode(guid="2", title="Alpha", audio_url="b")),
        (a, PodcastEpisode(guid="3", title="Aardvark", audio_url="c", played=True)),
    ]
    save(library, "downloads", PlaceView(sort="title_az", grouping="flat", finished=False))
    assert [ep.guid for _, ep in pairs_for_place(library, "downloads", iter(rows), limit=1)] == [
        "2"
    ]
    assert len(pairs_for_place(library, "personal_audio", iter(rows), limit=None)) == 3
    save(library, "downloads", PlaceView(sort="title_az", grouping="grouped", finished=False))
    assert [ep.guid for _, ep in pairs_for_place(library, "downloads", iter(rows), limit=2)] == [
        "1",
        "2",
    ]


def test_per_place_columns_do_not_change_the_default_or_other_places():
    from quill.core.media.list_columns import ColumnLayouts
    from quill.core.podcasts.list_columns import EPISODES, SURFACES
    from quill.core.podcasts.place_views import columns, save_columns

    library = SimpleNamespace(extra_settings={})
    default = ColumnLayouts.defaults(SURFACES)
    changed = columns(library, "inbox", default)
    changed.set_visible(EPISODES.id, "podcast", True)
    save_columns(library, "inbox", changed)
    assert columns(library, "inbox", default).is_visible(EPISODES.id, "podcast")
    assert not columns(library, "downloads", default).is_visible(EPISODES.id, "podcast")
    save(library, "inbox", PlaceView(False))
    assert columns(library, "inbox", default).is_visible(EPISODES.id, "podcast")


def test_folder_and_day_grouping_preserve_rows_before_limit():
    from quill.core.podcasts.arrangements import pairs_for_place
    from quill.core.podcasts.models import PodcastEpisode, PodcastFolder, PodcastShow
    from quill.core.podcasts.subscriptions import PodcastLibrary

    lib = PodcastLibrary(folders=[PodcastFolder("z", "Zebra"), PodcastFolder("a", "Alpha")])
    z = PodcastShow(id="zshow", title="AAA", folder_id="z")
    a = PodcastShow(id="ashow", title="ZZZ", folder_id="a")
    rows = [
        (z, PodcastEpisode(guid="z", title="A", audio_url="z", published="2026-12-21T12:00:00Z")),
        (a, PodcastEpisode(guid="a", title="Z", audio_url="a", published="2026-12-22T12:00:00Z")),
    ]
    for grouping in ("folder", "day"):
        save(lib, "downloads", PlaceView(sort="title_az", grouping=grouping))
        assert [e.guid for _, e in pairs_for_place(lib, "downloads", rows, limit=2)] == ["a", "z"]
        assert [e.guid for _, e in pairs_for_place(lib, "downloads", rows, limit=1)] == ["a"]


def test_wording_and_spoken_order_are_independent_of_visible_columns():
    from quill.core.media.list_columns import ColumnLayouts
    from quill.core.podcasts.list_columns import EPISODES, SURFACES
    from quill.core.podcasts.models import PodcastEpisode
    from quill.core.podcasts.place_views import (
        columns,
        row_format,
        save_speech,
        speech_layout,
        spoken_row,
    )

    lib = SimpleNamespace(extra_settings={})
    default = ColumnLayouts.defaults(SURFACES)
    spoken = default.copy()
    spoken.set_order(EPISODES.id, ["published", "title", "duration"])
    save_speech(lib, "inbox", spoken)
    assert columns(lib, "inbox", default).columns(EPISODES.id)[0].id == "title"
    episode = PodcastEpisode(
        guid="1",
        title="Story",
        audio_url="u",
        published="2026-12-22T12:00:00Z",
        duration_seconds=3600,
    )
    values = row_format(
        PlaceView(date_style="long", duration_style="long"), {"title": "Story"}, episode
    )
    assert spoken_row(speech_layout(lib, "inbox"), values).startswith(
        "22 December 2026, Story, 1 hour"
    )
    save_speech(lib, "inbox", None)
    assert speech_layout(lib, "inbox") is None


def test_speech_provider_answers_only_custom_row_names():
    from quill.ui.podcasts.spoken_episode_rows import attach

    class Accessible:
        def __init__(self, _window):
            pass

    wx = SimpleNamespace(Accessible=Accessible, ACC_OK=0, ACC_NOT_IMPLEMENTED=1)
    control = SimpleNamespace(SetAccessible=lambda _helper: None)
    assert attach(wx, control, lambda row: "Custom row" if row == 0 else None)
    helper = control._cast_spoken_rows
    assert helper.GetName(0) == (1, "")
    assert helper.GetName(1) == (0, "Custom row")
    assert helper.GetName(2) == (1, "")
