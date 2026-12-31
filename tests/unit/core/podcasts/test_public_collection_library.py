"""Offline Cast-only sidecar foundation, including legacy store isolation."""

import json
import os
import zipfile
from dataclasses import replace

import pytest

from quill.core import net_public
from quill.core.podcasts import backup as cast_backup
from quill.core.podcasts import public_collection_library as store
from quill.core.podcasts.feed_reader import FeedInfo
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary, load_library, save_library
from quill.core.radio import backup as radio_backup

SOURCE = "https://publisher.example.org/collection.opml"
FEED = "https://publisher.example.org/public.xml"
AUDIO = "https://publisher.example.org/public.mp3"


def _preview(title="Publisher show", audio=AUDIO, guid="publisher guid"):
    return FeedInfo(
        title,
        "https://publisher.example.org",
        "https://publisher.example.org/art.jpg",
        [
            PodcastEpisode(
                guid,
                "Episode",
                audio,
                duration_seconds=60,
                description="<b>Notes</b>",
                downloaded_path="C:/private/file.mp3",
                played=True,
                position_ms=123,
            )
        ],
    )


def _prepare(source=SOURCE, feed=FEED, info=None):
    return store.prepare(feed, "Publisher", info or _preview(), collection_url=source)


def test_sidecar_does_not_change_legacy_library_or_backup(tmp_path, monkeypatch):
    monkeypatch.setattr(net_public, "fetch", lambda *a, **k: pytest.fail("No network"))
    ordinary = PodcastShow("ordinary", "Regular", feed_url="https://other.example.org/rss")
    save_library(tmp_path, PodcastLibrary(shows=[ordinary]))
    legacy_path = tmp_path / "podcasts_library.json"
    before = legacy_path.read_bytes()
    first = _prepare()
    assert first.id == _prepare().id and first.id.startswith("guarded-show-")
    assert first.episodes[0].guid.startswith("guarded-episode-")
    assert first.episodes[0].description == "Notes"
    assert not first.episodes[0].played and first.episodes[0].position_ms == 0
    current = store.follow_many(tmp_path, store.load(tmp_path), (first,))
    assert current == store.load(tmp_path)
    assert current.revision == 1 and current.shows == (first,)
    guarded_path = tmp_path / store.FILENAME
    guarded_before = guarded_path.read_bytes()
    assert legacy_path.read_bytes() == before
    # Old readers only consume "shows", even if this separate file were
    # accidentally parsed as a library; its discriminator never exposes them.
    assert not json.loads(guarded_before).get("shows")
    assert b"private/file" not in guarded_before and b"art.jpg" not in guarded_before
    # Exercise the ordinary read/write path, simulating an older writer's full
    # rewrite of the known legacy file, not just reading its metadata.
    legacy = load_library(tmp_path)
    legacy.shows[0].title = "Legacy edit"
    save_library(tmp_path, legacy)
    assert guarded_path.read_bytes() == guarded_before
    assert all(url.encode() not in legacy_path.read_bytes() for url in (SOURCE, FEED, AUDIO))
    radio_target = tmp_path / "legacy.qrbackup"
    radio_backup.create_backup(tmp_path, radio_target)
    with zipfile.ZipFile(radio_target) as archive:
        assert all(store.FILENAME not in name for name in archive.namelist())
        assert FEED.encode() not in archive.read("data/podcasts_library.json")
    cast_target = tmp_path / "guarded.qcbackup"
    cast_backup.create_backup(tmp_path, cast_target)
    with zipfile.ZipFile(cast_target) as archive:
        assert f"data/{store.FILENAME}" in archive.namelist()
        assert FEED.encode() not in archive.read("data/podcasts_library.json")


def test_reviewed_cas_refresh_position_and_unfollow(tmp_path):
    first, second = _prepare(), _prepare(feed="https://other.example.org/feed")
    empty = store.load(tmp_path)
    current = store.follow_many(tmp_path, empty, (first, second))
    path = tmp_path / store.FILENAME
    before = path.read_bytes()
    with pytest.raises(store.GuardedLibraryError, match="changed"):
        store.follow_many(tmp_path, empty, (first,))
    assert path.read_bytes() == before
    # Same feed from another publisher never takes over existing provenance.
    assert (
        store.follow_many(tmp_path, current, (_prepare("https://other.example.org/list"),))
        == current
    )
    episode = first.episodes[0]
    current = store.set_position(
        tmp_path,
        current,
        first.id,
        episode.guid,
        audio_url=AUDIO,
        position_ms=4321,
        played=True,
    )
    candidate = _prepare(info=_preview(title="Updated title"))
    current = store.refresh(tmp_path, current, candidate)
    updated = current.find_show(first.id)
    assert updated is not None
    assert updated.title == "Updated title"
    assert updated.episodes[0].played and updated.episodes[0].position_ms == 4321
    before = path.read_bytes()
    with pytest.raises(store.GuardedLibraryError, match="address changed"):
        store.refresh(
            tmp_path,
            current,
            _prepare(info=_preview(audio="https://publisher.example.org/new.mp3")),
        )
    with pytest.raises(store.GuardedLibraryError, match="identity changed"):
        store.set_position(
            tmp_path,
            current,
            first.id,
            episode.guid,
            audio_url="https://other.example.org/new",
            position_ms=9,
            played=False,
        )
    assert path.read_bytes() == before
    current = store.unfollow(tmp_path, current, first.id)
    assert current.shows == (second,)
    assert not current.find_show(first.id)


