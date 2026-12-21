"""Send to / second-launch requests wait while a modal dialog is open."""

from pathlib import Path
from types import SimpleNamespace

from quill.core import ipc
from quill.ui import main_frame as mf
from quill.ui import modal_stack
from quill.ui.main_frame import MainFrame


class _Frame:
    def __init__(self) -> None:
        self.shown = 0

    def Show(self, _flag: bool) -> None:
        self.shown += 1

    def Raise(self) -> None:
        pass

    def RequestUserAttention(self) -> None:
        pass


def _host() -> SimpleNamespace:
    host = SimpleNamespace(frame=_Frame(), handled=[])
    host._handle_shell_request = host.handled.append
    return host


def test_request_waits_for_modal_then_dispatches(tmp_path: Path, monkeypatch) -> None:
    doc = tmp_path / "a.txt"
    doc.write_text("x", encoding="utf-8")
    batches = [[ipc.OpenRequest(doc, action="ocr")]]
    calls: list[int] = []

    def fake_drain(slot: str = "") -> list:
        calls.append(1)
        return batches.pop(0) if batches else []

    monkeypatch.setattr(mf, "drain_open_requests", fake_drain)
    host = _host()
    dialog = object()
    stack = modal_stack.stack_of(host)
    stack.push(dialog)
    MainFrame._on_ipc_timer(host, None)
    assert calls == []  # queue untouched while the dialog is open
    assert host.handled == []
    assert host.frame.shown == 0
    stack.pop(dialog)
    MainFrame._on_ipc_timer(host, None)
    assert [r.action for r in host.handled] == ["ocr"]
    assert host.frame.shown == 1
