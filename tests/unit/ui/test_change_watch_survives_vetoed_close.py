"""A vetoed close, or one turned into "hide to the tray", keeps the watch (#4708 row 35).

The watch ended inside EVT_CLOSE, before the app had decided whether the window
would really go. Cancelling the "unsaved changes" prompt, or minimising to the
tray, left a window that looked the same and silently watched nothing, and
could never be watched again ("This window has closed").
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.ui import change_watch_controller as cwc
from tests.unit.ui.test_change_watch_controller import BLUE, _Host, _inline_submit, _Rig


class _Frame:
    def __init__(self) -> None:
        self.being_deleted = False

    def IsBeingDeleted(self) -> bool:  # noqa: N802
        return self.being_deleted


@pytest.fixture
def rig(monkeypatch: pytest.MonkeyPatch):
    host = _Host()
    host.frame = _Frame()
    state = _Rig()
    queued: list[tuple] = []
    monkeypatch.setattr(
        "quill.ui.hosted_ai_picture_consent.ask_picture_consent", lambda _h, _c: True
    )
    monkeypatch.setattr(cwc.ChangeWatchController, "_start_timer", lambda self: None)
    monkeypatch.setattr(cwc.ChangeWatchController, "_bind_close", lambda self: None)
    controller = cwc.ChangeWatchController(
        host,
        submit=_inline_submit,
        call_after=lambda fn, *a: queued.append((fn, a)),
        clock=lambda: state.now,
        ocr=state.ocr,
    )

    def settle() -> None:
        while queued:
            fn, args = queued.pop(0)
            fn(*args)

    return SimpleNamespace(
        host=host, state=state, controller=controller, queued=queued, settle=settle
    )


def _start(rig) -> None:
    assert rig.controller.request_start(subject="the screen", grab=rig.state.grab)
    rig.controller.tick()  # the baseline look
    rig.settle()


def test_a_vetoed_close_leaves_the_watch_running(rig) -> None:
    _start(rig)

    rig.controller.close_requested()  # EVT_CLOSE arrives...
    rig.settle()  # ...and the app vetoed it: the frame is still there

    assert rig.controller.watching is True
    grabs = rig.state.grabs
    rig.controller.tick()
    rig.settle()
    assert rig.state.grabs == grabs + 1, "it is still looking"
    assert rig.host.said == ["Watching the screen for changes."], "and said nothing false"


def test_nothing_is_looked_at_while_the_close_is_being_decided(rig) -> None:
    _start(rig)
    grabs = rig.state.grabs

    rig.controller.close_requested()
    rig.controller.tick()  # a timer tick lands before the close is settled

    assert rig.state.grabs == grabs


def test_a_real_close_ends_it_silently_and_nothing_more_is_grabbed(rig) -> None:
    _start(rig)
    grabs = rig.state.grabs

    rig.controller.close_requested()
    rig.host.frame.being_deleted = True  # the app called Destroy()
    rig.settle()

    assert rig.controller.watching is False
    rig.state.picture = BLUE
    rig.controller.tick()
    rig.settle()
    assert rig.state.grabs == grabs
    assert rig.host.service.sent == []
    assert rig.host.said == ["Watching the screen for changes."]


def test_a_result_that_lands_during_a_real_close_is_not_spoken(rig) -> None:
    _start(rig)
    rig.state.words = "before"
    rig.controller.tick()
    rig.settle()
    rig.state.picture = BLUE
    rig.state.words = "after words"
    rig.controller.tick()  # its report is queued, not yet delivered

    rig.controller.close_requested()
    rig.host.frame.being_deleted = True
    rig.settle()

    assert rig.host.said == ["Watching the screen for changes."]


def test_a_result_that_lands_during_a_vetoed_close_is_still_spoken(rig) -> None:
    _start(rig)
    rig.state.picture = BLUE
    rig.state.words = "new words"
    rig.controller.close_requested()
    # The look was already under way when Close was pressed; its answer arrives
    # while the close is still being decided.
    rig.controller._closing = False
    rig.controller.tick()
    rig.controller._closing = True

    rig.settle()  # vetoed

    assert rig.controller.watching is True
    assert len(rig.host.said) == 2, "the change was reported once the close was refused"
