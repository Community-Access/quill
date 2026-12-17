"""QUILL Studio opens files other family apps hand it (Capture's Edit in Studio)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from quill.apps import studio_handoff
from quill.core import app_handoff


def test_a_second_launch_with_a_file_hands_it_on(monkeypatch):
    posted = []
    monkeypatch.setattr(app_handoff, "post", lambda key, path: posted.append((key, path)) or True)
    handed, passed_on = studio_handoff.route_launch(["--open", "C:/take.m4a"], True)
    assert passed_on and posted == [("studio", Path("C:/take.m4a"))]
    handed, passed_on = studio_handoff.route_launch(["--open", "C:/take.m4a"], False)
    assert handed == Path("C:/take.m4a") and not passed_on  # this launch opens it
    assert studio_handoff.route_launch([], True) == (None, False)  # the usual "already running"


class _Frame:
    def IsIconized(self):
        return True

    def Iconize(self, _value):
        self.restored = True

    def Raise(self):
        self.raised = True


def _studio(opened):
    host = studio_handoff.StudioHandoffMixin()
    host.frame = _Frame()
    host.open_book = lambda path: opened.append(path)
    return host


def test_the_running_studio_opens_handed_files_when_nothing_is_open(monkeypatch):
    opened = []
    host = _studio(opened)
    monkeypatch.setattr(app_handoff, "take", lambda key: [Path("C:/a.m4a")])
    monkeypatch.setattr(
        studio_handoff.modal_stack, "stack_of", lambda _o: SimpleNamespace(top=lambda: None)
    )
    host._poll_handoff()
    assert opened == [Path("C:/a.m4a")]
    assert host.frame.raised and host.frame.restored


def test_a_handed_file_waits_while_a_dialog_is_open(monkeypatch):
    opened, taken = [], []
    host = _studio(opened)
    monkeypatch.setattr(app_handoff, "take", lambda key: taken.append(key) or [])
    monkeypatch.setattr(
        studio_handoff.modal_stack, "stack_of", lambda _o: SimpleNamespace(top=lambda: object())
    )
    host._poll_handoff()
    assert opened == [] and taken == []  # left on disk for the next poll


def test_shutdown_stops_handoff_polling():
    from unittest.mock import Mock

    host = _studio([])
    host._stop_handoff()  # launch was interrupted before timers were built
    host._handoff_timer = Mock()
    host._stop_handoff()
    host._handoff_timer.Stop.assert_called_once_with()


def test_a_frame_pair_opens_the_first_now_and_queues_the_second(monkeypatch):
    """Quill Converter hands a compared frame pair as two --open values (#4154)."""
    posted = []
    monkeypatch.setattr(app_handoff, "post", lambda key, path: posted.append((key, path)) or True)
    argv = ["--open", "C:/converted.png", "--open", "C:/source.png"]
    assert studio_handoff.route_launch(argv, False) == (Path("C:/converted.png"), False)
    assert posted == [("studio", Path("C:/source.png"))]  # waits for the first to close
    posted.clear()
    assert studio_handoff.route_launch(argv, True) == (Path("C:/converted.png"), True)
    assert posted == [("studio", Path("C:/converted.png")), ("studio", Path("C:/source.png"))]


def test_a_handed_picture_opens_in_the_inspector_not_the_workbench(monkeypatch):
    opened, inspected = [], []
    host = _studio(opened)
    host.inspect_picture_path = lambda path, origin: inspected.append((path, origin))
    monkeypatch.setattr(
        app_handoff, "take", lambda key: [Path("C:/frame.PNG"), Path("C:/take.m4a")]
    )
    monkeypatch.setattr(
        studio_handoff.modal_stack, "stack_of", lambda _o: SimpleNamespace(top=lambda: None)
    )
    host._poll_handoff()
    assert inspected == [(Path("C:/frame.PNG"), "Opened picture")]
    assert opened == [Path("C:/take.m4a")]
