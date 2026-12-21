"""Quillin host services and consent run on the UI thread; runs are bounded.

#2654 / #2648: event and timer handlers run on daemon threads, but the services
they reach drive wx widgets, modal dialogs and the clipboard. #2658: a hung
worker must not pile up threads and processes.
"""

from __future__ import annotations

import queue
import threading
from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any

import pytest

import quill.ui.main_frame_quillins as quillins_module
import quill.ui.quillin_event_runner as runner
from quill.core.quillins.model import QuillinError
from quill.ui.main_frame_quillins_host import _EditorHostServices
from quill.ui.quillin_ui_bridge import call_on_ui_thread


class _UiLoop:
    """A fake wx: ``CallAfter`` queues work for one dedicated 'UI' thread."""

    def __init__(self, *, pump: bool = True) -> None:
        self._jobs: queue.Queue[Any] = queue.Queue()
        self._pump = pump
        self.thread = threading.Thread(target=self._loop, daemon=True)
        if pump:
            self.thread.start()

    def _loop(self) -> None:
        while True:
            job = self._jobs.get()
            if job is None:
                return
            func, args = job
            func(*args)

    def CallAfter(self, func: Any, *args: Any) -> None:  # noqa: N802 - wx spelling
        self._jobs.put((func, args))

    def IsMainThread(self) -> bool:  # noqa: N802 - wx spelling
        return threading.current_thread() is self.thread

    def stop(self) -> None:
        self._jobs.put(None)


@pytest.fixture
def ui() -> Iterator[_UiLoop]:
    loop = _UiLoop()
    yield loop
    loop.stop()


def _on_worker(func: Any) -> Any:
    """Run *func* on a fresh non-UI thread and return (or re-raise) its result."""
    box: dict[str, Any] = {}

    def _go() -> None:
        try:
            box["value"] = func()
        except BaseException as error:
            box["error"] = error

    thread = threading.Thread(target=_go)
    thread.start()
    thread.join(10)
    assert not thread.is_alive(), "worker thread hung"
    if "error" in box:
        raise box["error"]
    return box.get("value")


class _Editor:
    def __init__(self, record: list[tuple[str, threading.Thread]]) -> None:
        self._record = record

    def GetValue(self) -> str:  # noqa: N802 - wx spelling
        self._record.append(("GetValue", threading.current_thread()))
        return "hello"

    def WriteText(self, text: str) -> None:  # noqa: N802 - wx spelling
        self._record.append(("WriteText", threading.current_thread()))


def test_bridge_runs_the_callable_on_the_ui_thread(ui: _UiLoop) -> None:
    seen = _on_worker(lambda: call_on_ui_thread(ui, threading.current_thread))
    assert seen is ui.thread


def test_bridge_calls_through_when_already_on_the_ui_thread(ui: _UiLoop) -> None:
    """Queueing and waiting on the thread that is waiting would deadlock."""
    done = threading.Event()
    result: list[Any] = []

    def _on_ui() -> None:
        result.append(call_on_ui_thread(ui, lambda: "inline", timeout=1.0))
        done.set()

    ui.CallAfter(_on_ui)
    assert done.wait(5)
    assert result == ["inline"]


def test_bridge_reraises_the_callable_error_on_the_caller(ui: _UiLoop) -> None:
    def _boom() -> None:
        raise ValueError("nope")

    with pytest.raises(ValueError, match="nope"):
        _on_worker(lambda: call_on_ui_thread(ui, _boom))


def test_bridge_times_out_instead_of_hanging_and_abandons_the_call() -> None:
    stalled = _UiLoop(pump=False)  # the UI thread never gets to it
    ran: list[int] = []

    with pytest.raises(QuillinError):
        _on_worker(lambda: call_on_ui_thread(stalled, lambda: ran.append(1), timeout=0.1))
    assert (
        _on_worker(
            lambda: call_on_ui_thread(stalled, lambda: ran.append(2), timeout=0.1, default="dflt")
        )
        == "dflt"
    )
    # A late UI thread must not run work whose caller already gave up.
    while not stalled._jobs.empty():
        func, args = stalled._jobs.get()
        func(*args)
    assert ran == []


def test_editor_services_touch_wx_only_on_the_ui_thread(ui: _UiLoop) -> None:
    record: list[tuple[str, threading.Thread]] = []
    frame = SimpleNamespace(_wx=ui, editor=_Editor(record))
    services = _EditorHostServices(frame)

    text = _on_worker(services.get_text)
    _on_worker(lambda: services.insert_text("x"))

    assert text == "hello"
    assert [name for name, _ in record] == ["GetValue", "WriteText"]
    assert all(thread is ui.thread for _, thread in record), (
        "a daemon handler thread reached the editor directly (#2654)"
    )


