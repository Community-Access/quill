"""Private sidecar backup/restore is a distinct, versioned Cast-only operation."""

import json
import zipfile

import pytest

from quill.core.podcasts import backup
from quill.core.podcasts import public_collection_library as guarded
from quill.core.podcasts.feed_reader import FeedInfo
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary, save_library

SOURCE = "https://publisher.example.org/list.opml"
FEED = "https://publisher.example.org/guarded.xml"
AUDIO = "https://publisher.example.org/guarded.mp3"
MANIFEST = "quill-cast-backup.json"
MEMBER = "data/" + guarded.FILENAME


def _seed(base):
    ordinary = PodcastShow("regular", "Ordinary", feed_url="https://other.example.org/feed")
    save_library(base, PodcastLibrary(shows=[ordinary]))
    row = guarded.prepare(
        FEED,
        "Guarded",
        FeedInfo("Guarded", "", "", [PodcastEpisode("id", "Episode", AUDIO)]),
        collection_url=SOURCE,
    )
    snapshot = guarded.follow_many(base, guarded.load(base), (row,))
    return guarded.set_position(
        base,
        snapshot,
        row.id,
        row.episodes[0].guid,
        audio_url=AUDIO,
        position_ms=987,
        played=True,
    )


def _archive(path, *, schema, names, members):
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            MANIFEST, json.dumps({"schema": schema, "app": "quill-cast", "data_files": names})
        )
        for name, payload in members:
            archive.writestr(name, payload)


def test_guarded_cast_backup_roundtrip_preserves_private_state_and_revision(tmp_path):
    source, dest = tmp_path / "source", tmp_path / "dest"
    original, target = _seed(source), _seed(dest)
    target = guarded.unfollow(dest, target, target.shows[0].id)
    payload = tmp_path / "new.qcbackup"
    backup.create_backup(source, payload, shows=1)
    manifest = backup.read_manifest(payload)
    assert manifest.schema == 2 and guarded.FILENAME in manifest.data_files
    assert "not their audio files" in manifest.describe()
    with zipfile.ZipFile(payload) as archive:
        assert guarded.validate_backup(archive.read(MEMBER)).shows == original.shows
        assert FEED.encode() not in archive.read("data/podcasts_library.json")
        assert all(
            "guarded" not in name for name in archive.namelist() if name.startswith("episodes/")
        )
    restored = backup.restore_backup(payload, dest)
    current = guarded.load(dest)
    assert guarded.FILENAME in restored.data_files and current.shows == original.shows
    assert current.revision == target.revision + 1
    assert current.shows[0].episodes[0].position_ms == 987
    with pytest.raises(guarded.GuardedLibraryError, match="changed"):
        guarded.restore_bytes(dest, target, guarded.backup_bytes(current))


def test_old_cast_backup_and_scoped_restore_leave_existing_sidecar_untouched(tmp_path):
    target = tmp_path / "target"
    prior = _seed(target)
    before = (target / guarded.FILENAME).read_bytes()
    old = tmp_path / "old.qcbackup"
    _archive(
        old,
        schema=1,
        names=["podcasts_library.json"],
        members=[("data/podcasts_library.json", b'{"shows":[]}')],
    )
    assert backup.read_manifest(old).schema == 1
    assert backup.restore_backup(old, target).data_files == ("podcasts_library.json",)
    assert (target / guarded.FILENAME).read_bytes() == before
    new = tmp_path / "new.qcbackup"
    backup.create_backup(target, new)
    assert backup.restore_backup(
        new, target, only_data=frozenset({"podcasts_library.json"})
    ).data_files == ("podcasts_library.json",)
    assert guarded.load(target) == prior


@pytest.mark.parametrize(
    "case",
    (
        "old_schema",
        "missing",
        "ambiguous",
        "malformed",
        "future_sidecar",
        "newer_schema",
        "misrouted",
        "oversize",
    ),
)
def test_guarded_backup_errors_precede_every_write(tmp_path, monkeypatch, case):
    target = tmp_path / "target"
    prior = _seed(target)
    ordinary = target / "podcasts_library.json"
    before, before_sidecar = ordinary.read_bytes(), (target / guarded.FILENAME).read_bytes()
    payload = guarded.backup_bytes(prior)
    schema, names, members = (
        2,
        [guarded.FILENAME, "podcasts_library.json"],
        [(MEMBER, payload), ("data/podcasts_library.json", b'{"shows":[]}')],
    )
    if case == "old_schema":
        schema = 1
    elif case == "missing":
        members.pop(0)
    elif case == "ambiguous":
        members.append(("data//" + guarded.FILENAME, payload))
    elif case == "malformed":
        members[0] = MEMBER, b'{"bad":'
    elif case == "future_sidecar":
        raw = json.loads(payload)
        raw["format"] = "quill-cast-guarded-subscriptions/99"
        members[0] = MEMBER, json.dumps(raw)
    elif case == "newer_schema":
        schema = 99
    elif case == "misrouted":
        members[1] = "data/podcasts_library.json", payload
    elif case == "oversize":
        monkeypatch.setattr(guarded, "MAX_BYTES", 32)
    path = tmp_path / "bad.qcbackup"
    _archive(path, schema=schema, names=names, members=members)
    with pytest.raises(backup.CastBackupError):
        backup.restore_backup(path, target)
    assert ordinary.read_bytes() == before
    assert (target / guarded.FILENAME).read_bytes() == before_sidecar


