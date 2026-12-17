from types import SimpleNamespace

from quill.core.podcasts.cast_discovery import (
    DiscoveryShow,
    combine_shows,
    feed_feature_summary,
    feed_identity,
)
from quill.core.podcasts.itunes_search import PodcastSearchResult


def test_blend_matches_feed_not_title():
    apple = DiscoveryShow(PodcastSearchResult("Same name", "https://EXAMPLE.com/a#"), "Apple")
    index = DiscoveryShow(PodcastSearchResult("New name", "https://example.com/a"), "Podcast Index")
    other = DiscoveryShow(
        PodcastSearchResult("Same name", "https://example.com/b"), "Podcast Index"
    )
    assert [row.source for row in combine_shows([apple], [index, other])] == [
        "Both",
        "Podcast Index",
    ]
    assert not feed_identity("https://user:password@example.com/a")
    assert feed_identity("https://example.com/a?x=1") != feed_identity("https://example.com/a?x=2")


def test_preview_counts_only_feed_declared_features():
    episode = SimpleNamespace(transcript_url="https://example.com/t", chapters_url="")
    blank = SimpleNamespace()
    assert (
        feed_feature_summary([episode, blank])
        == "In the recent episodes shown: Transcripts: 1 of 2."
    )
    assert feed_feature_summary([]) == ""
