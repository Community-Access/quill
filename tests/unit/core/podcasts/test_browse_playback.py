from types import SimpleNamespace

from quill.core.podcasts.browse_playback import remember_episode
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.opml import export_opml
from quill.core.podcasts.queue_steps import step_next
from quill.core.podcasts.subscriptions import PodcastLibrary, load_library, save_library
from quill.ui.podcasts.browse_playback import act_on_browse_episode
from quill.ui.podcasts.main_chapter_controls import chapter_controls_key

FEED = "https://publisher.example/feed"
CHAPTERS = "https://publisher.example/episode.chapters.json"


def _episode(guid="exact"):
    return PodcastEpisode(
        guid=guid,
        title="Exact episode",
        audio_url="https://publisher.example/episode.mp3",
        chapters_url=CHAPTERS,
        transcript_url="https://publisher.example/episode.vtt",
        description="00:00 Intro",
    )


def test_queue_survives_restart_without_following_or_exporting(tmp_path):
    library = PodcastLibrary()
    host = SimpleNamespace(
        _podcast_library=library,
        _save_podcast_library=lambda: save_library(tmp_path, library),
    )
    assert act_on_browse_episode(host, FEED, "Show", _episode(), enqueue=True, say=lambda _: None)
    assert act_on_browse_episode(host, FEED, "Show", _episode(), enqueue=True, say=lambda _: None)
    reopened = load_library(tmp_path)
    assert len(reopened.queue) == 1
    assert not reopened.shows
    assert reopened.find_show_by_feed_url(FEED) is None
    assert FEED not in export_opml(reopened)
    nxt = step_next(reopened, "", "")
    assert nxt.kind == "play"
    assert nxt.episode.guid == "exact" and nxt.episode.chapters_url == CHAPTERS
    assert nxt.episode.transcript_url.endswith(".vtt")


def test_browse_uses_the_normal_player_and_chapter_identity(monkeypatch, tmp_path):
    from quill.core.podcasts import playback_cache
    from quill.ui.podcasts import episode_start

    monkeypatch.setattr(playback_cache, "cached_audio", lambda *a: None)
    monkeypatch.setattr(episode_start, "cross_app_start", lambda _show, _ep, ms: (ms, ""))
    library = PodcastLibrary()
    host = SimpleNamespace(_podcast_library=library)
    host._save_podcast_library = lambda: save_library(tmp_path, library)
    calls = []

    def normal_play(**payload):
        show = library.find_show(payload["show_id"])
        current = show.find_episode(payload["episode_guid"])
        assert current.chapters_url == CHAPTERS
        assert current.description == "00:00 Intro"
        host._podcast_controller.state = SimpleNamespace(
            state=SimpleNamespace(name="PLAYING"), show_id=show.id, episode_guid=current.guid
        )
        host._podcast_chapters_key = (show.id, current.guid)
        host._podcast_current_chapters = [object()]
        calls.append(payload)

    host._podcast_controller = SimpleNamespace(play_episode=normal_play)
    assert act_on_browse_episode(host, FEED, "Show", _episode(), enqueue=False, say=lambda _: None)
    assert calls[0]["source"].endswith("episode.mp3")
    assert chapter_controls_key(host) == (calls[0]["show_id"], "exact")
    host._podcast_controller.state.show_id = "different-show"
    assert chapter_controls_key(host) is None
    assert not library.shows


def test_reuses_only_the_exact_followed_episode_and_preserves_progress():
    original = _episode()
    original.position_ms = 3400
    show = PodcastShow(id="followed", title="Followed", feed_url=FEED, episodes=[original])
    library = PodcastLibrary(shows=[show])
    assert remember_episode(library, FEED, "Show", _episode()) == (show, original)
    assert original.position_ms == 3400
    other, episode = remember_episode(library, "https://another.example/feed", "Other", _episode())
    assert other.id != show.id and episode is not original
    assert library.shows == [show]


def test_no_playable_url_does_not_add_a_record():
    library = PodcastLibrary()
    episode = _episode()
    episode.audio_url = "file:///tmp/not-from-a-publisher.mp3"
    assert remember_episode(library, FEED, "Show", episode) is None
    assert not library.browse_shows and not library.queue


def test_browse_records_use_opaque_metadata_older_radio_already_preserves(tmp_path):
    import json

    from quill.core.podcasts.browse_playback import BROWSE_RECORDS_KEY

    library = PodcastLibrary()
    show, episode = remember_episode(library, FEED, "Show", _episode())
    library.queue_episode(show.id, episode.guid)
    save_library(tmp_path, library)
    path = tmp_path / "podcasts_library.json"
    raw = json.loads(path.read_text())
    assert raw["extra_settings"][BROWSE_RECORDS_KEY][0]["id"] == show.id
    assert "browse_shows" not in raw
    # This is the old serializer contract for extra_settings: copy opaque
    # entries through while editing ordinary subscriptions.
    raw["extra_settings"] = dict(raw["extra_settings"])
    raw["shows"] = [PodcastShow(id="radio-added", title="Radio-added").to_dict()]
    path.write_text(json.dumps(raw))
    reopened = load_library(tmp_path)
    assert [row.id for row in reopened.shows] == ["radio-added"]
    assert step_next(reopened, "", "").episode.guid == episode.guid
