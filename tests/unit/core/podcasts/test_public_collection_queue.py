"""Private guarded manual queue: no addresses, downloads, or generic state."""

from __future__ import annotations

import json

import pytest

from quill.core.podcasts import public_collection_library as library
from quill.core.podcasts import public_collection_queue as queue
from quill.core.podcasts.feed_reader import parse_feed

SOURCE = "https://example.org/collection.opml"
FEED = "https://example.org/feed.xml"


@pytest.fixture
def show(tmp_path):
    info = parse_feed(b"""<rss version='2.0'><channel><title>Public Show</title>
    <item><title>One</title><guid>1</guid>
    <enclosure url='https://example.org/a.mp3' type='audio/mpeg'/></item>
    <item><title>Two</title><guid>2</guid>
    <enclosure url='https://example.org/b.mp3' type='audio/mpeg'/></item>
    </channel></rss>""")
    row = library.prepare(FEED, "Show", info, collection_url=SOURCE)
    library.follow_many(tmp_path, library.load(tmp_path), (row,))
    return row


def local(tmp_path, show, episode):
    path = library.download_path(tmp_path, show, episode)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((b"\xff\xfb\x90\x00" + b"\0" * 413) * 4)
    return path


def test_only_verified_downloads_are_eligible(tmp_path, show):
    episode = show.episodes[0]
    with pytest.raises(queue.GuardedQueueError):
        queue.add_local(tmp_path, queue.load(tmp_path), show.id, episode.guid)
    path = local(tmp_path, show, episode)
    saved = queue.add_local(tmp_path, queue.load(tmp_path), show.id, episode.guid)
    assert queue.resolve(tmp_path, saved.entries[0]) == (show, episode, path)
    assert queue.add_local(tmp_path, saved, show.id, episode.guid) == saved
    raw = (tmp_path / queue.FILENAME).read_bytes()
    assert all(url.encode() not in raw for url in (SOURCE, FEED, episode.audio_url))
    assert not (tmp_path / "podcasts_library.json").exists()


def test_order_and_exact_revision_conflict(tmp_path, show):
    first, second = show.episodes
    for episode in show.episodes:
        local(tmp_path, show, episode)
    initial = queue.load(tmp_path)
    one = queue.add_local(tmp_path, initial, show.id, first.guid)
    two = queue.add_local(tmp_path, one, show.id, second.guid)
    moved = queue.move(tmp_path, two, two.entries[1].key, -1)
    assert [row.guid for row in queue.load(tmp_path).entries] == [second.guid, first.guid]
    with pytest.raises(queue.GuardedQueueError):
        queue.remove(tmp_path, two, two.entries[0].key)
    assert queue.load(tmp_path) == moved
    removed = queue.remove(tmp_path, moved, moved.entries[0].key)
    assert len(removed.entries) == 1
    assert library.load(tmp_path).shows == (show,)


def test_removed_membership_missing_file_and_playlist_payload_fail_closed(tmp_path, show):
    episode = show.episodes[0]
    path = local(tmp_path, show, episode)
    saved = queue.add_local(tmp_path, queue.load(tmp_path), show.id, episode.guid)
    path.write_bytes(b"#EXTM3U\nhttps://localhost/media")
    assert queue.resolve(tmp_path, saved.entries[0]) is None
    path.unlink()
    assert queue.resolve(tmp_path, saved.entries[0]) is None
    local(tmp_path, show, episode)
    library.unfollow(tmp_path, library.load(tmp_path), show.id)
    assert queue.resolve(tmp_path, saved.entries[0]) is None
    assert queue.load(tmp_path) == saved


def test_corrupt_queue_is_not_empty_or_overwritten(tmp_path, show):
    path = tmp_path / queue.FILENAME
    payload = b'{"format":"quill-cast-guarded-queue/1","revision":1,"revision":2,"entries":[]}'
    path.write_bytes(payload)
    with pytest.raises(queue.GuardedQueueError):
        queue.load(tmp_path)
    local(tmp_path, show, show.episodes[0])
    with pytest.raises(queue.GuardedQueueError):
        queue.add_local(tmp_path, queue.Snapshot(), show.id, show.episodes[0].guid)
    assert path.read_bytes() == payload


def test_queue_records_cannot_be_promoted_to_ordinary_library(tmp_path, show):
    from quill.core.podcasts.subscriptions import load_library

    local(tmp_path, show, show.episodes[0])
    saved = queue.add_local(tmp_path, queue.load(tmp_path), show.id, show.episodes[0].guid)
    data = json.loads((tmp_path / queue.FILENAME).read_bytes())
    assert set(data) == {"format", "revision", "entries"}
    assert not load_library(tmp_path).shows
    assert saved.entries


def test_queue_cannot_overwrite_an_adjacent_shared_file_through_symlink(tmp_path, show):
    ordinary = tmp_path / "podcasts_library.json"
    original = b'{"shows":[]}'
    ordinary.write_bytes(original)
    path = tmp_path / queue.FILENAME
    try:
        path.symlink_to(ordinary)
    except OSError:
        pytest.skip("Cannot create a symlink on this machine")
    local(tmp_path, show, show.episodes[0])
    with pytest.raises((OSError, ValueError, queue.GuardedQueueError)):
        queue.add_local(tmp_path, queue.Snapshot(), show.id, show.episodes[0].guid)
    assert ordinary.read_bytes() == original


def test_queue_rejects_nonempty_zero_revision(tmp_path, show):
    local(tmp_path, show, show.episodes[0])
    queue.add_local(tmp_path, queue.load(tmp_path), show.id, show.episodes[0].guid)
    path = tmp_path / queue.FILENAME
    raw = json.loads(path.read_bytes())
    raw["revision"] = 0
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(queue.GuardedQueueError, match="revision"):
        queue.load(tmp_path)
