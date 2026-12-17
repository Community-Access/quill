"""Driver-free TWAIN contracts. No installed scanner or vendor software is opened."""

import ctypes as c
import io
import json
import subprocess
import sys
import threading
from types import SimpleNamespace

import pytest
from PIL import Image

from quill.io.scanning import start_flatbed, twain
from quill.io.scanning import twain_helper as helper

KEY = "a" * 64


def test_twain_legacy_windows_layout():
    assert c.sizeof(helper.Identity) == 156
    assert c.sizeof(helper.Event) == 2 + c.sizeof(c.c_void_p)
    assert c.sizeof(helper.Value) == c.sizeof(helper.Transfers) == 6
    assert c.sizeof(helper.Capability) == 4 + c.sizeof(c.c_void_p)


def test_duplicate_names_preserved_identical_identities_refused():
    a = helper.Identity(product=b"Scanner", manufacturer=b"Company A")
    b = helper.Identity(product=b"Scanner", manufacturer=b"Company B")
    manager = object.__new__(helper.Manager)
    manager.sources = lambda: [a, b]
    assert json.loads(manager.operation(None, "list"))["sources"] == [
        ["Scanner", a.key()],
        ["Scanner", b.key()],
    ]
    manager.sources = lambda: [a, a, b]
    assert json.loads(manager.operation(None, "list")) == {
        "sources": [["Scanner", b.key()]],
        "ambiguous": True,
    }
    for key in [a.key(), KEY]:
        with pytest.raises(helper.DriverError):
            manager.operation(None, key)


def test_exact_source_and_native_dib_import(monkeypatch):
    raw = io.BytesIO()
    Image.new("L", (7, 12), color=107).save(raw, "DIB")
    a = helper.Identity(product=b"Scanner", manufacturer=b"Company A")
    b = helper.Identity(product=b"Scanner", manufacturer=b"Company B")
    manager = object.__new__(helper.Manager)
    manager.sources = lambda: [b, a]
    calls = []

    def call(source, kind, message, data, group=helper.CONTROL):
        calls.append(message)
        if message in (helper.OPEN_DS, helper.CLOSE_DS):
            assert data is a
        if message == helper.GET:
            assert source is a
            return helper.DONE
        return helper.SUCCESS

    manager.call = call
    manager.wait_ready = lambda source: None
    manager.read_memory = lambda *_: raw.getvalue()
    manager.feeder = lambda source: False
    manager.setting = lambda *_: None
    monkeypatch.setattr(twain, "_run", lambda key, *_: manager.operation(None, key))
    received = []
    ready = threading.Event()

    def finish(page, error):
        received.append((page, error))
        ready.set()

    start_flatbed("twain:" + a.key(), twain.SOURCE, finish)
    assert ready.wait(3)
    [(page, error)] = received
    assert not error and (page.width, page.height) == (7, 12)
    assert Image.open(io.BytesIO(page.to_png())).getpixel((0, 0)) == 107
    assert calls == [
        helper.OPEN_DS,
        helper.ENABLE,
        helper.GET,
        helper.END_TRANSFER,
        helper.DISABLE,
        helper.CLOSE_DS,
    ]


def test_changed_source_after_open_never_enabled():
    manager = object.__new__(helper.Manager)
    source = helper.Identity(product=b"Flatbed")
    manager.sources = lambda: [source]
    calls = []

    def call(_, kind, message, data):
        calls.append(message)
        data.product = b"Other"
        return helper.SUCCESS

    manager.call = call
    with pytest.raises(helper.DriverError):
        manager.operation(None, source.key())
    assert calls == [helper.OPEN_DS, helper.CLOSE_DS]


def test_still_in_feeder_mode_is_refused():
    manager = object.__new__(helper.Manager)
    manager.feeder = lambda source: True
    manager.setting = lambda *_: None
    with pytest.raises(helper.DriverError):
        manager.configure(None)


@pytest.mark.parametrize("why", ["timeout", "cancel", "missing"])
def test_helper_exit_deadline_and_cancel(monkeypatch, why):
    events = []
    stop = threading.Event()
    if why == "cancel":
        stop.wait = lambda seconds: True

    def start(args, **kwargs):
        assert args[0] == sys.executable and args[-2:] == [twain.SWITCH, "list"]
        result = 2 if why == "missing" else None
        return SimpleNamespace(
            poll=lambda: result,
            returncode=result,
            kill=lambda: events.append("kill"),
            wait=lambda timeout: events.append(timeout),
        )

    with monkeypatch.context() as m:
        m.setattr(twain, "sys", SimpleNamespace(platform="win32", executable=sys.executable))
        m.setattr(subprocess, "CREATE_NO_WINDOW", 0, raising=False)
        m.setattr(subprocess, "Popen", start)
        if why == "missing":
            assert twain.discover(stop) == ([], twain.MISSING)
            assert not events
        else:
            with pytest.raises(
                twain.TwainError, match="timed out" if why == "timeout" else "stopped"
            ):
                twain._run("list", stop, 0)
            assert events == ["kill", 2]


def test_non_windows_never_loads_dsm(monkeypatch):
    monkeypatch.setattr(twain, "sys", SimpleNamespace(platform="linux"))
    assert twain.discover(threading.Event()) == ([], twain.MISSING)


@pytest.mark.skipif(sys.platform != "win32", reason="Win32 redirected handle")
def test_windows_real_child_transport_without_driver(monkeypatch, tmp_path):
    # Execute the child entry point with a fixture manager in a new interpreter.
    # Both the process boundary and the returned native handle are real.
    child = tmp_path / "fixture.py"
    child.write_text(
        "import sys,ctypes\n"
        "from quill.io.scanning import twain_helper as h\n"
        "real = ctypes.WinDLL\n"
        "ctypes.WinDLL = lambda name,**kw: object() if name=='TWAINDSM.dll' else real(name,**kw)\n"
        "h.Manager = lambda lib: type('Fake', (), {'run':lambda self,key:b'page'})()\n"
        "raise SystemExit(h.main())\n",
        encoding="utf-8",
    )
    from pathlib import Path

    monkeypatch.setenv("PYTHONPATH", str(Path(__file__).resolve().parents[3]))
    launch = subprocess.Popen

    def fixture_child(args, **kwargs):
        return launch([args[0], str(child), *args[-2:]], **kwargs)

    monkeypatch.setattr(subprocess, "Popen", fixture_child)
    assert twain._run(KEY, threading.Event(), 15) == b"page"


def test_real_stalled_child_is_reaped_and_temp_closed(monkeypatch):
    launch = subprocess.Popen
    children = []
    outputs = []

    def hung(args, **kwargs):
        outputs.append(kwargs["stdout"])
        children.append(launch([args[0], "-c", "import time; time.sleep(30)"], **kwargs))
        return children[-1]

    monkeypatch.setattr(twain, "sys", SimpleNamespace(platform="win32", executable=sys.executable))
    monkeypatch.setattr(subprocess, "Popen", hung)
    if sys.platform != "win32":
        monkeypatch.setattr(subprocess, "CREATE_NO_WINDOW", 0, raising=False)
    with pytest.raises(twain.TwainError, match="timed out"):
        twain._run("list", threading.Event(), 0.2)
    assert children[0].poll() is not None
    assert outputs[0].closed
