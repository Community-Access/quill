"""Braille translation waits on the liblouis worker off the UI thread (#4706 row 3).

Translate, Translate Selection, Back-Translate, Back-Translate (Auto-Detect)
and Convert BRF File: each returns before the worker has been asked anything,
and each then says and does exactly what it did when it ran in the handler.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

import quill.core.braille_detect as braille_detect
import quill.core.braille_worker_client as worker
from quill.ui.main_frame import MainFrame

ID_OK = 5100


class _Tasks:
    """A task manager that runs nothing until the test says so."""

    def __init__(self) -> None:
        self.jobs: list[tuple[str, Any, Any, Any]] = []

    def submit(self, name: str, func: Any, *, on_success=None, on_failure=None, **_kw: Any):
        self.jobs.append((name, func, on_success, on_failure))

    def finish(self) -> str:
        name, func, on_success, on_failure = self.jobs.pop(0)
        try:
            result = func(cancellation_token=None, operation_id=name, progress_callback=None)
        except Exception as error:  # noqa: BLE001 - delivered as the manager does
            on_failure(name, error)
            return name
        on_success(name, result)
        return name


class _Editor:
    def __init__(self, text: str = "hello", selection: str = "") -> None:
        self._text = text
        self._selection = selection

    def GetValue(self) -> str:
        return self._text

    def GetStringSelection(self) -> str:
        return self._selection


class _FileDialog:
    path = ""

    def __init__(self, *_a: Any, **_k: Any) -> None:
        pass

    def __enter__(self) -> _FileDialog:
        return self

    def __exit__(self, *_a: Any) -> None:
        return None

    def GetPath(self) -> str:
        return type(self).path


def _frame(text: str = "hello world", selection: str = "") -> MainFrame:
    frame = MainFrame.__new__(MainFrame)
    frame._wx = SimpleNamespace(  # type: ignore[attr-defined]
        ICON_ERROR=1, OK=2, ID_OK=ID_OK, FD_OPEN=1, FD_FILE_MUST_EXIST=2, FileDialog=_FileDialog
    )
    frame.frame = object()
    frame._task_manager = _Tasks()
    frame.said: list[str] = []  # type: ignore[attr-defined, misc]
    frame.boxes: list[tuple[str, str]] = []  # type: ignore[attr-defined, misc]
    frame.opened: list[str] = []  # type: ignore[attr-defined, misc]
    frame._announce = lambda m: frame.said.append(m)  # type: ignore[method-assign]
    frame._show_message_box = lambda m, t, _s=0: frame.boxes.append((m, t))  # type: ignore[method-assign]
    frame._show_modal_dialog = lambda _d, _t: ID_OK  # type: ignore[method-assign]
    frame._create_document_tab = (  # type: ignore[method-assign]
        lambda doc, select=True: frame.opened.append(doc.text)
    )
    frame.editor = _Editor(text, selection)
    return frame


@pytest.fixture
def louis(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """A fake liblouis worker and detector that record what they were asked."""
    calls: dict[str, Any] = {"forward": [], "back": [], "detect": []}

    def forward(text: str, table: str = "", **_k: Any) -> str:
        calls["forward"].append((text, table))
        return ",hello _w\x0c"

    def back(text: str, table: str = "", **_k: Any) -> str:
        calls["back"].append((text, table))
        return "hello world again"

    def detect(text: str, **_k: Any) -> Any:
        calls["detect"].append(text)
        return SimpleNamespace(table="en-us-g2", label="EBAE Grade 2")

    monkeypatch.setattr(worker, "forward_translate", forward)
    monkeypatch.setattr(worker, "back_translate", back)
    monkeypatch.setattr(braille_detect, "detect_braille_table", detect)
    return calls


# One row per forward command: the handler, the table, the sentence.
_FORWARD = [
    (lambda f: f.translate_to_ueb_g2(), "en-ueb-g2", "Translated to UEB G2. 1 braille pages."),
    (lambda f: f.translate_to_ueb_g1(), "en-ueb-g1", "Translated to UEB G1. 1 braille pages."),
    (
        lambda f: f.translate_to_standard_g2(),
        "en-us-g2",
        "Translated to Standard American Grade 2. 1 braille pages.",
    ),
    (
        lambda f: f.translate_to_standard_g1(),
        "en-us-g1",
        "Translated to Standard American Grade 1. 1 braille pages.",
    ),
]


@pytest.mark.parametrize(("command", "table", "sentence"), _FORWARD)
def test_translate_returns_first_then_opens_the_tab_and_says_so(
    louis, monkeypatch, command, table, sentence
) -> None:
    frame = _frame("hello world")
    monkeypatch.setattr(frame, "_brf_page_count", lambda _text: 1)

    command(frame)

    assert louis["forward"] == [], "liblouis must not be asked on the UI thread"
    assert frame.opened == []
    assert frame.said == ["Translating to braille..."]

    frame._task_manager.finish()

    assert louis["forward"] == [("hello world", table)]
    assert frame.opened == [",hello _w\x0c"]
    assert frame.said[-1] == sentence
    assert frame.boxes == []


def test_translate_selection_sends_only_the_selection(louis, monkeypatch) -> None:
    frame = _frame("whole document", selection="just this")
    monkeypatch.setattr(frame, "_brf_page_count", lambda _text: 2)

    frame.translate_selection_to_ueb()
    assert louis["forward"] == []
    frame._task_manager.finish()

    assert louis["forward"] == [("just this", "en-ueb-g2")]
    assert frame.said[-1] == "Translated selection to UEB G2. 2 braille pages."
    assert frame.opened == [",hello _w\x0c"]


def test_translate_selection_with_nothing_selected_starts_no_work(louis) -> None:
    frame = _frame("whole document", selection="")

    frame.translate_selection_to_ueb()

    assert frame.said == ["Nothing to translate."]
    assert frame._task_manager.jobs == []


def test_back_translate_returns_first_then_opens_the_draft(louis) -> None:
    frame = _frame(",whole _docu;t", selection=",sel")

    frame.back_translate_ueb()

    assert louis["back"] == [], "liblouis must not be asked on the UI thread"
    assert frame.said == ["Translating braille to text..."]

    frame._task_manager.finish()

    assert louis["back"] == [(",sel", "en-ueb-g2")]
    assert frame.opened == ["hello world again"]
    assert frame.said[-1] == (
        "Back-translation draft from selection. 3 words. Review against the BRF."
    )


def test_auto_back_translate_detects_and_translates_off_the_ui_thread(louis) -> None:
    frame = _frame(",whole _docu;t")

    frame.back_translate_auto()

    assert louis["detect"] == [] and louis["back"] == []
    assert frame.said == ["Detecting braille code..."]

    assert frame._task_manager.finish() == "braille-detect"
    assert louis["detect"] == [",whole _docu;t"]
    assert louis["back"] == [], "the translation is a second worker job, not a UI-thread call"

    assert frame._task_manager.finish() == "braille-translate"
    assert louis["back"] == [(",whole _docu;t", "en-us-g2")]
    assert frame.opened == ["hello world again"]
    assert frame.said == [
        "Detecting braille code...",
        "Detected EBAE Grade 2. Back-translation draft from document: 3 words. "
        "Use Save As to export it as Markdown, HTML, Word, or plain text.",
    ]


def test_auto_back_translate_detection_failure_is_spoken_and_shown(louis, monkeypatch) -> None:
    error = worker.WorkerError("liblouis is not installed")

    def boom(_text: str, **_k: Any) -> Any:
        raise error

    monkeypatch.setattr(braille_detect, "detect_braille_table", boom)
    frame = _frame(",whole _docu;t")

    frame.back_translate_auto()
    frame._task_manager.finish()

    message = f"Could not detect the braille code: {error}"
    assert frame.said[-1] == message
    assert frame.boxes == [(message, "Braille Translation")]
    assert frame._task_manager.jobs == [] and frame.opened == []


def test_convert_brf_file_reads_detects_and_translates_off_the_ui_thread(louis, tmp_path) -> None:
    source = tmp_path / "book.brf"
    source.write_text(",! book", encoding="utf-8")
    _FileDialog.path = str(source)
    frame = _frame("the open document is not the source")
    read: list[Path] = []
    real_read = Path.read_text

    def spy(self: Path, *a: Any, **k: Any) -> str:
        read.append(self)
        return real_read(self, *a, **k)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(Path, "read_text", spy)
        frame.convert_brf_file()
        assert source not in read, "the file must not be read on the UI thread"
        assert frame.said == []

        assert frame._task_manager.finish() == "braille-read-brf"
    assert frame.said == ["Detecting braille code..."]
    assert frame._task_manager.finish() == "braille-detect"
    assert frame._task_manager.finish() == "braille-translate"

    assert louis["detect"] == [",! book"]
    assert louis["back"] == [(",! book", "en-us-g2")]
    assert frame.opened == ["hello world again"]
    assert frame.said[-1] == (
        "Converted book.brf. Detected EBAE Grade 2: 3 words. "
        "Use Save As to export it as Markdown, HTML, Word, or plain text."
    )


def test_convert_brf_file_that_cannot_be_read_says_why(louis, tmp_path) -> None:
    _FileDialog.path = str(tmp_path / "gone.brf")
    frame = _frame()

    frame.convert_brf_file()
    frame._task_manager.finish()

    assert frame.said[-1].startswith("Could not read gone.brf: ")
    assert frame.boxes == [(frame.said[-1], "Convert BRF File")]
    assert frame._task_manager.jobs == [] and louis["detect"] == []


def test_translation_failure_is_spoken_and_shown_and_opens_nothing(louis, monkeypatch) -> None:
    error = worker.WorkerError("liblouis is not installed")

    def boom(*_a: Any, **_k: Any) -> str:
        raise error

    monkeypatch.setattr(worker, "forward_translate", boom)
    frame = _frame("hello")

    frame.translate_to_ueb_g2()
    frame._task_manager.finish()

    assert frame.said[-1] == f"Translation failed: {error}"
    assert frame.boxes == [(f"Translation failed: {error}", "Braille Translation")]
    assert frame.opened == []


def test_an_empty_answer_is_a_failure_not_an_empty_tab(louis, monkeypatch) -> None:
    monkeypatch.setattr(worker, "forward_translate", lambda *_a, **_k: "")
    frame = _frame("hello")

    frame.translate_to_ueb_g2()
    frame._task_manager.finish()

    message = "Translation failed: the worker returned an empty result."
    assert frame.said[-1] == message
    assert frame.boxes == [(message, "Braille Translation")]
    assert frame.opened == []


def test_a_second_request_while_one_runs_is_refused_then_allowed(louis, monkeypatch) -> None:
    frame = _frame("hello world")
    monkeypatch.setattr(frame, "_brf_page_count", lambda _text: 1)
    frame.translate_to_ueb_g2()

    frame.back_translate_ueb()

    assert frame.said[-1] == "A braille translation is already running."
    assert len(frame._task_manager.jobs) == 1
    frame._task_manager.finish()
    assert len(frame.opened) == 1

    frame.back_translate_ueb()
    frame._task_manager.finish()
    assert len(frame.opened) == 2
