# ruff: noqa: F811 - the shared fixtures are imported from test_scribe_ui and used by name
"""Opening a Scribe result that QUILL reads first, off the UI thread (#4706 row 24).

The accessible HTML (and a Word or EPUB import) opens as a readable document:
the file is converted on the Scribe controller's task pool, never on the UI
thread, and the result sentence is said when the new tab exists. A file that
cannot be read makes no tab, leaves every open tab alone and is one sentence;
a second request for a file still being read is ignored with a short answer.

Through the real entry points -- Open Result (``open_job_result``), the
result sentence of a finished job (``_say_result``), a Next Step and Open in
QUILL from Documents in My Scribe Account -- with a fake parser and a pool run
by hand. No account, no network.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.document import Document
from quill.core.scribe import queue as q
from quill.ui.main_frame_scribe import QuillScribeHost, ScribeMixin
from tests.unit.ui.test_scribe_ui import controller, isolated  # noqa: F401
from tests.wx_session import patch_call_after

pytestmark = pytest.mark.usefixtures("wx_session_app")


class _Tab:
    def __init__(self, document: Any) -> None:
        self.document = document


class _Frame(ScribeMixin):
    """Just enough of MainFrame: tabs, status and speech."""

    def __init__(self, controller: Any) -> None:
        self._controller = controller
        self._document_tabs: list[_Tab] = [_Tab(Document(text="My own work"))]
        self.said: list[str] = []
        self.status: list[str] = []
        self.ran: list[str] = []
        self.frame = None

    def _scribe(self) -> Any:
        return self._controller

    def _create_document_tab(self, document: Any, select: bool = True) -> int:
        self._document_tabs.append(_Tab(document))
        return len(self._document_tabs) - 1

    def _select_tab(self, index: int) -> None:
        pass

    def _set_tab_page_text(self, index: int, title: str) -> None:
        pass

    def _set_status(self, text: str) -> None:
        self.status.append(text)

    def _announce(self, text: str) -> None:
        self.said.append(text)

    def read_all(self) -> None:
        self.ran.append("read_all")


@pytest.fixture
def world(controller: Any, isolated: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    import quill.io.docconvert as docconvert

    held: list[Any] = []
    parsed: list[Path] = []
    behaviour: dict[str, Any] = {"error": None}

    def background(work: Any, done: Any, failed: Any = None) -> None:
        def run() -> None:
            try:
                result = work()
            except Exception as error:  # noqa: BLE001 - delivered as the pool would
                failed(error)
                return
            done(result)

        held.append(run)

    def fake_convert(path: Path) -> Any:
        parsed.append(path)
        if behaviour["error"] is not None:
            raise behaviour["error"]
        return SimpleNamespace(text="Garden handbook\n\nIntro", tier="", warnings=[])

    monkeypatch.setattr(controller, "_background", background)
    monkeypatch.setattr(docconvert, "convert_document", fake_convert)
    monkeypatch.setattr(
        "quill.core.import_convert.opened_sentence", lambda name, _outcome: f"{name} opened."
    )
    frame = _Frame(controller)
    controller.host = QuillScribeHost(frame)
    html = isolated / "Garden.html"
    html.write_text("<h1>Garden</h1>", encoding="utf-8")
    job = q.Job(file_name="Garden.pdf", app="QUILL", outputs={"html": str(html)}, state=q.DONE)
    return SimpleNamespace(
        frame=frame, held=held, parsed=parsed, behaviour=behaviour, job=job, html=html
    )


def test_open_result_reads_off_the_ui_thread_and_speaks_when_the_tab_exists(
    controller: Any, world: Any
) -> None:
    assert controller.open_job_result(world.job) == ""
    assert world.parsed == [] and len(world.frame._document_tabs) == 1  # nothing read here
    assert world.frame.said == []
    world.held.pop()()
    assert world.parsed == [world.html]
    assert len(world.frame._document_tabs) == 2
    assert world.frame._document_tabs[1].document.text.startswith("Garden handbook")
    assert world.frame.said == ["The accessible HTML is open in a new tab."]


def test_a_file_that_cannot_be_read_is_one_sentence_and_no_tab(controller: Any, world: Any) -> None:
    world.behaviour["error"] = ValueError("not a document")
    controller.open_job_result(world.job)
    world.held.pop()()
    assert world.frame.said == [
        "Scribe for Documents made Garden.html, but QUILL could not read it: not a document"
    ]
    assert len(world.frame._document_tabs) == 1
    assert world.frame._document_tabs[0].document.text == "My own work"


def test_a_second_open_while_the_first_is_read_is_ignored(controller: Any, world: Any) -> None:
    controller.open_job_result(world.job)
    controller.open_job_result(world.job)
    assert len(world.held) == 1  # one read, not two
    assert world.frame.said == ["The accessible HTML is still opening."]
    world.held.pop()()
    assert len(world.frame._document_tabs) == 2
    assert world.frame.said[-1] == "The accessible HTML is open in a new tab."


def test_the_result_sentence_of_a_finished_job_waits_for_the_tab(
    controller: Any, world: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    options = controller.options()
    options.open_results = "yes"
    monkeypatch.setattr(controller, "options", lambda: options)
    monkeypatch.setattr(controller, "_may_open_now", lambda: True)
    told: list[str] = []
    monkeypatch.setattr(controller, "_tell", lambda _moment, text, **_k: told.append(text))
    controller._say_result(world.job, "")
    assert told == []  # not before the tab exists
    world.held.pop()()
    assert len(told) == 1 and "open in a new tab" in told[0]
    assert len(world.frame._document_tabs) == 2


def test_a_failed_read_goes_inside_the_one_result_sentence(
    controller: Any, world: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    options = controller.options()
    options.open_results = "yes"
    monkeypatch.setattr(controller, "options", lambda: options)
    monkeypatch.setattr(controller, "_may_open_now", lambda: True)
    told: list[str] = []
    monkeypatch.setattr(controller, "_tell", lambda _moment, text, **_k: told.append(text))
    world.behaviour["error"] = ValueError("broken")
    controller._say_result(world.job, "")
    world.held.pop()()
    assert len(told) == 1 and "could not read it: broken" in told[0]
    assert world.frame.said == []  # nothing said beside the one sentence
    assert len(world.frame._document_tabs) == 1


def test_a_next_step_runs_its_command_on_the_new_tab(
    controller: Any, world: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    patch_call_after(monkeypatch)
    step = controller.host._then(world.html, "read_all", world.job)
    step()
    assert world.frame.ran == []  # the tab is not there yet
    world.held.pop()()
    assert world.frame.ran == ["read_all"] and len(world.frame._document_tabs) == 2


def test_a_next_step_whose_file_cannot_be_read_says_so_and_runs_nothing(
    controller: Any, world: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    patch_call_after(monkeypatch)
    world.behaviour["error"] = ValueError("broken")
    controller.host._then(world.html, "read_all", world.job)()
    world.held.pop()()
    assert world.frame.ran == []
    assert world.frame.said == [
        "Scribe for Documents made Garden.html, but QUILL could not read it: broken"
    ]


def test_open_in_quill_from_my_scribe_documents_speaks_when_the_tab_exists(
    controller: Any, world: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.scribe.model import DocumentSummary
    from quill.ui import scribe_documents_dialog as module

    monkeypatch.setattr(module.wx, "CallLater", lambda _ms, fn, *a: fn(*a))
    monkeypatch.setattr(
        "quill.core.scribe.library.Library.files_for", lambda _self, _id: [("html", world.html)]
    )
    ended: list[int] = []
    stub = SimpleNamespace(_controller=controller, EndModal=ended.append)
    module.ScribeDocumentsDialog._open(stub, DocumentSummary(id="d1", title="Garden.pdf"))
    assert ended and world.frame.said == []  # the dialog closes; the read goes on
    world.held.pop()()
    assert world.frame.said == ["The accessible HTML is open in a new tab."]
