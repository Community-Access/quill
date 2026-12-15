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
