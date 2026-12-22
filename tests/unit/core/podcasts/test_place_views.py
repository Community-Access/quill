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
    rows = [(a, PodcastEpisode(guid="1", title="Zulu", audio_url="a")),
            (b, PodcastEpisode(guid="2", title="Alpha", audio_url="b")),
            (a, PodcastEpisode(guid="3", title="Aardvark", audio_url="c", played=True))]
    save(library, "downloads", PlaceView(sort="title_az", grouping="flat", finished=False))
    assert [ep.guid for _, ep in pairs_for_place(library, "downloads", iter(rows), limit=1)] == ["2"]
    assert len(pairs_for_place(library, "personal_audio", iter(rows), limit=None)) == 3
    save(library, "downloads", PlaceView(sort="title_az", grouping="grouped", finished=False))
    assert [ep.guid for _, ep in pairs_for_place(library, "downloads", iter(rows), limit=2)] == ["1", "2"]


def test_per_place_columns_do_not_change_the_default_or_other_places():
    from quill.core.media.list_columns import ColumnLayouts
    from quill.core.podcasts.list_columns import SURFACES, EPISODES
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
