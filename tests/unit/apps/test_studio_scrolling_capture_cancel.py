"""#4713 row 41 (#3449): Studio's scrolling capture walks the control tree once
per shot, stops when cancelled, and a cancelled or repeated capture does not
leave the next one blocked or stacked. All targets and controls are synthetic."""

from __future__ import annotations

import contextlib
from dataclasses import dataclass, field
from types import SimpleNamespace

import pytest

from quill.apps.studio_capture import StudioCaptureMixin
from quill.core.studio_capture import CaptureTarget
from quill.platform.windows import screenshot_scroll, screenshot_uia
from quill.stability.task_manager import CancellationToken, CancelledError

WINDOW = CaptureTarget("window", "Notepad", (0, 0, 800, 600), 77, 1234)


@dataclass(frozen=True)
class _Evidence:
    path: str
    sha256: str = "x"
    metadata: dict = field(default_factory=dict)


class _Task:
    def __init__(self) -> None:
        self.cancellation_token = CancellationToken()


@pytest.fixture
def studio(tmp_path):
    host = StudioCaptureMixin.__new__(StudioCaptureMixin)
    host._capture_lifetime = object()  # skip the real frame binding
    host.spoken = []
    host._announce = host.spoken.append
    host._set_status = lambda *_a, **_k: None
    host.submitted = []

    def submit(name, work, **callbacks):
        task = _Task()
        host.submitted.append((task, work, callbacks))
        return task

    host._task_manager = SimpleNamespace(submit=submit)
    return host, tmp_path


def test_a_second_start_while_one_is_pending_is_refused(studio) -> None:
    host, folder = studio
    host._start_capture(WINDOW, folder, 0, "Scrolling capture", 3)
    host._start_capture(WINDOW, folder, 0, "Scrolling capture", 3)
    assert len(host.submitted) == 1
    assert any("already pending" in line for line in host.spoken)


def test_cancel_cancels_the_worker_and_frees_the_next_start(studio) -> None:
    host, folder = studio
    host._start_capture(WINDOW, folder, 0, "Scrolling capture", 3)
    task, _work, callbacks = host.submitted[0]
    host.cancel_screen_capture()
    assert task.cancellation_token.is_cancelled()
    callbacks["on_failure"]("id", CancelledError("Operation cancelled"))  # the manager's report
    assert host._capture_pending is False
    host._start_capture(WINDOW, folder, 0, "Scrolling capture", 3)
    assert len(host.submitted) == 2


def test_a_submit_that_raises_does_not_block_the_next_start(studio) -> None:
    host, folder = studio
    real = host._task_manager.submit

    def broken(*_a, **_k):
        raise RuntimeError("executor is shut down")

    host._task_manager.submit = broken
    with pytest.raises(RuntimeError):
        host._start_capture(WINDOW, folder, 0, "One screenshot")
    assert host._capture_pending is False
    host._task_manager.submit = real
    host._start_capture(WINDOW, folder, 0, "One screenshot")
    assert len(host.submitted) == 1


def _scroll_fakes(monkeypatch, token, *, cancel_after: int | None = None):
    """Drive capture_scrolling with no window, UIA or screen."""
    shots: list = []
    calls = {"scroll": [], "capture": []}

    class Pattern:
        CurrentVerticalViewSize = 50.0
        CurrentVerticalScrollPercent = 0.0

        def SetScrollPercent(self, _h, percent):
            calls["scroll"].append(percent)
            self.CurrentVerticalScrollPercent = percent

    pattern = Pattern()
    element = screenshot_uia.ScreenshotControl("Doc", "document", (0, 0, 800, 500), (1,), 77, 1234)

    @contextlib.contextmanager
    def automation():
        yield SimpleNamespace(ElementFromHandle=lambda _h: object()), object()

    def capture_target(folder, target, cancellation_token=None, *, recheck_after_grab=True):
        calls["capture"].append((cancellation_token, recheck_after_grab))
        shots.append(target)
        if cancel_after is not None and len(shots) >= cancel_after:
            token.cancel()
        return _Evidence(f"{folder}/{len(shots)}.png")

    monkeypatch.setattr(screenshot_scroll, "automation", automation)
    monkeypatch.setattr(screenshot_scroll, "physical_pixels", contextlib.nullcontext)
    monkeypatch.setattr(screenshot_scroll, "window_target", lambda _h: WINDOW)
    monkeypatch.setattr(screenshot_scroll, "_find_scroller", lambda *_a: (element, pattern))
    monkeypatch.setattr(screenshot_scroll, "capture_target", capture_target)
    monkeypatch.setattr(screenshot_scroll, "save_capture_report", lambda _e: None)
    monkeypatch.setattr(
        screenshot_scroll, "stitch_vertical", lambda caps, _f: SimpleNamespace(path="joined.png")
    )
    token.event.wait = lambda _s=None: True  # no real 0.4 s pauses
    return pattern, calls


