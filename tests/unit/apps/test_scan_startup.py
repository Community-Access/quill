"""Actual Scan launch calls optional services on the first GUI event turn."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.apps import scan_help_commands, scan_startup
from quill.apps.scan_background import ScanBackground


@pytest.mark.parametrize("hidden", [False, True])
def test_actual_launch_defers_each_optional_service_and_keeps_start_confirmation_first(
    monkeypatch, tmp_path, hidden
):
    events = []
    queued = []
    delivery = object()
    host = SimpleNamespace(
        closed=False,
        tray=SimpleNamespace(launch=lambda *, hidden: events.append(("launch", hidden))),
        _announce=lambda message: events.append(("announce", message)),
        say=lambda message: events.append(("say", message)),
        start_background_queue=lambda: events.append("recognition"),
        refresh=lambda: events.append("refresh"),
        deliver_watch_item=delivery,
        initialize_scan_watch=lambda path, *, delivery_callback: events.append((
            "watch",
            path,
            delivery_callback,
        )),
    )
    monkeypatch.setattr(
        scan_help_commands.wx, "CallAfter", lambda task, *a: queued.append((task, a))
    )
    monkeypatch.setattr(scan_help_commands, "installed", lambda: "1.3.0+1")
    monkeypatch.setattr(
        scan_help_commands,
        "confirm_update_start",
        lambda version, announce: events.append(("confirmed", version)),
    )
    monkeypatch.setattr(scan_startup.scan_paths, "recovery_root", lambda: tmp_path / "recovery")
    scan_help_commands.ScanHelpCommands.launch(host, hidden=hidden)
    assert events == [("launch", hidden)]
    assert len(queued) == 2
    for task, args in queued:
        task(*args)
    assert events == [
        ("launch", hidden),
        ("confirmed", "1.3.0+1"),
        "recognition",
        "refresh",
        ("watch", tmp_path / "watch", delivery),
    ]


def test_one_failed_optional_service_does_not_block_later_services(monkeypatch, tmp_path):
    ran = []
    queued = []

    def fail():
        raise RuntimeError("recognition unavailable")

    host = SimpleNamespace(
        closed=False,
        start_background_queue=fail,
        refresh=lambda: ran.append("refresh"),
        deliver_watch_item=object(),
        initialize_scan_watch=lambda *a, **kw: ran.append("watch"),
        say=ran.append,
    )
    monkeypatch.setattr(scan_startup.scan_paths, "recovery_root", lambda: tmp_path / "recovery")
    wx = SimpleNamespace(CallAfter=queued.append)
    scan_startup.defer_scan_startup(host, wx)
    scan_startup.defer_scan_startup(host, wx)
    assert ran == [] and len(queued) == 1
    queued[0]()
    assert ran == [
        "Could not start background recognition queue. See the Scan log.",
        "refresh",
        "watch",
    ]


@pytest.mark.parametrize("close_before_dispatch", [True, False])
def test_closed_scan_does_not_start_services(monkeypatch, tmp_path, close_before_dispatch):
    ran = []
    queued = []
    host = SimpleNamespace(closed=False)

    def first():
        ran.append("recognition")
        host.closed = True

    host.start_background_queue = first
    host.refresh = lambda: ran.append("refresh")
    host.deliver_watch_item = object()
    host.initialize_scan_watch = lambda *a, **kw: ran.append("watch")
    host.say = ran.append
    monkeypatch.setattr(scan_startup.scan_paths, "recovery_root", lambda: tmp_path / "recovery")
    scan_startup.defer_scan_startup(host, SimpleNamespace(CallAfter=queued.append))
    host.closed = close_before_dispatch
    queued[0]()
    assert ran == ([] if close_before_dispatch else ["recognition"])


def test_background_queue_failure_keeps_manual_fallback_and_starts_idle_timer(
    monkeypatch, tmp_path
):
    from quill.apps import scan_background

    ran = []
    host = SimpleNamespace(
        closed=False,
        recognition_jobs=None,
        idle_timer=SimpleNamespace(Start=lambda delay: ran.append(delay)),
        say=ran.append,
    )

    def fail(_path):
        raise OSError("disk unavailable")

    monkeypatch.setattr(scan_background.scan_paths, "recovery_root", lambda: tmp_path / "recovery")
    monkeypatch.setattr(scan_background, "RecognitionJobQueue", fail)
    ScanBackground.start_background_queue(host)
    assert host.recognition_jobs is None
    assert ran == [
        "Background recognition recovery is unavailable. Reading can still be "
        "started manually from the Batch menu.",
        scan_background.IDLE_EVERY,
    ]


def test_background_timer_exists_before_queue_open_and_can_be_stopped(monkeypatch, tmp_path):
    from quill.apps import scan_background

    ran = []
    timer = SimpleNamespace(Start=lambda delay: ran.append(delay), Stop=lambda: ran.append("stop"))
    host = SimpleNamespace(
        closed=False,
        Bind=lambda *a: None,
        page_list=SimpleNamespace(Bind=lambda *a: None),
        paused_on_page=lambda _event: None,
    )
    monkeypatch.setattr(scan_background.wx, "Timer", lambda _host: timer)
    monkeypatch.setattr(scan_background.scan_paths, "recovery_root", lambda: tmp_path / "recovery")
    queue = object()
    monkeypatch.setattr(
        scan_background, "RecognitionJobQueue", lambda _path: ran.append("queue") or queue
    )
    ScanBackground.start_background(host)
    assert ran == [] and host.recognition_jobs is None and host.idle_timer is timer
    host.idle_timer.Stop()
    assert ran == ["stop"]
    ScanBackground.start_background_queue(host)
    assert host.recognition_jobs is queue and ran == ["stop", "queue", scan_background.IDLE_EVERY]
