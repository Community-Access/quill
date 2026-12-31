from __future__ import annotations

import io
import threading
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import Mock

import pytest

from quill.core import net_public
from quill.core.podcasts import feed_auth
from quill.core.podcasts.acquisition import download_when_queued, episodes_to_auto_download
from quill.core.podcasts.download_queue import DownloadRefusedError
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.public_collection_download import download_public_mp3
from quill.core.podcasts.public_collection_feed import (
    open_public_audio,
    read_public_collection_feed,
    verified_audio,
)
from quill.core.podcasts.subscriptions import PodcastLibrary

FEED = b"""<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">
<channel><title>Collection podcast</title><link>https://example.org</link>
<item><title>Public</title><guid>public</guid><description>&lt;b&gt;Notes&lt;/b&gt;</description>
<enclosure url="https://example.org/episode.mp3" type="audio/mpeg"/></item>
<item><title>Private</title><guid>private</guid>
<enclosure url="https://localhost/episode.mp3" type="audio/mpeg"/></item>
<item><title>Signed</title><guid>signed</guid>
<enclosure url="https://example.org/episode.mp3?token=secret" type="audio/mpeg"/></item>
</channel></rss>"""


def test_public_feed_only_uses_pinned_fetch_and_eligible_main_enclosures(monkeypatch):
    fetch = Mock(return_value=net_public.HttpReply(200, {}, FEED))
    monkeypatch.setattr(net_public, "fetch", fetch)
    info = read_public_collection_feed("https://example.org/feed.xml")
    assert [e.guid for e in info.episodes] == ["public"]
    assert info.homepage == "" and info.tags.is_empty
    assert info.episodes[0].description == "Notes"
    assert fetch.call_args.kwargs["require_pinned"] is True
    policy = fetch.call_args.kwargs["url_policy"]
    with pytest.raises(net_public.RefusedAddress):
        policy("https://example.org/redirect?token=secret")


def test_public_subscription_persists_and_disables_automatic_acquisition():
    episode = PodcastEpisode("id", "Episode", "https://example.org/episode.mp3")
    show = PodcastShow(
        "show",
        "Show",
        feed_url="https://example.org/feed",
        episodes=[episode],
        public_collection_only=True,
    )
    restored = PodcastShow.from_dict(show.to_dict())
    assert restored is not None and restored.public_collection_only
    carried = restored.episodes[0]
    library = PodcastLibrary(shows=[restored])
    assert not episodes_to_auto_download(library, restored, queued_guids=frozenset({"id"}))
    assert not download_when_queued(library, restored, carried)
    assert feed_auth.playback_source(restored, carried) == ""
    assert feed_auth.auth_header_for_url(restored, carried.audio_url) == ""
    ordinary = PodcastShow("ordinary", "Ordinary", feed_url=show.feed_url)
    assert feed_auth.playback_source(ordinary, carried) == carried.audio_url


def test_redirect_query_refused_before_next_hop(monkeypatch):
    url = "https://example.org/public.mp3"
    redirect = "https://example.org/private.mp3?token=secret"
    open_once = Mock(
        side_effect=urllib.error.HTTPError(url, 302, "redirect", {"Location": redirect}, None)
    )
    monkeypatch.setattr(net_public, "open_public_once", open_once)
    req = urllib.request.Request(url, headers={"Authorization": "Never send me"})
    with pytest.raises(net_public.RefusedAddress):
        open_public_audio(req, timeout=1)
    open_once.assert_called_once()
    assert not open_once.call_args.args[0].has_header("Authorization")
    assert open_once.call_args.kwargs["require_pinned"] is True


def _mp3_frames() -> bytes:
    # MPEG1 Layer III 128 kbps / 44.1 kHz; each frame has 417 bytes.
    frame = b"\xff\xfb\x90\x00" + b"\0" * 413
    return frame * 4


class Reply(io.BytesIO):
    status = 200

    def __init__(self, payload: bytes, mime: str = "audio/mpeg") -> None:
        super().__init__(payload)
        self.headers = {"Content-Type": mime, "Content-Length": str(len(payload))}


def test_only_explicit_guarded_download_becomes_playable(monkeypatch, tmp_path: Path):
    from quill.core.podcasts import public_collection_feed as public

    destination = tmp_path / "normal.mp3"
    monkeypatch.setattr(public, "open_public_audio", Mock(return_value=Reply(_mp3_frames())))
    assert (
        download_public_mp3(
            "https://example.org/episode.mp3",
            destination,
            pause_event=threading.Event(),
            cancel_event=threading.Event(),
            on_progress=lambda *_: None,
        )
        == "completed"
    )
    assert verified_audio(destination)
    show = PodcastShow("p", "P", public_collection_only=True)
    episode = PodcastEpisode(
        "e", "E", "https://example.org/a.mp3", downloaded_path=str(destination)
    )
    assert feed_auth.playback_source(show, episode) == str(destination)
    destination.write_bytes(b"#EXTM3U\nhttps://localhost/private.mp3")
    assert feed_auth.playback_source(show, episode) == ""


