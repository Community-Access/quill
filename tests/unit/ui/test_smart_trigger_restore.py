"""A smart trigger that fails must not cost the user the text they typed (#4690 row 32)."""

from __future__ import annotations

from types import SimpleNamespace

from quill.ui import main_frame_quillins as module
from quill.ui.main_frame_quillins import QuillinsMenuMixin


class _Editor:
    def __init__(self, text: str) -> None:
        self.text = text
        self.caret = len(text)

    def Replace(self, start: int, end: int, new: str) -> None:  # noqa: N802
        self.text = self.text[:start] + new + self.text[end:]

    def SetInsertionPoint(self, pos: int) -> None:  # noqa: N802
        self.caret = pos

    def GetLastPosition(self) -> int:  # noqa: N802
        return len(self.text)


class _Host(QuillinsMenuMixin):
    def __init__(self, text: str, *, fail: bool) -> None:
        self._editor = _Editor(text)
        self._fail = fail
        self._wx = SimpleNamespace(CallAfter=lambda fn, *a: fn(*a))
        self._announced: list[str] = []

    def _frame_editor(self) -> _Editor:
        return self._editor

    def _announce(self, message: str, **_kw: object) -> None:
        self._announced.append(message)


def _host(monkeypatch, text: str, *, fail: bool) -> _Host:
    host = _Host(text, fail=fail)
    definition = SimpleNamespace(command_id="q.demo", name="demo", quillin_id="q")
    resolution = SimpleNamespace(definition=definition, args=("x",))
    host._quillin_smart_trigger_index = {"demo": definition}
    monkeypatch.setattr(module, "parse_smart_trigger_line", lambda line: object())
    monkeypatch.setattr(module, "resolve_smart_trigger", lambda *a, **k: resolution)
    host._smart_trigger_enabled = lambda d: True  # type: ignore[method-assign]
    host.fire_quillin_event = lambda *a, **k: None  # type: ignore[method-assign]

    def run(command_id, context=None, on_failure=None):
        if fail and on_failure is not None:
            on_failure()

    host.run_quillin_command = run  # type: ignore[method-assign]
    return host


def test_failed_trigger_puts_the_typed_text_back(monkeypatch) -> None:
    host = _host(monkeypatch, "intro\n=demo(x)", fail=True)
    assert host.dispatch_smart_trigger_line("=demo(x)", 6, 14) is True
    assert host._editor.text == "intro\n=demo(x)"
    assert host._editor.caret == len("intro\n=demo(x)")


def test_successful_trigger_leaves_the_text_removed(monkeypatch) -> None:
    host = _host(monkeypatch, "intro\n=demo(x)", fail=False)
    assert host.dispatch_smart_trigger_line("=demo(x)", 6, 14) is True
    assert host._editor.text == "intro\n"


def test_handler_error_restores_through_the_real_runner(monkeypatch) -> None:
    host = _Host("=demo(x)", fail=True)
    calls: list[str] = []

    class _Boom:
        def start(self) -> None:
            raise RuntimeError("no")

        def close(self) -> None:
            calls.append("closed")

    monkeypatch.setattr(module, "make_editor_host", lambda *a, **k: _Boom())
    monkeypatch.setattr(module, "announce_on_ui", lambda frame, message: calls.append(message))
    host._editor.Replace(0, 8, "")
    manifest = SimpleNamespace(id="q")
    host._run_quillin_handler(
        manifest,
        None,
        "q.demo",
        {},
        on_failure=lambda: host._restore_smart_trigger_text(0, "=demo(x)"),
    )
    assert host._editor.text == "=demo(x)"
    assert "closed" in calls
