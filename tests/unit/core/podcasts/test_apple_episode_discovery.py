from quill.core.podcasts.apple_episode_discovery import episode_row, lookup_identity
from quill.core.podcasts.apple_podcasts import AppleShow


def test_episode_chart_requires_matching_id_and_apple_origin():
    def parse(url):
        return episode_row(AppleShow("1001", "An episode", page_url=url))

    exact = parse("https://podcasts.apple.com/us/podcast/episode/id52?i=1001")
    assert exact is not None and exact.show_id == "52"
    assert not parse("https://podcasts.apple.com/us/podcast/episode/id52?i=1002")
    assert not parse("https://example.org/us/podcast/episode/id52?i=1001")
    assert not parse("https://podcasts.apple.com/us/podcast/episode/id52?i=1001&i=1002")


def test_lookup_requires_unique_episode_and_same_publisher_feed():
    chart = episode_row(
        AppleShow(
            "1001", "An episode", page_url="https://podcasts.apple.com/us/podcast/id52?i=1001"
        )
    )
    assert chart is not None
    feed = "https://example.org/feed"
    parent = {"kind": "podcast", "collectionId": 52, "feedUrl": feed}
    track = {
        "kind": "podcast-episode",
        "trackId": 1001,
        "collectionId": 52,
        "episodeGuid": "CaseSensitive",
        "feedUrl": feed,
    }
    assert lookup_identity(chart, {"results": [parent, track]}) == (feed, "CaseSensitive")
    assert lookup_identity(chart, {"results": [parent, track, track]}) is None
    assert lookup_identity(chart, {"results": [parent, dict(track, feedUrl=None)]}) is None
    assert lookup_identity(chart, {"results": [parent, dict(track, trackId=1002)]}) is None


def test_shared_episode_link_preserves_the_storefront_and_exact_ids():
    from quill.core.podcasts.apple_episode_discovery import parse_episode_link

    parsed = parse_episode_link(
        " https://podcasts.apple.com/gb/podcast/the-show/id52?i=1001&l=en-GB "
    )
    assert parsed is not None
    country, episode = parsed
    assert (country, episode.show_id, episode.episode_id) == ("gb", "52", "1001")
    unscoped = parse_episode_link("https://podcasts.apple.com/podcast/id52?i=1001")
    assert unscoped is not None and unscoped[0] == "us"


def test_shared_episode_link_rejects_unsafe_origins_and_ambiguous_episode_ids():
    from quill.core.podcasts.apple_episode_discovery import parse_episode_link

    for url in (
        "http://podcasts.apple.com/us/podcast/id52?i=1001",
        "https://podcasts.apple.com@other.test/us/podcast/id52?i=1001",
        "https://podcasts.apple.com.other.test/us/podcast/id52?i=1001",
        "https://podcasts.apple.com/us/podcast/id52",
        "https://podcasts.apple.com/us/podcast/id52?i=&i=1001",
        "https://podcasts.apple.com/us/podcast/id52?i=1001&i=1001",
        "https://podcasts.apple.com/us/pod\ncast/id52?i=1001",
    ):
        assert parse_episode_link(url) is None
