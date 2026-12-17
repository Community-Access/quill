"""Radio directory results and metadata using only in-memory providers."""

import pytest

from quill.core.radio import captions, global_player, musicbrainz
from quill.core.radio import youtube_search_filters as search


def test_live_filter_does_not_return_finished_items_as_live():
    saved = {"title": "Last night", "id": "aaaaaaaaaaa", "live_status": "was_live"}
    live = {"title": "Today", "id": "bbbbbbbbbbb", "live_status": "is_live"}
    rows = [saved]

    def fetch(*_):
        return {"entries": rows}

    options = search.Filters(kind=search.LIVE)
    assert search.search("jazz", options, fetch=fetch) == []
    rows.append(live)
    assert [r.title for r in search.search("jazz", options, fetch=fetch)] == ["Today"]
    assert len(search.search("jazz", search.Filters(), fetch=fetch)) == 2


@pytest.mark.parametrize("language", ["fr", "FR_ca", "fr-FR"])
def test_video_language_wins_within_the_same_caption_source(language):
    def track(tag):
        return [{"ext": "vtt", "url": f"https://example.test/{tag}"}]

    info = {
        "language": language,
        "subtitles": {"en": track("english"), "fr": track("french"), "fr-CA": track("canada")},
        "automatic_captions": {"fr-FR": track("machine")},
    }
    expected = "canada" if language == "FR_ca" else "french"
    assert captions.pick_caption_track(info) == (f"https://example.test/{expected}", False)
    del info["language"]
    assert captions.pick_caption_track(info) == ("https://example.test/english", False)


def test_unreadable_station_port_is_not_a_station_page():
    assert not global_player.is_station_page("https://www.globalplayer.com:unknown/live/radio/")
    assert global_player.is_station_page("https://www.globalplayer.com/live/radio/")


@pytest.mark.parametrize("bad", ["unknown", -1, {}, True, float("inf")])
def test_cached_duration_cannot_hide_song_facts(monkeypatch, bad):
    def read(*args, **kwargs):
        return {"release": "First", "year": "2022", "length_ms": bad}, 0

    monkeypatch.setattr(musicbrainz.directory_cache, "resolve", read)
    result = musicbrainz.lookup("Band", "Song")
    assert result.release == "First" and result.year == "2022"
    assert result.length_ms == 0


def test_federated_search_keeps_distinct_same_title_books(monkeypatch):
    from types import SimpleNamespace

    from quill.core.media import librivox
    from quill.core.radio import federated_search

    books = [
        SimpleNamespace(title="Stories", authors="Author", total_time="1:00", book_id=key)
        for key in ("101", "202", "101")
    ]
    monkeypatch.setattr(librivox, "search", lambda *_args, **_kw: books)
    rows = federated_search.search_source("librivox", "stories")
    assert [row.station_uuid for row in rows] == ["librivoxbook:101", "librivoxbook:202"]


def test_browse_reuses_a_full_gutenberg_page_after_a_small_search(monkeypatch):
    from quill.core.radio import gutendex
    from quill.core.radio.models import RadioStation

    cache = {}

    def resolve(key, loader, **kwargs):
        if key not in cache:
            cache[key] = loader()
        return cache[key], 0

    monkeypatch.setattr(gutendex.directory_cache, "resolve", resolve)
    monkeypatch.setattr(gutendex, "_fetch", lambda _: "")
    books = [RadioStation(name=str(i), stream_url=f"https://example.test/{i}") for i in range(32)]
    monkeypatch.setattr(gutendex, "parse_books", lambda _: books)
    for size in (10, 30, 5):
        assert len(gutendex.audiobooks(query="stories", limit=size)) == size
    assert len(cache) == 1


def test_a_card_without_audio_does_not_borrow_the_next_play_link():
    from quill.core.radio import xiph

    page = (
        '<h5 class="card-title">Off air</h5><a href="/codecs/mp3">MP3</a>'
        '<h5 class="card-title">News</h5><a href="/codecs/aac">AAC</a>'
        '<a href="https://example.test/news" class="btn btn-sm btn-primary">Play</a>'
    )
    rows = xiph.parse_stations(page)
    assert [(r.name, r.codec) for r in rows] == [("News", "AAC")]


def test_browse_accounts_for_completion_between_timeout_and_collection(monkeypatch):
    from quill.core.radio import federated_browse as browse
    from quill.core.radio.browse_nodes import folder

    target = browse.TARGETS[0]
    monkeypatch.setattr(browse, "_ask", lambda *_a, **_kw: ([folder("one", "Morning")], ""))

    def at_deadline(futures, timeout):
        next(iter(futures)).result(timeout=2)
        raise TimeoutError

    monkeypatch.setattr(browse, "as_completed", at_deadline)
    result = browse.search_everything("morning", targets=(target,))
    assert result.asked == [target.label]
    assert not result.failed
    assert [row.label for row in result.rows] == ["Morning"]


@pytest.mark.parametrize(
    "name",
    [
        "audius_trending",
        "audius_search",
        "mixcloud_shows",
        "mixcloud_search",
        "ccmixter_by_tag",
        "ccmixter_search",
    ],
)
def test_music_directory_requests_keep_distinct_limit_keys(monkeypatch, name):
    from quill.core.radio import free_music

    keys = []
    monkeypatch.setattr(free_music, "_cached", lambda key, *_a, **_kw: keys.append(key) or [])
    for size in (1, 6, 1):
        getattr(free_music, name)("jazz", limit=size)
    assert keys[0] == keys[2] and keys[0] != keys[1]


def test_resolved_video_keeps_native_automatic_captions():
    from quill.core.radio.youtube import stream_from_info

    info = {
        "language": "fr",
        "automatic_captions": {
            "en": [{"url": "https://example.test/en", "ext": "vtt"}],
            "fr": [{"url": "https://example.test/fr", "ext": "vtt"}],
        },
    }
    stream = stream_from_info(info, "https://example.test/video")
    assert stream.caption_url == "https://example.test/fr"
    assert stream.caption_is_automatic
