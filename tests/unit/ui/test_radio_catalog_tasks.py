"""Drive Station Catalog Status, startup and the minute tick without provider calls."""

from __future__ import annotations

import hashlib
import json
import lzma
import threading
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.radio.catalog import SeedMissingError, seed
from quill.core.radio.catalog.refresh import SourceSpec, refresh
from quill.core.radio.catalog.store import CatalogStore, StationRow, current_generation
from quill.ui.radio import catalog_status_dialog as dialog
from quill.ui.radio import catalog_ui as ui


class _Tasks:
    """Hold submitted jobs and deliver results on the caller, as wx would."""

    def __init__(self):
        self.jobs = []

    def submit(self, name, work, *, on_success, on_failure, **_kwargs):
        self.jobs.append((name, work, on_success, on_failure))

    def finish(self):
        name, work, success, failure = self.jobs.pop(0)
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(work)
            try:
                result = future.result(timeout=5)
            except Exception as exc:
                if not failure:
                    raise
                failure(name, exc)
            else:
                if success:
                    success(name, result)


@pytest.fixture
def host():
    return SimpleNamespace(
        _radio_history=SimpleNamespace(
            catalog_enabled=True, catalog_refresh_hours=24, catalog_refresh_on_startup=True
        ),
        _radio_catalog=SimpleNamespace(
            age_seconds=lambda: None, source_health=lambda: [], reopen_if_stale=lambda: None
        ),
        _task_manager=_Tasks(),
        _announce=Mock(),
        frame=Mock(),
    )


def _open(host, monkeypatch, modal):
    buttons = {}

    def button(_parent, *args, label):
        control = Mock()
        buttons[label.lstrip("&").split()[0]] = control
        return control

    def click(name):
        buttons[name].Bind.call_args.args[1](None)

    rows, window = Mock(), Mock()
    rows.GetCount.return_value = 1
    rows.GetSelection.return_value = 0
    host._wx = SimpleNamespace(
        Dialog=Mock(return_value=window),
        BoxSizer=Mock(),
        StaticText=Mock(),
        ListBox=Mock(return_value=rows),
        Button=button,
        DEFAULT_DIALOG_STYLE=1,
        RESIZE_BORDER=2,
        VERTICAL=1,
        HORIZONTAL=2,
        ALL=1,
        LB_SINGLE=1,
        LEFT=1,
        RIGHT=2,
        EXPAND=4,
        ID_CLOSE=3,
        EVT_BUTTON=object(),
        CallAfter=lambda fn: fn(),
    )
    monkeypatch.setattr(dialog, "dip_size", lambda *_: (700, 460))
    monkeypatch.setattr(dialog, "apply_modal_ids", lambda *_a, **_kw: None)
    monkeypatch.setattr(dialog, "apply_listbox_activation", lambda *_: None)
    host._show_modal_dialog = lambda *_: modal(click, rows)
    dialog.show_catalog_status(host)
    window.Destroy.assert_called_once()
    return rows


def test_startup_excludes_tick_update_and_rebuild_then_releases(host, monkeypatch):
    refresh_now = Mock()
    rebuild = Mock()
    monkeypatch.setattr(ui, "_refresh_now", refresh_now)
    monkeypatch.setattr(seed, "rebuild_from_seed", rebuild)
    jobs = host._task_manager

    def exercise(click, rows):
        jobs.finish()
        ui.refresh_on_startup(host)
        ui.maybe_refresh_on_tick(host)
        click("Update")
        click("Rebuild")
        assert len(jobs.jobs) == 1
        rebuild.assert_not_called()
        jobs.finish()
        refresh_now.assert_called_once()
        assert not host._catalog_refresh_running
        ui.maybe_refresh_on_tick(host)
        assert len(jobs.jobs) == 1
        jobs.finish()
        assert refresh_now.call_count == 2

    _open(host, monkeypatch, exercise)


@pytest.mark.parametrize("age", [60, None])
def test_startup_guard_clears_on_fresh_catalog_and_worker_failure(host, monkeypatch, age):
    host._radio_catalog.age_seconds = lambda: age
    refresh_now = Mock(side_effect=OSError("offline"))
    monkeypatch.setattr(ui, "_refresh_now", refresh_now)
    ui.refresh_on_startup(host)
    ui.maybe_refresh_on_tick(host)
    assert len(host._task_manager.jobs) == 1
    host._task_manager.finish()
    assert not host._catalog_refresh_running
    assert refresh_now.call_count == int(age is None)
    host._announce.assert_not_called()


