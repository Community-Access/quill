"""Cast and Radio may keep the shared library open for a whole session."""

import subprocess
import sys

import pytest

from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.subscriptions import (
    PodcastLibrary,
    PodcastLibraryReadError,
    library_path,
    load_library,
    save_library,
)
from quill.ui.podcasts.save_snapshot import Changes, coherent_chunks


@pytest.mark.parametrize("radio_first", [False, True])
def test_preferences_and_cast_follow_survive_restart(tmp_path, radio_first):
    from types import SimpleNamespace

    save_library(tmp_path, PodcastLibrary())
    cast = load_library(tmp_path)
    cast.shows.append(PodcastShow("one", "One", feed_url="https://example.org/feed"))
    host = SimpleNamespace(_podcast_library=cast)

    def radio():
        subprocess.run(
            [
                sys.executable,
                "-c",
                """
from pathlib import Path
import sys
from quill.core import paths
from quill.apps.radio_preferences_load import save_shared_check_minutes
paths.app_data_dir = lambda: Path(sys.argv[1])
assert save_shared_check_minutes(30) is not False
""",
                str(tmp_path),
            ],
            check=True,
            timeout=20,
        )

    if radio_first:
        radio()
    chunks = coherent_chunks(host, Changes(), json_payload=True)
    with pytest.raises(StopIteration) as result:
        while True:
            next(chunks)
    save_library(tmp_path, result.value.value)
    if not radio_first:
        radio()
    cast.shows[0].title = "Renamed"
    save_library(tmp_path, cast)
    reopened = load_library(tmp_path, strict=True)
    assert reopened.settings.check_interval_minutes == 30
    assert reopened.shows[0].title == "Renamed"


def test_read_failure_does_not_authorize_a_later_overwrite(tmp_path):
    path = library_path(tmp_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"{")
    fallback = load_library(tmp_path)
    path.write_bytes(b'{"shows":[]}')
    with pytest.raises(PodcastLibraryReadError, match="could not be read"):
        save_library(tmp_path, fallback)
    assert path.read_bytes() == b'{"shows":[]}'


def test_stale_whole_save_cannot_erase_a_radio_subscription(tmp_path):
    from quill.core.radio.podcast_follow import follow_feed

    cast = load_library(tmp_path)
    follow_feed(tmp_path, feed_url="https://example.org/radio", title="Radio")
    with pytest.raises(PodcastLibraryReadError, match="Another window"):
        save_library(tmp_path, cast)
    assert load_library(tmp_path).shows[0].title == "Radio"


def test_interrupted_save_releases_lock_and_preserves_revision(tmp_path, monkeypatch):
    from quill.core.podcasts import library_transaction

    library = load_library(tmp_path)
    save_library(tmp_path, library)
    original = library_path(tmp_path).read_bytes()
    library.last_auto_check = "2026-12-12"

    def full(*_args):
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(library_transaction, "write_json_atomic", full)
        with pytest.raises(OSError, match="disk full"):
            save_library(tmp_path, library)
    assert library_path(tmp_path).read_bytes() == original
    save_library(tmp_path, library)
    assert load_library(tmp_path).last_auto_check == "2026-12-12"


def test_locked_library_refuses_an_overlapping_writer_then_recovers(tmp_path):
    from quill.core.podcasts.library_transaction import _exclusive, save_interval

    path = library_path(tmp_path)
    with _exclusive(path):
        with pytest.raises(OSError):
            save_interval(path, 30)
        assert not path.exists()
    save_interval(path, 30)
    assert load_library(tmp_path).settings.check_interval_minutes == 30


def test_save_coordination_never_enters_the_shared_format(tmp_path):
    import json

    from quill.core.podcasts.library_payload import serialize
    from quill.core.podcasts.library_transaction import save_interval

    library = PodcastLibrary(shows=[PodcastShow("show", "News")])
    save_library(tmp_path, library)
    expected = serialize(library)
    assert json.loads(library_path(tmp_path).read_text(encoding="utf-8")) == expected
    save_interval(library_path(tmp_path), 30)
    expected["settings"]["check_interval_minutes"] = 30
    assert json.loads(library_path(tmp_path).read_text(encoding="utf-8")) == expected
