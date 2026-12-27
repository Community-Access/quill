"""The station catalogue's own refresh really runs, and a failure is one line.

Asked for 2026-12-26 beside the audiobook-list change ("leave radio data
shipped but refresh should work as well"). The neighbours in
``test_radio_catalog_tasks.py`` cover the locking; these follow one refresh
end to end through ``catalog_ui`` into a real store, with fake sources:

* Station > Update Station Catalog runs on the task manager, says it started,
  and ends with exactly one sentence -- counts, then the source that failed;
* a source that fails part-way keeps its previous stations, while the other
  source's changes land;
* the minute tick refreshes when the interval says one is due, and not before;
* startup refreshes a stale catalog and leaves a fresh one alone.
"""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.radio.catalog import sources as catalog_sources
from quill.core.radio.catalog.refresh import SourceSpec, refresh
from quill.core.radio.catalog.store import CatalogStore, StationRow
from quill.ui.radio import catalog_ui as ui


def _row(key: str, name: str) -> StationRow:
    return StationRow(
        key=key, name=name, stream_url=f"https://example.org/{key}", source_id="", country="Canada"
    )


class _Tasks:
    def __init__(self) -> None:
        self.jobs: list = []
        self.threads: list = []

    def submit(self, name, work, *, on_success, on_failure, **_kwargs):
        self.jobs.append((name, work, on_success, on_failure))

    def finish(self):
        name, work, success, failure = self.jobs.pop(0)

        def run():
            self.threads.append(threading.current_thread())
            return work()

        with ThreadPoolExecutor(max_workers=1) as pool:
            try:
                result = pool.submit(run).result(timeout=10)
            except Exception as exc:  # noqa: BLE001
                failure(name, exc)
            else:
                success(name, result)
        return name


@pytest.fixture
def host(tmp_path, monkeypatch):
    from quill.ui import startup_launch

    monkeypatch.setattr(startup_launch, "ensure_ssl_trust", lambda: None)
    store = CatalogStore(tmp_path / "catalog")
    yield SimpleNamespace(
        _radio_history=SimpleNamespace(
            catalog_enabled=True,
            catalog_refresh_hours=24,
            catalog_refresh_on_startup=True,
            browse_sources_enabled=None,
        ),
        _radio_catalog=store,
        _task_manager=_Tasks(),
        _announce=Mock(),
        frame=Mock(),
    )
    store.close()


def _specs(monkeypatch, pages_by_source):
    specs = [
        SourceSpec(source_id, source_id.replace("_", " ").title(), pages)
        for source_id, pages in pages_by_source.items()
    ]
    monkeypatch.setattr(catalog_sources, "station_specs", lambda: specs)
    monkeypatch.setattr(ui, "_enabled_spec_ids", lambda _host: set(pages_by_source))
    return specs


def test_a_source_that_fails_part_way_keeps_its_stations(tmp_path) -> None:
    store = CatalogStore(tmp_path / "c")
    try:
        good = SourceSpec("radio_browser", "Radio Browser", lambda: iter([[_row("a", "A")]]))
        refresh([good], store, now=1.0)

        def broken():
            yield [_row("a", "A renamed"), _row("b", "B")]
            raise TimeoutError("timed out")

        other = SourceSpec("other", "Other", lambda: iter([[_row("z", "Z")]]))
        summary = refresh(
            [SourceSpec("radio_browser", "Radio Browser", broken), other], store, now=2.0
        )
        names = {row.name for row in store.by_country("Canada")}
        assert names == {"A", "Z"}, "the failed source's half-walk must roll back"
        assert [o.status for o in summary.outcomes] == ["stale", "ok"]
        assert summary.spoken() == (
            "Station catalog updated: 1 new station. "
            "Radio Browser could not be reached; keeping what you have."
        )
    finally:
        store.close()


def test_update_now_runs_off_the_ui_thread_and_says_one_line(host, monkeypatch) -> None:
    def broken():
        raise TimeoutError("timed out")

    _specs(monkeypatch, {"radio_browser": lambda: iter([[_row("a", "A")]]), "other": broken})
    ui.update_catalog_command(host)
    assert host._announce.call_args_list[0].args == ("Updating the station catalog...",)
    assert host._task_manager.finish() == "radio-catalog-refresh"
    assert host._task_manager.threads[0] is not threading.main_thread()
    spoken = [c.args[0] for c in host._announce.call_args_list[1:]]
    assert spoken == [
        "Station catalog updated: 1 new station. Other could not be reached; keeping what you have."
    ]


def test_a_crash_mid_refresh_says_it_and_keeps_the_catalog(host, monkeypatch) -> None:
    _specs(monkeypatch, {"radio_browser": lambda: iter([[_row("a", "A")]])})
    ui.update_catalog_command(host)
    host._task_manager.finish()
    before = {r.name for r in host._radio_catalog.by_country("Canada")}

    def explode(*_a, **_k):
        raise RuntimeError("disk full")

    monkeypatch.setattr("quill.core.radio.catalog.refresh.refresh", explode)
    host._announce.reset_mock()
    ui.update_catalog_command(host)
    host._task_manager.finish()
    assert [c.args[0] for c in host._announce.call_args_list] == [
        "Updating the station catalog...",
        "The catalog update could not finish. Keeping what you have.",
    ]
    assert {r.name for r in host._radio_catalog.by_country("Canada")} == before == {"A"}


def test_the_tick_refreshes_only_when_the_interval_is_due(host, monkeypatch) -> None:
    _specs(monkeypatch, {"radio_browser": lambda: iter([[_row("a", "A")]])})
    ui.maybe_refresh_on_tick(host)
    assert host._task_manager.finish() == "radio-catalog-refresh"
    assert {r.name for r in host._radio_catalog.by_country("Canada")} == {"A"}
    ui.maybe_refresh_on_tick(host)  # just refreshed: queued, but nothing is due
    host._task_manager.finish()
    assert host._announce.call_count == 1  # the quiet tick spoke once, for the new station
    host._radio_history.catalog_refresh_hours = 0  # "Manually only"
    ui.maybe_refresh_on_tick(host)
    assert host._task_manager.jobs == []


def test_startup_refreshes_a_stale_catalog_and_skips_a_fresh_one(host, monkeypatch) -> None:
    _specs(monkeypatch, {"radio_browser": lambda: iter([[_row("a", "A")]])})
    ui.refresh_on_startup(host)
    assert host._task_manager.finish() == "radio-catalog-startup"
    assert {r.name for r in host._radio_catalog.by_country("Canada")} == {"A"}
    calls: list = []
    monkeypatch.setattr("quill.core.radio.catalog.refresh.refresh", lambda *a, **k: calls.append(1))
    ui.refresh_on_startup(host)  # fresh now: the floor skips it
    host._task_manager.finish()
    assert calls == []
    host._radio_history.catalog_refresh_on_startup = False
    ui.refresh_on_startup(host)
    assert host._task_manager.jobs == []
