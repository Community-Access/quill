"""Synthetic process snapshots and process loopback. No executable is run."""

import sys
import threading
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.capture_app_list import is_waiting_app, pin_app, waiting_app
from quill.core.demo_recording import SoundSource
from quill.platform.windows import capture_waiting
from quill.platform.windows.demo_audio import make_source


class Process:
    def __init__(self, path, pid=43122, created=20.0):
        self.path, self.pid, self.created = path, pid, created
        self.info = {"name": path.name}
        self.running = True
        self.ancestors = []
        self.descendants = []

    def name(self):
        return self.path.name

    def parents(self):
        return self.ancestors

    def children(self, *, recursive):
        assert recursive
        return self.descendants

    def create_time(self):
        return self.created

    def exe(self):
        return str(self.path)

    def is_running(self):
        return self.running


@pytest.fixture
def current(tmp_path, monkeypatch):
    path = tmp_path / "Player.exe"
    path.write_bytes(b"synthetic placeholder")
    process = Process(path)
    current = {process.pid: process}
    psutil = SimpleNamespace(
        Process=current.__getitem__,
        process_iter=lambda _fields: list(current.values()),
        Error=KeyError,
    )
    monkeypatch.setitem(sys.modules, "psutil", psutil)
    return current, process, waiting_app(str(path))


def test_start_absent_join_quit_rejoin_and_stop(current, monkeypatch):
    processes, process, source = current
    processes.clear()
    takes = []
    sink, events = Mock(), Mock()
    app = make_source(source, events, studio_pid=12345)
    app.stream = sink
    app.set_muted(True)

    class Loopback:
        def __init__(self, pid, receive, **options):
            self.receive = receive
            self.error = ""
            self.stop = Mock()
            takes.append((pid, options["exclude"], options["device_id"]))

        def run(self):
            assert not self._target_gone()
            self.receive(b"test", 1.0)
            if len(takes) == 1:
                app.set_muted(False)
                process.running = False
                self.receive(b"stale", 2.0)
                assert self._target_gone()
                processes.clear()
            else:
                app.close()
                self.receive(b"late", 3.0)

    class Clock:
        def __init__(self):
            self.stopped = False
            self.tick = 0

        def is_set(self):
            return self.stopped

        def set(self):
            self.stopped = True

        def wait(self, delay):
            assert delay > 0
            self.tick += 1
            assert self.tick < 5
            if self.tick == 1:
                processes[process.pid] = process
            if self.tick == 3:
                processes[43123] = Process(process.path, pid=43123, created=30.0)
            return self.stopped

    app._stop = Clock()
    monkeypatch.setitem(
        sys.modules,
        "quill.platform.windows.process_loopback",
        SimpleNamespace(PcmLoopback=Loopback),
    )
    monkeypatch.setattr(threading.Thread, "start", lambda worker: worker.run())
    assert app.open() == ""
    assert takes == [(43122, False, ""), (43123, False, "")]
    assert [args.args[0] for args in sink.write.call_args_list] == [bytes(4), b"test"]
    assert app._capture is None and app.source == source
    events.assert_not_called()


def test_file_replacement_blocks_open_and_saved_consent(current):
    _, process, source = current
    process.path.write_bytes(b"changed")
    with pytest.raises(ValueError):
        waiting_app(source.process_path, file_id=source.process_file_id)
    assert make_source(source, Mock(), studio_pid=111).open()
    assert capture_waiting._find_root(source, 111) is None
    assert waiting_app(source.process_path).source_id != source.source_id


def test_matching_name_or_pid_does_not_prove_identity(current, tmp_path):
    _, process, source = current
    live = SoundSource(
        "application",
        "Player",
        "app-live",
        True,
        process_name="player.exe",
        process_id=process.pid,
        process_created=process.created,
        follow_restarts=False,
        level_db=-5.0,
        track=3,
        pan=20,
    )
    assert pin_app(live) == replace(source, level_db=-5.0, track=3, pan=20)
    process.created += 1
    with pytest.raises(ValueError):
        pin_app(live)
    other = tmp_path / "other"
    other.mkdir()
    process.path = other / process.path.name
    process.path.write_bytes(b"synthetic placeholder")
    assert capture_waiting._find_root(source, 111) is None


@pytest.mark.parametrize(
    "name", ["jfw", "NVDA", "Narrator", "fsSynth32", "fsSynth64", "QuillCapture"]
)
def test_forbidden_files_and_trees_wait_in_silence(current, tmp_path, name):
    _, process, source = current
    path = tmp_path / f"{name}.exe"
    path.write_bytes(b"synthetic")
    with pytest.raises(ValueError):
        waiting_app(str(path))
    process.ancestors = [Process(path, 34567)]
    assert capture_waiting._find_root(source, 111) is None
    process.descendants, process.ancestors = process.ancestors, []
    assert capture_waiting._find_root(source, 111) is None


def test_ambiguous_roots_are_skipped_but_one_process_tree_can_join(current):
    processes, process, source = current
    second = Process(process.path, 43123)
    processes[second.pid] = second
    assert capture_waiting._find_root(source, 111) is None
    process.descendants = [second]
    assert capture_waiting._find_root(source, 111) == (process, process.created)


@pytest.mark.parametrize(
    "change",
    [
        {"process_file_id": ""},
        {"process_path": ""},
        {"source_id": "../elsewhere"},
        {"follow_restarts": False},
        {"kind": "system"},
        {"process_id": 9},
    ],
)
def test_partial_or_conflicting_identity_cannot_open_any_capture(current, change):
    _, _, source = current
    bad = replace(source, **change)
    assert not is_waiting_app(bad)
    assert make_source(bad, Mock(), studio_pid=111).open()


def test_stop_interrupts_idle_worker(current, monkeypatch):
    _, _, source = current
    polling = threading.Event()

    def absent(source, avoid):
        polling.set()
        return None

    monkeypatch.setattr(capture_waiting, "_find_root", absent)
    app = make_source(source, Mock(), studio_pid=111)
    assert app.open() == ""
    try:
        assert polling.wait(2)
    finally:
        app.close()
        app._thread.join(2)
    assert not app._thread.is_alive()


def test_identity_change_during_activation_discards_first_and_pending_packets(current, monkeypatch):
    _, process, source = current
    app = make_source(source, Mock(), studio_pid=111)
    app.stream = Mock()

    class Loopback:
        def __init__(self, pid, receive, **options):
            self.receive = receive
            self.error = ""
            self.stop = Mock()

        def run(self):
            assert not self._target_gone()
            process.running = False
            self.receive(b"lost", 1.0)
            self.stop.assert_called_once()
            process.running = True
            self.receive(b"late", 2.0)

    monkeypatch.setitem(
        sys.modules,
        "quill.platform.windows.process_loopback",
        SimpleNamespace(PcmLoopback=Loopback),
    )
    assert not app._listen(process, process.created)
    app.stream.write.assert_not_called()