def test_mp3_mime_with_playlist_payload_is_refused(monkeypatch, tmp_path):
    from quill.core.podcasts import public_collection_feed as public

    destination = tmp_path / "bad.mp3"
    monkeypatch.setattr(
        public,
        "open_public_audio",
        Mock(return_value=Reply(b"#EXTM3U\nhttps://localhost/track.mp3")),
    )
    with pytest.raises(DownloadRefusedError):
        download_public_mp3(
            "https://example.org/episode.mp3",
            destination,
            pause_event=threading.Event(),
            cancel_event=threading.Event(),
            on_progress=lambda *_: None,
        )
    assert not destination.exists()
    assert not list(tmp_path.iterdir())


def test_reviewed_constructor_carries_source_and_flag(monkeypatch):
    from quill.core.podcasts import public_collection_release
    from quill.core.podcasts.public_collection_feed import public_collection_show

    monkeypatch.setattr(net_public, "fetch", Mock(return_value=net_public.HttpReply(200, {}, FEED)))
    address = "https://example.org/feed.xml"
    collection = "https://example.org/list.opml"
    info = read_public_collection_feed(address)
    assert not public_collection_release.follow_enabled()
    with pytest.raises(net_public.RefusedAddress, match="not enabled"):
        public_collection_show(address, "Publisher", info, collection_url=collection)
    monkeypatch.setattr(public_collection_release, "PUBLIC_COLLECTION_FOLLOW_ENABLED", True)
    show = public_collection_show(address, "Publisher", info, collection_url=collection)
    restored = PodcastShow.from_dict(show.to_dict())
    assert restored is not None and restored.public_collection_only
    assert restored.public_collection_source_url == collection
    with pytest.raises(net_public.RefusedAddress):
        public_collection_show(address, "Publisher", info, collection_url=collection + "?secret=1")


def test_radio_subscribed_collection_does_not_fetch_or_stream(monkeypatch):
    from quill.core.podcasts import subscriptions
    from quill.core.radio.browse_libraries import _browse_my_podcast_show

    show = PodcastShow(
        "s",
        "Public collection",
        feed_url="https://example.org/feed.xml",
        public_collection_only=True,
    )
    monkeypatch.setattr(
        subscriptions, "load_library", lambda *_a, **_kw: PodcastLibrary(shows=[show])
    )
    blocked = Mock(side_effect=AssertionError("Radio must not fetch a collection subscription"))
    monkeypatch.setattr(net_public, "fetch", blocked)
    assert _browse_my_podcast_show([show.feed_url], safe_mode=False) == []
    blocked.assert_not_called()


def test_restricted_lineup_episode_cannot_become_radio_station():
    from quill.core.lineups.sources import episode_facts
    from quill.ui.radio.lineups_playback import station_of

    episode = PodcastEpisode("e", "E", "https://example.org/a.mp3")
    show = PodcastShow("p", "P", public_collection_only=True)
    facts = episode_facts(show, episode)
    assert facts.payload == {"public_collection_only": True}
    assert station_of(facts.ref, facts, {"stream_url": episode.audio_url}) is None
    assert station_of(facts.ref, None, dict(facts.payload)) is None


def test_direct_detached_shared_writer_cannot_bypass_release_boundary(tmp_path):
    from quill.core.podcasts.library_payload import LibraryPayload
    from quill.core.podcasts.library_transaction import PodcastLibraryReadError
    from quill.core.podcasts.subscriptions import save_library

    ordinary = PodcastShow("normal", "Normal", feed_url="https://public.example.org/rss")
    save_library(tmp_path, PodcastLibrary(shows=[ordinary]))
    path = tmp_path / "podcasts_library.json"
    before = path.read_bytes()
    raw = {
        "id": "guarded",
        "title": "Guarded",
        "feed_url": "https://public.example.org/guarded",
        "public_collection_only": True,
        "episodes": [{"audio_url": "https://public.example.org/audio.mp3"}],
    }
    for data in (
        {"shows": [ordinary.to_dict(), raw]},
        {"extra_settings": {"browse_episode_records": [raw]}},
    ):
        with pytest.raises(PodcastLibraryReadError, match="cannot safely be written"):
            save_library(tmp_path, LibraryPayload(data))
        assert path.read_bytes() == before
