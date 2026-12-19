"""Download All counts a copy saved under the old title-only name (#4694 row 29)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from quill.core.radio import downloadable
from quill.ui.radio import download_runner


def _station() -> SimpleNamespace:
    return SimpleNamespace(
        name="Episode One",
        stream_url="https://media.example.com/show/ep1.mp3",
        source="podcast",
    )


def _host(monkeypatch, folder: Path) -> SimpleNamespace:
    host = SimpleNamespace()
    monkeypatch.setattr(download_runner, "destination_for", lambda *_a, **_k: folder)
    monkeypatch.setattr(download_runner, "queue_of", lambda _h: SimpleNamespace(items=[]))
    return host


def test_an_old_name_copy_counts_as_already_downloaded(tmp_path: Path, monkeypatch) -> None:
    station = _station()
    host = _host(monkeypatch, tmp_path)
    legacy = downloadable.legacy_filename(station, url=station.stream_url)
    assert legacy != downloadable.suggested_filename(station, url=station.stream_url)
    assert not download_runner.already_have(host, station)
    (tmp_path / legacy).write_bytes(b"audio")
    assert download_runner.already_have(host, station)


def test_the_tagged_name_still_counts(tmp_path: Path, monkeypatch) -> None:
    station = _station()
    host = _host(monkeypatch, tmp_path)
    (tmp_path / downloadable.suggested_filename(station, url=station.stream_url)).write_bytes(b"a")
    assert download_runner.already_have(host, station)


def test_download_all_skips_an_episode_kept_only_under_its_old_name(
    tmp_path: Path, monkeypatch
) -> None:
    from quill.core.podcasts.download_batch import plan_download_all

    old = _station()
    new = SimpleNamespace(
        name="Episode Two",
        stream_url="https://media.example.com/show/ep2.mp3",
        source="podcast",
    )
    host = _host(monkeypatch, tmp_path)
    (tmp_path / downloadable.legacy_filename(old, url=old.stream_url)).write_bytes(b"audio")

    batch = plan_download_all(
        [old, new],
        already_have=lambda row: download_runner.already_have(host, row, work="Show"),
    )

    assert batch.started == (new,)
    assert batch.skipped == 1
    assert "1 skipped" in batch.sentence("Show")
