"""The Scribe controller's lifetime and a protected document's password.

#4705 row 23: a host's controller lives on the host and is released when the
host's window is destroyed (runner stopped, lock handed on); a new host that
happens to get a dead host's ``id()`` never inherits its controller.
#4702 C101: the password from the convert dialog is with the runner before
the job reaches the queue, or the job is not queued and one sentence says
why; the password itself is never said.

A fake runner and a fake queue: no account, no upload, no network.
"""

# ruff: noqa: F811 - the shared fixtures are imported from test_scribe_ui and used by name
from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.scribe import queue as q
from quill.core.scribe.model import ScribeSettings
from tests.unit.ui.test_scribe_ui import Host, controller, isolated  # noqa: F401

pytestmark = pytest.mark.usefixtures("wx_session_app")

SECRET = "correct horse battery staple"


class _Service:
    def __init__(self) -> None:
        self._passwords: dict[str, str] = {}
        self.holding = False
        self.stopped = False

    def wake(self) -> None:
        pass

    def stop(self) -> None:
        self.stopped = True


def _choice(password: str) -> Any:
    return SimpleNamespace(
        formats=["docx"],
        settings=ScribeSettings(),
        save_as_defaults=False,
        password=password,
        stream=False,
    )


# ----------------------------------------------------- C101: the password


def test_the_password_is_with_the_runner_before_the_job_is_queued(
    controller: Any, isolated: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    service = _Service()
    controller._service = service
    seen_at_add: list[dict[str, str]] = []
    real_add = controller.queue.add

    def add(jobs: list[q.Job], **kwargs: Any) -> Any:
        seen_at_add.append(dict(service._passwords))
        return real_add(jobs, **kwargs)

    monkeypatch.setattr(controller.queue, "add", add)
    source = isolated / "Locked.pdf"
    source.write_bytes(b"%PDF")
    jobs = controller.queue_choice(_choice(SECRET), paths=[source])
    assert seen_at_add == [{jobs[0].id: SECRET}]
    assert all(SECRET not in said for said in controller.host.said)


def test_a_password_that_cannot_be_kept_queues_nothing_and_says_why(
    controller: Any, isolated: Any, monkeypatch: pytest.MonkeyPatch, caplog: Any
) -> None:
    monkeypatch.setattr(controller, "ensure_service", lambda: None)  # no runner here
    source = isolated / "Locked.pdf"
    source.write_bytes(b"%PDF")
    with caplog.at_level("DEBUG"):
        jobs = controller.queue_choice(_choice(SECRET), paths=[source])
    assert jobs == [] and controller.queue.jobs() == []
    assert controller.host.said[-1].startswith("Locked.pdf was not sent")
    assert "Nothing was queued" in controller.host.said[-1]
    assert all(SECRET not in said for said in controller.host.said)
    assert SECRET not in caplog.text


def test_a_queue_that_refuses_the_job_drops_the_held_password(
    controller: Any, isolated: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    service = _Service()
    controller._service = service

    def refuse(*_a: Any, **_k: Any) -> None:
        raise OSError("queue locked")

    monkeypatch.setattr(controller.queue, "add", refuse)
    source = isolated / "Locked.pdf"
    source.write_bytes(b"%PDF")
    with pytest.raises(OSError):
        controller.queue_choice(_choice(SECRET), paths=[source])
    assert service._passwords == {}


# ---------------------------------------------- row 23: the controller's life


class _WindowHost(Host):
    def __init__(self, window: Any) -> None:
        super().__init__()
        self.window = window

    def scribe_owner_window(self) -> Any:
        return self.window


def test_the_controller_is_released_with_its_hosts_window(isolated: Any) -> None:
    import wx

    from quill.ui.scribe_controller import _INSTANCES, controller_for

    frame = wx.Frame(None)
    host = _WindowHost(frame)
    made = controller_for(host)
    assert controller_for(host) is made
    service = _Service()
    made._service = service
    event = wx.WindowDestroyEvent(frame)
    event.SetId(frame.GetId())  # as wxWindowBase::SendDestroyEvent sends it
    frame.GetEventHandler().ProcessEvent(event)
    frame.Destroy()
    assert made.released and service.stopped
    assert _INSTANCES.get(id(host)) is not made
    again = controller_for(host)
    assert again is not made and not again.released
    made._deliver("error", q.Job(file_name="Gone.pdf", message="late"))
    assert host.said == []  # an event after the window closed is dropped


def test_the_controller_is_released_when_wx_hands_back_a_fresh_wrapper(
    isolated: Any,
) -> None:
    """While a window is going, wx gives its destroy event a fresh wrapper, so
    an identity test never matched and the controller outlived its window."""
    import wx

    from quill.ui.scribe_controller import controller_for

    frame = wx.Frame(None)
    try:
        host = _WindowHost(frame)
        made = controller_for(host)
        made._service = _Service()
        stand_in = wx.Frame(None)  # another wrapper carrying the frame's ID
        try:
            event = wx.WindowDestroyEvent(stand_in)
            event.SetId(frame.GetId())
            frame.GetEventHandler().ProcessEvent(event)
        finally:
            stand_in.Destroy()
        assert made.released
    finally:
        frame.Destroy()


def test_a_new_host_with_a_reused_id_never_inherits_a_controller(isolated: Any) -> None:
    from quill.ui.scribe_controller import _INSTANCES, ScribeController, controller_for

    old = ScribeController(Host())
    fresh = Host()
    _INSTANCES[id(fresh)] = old  # as if the old host's id() had come round again
    made = controller_for(fresh)
    assert made is not old and made.host is fresh
    assert _INSTANCES[id(fresh)] is made


def test_the_destroy_of_a_child_window_does_not_release_the_controller(
    isolated: Any,
) -> None:
    import wx

    from quill.ui.scribe_controller import controller_for

    frame = wx.Frame(None)
    try:
        host = _WindowHost(frame)
        made = controller_for(host)
        child = wx.Panel(frame)
        event = wx.WindowDestroyEvent(child)
        event.SetId(child.GetId())  # a child's destroy carries the child's ID
        frame.GetEventHandler().ProcessEvent(event)
        assert made.released is False
    finally:
        frame.Destroy()
