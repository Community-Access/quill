"""Unfinished work an update must not restart under (#2560)."""

from __future__ import annotations

import pytest

from quill.core import work_in_progress as wip


@pytest.fixture(autouse=True)
def _clean():
    wip.reset_for_tests()
    yield
    wip.reset_for_tests()


def test_nothing_held_means_a_restart_loses_nothing() -> None:
    assert wip.why_not_now() == ""


def test_the_first_unfinished_reason_is_said_and_release_removes_it() -> None:
    state = {"running": True}
    release = wip.hold(lambda: "A task is still running" if state["running"] else "")
    wip.hold(lambda: "An instruction has not been sent")
    assert wip.why_not_now() == "A task is still running"
    state["running"] = False
    assert wip.why_not_now() == "An instruction has not been sent"
    release()
    release()  # safe to repeat
    state["running"] = True
    assert wip.why_not_now() == "An instruction has not been sent"


def test_a_broken_reason_never_blocks_updates() -> None:
    def broken() -> str:
        raise RuntimeError("window gone")

    wip.hold(broken)
    assert wip.why_not_now() == ""