def test_clipboard_and_prompt_services_run_on_the_ui_thread(ui: _UiLoop) -> None:
    threads: dict[str, threading.Thread] = {}

    def _remember(name: str, value: Any) -> Any:
        threads[name] = threading.current_thread()
        return value

    frame = SimpleNamespace(
        _wx=ui,
        _read_clipboard_text=lambda: _remember("read", "clip"),
        _write_clipboard_text=lambda text: _remember("write", None),
        _power_tools_prompt_single=lambda t, label, default: _remember("prompt", "answer"),
    )
    services = _EditorHostServices(frame)

    assert _on_worker(services.get_clipboard) == "clip"
    _on_worker(lambda: services.set_clipboard("v"))
    assert _on_worker(lambda: services.prompt("t", "l", "d")) == "answer"
    assert set(threads.values()) == {ui.thread}
    assert set(threads) == {"read", "write", "prompt"}


def _consent_frame(ui: _UiLoop, shown_on: list[threading.Thread]) -> Any:
    class _Dialog:
        def Destroy(self) -> None:  # noqa: N802 - wx spelling
            return None

    wx = SimpleNamespace(
        CallAfter=ui.CallAfter,
        IsMainThread=ui.IsMainThread,
        MessageDialog=lambda *a, **k: _Dialog(),
        YES_NO=1,
        NO_DEFAULT=2,
        ICON_QUESTION=4,
        ID_YES=5,
        ID_NO=6,
    )

    class _Frame(quillins_module.QuillinsMenuMixin):
        def __init__(self) -> None:
            self._wx = wx
            self.frame = object()

        def _show_modal_dialog(self, dialog: Any, title: str) -> int:
            shown_on.append(threading.current_thread())
            return wx.ID_YES

    return _Frame()


