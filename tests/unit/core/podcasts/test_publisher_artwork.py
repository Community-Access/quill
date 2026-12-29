from __future__ import annotations

import io
from unittest.mock import Mock

import pytest
from PIL import Image

from quill.core import net_public
from quill.core.podcasts.artwork import (
    Artwork,
    ArtworkCache,
    ArtworkError,
    artwork_for,
    eligible_address,
)
from quill.core.podcasts.feed_reader import parse_feed
from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.subscriptions import merge_episodes

FEED = b"""<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">
<channel><title>Show</title><image><url>https://example.org/show.png</url>
<title>Blue logo</title></image>
<item><title>First episode</title><guid>first</guid><itunes:image href="https://example.org/first.png"/>
<enclosure url="https://example.org/first.mp3" type="audio/mpeg"/></item>
<item><title>Second episode</title><guid>second</guid>
<enclosure url="https://example.org/second.mp3" type="audio/mpeg"/></item></channel></rss>"""


def _show() -> PodcastShow:
    data = parse_feed(FEED)
    return PodcastShow(
        "show",
        data.title,
        feed_url="https://example.org/feed.xml",
        artwork_url=data.artwork_url,
        artwork_alt=data.artwork_alt,
        episodes=data.episodes,
    )


def _image() -> bytes:
    stream = io.BytesIO()
    Image.new("RGB", (800, 400), "blue").save(stream, format="PNG")
    return stream.getvalue()


def test_feed_roundtrip_and_episode_precedence() -> None:
    show = _show()
    restored = PodcastShow.from_dict(show.to_dict())
    assert restored is not None
    first, second = restored.episodes
    assert artwork_for(restored, first) == Artwork(
        "Episode artwork for First episode", "https://example.org/first.png"
    )
    assert artwork_for(restored, second) == Artwork(
        "Podcast artwork for Show", "https://example.org/show.png", "Blue logo"
    )
    first.played = True
    replacement = parse_feed(FEED.replace(b"first.png", b"new.png"))
    merge_episodes(restored, replacement.episodes)
    assert first.played and first.artwork_url.endswith("new.png")
    restored.feed_username = "private"
    assert artwork_for(restored, first) is None
    restored.feed_username = ""
    restored.feed_url += "?token=secret"
    assert artwork_for(restored, second) is None


@pytest.mark.parametrize(
    "url",
    [
        "http://example.org/image.png",
        "https://localhost/image.png",
        "https://user:pw@example.org/a",
        "https://example.org/a?token=secret",
        "file:///tmp/a",
        "https://[invalid",
        "https://example.org:8080/art.png",
    ],
)
def test_private_or_unsafe_url_is_rejected(url: str) -> None:
    assert not eligible_address(url)


def test_cache_explicit_fetch_and_offline_reuse(monkeypatch: pytest.MonkeyPatch) -> None:
    show = _show()
    artwork = artwork_for(show, show.episodes[0])
    assert artwork is not None
    fetch = Mock(return_value=net_public.HttpReply(200, {"Content-Type": "image/png"}, _image()))
    monkeypatch.setattr(net_public, "fetch", fetch)
    cache = ArtworkCache()
    with pytest.raises(ArtworkError, match="Safe Mode"):
        cache.get(artwork, safe_mode=True)
    fetch.assert_not_called()
    one = cache.get(artwork)
    assert cache.get(artwork, safe_mode=True) == one
    fetch.assert_called_once()
    assert fetch.call_args.kwargs["require_pinned"] is True
    policy = fetch.call_args.kwargs["url_policy"]
    with pytest.raises(ArtworkError):
        policy("https://example.org/picture?token=secret")
    with Image.open(io.BytesIO(one)) as image:
        assert image.size == (360, 180)


def test_errors_are_not_cached_or_reveal_urls(monkeypatch: pytest.MonkeyPatch) -> None:
    artwork = Artwork("Picture", "https://example.org/picture.png")
    fetch = Mock(side_effect=OSError("https://example.org/private?token=secret"))
    monkeypatch.setattr(net_public, "fetch", fetch)
    cache = ArtworkCache()
    with pytest.raises(ArtworkError, match="could not be loaded") as error:
        cache.get(artwork)
    assert "secret" not in str(error.value)
    fetch.side_effect = None
    fetch.return_value = net_public.HttpReply(200, {"Content-Type": "text/html"}, b"not image")
    with pytest.raises(ArtworkError, match="supported artwork"):
        cache.get(artwork)
    fetch.return_value = net_public.HttpReply(200, {"Content-Type": "image/png"}, _image())
    assert cache.get(artwork)
    assert fetch.call_count == 3


def test_radio_browse_rows_offer_same_artwork_without_network(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.core.radio.browse_libraries import _episode_leaves
    from quill.core.radio.row_actions import VIEW_ARTWORK, actions_for

    mock = Mock(side_effect=AssertionError("browse must never fetch artwork"))
    monkeypatch.setattr(net_public, "fetch", mock)
    feed = parse_feed(FEED)
    nodes = _episode_leaves(feed, "https://example.org/feed.xml", source="Subscribed Podcasts")
    assert nodes[0].station.artwork == Artwork(
        "Episode artwork for First episode", "https://example.org/first.png"
    )
    assert nodes[1].station.artwork.publisher_text == "Blue logo"
    assert VIEW_ARTWORK in [row.id for row in actions_for("podepisode", station=nodes[0].station)]
    private = _episode_leaves(
        feed, "https://example.org/feed.xml", source="Subscribed Podcasts", private=True
    )
    assert all(node.station.artwork is None for node in private)
    mock.assert_not_called()


def test_cast_about_episode_offers_publisher_description() -> None:
    from quill.core.podcasts.extras import ACTION_ARTWORK
    from quill.ui.podcasts.extras_command import episode_extras, has_extras

    show = _show()
    assert has_extras(show, show.episodes[0])
    extras = episode_extras(None, show, show.episodes[1])
    section = extras.section("artwork")
    assert section is not None
    assert section.rows[0].action == ACTION_ARTWORK
    assert "Blue logo" in section.rows[0].label


def test_redirect_to_parameterized_artwork_never_fetches(monkeypatch: pytest.MonkeyPatch) -> None:
    from urllib.error import HTTPError

    from quill.core.podcasts.artwork import require_public_art_address

    first = "https://example.org/image.png"
    redirect = "https://example.org/image.png?token=secret"
    request = Mock(side_effect=HTTPError(first, 302, "redirect", {"Location": redirect}, None))
    monkeypatch.setattr(net_public, "_fetch_once", request)
    with pytest.raises(ArtworkError):
        net_public.fetch(first, max_bytes=10, timeout=2, url_policy=require_public_art_address)
    request.assert_called_once()


def test_mismatched_image_type_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    result = net_public.HttpReply(200, {"Content-Type": "image/jpeg"}, _image())
    monkeypatch.setattr(net_public, "fetch", Mock(return_value=result))
    with pytest.raises(ArtworkError, match="format or size"):
        ArtworkCache().get(Artwork("Picture", "https://example.org/picture.jpg"))


def test_both_apps_explain_artwork_preview_in_context_help():
    from quill.core.podcasts import surface_help as cast_help
    from quill.core.radio import surface_help as radio_help

    for help_catalog in (radio_help, cast_help):
        purpose = help_catalog.purpose_for_title("Publisher Artwork")
        assert "publisher-supplied" in purpose and "playback" in purpose
