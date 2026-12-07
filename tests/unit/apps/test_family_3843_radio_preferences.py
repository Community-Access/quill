"""Radio Preferences never rewrites a podcast library it could not read (#2888)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.apps import radio_preferences_load
from quill.core import paths
from quill.core.podcasts.subscriptions import (
    PodcastLibraryReadError,
    PodcastShow,
    library_path,
    load_library,
    save_library,
)


@pytest.fixture
def data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(paths, "app_data_dir", lambda: tmp_path)
    return tmp_path


def _library_with_a_show(data_dir: Path) -> Path:
    library = load_library(data_dir)
    library.shows.append(
        PodcastShow(id="kept", feed_url="https://x.example/feed.xml", title="Kept")
    )
    library.settings.check_interval_minutes = 60
    save_library(data_dir, library)
    return library_path(data_dir)


def test_ok_does_not_replace_a_torn_library_with_an_empty_one(data_dir: Path) -> None:
    path = _library_with_a_show(data_dir)
    path.write_bytes(path.read_bytes()[:-5])  # torn write
    torn = path.read_bytes()

    assert radio_preferences_load.save_shared_check_minutes(15) is False
    assert path.read_bytes() == torn


def test_ok_does_not_replace_a_locked_library(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _library_with_a_show(data_dir)
    before = path.read_bytes()
    real = Path.read_text

    def locked(self: Path, *args: object, **kwargs: object) -> str:
        if self == path:
            raise PermissionError(13, "sharing violation")
        return real(self, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(Path, "read_text", locked)
    assert radio_preferences_load.save_shared_check_minutes(15) is False
    monkeypatch.undo()
    assert path.read_bytes() == before


def test_ok_says_so_when_the_library_was_left_alone(data_dir: Path) -> None:
    path = _library_with_a_show(data_dir)
    assert radio_preferences_load.share_check_minutes(15) == ""
    path.write_bytes(path.read_bytes()[:-5])
    assert "could not be read" in radio_preferences_load.share_check_minutes(30)


def test_an_unchanged_cadence_does_not_rewrite_the_library(data_dir: Path) -> None:
    path = _library_with_a_show(data_dir)
    stamp = path.stat().st_mtime_ns
    assert radio_preferences_load.save_shared_check_minutes(60) is True
    assert path.stat().st_mtime_ns == stamp


def test_a_changed_cadence_keeps_every_show(data_dir: Path) -> None:
    _library_with_a_show(data_dir)
    assert radio_preferences_load.save_shared_check_minutes(15) is True
    library = load_library(data_dir, strict=True)
    assert library.settings.check_interval_minutes == 15
    assert [show.title for show in library.shows] == ["Kept"]


def test_reading_the_cadence_from_a_torn_library_raises(data_dir: Path) -> None:
    path = _library_with_a_show(data_dir)
    path.write_bytes(b'{"shows": [')
    with pytest.raises(PodcastLibraryReadError):
        radio_preferences_load._load_shared_check_minutes(180)


def test_a_failed_read_does_not_count_as_having_shown_the_shared_value() -> None:
    """The flag is what lets OK save the row back; a fallback must not set it."""
    said: list[str] = []
    app = SimpleNamespace(_radio_history=SimpleNamespace(), _announce=said.append)
    load = radio_preferences_load.PreferencesDataLoad(
        app,
        SimpleNamespace(dialog=None),
        cached_devices=[],
        mpv_present=False,
        device_names=[],
        output_device_choice_index=0,
        podcast_schedule_choice_index=1,
        fallback_shared_check_minutes=180,
    )

    load._loaded("op", ([], None))
    assert load.shared_check_minutes_loaded is False

    load._loaded("op", ([], 60))
    assert load.shared_check_minutes_loaded is True