def test_initial_load_and_rebuild_do_not_touch_storage_on_ui_thread(host, monkeypatch):
    seen = []

    def store(_host):
        seen.append(threading.current_thread())
        return host._radio_catalog

    monkeypatch.setattr(ui, "catalog_for", store)
    monkeypatch.setattr(
        seed, "rebuild_from_seed", lambda _: seen.append(threading.current_thread())
    )

    def exercise(click, rows):
        assert not seen
        host._task_manager.finish()
        assert seen and rows.Set.called
        rows.Set.reset_mock()
        click("Rebuild")
        assert host._catalog_refresh_running
        ui.maybe_refresh_on_tick(host)
        assert len(host._task_manager.jobs) == 1
        host._task_manager.finish()
        while host._task_manager.jobs:
            host._task_manager.finish()
        assert not host._catalog_refresh_running and rows.Set.called

    _open(host, monkeypatch, exercise)
    assert len(seen) >= 4 and threading.current_thread() not in seen


@pytest.mark.parametrize(
    "failure,words",
    [
        (SeedMissingError("missing"), "snapshot"),
        (PermissionError("private path"), "access"),
        (RuntimeError("private path"), "could not"),
    ],
)
def test_rebuild_handles_failure_by_cause_and_unlocks(host, monkeypatch, failure, words):
    monkeypatch.setattr(seed, "rebuild_from_seed", Mock(side_effect=failure))

    def exercise(click, rows):
        host._task_manager.finish()
        click("Rebuild")
        host._task_manager.finish()
        message = host._announce.call_args.args[0].lower()
        assert words in message and "private path" not in message
        assert not host._catalog_refresh_running

    _open(host, monkeypatch, exercise)


def test_closing_during_rebuild_drops_late_widget_updates_and_releases(host, monkeypatch):
    monkeypatch.setattr(seed, "rebuild_from_seed", Mock())

    def exercise(click, rows):
        host._task_manager.finish()
        click("Rebuild")
        rows.Set.reset_mock()

    rows = _open(host, monkeypatch, exercise)
    host._task_manager.finish()
    assert not host._catalog_refresh_running
    assert not host._task_manager.jobs
    rows.Set.assert_not_called()


def test_paused_callback_does_not_unlock_a_new_generation(host, monkeypatch):
    refresh_now = Mock()
    monkeypatch.setattr(ui, "_refresh_now", refresh_now)
    ui.refresh_on_startup(host)
    ui.pause(host)
    ui.maybe_refresh_on_tick(host)
    host._task_manager.finish()
    assert host._catalog_refresh_running
    refresh_now.assert_not_called()
    host._task_manager.finish()
    assert not host._catalog_refresh_running


def _fill(root, name):
    store = CatalogStore(root)
    station = StationRow(
        key=name,
        name=name,
        stream_url="https://example.org/audio",
        source_id="radio_browser",
        source_record_id=name,
    )
    refresh([SourceSpec("radio_browser", "Stations", lambda: iter([[station]]))], store, now=1000)
    return store


def _pack(directory, data):
    packed = lzma.compress(data)
    (directory / seed.SEED_NAME).write_bytes(packed)
    (directory / seed.MANIFEST_NAME).write_text(
        json.dumps({"built_at": "2026-01-01", "sha256": hashlib.sha256(packed).hexdigest()}),
        encoding="utf-8",
    )


def test_missing_or_unreadable_snapshot_preserves_current_catalog(tmp_path, monkeypatch):
    store = _fill(tmp_path, "existing")
    monkeypatch.setattr(seed, "seed_dir", lambda: tmp_path)
    with pytest.raises(SeedMissingError):
        seed.rebuild_from_seed(store)
    assert [r.key for r in store.top_voted()] == ["existing"]
    _pack(tmp_path, b"not a catalog")
    with pytest.raises(SeedMissingError):
        seed.rebuild_from_seed(store)
    assert [r.key for r in store.top_voted()] == ["existing"]
    store.close()


def test_successful_rebuild_replaces_even_same_seed_and_all_readers_notice(tmp_path, monkeypatch):
    store = _fill(tmp_path, "existing")
    assert store.top_voted()[0].key == "existing"
    monkeypatch.setattr(seed, "seed_dir", lambda: tmp_path)
    with ThreadPoolExecutor(max_workers=1) as pool:
        for name in ("first", "second"):
            source = _fill(tmp_path / name, name)
            source.close()
            _pack(tmp_path, (source.root / "catalog.1.db").read_bytes())
            pool.submit(seed.rebuild_from_seed, store).result(timeout=5)
            assert store.top_voted()[0].key == name
    assert current_generation(store.root) == 3
    store.close()


