"""document.before_close and document.before_save run at the right time (#2703).

before_close used to run after the tab was gone, so the handler read the
neighbouring document (or a destroyed control); before_save was never fired at
all. No worker process is started here: the host the events would start is a
fake that calls the same services a real handler's ``api`` calls.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import Mock

import pytest

from quill.core.document import Document
from quill.ui import quillin_document_events as events
from quill.ui import quillin_event_runner
from quill.ui.main_frame import MainFrame
from quill.ui.main_frame_write_safety import WriteSafetyMixin


class _Editor:
    def __init__(self, text: str) -> None:
        self.text = text
        self.alive = True

    def GetValue(self) -> str:  # noqa: N802
        assert self.alive, "read a destroyed control"
        return self.text

    def GetStringSelection(self) -> str:  # noqa: N802
        return ""

    def GetSelection(self) -> tuple[int, int]:  # noqa: N802
        return (2, 2)

    def GetInsertionPoint(self) -> int:  # noqa: N802
        return 2


def _manifest(*subscriptions: tuple[str, str]) -> Any:
    return SimpleNamespace(
        id="com.example.guard",
        name="Guard",
        contributes=SimpleNamespace(
            document_events=[
                {"event": event, "handler": handler} for event, handler in subscriptions
            ]
        ),
    )


@pytest.fixture(autouse=True)
def _every_event_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(events, "is_event_enabled", lambda _id, _event: True)


# ----------------------------------------------------------------- before_close


def _closing_frame() -> Any:
    frame = MainFrame.__new__(MainFrame)
    frame._wx = Mock()
    frame._fire_quillin_event = Mock()
    frame._discard_remote_download = Mock()
    frame._cancel_side_preview = Mock()
    frame.cue_document_closed = Mock()
    frame._refresh_sessions_menu = Mock()
    frame._select_tab = Mock()
    frame.notebook = Mock()
    frame._active_tab_index = 0
    frame._document_tabs = [
        SimpleNamespace(document=Document(path=Path("draft.md")), editor=_Editor("TODO finish")),
        SimpleNamespace(document=Document(path=Path("other.md")), editor=_Editor("neighbour")),
    ]
    frame._quillin_event_index = {
        "com.example.guard": (_manifest(("document.before_close", "on_close")), Path("."))
    }
    return frame


def test_before_close_reads_the_closing_document_not_the_one_left_in_front(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    frame = _closing_frame()
    closing, neighbour = (tab.editor for tab in frame._document_tabs)
    started: list[tuple[str, dict, Any]] = []

    def start(_frame, _manifest, _dir, handler, context, *, services=None, **_kw):
        started.append((handler, context, services))
        return True

    monkeypatch.setattr(quillin_event_runner, "run_event_handler_async", start)

    def delete_page(_index: int) -> None:
        closing.alive = False  # the control is destroyed with its page

    frame.notebook.DeletePage.side_effect = delete_page
    frame._close_tab(0)

    assert [(handler, context["file_path"]) for handler, context, _s in started] == [
        ("on_close", "draft.md")
    ]
    # The handler runs later, on its own thread, when the neighbour is in front
    # and the closed tab's control is gone. It still hears the closed document.
    api = started[0][2]
    assert api.get_text() == "TODO finish"
    assert api.get_cursor_offset() == 2
    assert api.get_selection_range() == {"start": 2, "end": 2}
    # And nothing it writes can land in the document left in front.
    api.set_text("stamped")
    api.insert_text("x")
    api.replace_range(0, 3, "y")
    assert neighbour.text == "neighbour"
    assert len(frame._document_tabs) == 1


def test_a_close_nobody_listens_to_reads_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    frame = _closing_frame()
    frame._quillin_event_index = {
        "com.example.guard": (_manifest(("document.after_save", "on_saved")), Path("."))
    }
    reads: list[str] = []
    frame._document_tabs[0].editor.GetValue = lambda: reads.append("read") or ""  # type: ignore[method-assign]
    monkeypatch.setattr(
        quillin_event_runner,
        "run_event_handler_async",
        lambda *_a, **_k: pytest.fail("no handler subscribes to before_close"),
    )
    frame._close_tab(0)
    assert reads == []


# ------------------------------------------------------------------ before_save


class _SavingFrame(WriteSafetyMixin):
    def __init__(self, text: str) -> None:
        self.document = Document(text=text, path=Path("notes.txt"))
        self.editor = _Editor(text)
        self.statuses: list[str] = []
        self.written: list[str] = []
        self._external_change_watcher = None
        self._quillin_event_index = {
            "com.example.guard": (_manifest(("document.before_save", "on_save")), Path("."))
        }
        self._quillin_consent = lambda *_a: True

    def _replace_document_text(self, text: str) -> None:
        self.editor.text = text

    def _write_document_to_disk(self, document: Document, target: Path | None = None) -> None:
        self.written.append(document.text)

    def _set_status(self, message: str) -> None:
        self.statuses.append(message)

    def _noop(self, *_a: Any, **_k: Any) -> None:
        pass

    _save_active_bookmarks = _save_inline_notes = _remember_active_caret = _noop
    _record_persistent_undo_state = flush_persistent_undo = _refresh_title = _noop


class _FakeHost:
    """Stands in for the worker: runs the handler body against the real services."""

    def __init__(self, services: Any, body: Any, log: list[str]) -> None:
        self.services, self.body, self.log = services, body, log

    def start(self) -> None:
        self.log.append("start")

    def load(self) -> None:
        self.log.append("load")

    def invoke_event(self, handler: str, context: dict) -> None:
        self.log.append(f"{handler} {context['file_path']}")
        self.body(self.services)

    def close(self) -> None:
        self.log.append("close")


def _host_factory(monkeypatch: pytest.MonkeyPatch, body: Any) -> list[str]:
    log: list[str] = []

    def make(frame, _manifest, _directory, _storage, *, services=None, **timeouts):
        from quill.ui.main_frame_quillins_host import _EditorHostServices

        assert timeouts == {
            "load_timeout": events.BEFORE_SAVE_BUDGET_SECONDS,
            "invoke_timeout": events.BEFORE_SAVE_BUDGET_SECONDS,
        }
        return _FakeHost(services or _EditorHostServices(frame), body, log)

    monkeypatch.setattr(quillin_event_runner, "make_editor_host", make)
    return log


def test_before_save_runs_first_and_what_it_changes_is_what_is_saved(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    frame = _SavingFrame("Updated: long ago\nBody\n")

    def stamp(api: Any) -> None:
        api.set_text(api.get_text().replace("long ago", "today"))

    log = _host_factory(monkeypatch, stamp)
    assert frame._write_named_document() is None
    assert log == ["start", "load", "on_save notes.txt", "close"]
    assert frame.written == ["Updated: today\nBody\n"]  # the stamp is in the file
    assert frame.editor.text == "Updated: today\nBody\n"  # and in the editor


def test_a_before_save_handler_that_fails_is_said_and_the_save_goes_on(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    frame = _SavingFrame("Body\n")

    def explode(_api: Any) -> None:
        raise RuntimeError("handler timed out")

    log = _host_factory(monkeypatch, explode)
    assert frame._write_named_document() is None
    assert frame.written == ["Body\n"]
    assert log[-1] == "close"  # the worker is never left running
    assert frame.statuses == [
        "Guard could not run before the save: handler timed out. The document is saved without it."
    ]


def test_a_save_with_no_before_save_listener_starts_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    frame = _SavingFrame("Body\n")
    frame._quillin_event_index = {
        "com.example.guard": (_manifest(("document.after_save", "on_saved")), Path("."))
    }
    log = _host_factory(monkeypatch, lambda _api: None)
    assert frame._write_named_document() is None
    assert log == [] and frame.written == ["Body\n"]


def test_save_as_runs_before_save_before_it_takes_the_text() -> None:
    """Save As has its own write; the hook sits ahead of the read of the editor."""
    import inspect

    body = inspect.getsource(MainFrame.save_file_as)
    hook = body.index("self._run_before_save_hooks(target)")
    assert hook < body.index("self.document.set_text(self.editor.GetValue())")
    assert hook < body.index("self._write_document_to_disk(self.document, target)")