def test_backup_is_versioned_independent_and_restore_is_reviewed(tmp_path):
    first = _prepare()
    current = store.follow_many(tmp_path, store.load(tmp_path), (first,))
    backup = store.backup_bytes(current)
    assert json.loads(backup)["format"] == store.FORMAT
    empty = store.unfollow(tmp_path, current, first.id)
    assert not empty.shows
    with pytest.raises(store.GuardedLibraryError, match="changed"):
        store.restore_bytes(tmp_path, current, backup)
    restored = store.restore_bytes(tmp_path, empty, backup)
    assert restored.shows == (first,) and restored.revision == empty.revision + 1
    path = tmp_path / store.FILENAME
    before = path.read_bytes()
    raw = json.loads(backup)
    raw["guarded_subscriptions"][0]["episodes"][0]["downloaded_path"] = "C:/wrong.mp3"
    with pytest.raises(store.GuardedLibraryError, match="newer format"):
        store.restore_bytes(tmp_path, restored, json.dumps(raw).encode())
    assert path.read_bytes() == before


@pytest.mark.parametrize(
    "url",
    (
        "http://127.0.0.1/private",
        "https://example.org/path?token=secret",
        "https://user:secret@example.org/feed",
        "https://example.org/feed#id",
        "https://example.org/secret/feed",
        "https://example.org/%2fprivate",
        "https://example.org:9443/feed",
    ),
)
def test_private_addresses_never_enter_sidecar(url, tmp_path):
    with pytest.raises(store.GuardedLibraryError):
        _prepare(source=url)
    with pytest.raises(store.GuardedLibraryError):
        _prepare(feed=url)
    with pytest.raises(store.GuardedLibraryError):
        _prepare(info=_preview(audio=url))
    assert not (tmp_path / store.FILENAME).exists()


def test_corrupt_unknown_and_duplicate_json_fail_closed(tmp_path):
    path = tmp_path / store.FILENAME
    for data in (
        b'{"format":',
        b'{"format":"newer","revision":1,"guarded_subscriptions":[]}',
        b'{"format":"quill-cast-guarded-subscriptions/1","revision":1,"revision":2,"guarded_subscriptions":[]}',
    ):
        path.write_bytes(data)
        with pytest.raises(store.GuardedLibraryError):
            store.load(tmp_path)
        with pytest.raises(store.GuardedLibraryError):
            store.follow_many(tmp_path, store.Snapshot(), (_prepare(),))
        assert path.read_bytes() == data


def test_path_is_canonical_and_not_shared(tmp_path):
    show = _prepare()
    episode = show.episodes[0]
    target = store.download_path(tmp_path, show, episode)
    assert target.parent == tmp_path / store.DOWNLOAD_DIR
    assert target.name.startswith("guarded-") and target.suffix == ".mp3"
    assert target != store.download_path(
        tmp_path, _prepare(feed="https://other.example.org/feed"), episode
    )
    assert not target.exists() and not target.parent.exists()
    with pytest.raises(store.GuardedLibraryError, match="identity changed"):
        store.download_path(
            tmp_path, show, replace(episode, audio_url="https://other.example.org/audio.mp3")
        )


def test_sidecar_and_download_symlinks_refuse_neighboring_legacy_file(tmp_path):
    ordinary = tmp_path / "podcasts_library.json"
    ordinary.write_bytes(b'{"shows":[]}')
    sidecar = tmp_path / store.FILENAME
    try:
        sidecar.symlink_to(ordinary)
    except (OSError, NotImplementedError):
        pytest.skip("Symlink creation unavailable")
    with pytest.raises(store.GuardedLibraryError):
        store.follow_many(tmp_path, store.Snapshot(), (_prepare(),))
    assert ordinary.read_bytes() == b'{"shows":[]}'
    sidecar.unlink()
    show = _prepare()
    target = store.download_path(tmp_path, show, show.episodes[0])
    target.parent.mkdir()
    target.symlink_to(ordinary)
    with pytest.raises(store.GuardedLibraryError, match="independent"):
        store.download_path(tmp_path, show, show.episodes[0])
    assert ordinary.read_bytes() == b'{"shows":[]}'


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="FIFO fixture is unavailable")
def test_nonregular_sidecar_is_refused_before_open(tmp_path):
    os.mkfifo(tmp_path / store.FILENAME)
    with pytest.raises(store.GuardedLibraryError, match="ordinary"):
        store.load(tmp_path)


def test_hardlinked_sidecar_is_never_used(tmp_path):
    ordinary = tmp_path / "podcasts_library.json"
    ordinary.write_bytes(b'{"shows":[]}')
    try:
        os.link(ordinary, tmp_path / store.FILENAME)
    except (OSError, NotImplementedError):
        pytest.skip("Hardlink creation unavailable")
    with pytest.raises(store.GuardedLibraryError, match="ordinary"):
        store.load(tmp_path)
    assert ordinary.read_bytes() == b'{"shows":[]}'