def test_restore_rolls_back_prior_sidecar_commit_on_ordinary_failure(tmp_path, monkeypatch):
    target = tmp_path / "target"
    previous = _seed(target)
    source = tmp_path / "source"
    candidate = _seed(source)
    candidate = guarded.unfollow(source, candidate, candidate.shows[0].id)
    path = tmp_path / "new.qcbackup"
    _archive(
        path,
        schema=2,
        names=[guarded.FILENAME, "podcasts_library.json"],
        members=[
            (MEMBER, guarded.backup_bytes(candidate)),
            ("data/podcasts_library.json", b'{"shows":[]}'),
        ],
    )
    old_sidecar = (target / guarded.FILENAME).read_bytes()
    old_ordinary = (target / "podcasts_library.json").read_bytes()
    write = backup.write_bytes_atomic

    def fail_ordinary(path, data):
        if path.name == "podcasts_library.json":
            raise OSError("synthetic ordinary write failure")
        write(path, data)

    monkeypatch.setattr(backup, "write_bytes_atomic", fail_ordinary)
    with pytest.raises(backup.CastBackupError, match="synthetic ordinary write failure"):
        backup.restore_backup(path, target)
    assert guarded.load(target) == previous
    assert (target / guarded.FILENAME).read_bytes() == old_sidecar
    assert (target / "podcasts_library.json").read_bytes() == old_ordinary


def test_guarded_payload_not_treated_as_ordinary_download_and_collisions_rejected(tmp_path):
    source = tmp_path / "source"
    snapshot = _seed(source)
    show = snapshot.shows[0]
    media = guarded.download_path(source, show, show.episodes[0])
    media.parent.mkdir()
    media.write_bytes(b"not included")
    archive = tmp_path / "backup.qcbackup"
    # A badly selected ordinary downloads root includes the whole data dir.
    backup.create_backup(source, archive, downloads_dir=source, include_episodes=True)
    with zipfile.ZipFile(archive) as zipped:
        assert MEMBER in zipped.namelist()
        assert not any(
            guarded.FILENAME in name for name in zipped.namelist() if name.startswith("episodes/")
        )
        assert not any(guarded.DOWNLOAD_DIR in name for name in zipped.namelist())
    bad = tmp_path / "bad.qcbackup"
    _archive(
        bad,
        schema=1,
        names=[],
        members=[("episodes/" + guarded.FILENAME, guarded.backup_bytes(snapshot))],
    )
    before = (source / guarded.FILENAME).read_bytes()
    with pytest.raises(backup.CastBackupError, match="collides"):
        backup.restore_backup(bad, source, downloads_dir=source)
    assert (source / guarded.FILENAME).read_bytes() == before


def test_corrupt_local_sidecar_refuses_to_replace_existing_backup(tmp_path):
    source = tmp_path / "source"
    _seed(source)
    dest = tmp_path / "existing.qcbackup"
    backup.create_backup(source, dest)
    before = dest.read_bytes()
    (source / guarded.FILENAME).write_bytes(b'{"bad":')
    with pytest.raises(backup.CastBackupError, match="guarded subscriptions"):
        backup.create_backup(source, dest)
    assert dest.read_bytes() == before


def test_guarded_restore_symlink_refuses_before_ordinary_file_write(tmp_path):
    source = tmp_path / "source"
    _seed(source)
    archive = tmp_path / "guarded.qcbackup"
    backup.create_backup(source, archive)
    target = tmp_path / "target"
    target.mkdir()
    ordinary = target / "podcasts_library.json"
    ordinary.write_bytes(b'{"shows":[]}')
    outside = tmp_path / "outside.json"
    outside.write_bytes(b"never touched")
    try:
        (target / guarded.FILENAME).symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("Symlink creation unavailable")
    with pytest.raises(backup.CastBackupError, match="independent|restore"):
        backup.restore_backup(archive, target)
    assert ordinary.read_bytes() == b'{"shows":[]}'
    assert outside.read_bytes() == b"never touched"
