"""Import, Export, Export as HTML and the DAISY export leave the UI thread free.

#4706 rows 1 and 22. Each route is checked on its own, three ways: the command
returns before the slow work has run, a finished run says and does what it
always did (including where focus goes), and a failed run says why.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

import quill.ui.main_frame as mf
from quill.core.document import Document
from quill.ui.main_frame import MainFrame
from quill.ui.main_frame_review import ReviewToolsMixin

ID_OK = 5100
ICON_ERROR = 0x200
OK = 0x4


class _Tasks:
    """A task manager that runs nothing until the test says so."""

    def __init__(self) -> None:
        self.jobs: list[tuple[str, Any, Any, Any]] = []

    def submit(self, name: str, func: Any, *, on_success=None, on_failure=None, **_kw: Any):
        self.jobs.append((name, func, on_success, on_failure))

    def finish(self) -> None:
        name, func, on_success, on_failure = self.jobs.pop(0)
        try:
            result = func(cancellation_token=None, operation_id=name, progress_callback=None)
        except Exception as error:  # noqa: BLE001 - delivered as the manager does
            on_failure(name, error)
            return
        on_success(name, result)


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


class _Editor:
    def __init__(self, text: str = "") -> None:
        self.text = text
        self.focused = 0

    def GetValue(self) -> str:
        return self.text

    def SetFocus(self) -> None:
        self.focused += 1


def _frame(monkeypatch: pytest.MonkeyPatch, chosen: Path) -> MainFrame:
    monkeypatch.setattr(mf, "get_external_tool_status", lambda _n: SimpleNamespace(installed=True))
    _FileDialog.path = str(chosen)
    frame = MainFrame.__new__(MainFrame)
    frame.queued: list[Any] = []  # type: ignore[attr-defined, misc]
    frame._wx = SimpleNamespace(
        FileDialog=_FileDialog,
        ID_OK=ID_OK,
        YES=2,
        ID_YES=5103,
        FD_OPEN=1,
        FD_SAVE=2,
        FD_FILE_MUST_EXIST=4,
        FD_OVERWRITE_PROMPT=8,
        ICON_ERROR=ICON_ERROR,
        ICON_INFORMATION=0x800,
        ICON_QUESTION=0x400,
        YES_NO=0xA,
        NO_DEFAULT=0x80,
        OK=OK,
        CallAfter=lambda fn, *a: frame.queued.append(fn),  # type: ignore[attr-defined]
    )
    frame.frame = object()
    frame._task_manager = _Tasks()
    frame.said: list[str] = []  # type: ignore[attr-defined, misc]
    frame.boxes: list[tuple[str, str, int]] = []  # type: ignore[attr-defined, misc]
    frame.tabs: list[Document] = []  # type: ignore[attr-defined, misc]
    frame.written: list[tuple[str, str, Path]] = []  # type: ignore[attr-defined, misc]
    frame.recent: list[Path] = []  # type: ignore[attr-defined, misc]
    frame.editor = _Editor("# Title\n\nBody\n")
    frame._show_modal_dialog = lambda _d, _t: ID_OK  # type: ignore[method-assign]
    frame._file_dialog_default_dir = lambda: ""  # type: ignore[method-assign]
    frame._set_status = lambda m: frame.said.append(m)  # type: ignore[method-assign]
    frame._set_status_quiet = lambda m: frame.said.append(f"(quiet) {m}")  # type: ignore[method-assign]
    frame._announce = lambda m: frame.said.append(m)  # type: ignore[method-assign]
    frame._record_recent = lambda p: frame.recent.append(p)  # type: ignore[method-assign]
    frame._suggested_save_basename = lambda _d="Untitled": "Report"  # type: ignore[method-assign]

    def _box(message: str, caption: str, style: int) -> int:
        frame.boxes.append((message, caption, style))
        return OK

    def _new_tab(document: Document, *, select: bool) -> None:
        assert select is True
        frame.tabs.append(document)
        frame.editor = _Editor(document.text)  # the new tab's own editor

    def _report(action: str, done: str, path: Path, **_k: Any) -> None:
        frame.written.append((action, done, path))

    frame._show_message_box = _box  # type: ignore[method-assign]
    frame._create_document_tab = _new_tab  # type: ignore[method-assign]
    frame._report_written = _report  # type: ignore[method-assign]
    return frame


# ---------------------------------------------------------------- import --


def _patch_import(monkeypatch: pytest.MonkeyPatch, outcome: Any) -> list[tuple[Any, ...]]:
    calls: list[tuple[Any, ...]] = []

    def fake(source: Path, to_format: str, *, from_format: str) -> Any:
        calls.append((source, to_format, from_format))
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr("quill.io.pandoc.convert_document_with_pandoc", fake)
    return calls


def test_import_returns_before_pandoc_has_run(monkeypatch, tmp_path) -> None:
    frame = _frame(monkeypatch, tmp_path / "letter.docx")
    calls = _patch_import(monkeypatch, SimpleNamespace(text="Dear all\n"))

    frame.import_document("docx")

    assert calls == [], "Pandoc must not run on the UI thread"
    assert frame.said == ["Importing letter.docx via Pandoc..."]
    assert frame.tabs == []
    assert [job[0] for job in frame._task_manager.jobs] == ["pandoc-import"]


def test_import_finished_opens_the_tab_says_so_and_focuses_it(monkeypatch, tmp_path) -> None:
    source = tmp_path / "letter.docx"
    frame = _frame(monkeypatch, source)
    before = frame.editor
    calls = _patch_import(monkeypatch, SimpleNamespace(text="Dear all\n"))
    frame.import_document("docx")

    frame._task_manager.finish()

    assert calls == [(source, "markdown", "docx")]
    assert [doc.text for doc in frame.tabs] == ["Dear all\n"]
    assert frame.tabs[0].modified is True and frame.tabs[0].path is None
    assert frame.recent == [source]
    assert frame.said[1:] == ["(quiet) Imported letter.docx", "Imported letter.docx as Markdown."]
    # Focus: queued for the new tab's editor, never the one that was in front.
    assert len(frame.queued) == 1
    frame.queued[0]()
    assert frame.editor.focused == 1 and before.focused == 0
    assert frame.boxes == []


def test_import_failure_says_why_and_opens_nothing(monkeypatch, tmp_path) -> None:
    from quill.io.pandoc import PandocConversionError

    frame = _frame(monkeypatch, tmp_path / "letter.docx")
    error = PandocConversionError("not a Word file")
    _patch_import(monkeypatch, error)
    frame.import_document("docx")

    frame._task_manager.finish()

    assert frame.boxes == [(f"Pandoc import failed: {error}", "Import", ICON_ERROR | OK)]
    assert "not a Word file" in frame.boxes[0][0]
    assert frame.said[-1] == "Pandoc import failed"
    assert frame.tabs == [] and frame.queued == [], "a failed import moves no focus"


# ---------------------------------------------------------------- export --


def _patch_export(monkeypatch: pytest.MonkeyPatch, error: Exception | None = None) -> list[Any]:
    calls: list[Any] = []

    def fake(source: Path, target: Path, *, from_format: str, to_format: str) -> Path:
        calls.append((Path(source), Path(target), from_format, to_format))
        if error is not None:
            raise error
        return target

    monkeypatch.setattr("quill.io.pandoc.convert_file_with_pandoc", fake)
    return calls


def _saved_document(tmp_path: Path, name: str = "report.md") -> Document:
    path = tmp_path / name
    path.write_text("# Title\n\nBody\n", encoding="utf-8")
    return Document(text="# Title\n\nBody\n", path=path, modified=False)


def _prompt(monkeypatch: pytest.MonkeyPatch, answer: bool) -> list[str]:
    asked: list[str] = []

    def fake(_parent: Any, *, output_path: str, target_format: str, show_modal_fn: Any) -> bool:
        asked.append(f"{output_path}:{target_format}")
        return answer

    monkeypatch.setattr("quill.ui.single_convert_dialog.prompt_open_in_new_window", fake)
    return asked


def test_export_returns_before_pandoc_has_run(monkeypatch, tmp_path) -> None:
    target = tmp_path / "out" / "report.docx"
    frame = _frame(monkeypatch, target)
    frame.document = _saved_document(tmp_path)
    calls = _patch_export(monkeypatch)
    asked = _prompt(monkeypatch, False)

    frame.export_document("docx")

    assert calls == [] and asked == [], "Pandoc must not run on the UI thread"
    assert frame.said == ["Exporting to report.docx via Pandoc..."]
    assert [job[0] for job in frame._task_manager.jobs] == ["pandoc-export"]


def test_export_finished_reports_the_file_and_asks_to_open_it(monkeypatch, tmp_path) -> None:
    target = tmp_path / "report.docx"
    frame = _frame(monkeypatch, target)
    asked_of = _saved_document(tmp_path)
    frame.document = asked_of
    calls = _patch_export(monkeypatch)
    asked = _prompt(monkeypatch, False)
    frame.export_document("docx")
    # The user moves to another tab while Pandoc works.
    frame.document = _saved_document(tmp_path, "other.md")
    editor = frame.editor

    frame._task_manager.finish()

    assert calls == [(asked_of.path, target, "gfm+hard_line_breaks", "docx")], (
        "the document that asked is the one exported"
    )
    assert frame.written == [("Export", "Exported", target)]
    assert frame.recent == [target]
    assert asked == ["report.docx:docx"]
    assert frame.said[-1] == f"Exported to {target}"
    assert editor.focused == 0 and frame.queued == [], "a declined export moves no focus"


def test_export_finished_opens_the_file_when_asked(monkeypatch, tmp_path) -> None:
    target = tmp_path / "report.md"
    frame = _frame(monkeypatch, target)
    frame.document = _saved_document(tmp_path, "source.md")
    _patch_export(monkeypatch)
    _prompt(monkeypatch, True)
    opened: list[Path] = []
    frame.open_file = lambda path=None: opened.append(path)  # type: ignore[method-assign]
    frame.export_document("markdown")

    frame._task_manager.finish()

    assert opened == [target]
    assert frame.written == [("Export", "Exported", target)]


def test_export_failure_says_why_and_asks_nothing(monkeypatch, tmp_path) -> None:
    from quill.io.pandoc import PandocConversionError

    target = tmp_path / "report.pdf"
    frame = _frame(monkeypatch, target)
    frame.document = _saved_document(tmp_path)
    error = PandocConversionError("no PDF engine")
    _patch_export(monkeypatch, error)
    asked = _prompt(monkeypatch, True)
    frame.export_document("pdf")

    frame._task_manager.finish()

    assert frame.boxes == [(f"Pandoc export failed: {error}", "Export", ICON_ERROR | OK)]
    assert "no PDF engine" in frame.boxes[0][0]
    assert frame.said[-1] == "Pandoc export failed"
    assert frame.written == [] and frame.recent == [] and asked == []


# ----------------------------------------------------------------- DAISY --


def _patch_daisy(monkeypatch: pytest.MonkeyPatch, error: Exception | None = None) -> list[Any]:
    calls: list[Any] = []

    def fake(text: str, book_dir: Path, *, title: str) -> None:
        calls.append((text, Path(book_dir), title))
        if error is not None:
            raise error

    monkeypatch.setattr("quill.io.daisy.write_daisy_textonly", fake)
    return calls


def test_daisy_export_returns_before_the_book_is_written(monkeypatch, tmp_path) -> None:
    frame = _frame(monkeypatch, tmp_path / "Report (DAISY)")
    frame.document = Document(text="x", path=None)
    calls = _patch_daisy(monkeypatch)

    frame.export_daisy()

    assert calls == [], "the book must not be written on the UI thread"
    assert frame.said == ["Exporting the DAISY talking book to Report (DAISY)..."]
    assert [job[0] for job in frame._task_manager.jobs] == ["daisy-export"]


def test_daisy_export_writes_the_text_it_was_asked_about(monkeypatch, tmp_path) -> None:
    from quill.io.daisy import NCC_FILENAME

    book = tmp_path / "Report (DAISY)"
    frame = _frame(monkeypatch, book)
    frame.document = Document(text="x", path=None)
    calls = _patch_daisy(monkeypatch)
    frame.export_daisy()
    editor = frame.editor
    editor.text = "typed after the export started"

    frame._task_manager.finish()

    assert calls == [("# Title\n\nBody\n", book, "Report")]
    assert frame.written == [("Export", "Exported the DAISY talking book", book)]
    assert frame.said[-1] == f"Exported DAISY talking book to {book / NCC_FILENAME}"
    assert editor.focused == 0 and frame.queued == [] and frame.boxes == []


def test_daisy_export_failure_says_why(monkeypatch, tmp_path) -> None:
    frame = _frame(monkeypatch, tmp_path / "Report (DAISY)")
    frame.document = Document(text="x", path=None)
    _patch_daisy(monkeypatch, OSError("disk full"))
    frame.export_daisy()

    frame._task_manager.finish()

    assert frame.boxes == [("DAISY export failed: disk full", "Export", ICON_ERROR | OK)]
    assert frame.said[-1] == "DAISY export failed"
    assert frame.written == []


# --------------------------------------------------------- Export as HTML --


class _HtmlHost(ReviewToolsMixin):
    """The slice of MainFrame the shared Export as HTML command touches."""

    def __init__(self, text: str, path: Path) -> None:
        self.editor = _Editor(text)
        self.document = SimpleNamespace(path=str(path))
        self.settings = SimpleNamespace(spellcheck_language="en_GB")
        self.frame = None
        self._task_manager = _Tasks()
        self.said: list[str] = []

    def _effective_markup_kind(self) -> str:
        return "markdown"

    def _suggested_save_basename(self, _default: str) -> str:
        return "Plan"

    def _set_status(self, message: str) -> None:
        self.said.append(message)

    def _show_modal_dialog(self, _dialog: Any, _title: str) -> int:
        import wx

        return wx.ID_OK


def _html_host(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, error: Exception | None = None):
    import wx

    target = tmp_path / "plan.html"
    _FileDialog.path = str(target)
    monkeypatch.setattr(wx, "FileDialog", _FileDialog)
    monkeypatch.setattr(
        "quill.core.external_tools.get_external_tool_status",
        lambda _n: SimpleNamespace(installed=True, version="pandoc 3.1.9"),
    )
    seen: dict[str, Any] = {}

    def fake(source: Path, out: Path, **kwargs: Any) -> Path:
        seen["args"] = kwargs["extra_args"]
        if error is not None:
            raise error
        out.write_text("<html></html>", encoding="utf-8")
        return out

    monkeypatch.setattr("quill.io.pandoc.convert_file_with_pandoc", fake)
    host = _HtmlHost("# Plan\n\nText\n", tmp_path / "notes" / "plan.md")
    return host, target, seen


def test_export_as_html_returns_before_pandoc_has_run(wx_session_app, monkeypatch, tmp_path):
    host, target, seen = _html_host(monkeypatch, tmp_path)

    host.cmd_export_html()

    assert seen == {} and not target.exists(), "Pandoc must not run on the UI thread"
    assert host.said == ["Exporting to plan.html..."]
    assert [job[0] for job in host._task_manager.jobs] == ["export-html"]


def test_export_as_html_finished_says_where_and_uses_what_it_was_asked_about(
    wx_session_app, monkeypatch, tmp_path
):
    host, target, seen = _html_host(monkeypatch, tmp_path)
    host.cmd_export_html()
    # Another tab, another language, while the page is being written.
    host.document = SimpleNamespace(path=str(tmp_path / "elsewhere" / "other.md"))
    host.settings = SimpleNamespace(spellcheck_language="fr_FR")

    host._task_manager.finish()

    assert target.exists()
    assert "--metadata=lang:en-GB" in seen["args"]
    assert f"--resource-path={tmp_path / 'notes'}" in seen["args"]
    assert host.said[-1] == f"Exported to plan.html in {tmp_path.name}."
    assert host.editor.focused == 0, "an export moves no focus"


def test_export_as_html_failure_says_why(wx_session_app, monkeypatch, tmp_path):
    host, target, _seen = _html_host(monkeypatch, tmp_path, OSError("access denied"))

    host.cmd_export_html()
    host._task_manager.finish()

    assert host.said[-1] == "Could not export plan.html: access denied"
    assert not target.exists()


# ------------------------------------------------------------ the helper --


def test_a_result_nobody_wants_any_more_is_dropped() -> None:
    from quill.ui.background_route import run_off_ui_thread

    host = SimpleNamespace(_task_manager=_Tasks())
    seen: list[Any] = []
    wanted = [True]
    run_off_ui_thread(
        host, "x", lambda: 1, seen.append, seen.append, still_wanted=lambda: wanted[0]
    )
    wanted[0] = False

    host._task_manager.finish()

    assert seen == []


def test_without_a_task_manager_the_work_still_happens() -> None:
    from quill.ui.background_route import run_off_ui_thread

    done: list[Any] = []
    failed: list[Any] = []
    run_off_ui_thread(object(), "x", lambda: 7, done.append, failed.append)
    run_off_ui_thread(object(), "x", lambda: 1 / 0, done.append, failed.append)

    assert done == [7]
    assert len(failed) == 1 and isinstance(failed[0], ZeroDivisionError)
