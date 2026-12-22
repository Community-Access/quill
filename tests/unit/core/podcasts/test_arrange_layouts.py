from quill.core.podcasts import arrange_layouts, place_views
from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary


def test_layout_switch_preserves_library_and_other_settings():
    library = PodcastLibrary(shows=[PodcastShow(id="show", title="Original")])
    library.extra_settings["unrelated"] = {"token": "secret"}
    place_views.save(library, "downloads", place_views.PlaceView(False))
    before = arrange_layouts.snapshot(library, "advanced")
    arrange_layouts.save(library, "Bedtime", before)
    place_views.save(library, "downloads", place_views.PlaceView())
    mode = arrange_layouts.apply(library, arrange_layouts.named(library)["Bedtime"])
    assert mode == "advanced"
    assert not place_views.state(library, "downloads").counts
    assert library.shows[0].title == "Original"
    assert library.extra_settings["unrelated"] == {"token": "secret"}
    assert "secret" not in str(before)


def test_reject_invalid_layout_without_mutation():
    library = PodcastLibrary()
    before = arrange_layouts.snapshot(library, "simple")
    try:
        arrange_layouts.apply(library, {"version": 500, "places": "bad"})
    except ValueError:
        pass
    else:
        raise AssertionError("unsupported layout accepted")
    assert arrange_layouts.snapshot(library, "simple") == before


def test_layout_name_collision_does_not_replace_existing_snapshot():
    library = PodcastLibrary()
    initial = arrange_layouts.snapshot(library, "simple")
    arrange_layouts.save(library, "Morning", initial)
    try:
        arrange_layouts.save(library, "Morning", arrange_layouts.snapshot(library, "advanced"))
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate layout name accepted")
    assert arrange_layouts.named(library)["Morning"] == initial


def test_selective_reset_retains_other_view_and_named_layouts():
    library = PodcastLibrary()
    place_views.save(library, "downloads", place_views.PlaceView(False))
    place_views.save(library, "inbox", place_views.PlaceView(False))
    arrange_layouts.save(library, "Morning", arrange_layouts.snapshot(library, "simple"))
    assert {key for key, _ in arrange_layouts.changes(library, "simple")} == {"view:downloads", "view:inbox"}
    assert arrange_layouts.reset(library, "simple", "view:downloads") == "simple"
    assert place_views.state(library, "downloads").counts
    assert not place_views.state(library, "inbox").counts
    arrange_layouts.reset(library, "simple", "all")
    assert place_views.state(library, "inbox").counts
    assert "Morning" in arrange_layouts.named(library)