def test_reading_status_does_not_remove_in_progress_generation(tmp_path):
    store = _fill(tmp_path, "existing")
    writer = store.begin_generation()
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            assert pool.submit(store.source_health).result(timeout=5)
        assert (store.root / "catalog.2.db").is_file()
    finally:
        writer.abandon()
        store.close()


def test_cancelling_queued_startup_allows_the_next_tick(host, monkeypatch):
    from concurrent.futures import Future

    from quill.stability import wx_dispatch

    monkeypatch.setattr(wx_dispatch, "call_ui_safely", lambda fn: fn())
    future = Future()
    host._task_manager.submit = Mock(return_value=SimpleNamespace(future=future))
    ui.refresh_on_startup(host)
    assert host._catalog_refresh_running
    assert future.cancel()
    assert not host._catalog_refresh_running
    host._task_manager = _Tasks()
    ui.maybe_refresh_on_tick(host)
    assert len(host._task_manager.jobs) == 1


def test_no_changes_when_disabled_or_in_safe_mode(host):
    host._safe_mode = True
    ui.refresh_on_startup(host)
    ui.rebuild_catalog_command(host, Mock())
    host._safe_mode = False
    host._radio_history.catalog_enabled = False
    ui.maybe_refresh_on_tick(host)
    ui.rebuild_catalog_command(host, Mock())
    assert not host._task_manager.jobs


def test_concurrent_first_status_and_startup_share_one_seed(host, monkeypatch, tmp_path):
    from quill.core import paths

    monkeypatch.setattr(paths, "machine_local_dir", lambda: tmp_path)
    host._radio_catalog = None
    entered, resume = threading.Event(), threading.Event()

    def delay(_store):
        entered.set()
        assert resume.wait(5)

    init = Mock(side_effect=delay)
    monkeypatch.setattr(ui, "_ensure_seeded", init)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(ui.catalog_for, host)
        assert entered.wait(5)
        try:
            second = pool.submit(ui.catalog_for, host)
            assert ui.catalog_for(host) is None  # a foreground browse does not wait
        finally:
            resume.set()
        assert first.result(timeout=5) is second.result(timeout=5)
    init.assert_called_once()


def test_failure_to_publish_keeps_previous_pointer_and_favorites(tmp_path, monkeypatch):
    from quill.core.radio.catalog import store as catalog_store

    favorites = tmp_path / "radio_favorites.json"
    favorites.write_bytes(b"synthetic user stations")
    store = _fill(tmp_path, "old")
    source = _fill(tmp_path / "source", "new")
    source.close()
    _pack(tmp_path, (source.root / "catalog.1.db").read_bytes())
    monkeypatch.setattr(seed, "seed_dir", lambda: tmp_path)
    monkeypatch.setattr(catalog_store, "_set_pointer", Mock(side_effect=PermissionError("busy")))
    with pytest.raises(PermissionError):
        seed.rebuild_from_seed(store)
    assert store.top_voted()[0].key == "old"
    assert favorites.read_bytes() == b"synthetic user stations"
    store.close()


def test_real_scheduler_busy_startup_refuses_all_other_writers(host, monkeypatch):
    from queue import Queue

    from quill.stability import task_manager

    delivered = Queue()
    monkeypatch.setattr(task_manager, "call_ui_safely", delivered.put)
    manager = host._task_manager = task_manager.TaskManager(max_workers=2)
    entered, release = threading.Event(), threading.Event()

    def delayed(*_args, **_kw):
        entered.set()
        assert release.wait(5)

    monkeypatch.setattr(ui, "_refresh_now", delayed)
    monkeypatch.setattr(seed, "rebuild_from_seed", Mock())
    try:
        ui.refresh_on_startup(host)
        assert entered.wait(5)
        ui.maybe_refresh_on_tick(host)
        ui.update_catalog_command(host)
        ui.rebuild_catalog_command(host, Mock())
        assert len(manager.snapshot()) == 1
        seed.rebuild_from_seed.assert_not_called()
        assert "already running" in host._announce.call_args.args[0]
        release.set()
        delivered.get(timeout=5)()
        assert not host._catalog_refresh_running
    finally:
        release.set()
        manager.shutdown()