def test_each_shot_resolves_the_element_once_and_hears_cancellation(monkeypatch, tmp_path) -> None:
    token = CancellationToken()
    _pattern, calls = _scroll_fakes(monkeypatch, token)
    screenshot_scroll.capture_scrolling(tmp_path, WINDOW, 3, token)
    assert len(calls["capture"]) == 3
    assert all(t is token and recheck is False for t, recheck in calls["capture"])


def test_cancelling_mid_capture_stops_the_worker_and_restores_the_scroll(
    monkeypatch, tmp_path
) -> None:
    token = CancellationToken()
    pattern, calls = _scroll_fakes(monkeypatch, token, cancel_after=2)
    with pytest.raises(CancelledError):
        screenshot_scroll.capture_scrolling(tmp_path, WINDOW, 10, token)
    assert len(calls["capture"]) == 2  # no third shot
    assert calls["scroll"][-1] == 0.0  # the user's scroll position came back
    assert list(tmp_path.glob("studio-scrolling-*.json"))  # what was taken is recorded


def _uia_tree(monkeypatch, count: int, token=None, cancel_at: int | None = None):
    """A flat window of *count* controls; ``walked`` counts the ones inspected."""
    walked: list[int] = []

    class Rect:
        left, top, right, bottom = 10, 10, 20, 20

    def element(index: int):
        def runtime_id():
            walked.append(index)
            if cancel_at is not None and len(walked) >= cancel_at:
                token.cancel()
            return (index,)

        return SimpleNamespace(
            CurrentIsPassword=False,
            CurrentIsOffscreen=False,
            CurrentProcessId=1234,
            CurrentBoundingRectangle=Rect,
            CurrentName=f"c{index}",
            CurrentLocalizedControlType="button",
            GetRuntimeId=runtime_id,
            kids=[],
        )

    root = element(0)
    root.kids = [element(i) for i in range(1, count)]

    class Walker:
        def GetFirstChildElement(self, el):
            return el.kids[0] if el.kids else None

        def GetNextSiblingElement(self, el):
            siblings = root.kids
            if el in siblings and siblings.index(el) + 1 < len(siblings):
                return siblings[siblings.index(el) + 1]
            return None

    @contextlib.contextmanager
    def automation():
        yield SimpleNamespace(ElementFromHandle=lambda _h: root, ControlViewWalker=Walker()), None

    import quill.platform.windows.studio_capture as studio_capture

    monkeypatch.setattr(screenshot_uia, "automation", automation)
    monkeypatch.setattr(studio_capture, "physical_pixels", contextlib.nullcontext)
    monkeypatch.setattr(studio_capture, "window_target", lambda _h: WINDOW)
    return walked


def test_resolving_a_control_stops_walking_once_it_is_found(monkeypatch) -> None:
    walked = _uia_tree(monkeypatch, 200)
    control = CaptureTarget(
        "element",
        "button: c3",
        (10, 10, 20, 20),
        77,
        1234,
        reference_bounds=WINDOW.bounds,
        element_id=(3,),
    )
    assert screenshot_uia.resolve_control(control) is control
    assert max(walked) <= 4  # not the other 195 controls


def test_resolving_a_control_stops_when_cancelled(monkeypatch) -> None:
    token = CancellationToken()
    walked = _uia_tree(monkeypatch, 200, token, cancel_at=5)
    control = CaptureTarget(
        "element",
        "button: c150",
        (10, 10, 20, 20),
        77,
        1234,
        reference_bounds=WINDOW.bounds,
        element_id=(150,),
    )
    with pytest.raises(CancelledError):
        screenshot_uia.resolve_control(control, token)
    assert len(walked) < 10
