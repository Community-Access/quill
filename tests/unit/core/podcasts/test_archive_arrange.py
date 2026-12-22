from quill.core.podcasts import archive_arrange as archive
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary


def test_archive_preserves_subscription_and_actual_episode():
    show = PodcastShow(
        id="a",
        title="A",
        episodes=[PodcastEpisode(guid="e", title="E", audio_url="url", position_ms=5000)],
    )
    lib = PodcastLibrary(shows=[show])
    archive.set_archived(lib, "a", True)
    assert not archive.projection(lib, "downloads").shows
    assert list(archive.pairs(lib, "downloads", [(show, show.episodes[0])])) == []
    assert lib.find_show("a") is show
    assert show.episodes[0].position_ms == 5000
    archive.set_archived(lib, "a", False)
    assert archive.projection(lib, "downloads").shows == [show]


def test_hide_is_per_place_and_show_hidden_does_not_unarchive():
    show = PodcastShow(id="a", title="A")
    lib = PodcastLibrary(shows=[show])
    archive.set_hidden(lib, "new_episodes", "show:a", True)
    assert not archive.projection(lib, "new_episodes").shows
    assert archive.projection(lib, "downloads").shows == [show]
    assert archive.toggle_show_hidden(lib, "new_episodes")
    assert archive.projection(lib, "new_episodes").shows == [show]
    archive.set_archived(lib, "a", True)
    assert not archive.projection(lib, "new_episodes").shows