def test_consent_dialog_is_shown_on_the_ui_thread(
    ui: _UiLoop, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("quill.ui.dialog_contract.apply_modal_ids", lambda *a, **k: None)
    shown_on: list[threading.Thread] = []
    frame = _consent_frame(ui, shown_on)

    allowed = _on_worker(lambda: frame._quillin_consent("fs.read", "read_file(x)"))

    assert allowed is True
    assert shown_on == [ui.thread], "consent opened a modal off the UI thread (#2648)"


def test_consent_denies_when_the_ui_thread_never_answers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stalled = _UiLoop(pump=False)
    monkeypatch.setattr(quillins_module, "UI_DIALOG_TIMEOUT", 0.1)
    frame = _consent_frame(stalled, [])

    assert _on_worker(lambda: frame._quillin_consent("net", "fetch(x)")) is False


# -- bounded runs (#2658) ------------------------------------------------------


class _BlockingHost:
    """Stands in for ExtensionHost: invoke_event blocks until released."""

    release = threading.Event()
    started = threading.Semaphore(0)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        pass

    def start(self) -> None:
        pass

    def load(self) -> None:
        pass

    def invoke_event(self, name: str, context: dict) -> None:
        _BlockingHost.started.release()
        _BlockingHost.release.wait(10)

    def close(self) -> None:
        pass


@pytest.fixture
def blocking_hosts(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    _BlockingHost.release = threading.Event()
    _BlockingHost.started = threading.Semaphore(0)
    monkeypatch.setattr(runner, "ExtensionHost", _BlockingHost)
    monkeypatch.setattr(runner, "_EditorHostServices", lambda frame: None)
    yield
    _BlockingHost.release.set()
    # let the worker threads unwind so the module counters return to zero
    for _ in range(100):
        if runner._active == 0:
            break
        threading.Event().wait(0.05)


def _frame() -> Any:
    return SimpleNamespace(
        _wx=SimpleNamespace(), _quillin_consent=lambda c, d: False, _set_status=lambda m: None
    )


def _manifest(quillin_id: str = "com.example.t") -> Any:
    return SimpleNamespace(id=quillin_id, capabilities=())


def test_a_timer_tick_is_skipped_while_the_previous_run_is_alive(blocking_hosts: None) -> None:
    frame, manifest = _frame(), _manifest()
    first = runner.run_event_handler_async(frame, manifest, None, "tick", {}, skip_if_running=True)
    assert _BlockingHost.started.acquire(timeout=5)
    second = runner.run_event_handler_async(frame, manifest, None, "tick", {}, skip_if_running=True)
    assert (first, second) == (True, False), "a hung timer handler piled up another worker"

    _BlockingHost.release.set()
    for _ in range(100):
        if runner._active == 0:
            break
        threading.Event().wait(0.05)
    # once the earlier run is over the next tick runs again
    assert runner.run_event_handler_async(frame, manifest, None, "tick", {}, skip_if_running=True)


def test_concurrent_runs_are_capped(blocking_hosts: None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runner, "MAX_CONCURRENT_RUNS", 2)
    frame = _frame()
    started = [
        runner.run_event_handler_async(frame, _manifest(f"com.example.q{i}"), None, "h", {})
        for i in range(4)
    ]
    assert started == [True, True, False, False]


def test_show_choices_builds_and_shows_the_dialog_on_the_ui_thread(ui: _UiLoop) -> None:
    made_on: list[threading.Thread] = []

    class _Choice:
        def __init__(self, *args: Any) -> None:
            made_on.append(threading.current_thread())

        def GetStringSelection(self) -> str:  # noqa: N802 - wx spelling
            return "b"

        def Destroy(self) -> None:  # noqa: N802 - wx spelling
            return None

    wx = SimpleNamespace(
        CallAfter=ui.CallAfter,
        IsMainThread=ui.IsMainThread,
        SingleChoiceDialog=_Choice,
        ID_OK=1,
    )
    shown_on: list[threading.Thread] = []

    def _show(dialog: Any, title: str) -> int:
        shown_on.append(threading.current_thread())
        return 1

    frame = SimpleNamespace(_wx=wx, _show_modal_dialog=_show)

    picked = _on_worker(lambda: _EditorHostServices(frame).show_choices("t", ["a", "b"]))

    assert picked == "b"
    assert made_on == [ui.thread]
    assert shown_on == [ui.thread]


def test_e2_15_rapid_activations_coalesce_to_one_worker_and_the_last_tab(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """#4715 E2-15 (#2712): a burst of tab switches runs one worker, ending on the last."""
    seen: list[str] = []
    threads: set[int] = set()
    gate = threading.Event()

    class _Host(_BlockingHost):
        def invoke_event(self, name: str, context: dict) -> None:
            threads.add(threading.get_ident())
            seen.append(context["title"])
            if len(seen) == 1:
                gate.wait(10)  # the first run is still going while the burst arrives

    monkeypatch.setattr(runner, "ExtensionHost", _Host)
    monkeypatch.setattr(runner, "_EditorHostServices", lambda frame: None)
    frame, manifest = _frame(), _manifest()
    for title in ("one", "two", "three", "four"):
        assert runner.run_event_handler_async(
            frame, manifest, None, "on_activated", {"title": title}, coalesce=True
        )
    gate.set()
    for _ in range(200):
        if runner._active == 0:
            break
        threading.Event().wait(0.05)
    assert seen == ["one", "four"]  # the first, then only the latest
    assert len(threads) == 1 and runner._active == 0
    assert "document.activated" in runner.COALESCED_EVENTS


def test_show_choices_parent_is_the_native_window_not_the_main_frame_object(
    ui: _UiLoop,
) -> None:
    parents: list[Any] = []
    focus: list[bool] = []

    class _Choice:
        def __init__(self, parent: Any, *args: Any) -> None:
            parents.append(parent)

        def GetStringSelection(self) -> str:  # noqa: N802 - wx spelling
            return "a"

        def Destroy(self) -> None:  # noqa: N802 - wx spelling
            return None

    wx = SimpleNamespace(
        CallAfter=ui.CallAfter,
        IsMainThread=ui.IsMainThread,
        SingleChoiceDialog=_Choice,
        ID_OK=1,
    )
    native = object()
    modal = object()

    def _show(dialog: Any, title: str) -> int:
        focus.append(True)  # _show_modal_dialog is what restores editor focus
        return 1

    frame = SimpleNamespace(
        _wx=wx, _show_modal_dialog=_show, frame=native, _dialog_parent=lambda: native
    )
    assert _on_worker(lambda: _EditorHostServices(frame).show_choices("t", ["a"])) == "a"
    assert parents == [native] and focus == [True]

    frame._dialog_parent = lambda: modal  # opened from inside another dialog
    _on_worker(lambda: _EditorHostServices(frame).show_choices("t", ["a"]))
    assert parents[-1] is modal
