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
