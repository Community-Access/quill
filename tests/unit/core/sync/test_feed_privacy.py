"""An address that is one listener's own key never goes in the readable file."""

from __future__ import annotations

import pytest

from quill.core.sync.feed_privacy import looks_private


@pytest.mark.parametrize(
    "url",
    [
        "https://feeds.supportingcast.fm/show/content/eyJabcTOKEN1234567890.rss",
        "https://private.example.com/rss/5f2c9a7be01d4c6f8a",
        "https://www.patreon.com/rss/show?auth=abc",
        "https://feeds.example.fm/a?t=9f8e7d6c5b4a",
        "https://feeds.example.fm/show?listener=9f8e7d6c5b4a3f2e1d0c",
        "https://feeds.example.fm/e73c998e-6e60-432f-8610-ae210140c5b1/feed.xml",
        "https://api.substack.com/feed/podcast/12345/private/abc.rss",
        "https://subscribers.transistor.fm/abc123",
        "https://me:secret@feeds.example.com/show",
        "https://feeds.example.com/show#mine",
        "http://192.168.1.20/podcast.xml",
        "http://nas/podcast.xml",
        "http://nas.local/podcast.xml",
        "https://feeds.example.com/listener@example.com/show.rss",
        "https://[broken/feed",
        "",
    ],
)
def test_addresses_that_stay_here(url: str) -> None:
    assert looks_private(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://feeds.simplecast.com/54nAGcIl",
        "https://feeds.megaphone.fm/ABCD1234567890EFGH",
        "https://www.omnycontent.com/d/playlist/e73c998e-6e60-432f-8610-ae210140c5b1/"
        "a91018a4-ea4f-4130-bf55-ae270180c327/podcast.rss",
        "https://feeds.acast.com/public/shows/5f2c9a7be01d4c6f8a123456",
        "https://www.youtube.com/feeds/videos.xml?channel_id=UCabcDEF1234567890xyzAB",
        "https://feeds.npr.org/510289/podcast.xml",
        "https://podcasts.files.bbci.co.uk/p02nq0gn.rss",
        "https://example.com/?feed=podcast",
        "https://example.com/the-long-running-daily-news-podcast-2024/feed",
        "https://example.com/category/Technology-And-Accessibility-Show-2027/rss",
        "http://feeds.example.com/old-show.xml",
        "https://audioboom.com/channels/12345678901234567.rss",
    ],
)
def test_ordinary_podcasts_are_shared(url: str) -> None:
    assert not looks_private(url)
