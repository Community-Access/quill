"""Attach Reference and Document Q&A read files off the UI thread (#3507, #3516).

The worker is a fake that runs only when the test says so, wrapped by the real
``run_off_thread`` so its stale-result and closed-dialog rules are the ones under
test. Nothing here reaches a provider or the network.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

import quill.ui.action_builder_dialog as builder_mod  # noqa: E402
import quill.ui.ai_document_qa_dialog as qa_mod  # noqa: E402
from quill.core.skill_store import SkillStore  # noqa: E402
from quill.ui import off_thread  # noqa: E402
from quill.ui.action_builder_dialog import ActionBuilderDialog  # noqa: E402
from quill.ui.ai_document_qa_dialog import AIDocumentQADialog  # noqa: E402


class _Worker:
    """Holds submitted jobs until the test runs them, in any order."""

    def __init__(self) -> None:
        self.jobs: list[tuple[str, Any, Any, Any]] = []

    def submit(self, name: str, fn: Any, *, on_success: Any, on_failure: Any) -> None:
        self.jobs.append((name, fn, on_success, on_failure))

    def run(self, index: int = 0) -> None:
        name, fn, ok, bad = self.jobs.pop(index)
        try:
            result = fn()
        except BaseException as error:  # noqa: BLE001 - handed to the failure path
            bad(name, error)
            return
        ok(name, result)


def _install(monkeypatch: pytest.MonkeyPatch, module: Any) -> _Worker:
    worker = _Worker()
    real = off_thread.run_off_thread

    def offload(work: Any, done: Any, **kwargs: Any) -> None:
        real(work, done, submit=worker.submit, call_after=lambda f, *a: f(*a), **kwargs)

    monkeypatch.setattr(module, "run_off_thread", offload)
    return worker


@pytest.fixture
def frame(wx_session_app: Any):  # noqa: ANN201
    window = wx.Frame(None)
    yield window
    window.Destroy()


# -- Attach Reference (#3507) --------------------------------------------------------


@pytest.fixture
def builder(frame: Any, tmp_path: Path):  # noqa: ANN201
    said: list[str] = []
    dialog = ActionBuilderDialog(frame, SkillStore(tmp_path / "skills"), announce_cb=said.append)
    dialog.said = said  # type: ignore[attr-defined]
    yield dialog
    if builder_mod.dialog_alive(dialog.dialog):
        dialog.close()


def _reads(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    read: list[Path] = []
    real = builder_mod.read_reference_text

    def spy(path: Path) -> str:
        read.append(path)
        return real(path)

    monkeypatch.setattr(builder_mod, "read_reference_text", spy)
    return read


def _file_dialog(chosen: Path | None) -> Any:
    """A stand-in for wx.FileDialog that answers with *chosen* (None: Cancel)."""

    class _Chooser:
        def __init__(self, *_args: Any, **_kwargs: Any) -> None:
            pass

        def __enter__(self) -> _Chooser:
            return self

        def __exit__(self, *_exc: object) -> None:
            return None

        def ShowModal(self) -> int:  # noqa: N802 - wx's name
            return wx.ID_OK if chosen is not None else wx.ID_CANCEL

        def GetPath(self) -> str:  # noqa: N802 - wx's name
            return str(chosen)

    return _Chooser


def test_the_attach_button_reads_the_file_off_the_ui_thread(
    builder: ActionBuilderDialog, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    worker = _install(monkeypatch, builder_mod)
    read = _reads(monkeypatch)
    ref = tmp_path / "agenda.md"
    ref.write_text("## Agenda\n- Decisions", encoding="utf-8")
    monkeypatch.setattr(builder_mod.wx, "FileDialog", _file_dialog(ref))

    builder._on_attach_reference(None)

    assert read == []  # nothing read in the button handler
    assert builder._status.GetLabel() == "Reading agenda.md..."
    worker.run()
    assert read == [ref]
    assert builder._reference_text == "## Agenda\n- Decisions"
    assert builder._ref_label.GetLabel() == "Reference attached: agenda.md"


def test_a_cancelled_file_choice_reads_nothing(
    builder: ActionBuilderDialog, monkeypatch: pytest.MonkeyPatch
) -> None:
    worker = _install(monkeypatch, builder_mod)
    monkeypatch.setattr(builder_mod.wx, "FileDialog", _file_dialog(None))
    builder._on_attach_reference(None)
    assert worker.jobs == []
    assert builder._reference_text == ""


def test_the_newest_attach_wins_whatever_order_the_reads_finish(
    builder: ActionBuilderDialog, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    worker = _install(monkeypatch, builder_mod)
    first, second = tmp_path / "first.md", tmp_path / "second.md"
    first.write_text("FIRST", encoding="utf-8")
    second.write_text("SECOND", encoding="utf-8")

    builder.attach_reference(first)
    builder.attach_reference(second)
    worker.run(1)  # the second finishes first
    worker.run(0)  # the first lands late and must not replace it

    assert builder._reference_text == "SECOND"
    assert builder._ref_label.GetLabel() == "Reference attached: second.md"


def test_a_failed_read_says_so_and_keeps_the_earlier_reference(
    builder: ActionBuilderDialog, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    worker = _install(monkeypatch, builder_mod)
    good = tmp_path / "good.md"
    good.write_text("KEEP", encoding="utf-8")
    builder.attach_reference(good)
    worker.run()

    def broken(_path: Path) -> str:
        raise OSError("the disk went away")

    monkeypatch.setattr(builder_mod, "read_reference_text", broken)
    builder.attach_reference(tmp_path / "bad.docx")
    worker.run()

    assert builder._reference_text == "KEEP"
    status = builder._status.GetLabel()
    assert status.startswith("Could not read bad.docx: the disk went away")
    assert status.endswith("The earlier reference is still attached.")
    assert builder.said[-1] == status  # type: ignore[attr-defined]


def test_an_empty_file_is_refused_not_attached(
    builder: ActionBuilderDialog, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    worker = _install(monkeypatch, builder_mod)
    empty = tmp_path / "empty.txt"
    empty.write_text("   \n", encoding="utf-8")
    builder.attach_reference(empty)
    worker.run()
    assert builder._reference_text == ""
    assert builder._status.GetLabel() == "Could not read any text from empty.txt."


def test_save_waits_for_a_reference_still_being_read(
    builder: ActionBuilderDialog, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    worker = _install(monkeypatch, builder_mod)
    ref = tmp_path / "style.md"
    ref.write_text("House style", encoding="utf-8")
    builder._name.SetValue("Styled")
    builder._instructions.SetValue("Rewrite in house style.")

    builder.attach_reference(ref)
    builder._on_save(None)
    assert builder.get_saved() is None
    assert builder._status.GetLabel() == "Still reading style.md. Save once it is attached."

    worker.run()
    builder._on_save(None)
    assert builder.get_saved() is not None


def test_a_read_finishing_after_the_dialog_closed_touches_nothing(
    builder: ActionBuilderDialog, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    worker = _install(monkeypatch, builder_mod)
    ref = tmp_path / "late.md"
    ref.write_text("LATE", encoding="utf-8")
    builder.attach_reference(ref)
    builder.close()
    worker.run()  # must not raise on a destroyed widget


def test_a_large_text_reference_is_read_only_up_to_its_cap(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    big = tmp_path / "big.txt"
    big.write_text("w" * (builder_mod._REFERENCE_CHAR_CAP * 40), encoding="utf-8")
    monkeypatch.setattr(Path, "read_text", lambda *_a, **_k: pytest.fail("the whole file was read"))
    assert len(builder_mod.read_reference_text(big)) == builder_mod._REFERENCE_CHAR_CAP


# -- Document Q&A (#3516) ------------------------------------------------------------


@pytest.fixture
def qa(frame: Any, monkeypatch: pytest.MonkeyPatch):  # noqa: ANN201
    spoken: list[str] = []
    monkeypatch.setattr(AIDocumentQADialog, "_announce_status", lambda _s, m: spoken.append(m))
    dialog = AIDocumentQADialog(
        frame,
        "The editor document.",
        "Editor",
        show_modal_dialog=lambda *_a, **_k: None,
        connection=object(),
        api_key="",
    )
    dialog.spoken = spoken  # type: ignore[attr-defined]
    yield dialog
    if qa_mod.dialog_alive(dialog.dialog):
        dialog.dialog.Destroy()


def _qa_reads(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    read: list[Path] = []

    def fake(path: Path) -> str:
        read.append(path)
        if path.name.startswith("bad"):
            raise ValueError(f"{path.name} is not a text document.")
        return f"Text of {path.name}."

    monkeypatch.setattr(qa_mod, "read_document_for_questions", fake)
    return read


def test_a_chosen_file_is_parsed_off_the_ui_thread(
    qa: AIDocumentQADialog, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    worker = _install(monkeypatch, qa_mod)
    read = _qa_reads(monkeypatch)

    qa._load_file(tmp_path / "report.pdf")
    assert read == []
    assert qa._context.document_text == "The editor document."
    assert qa.spoken[-1] == "Reading report.pdf..."  # type: ignore[attr-defined]

    worker.run()
    assert qa._context.document_text == "Text of report.pdf."
    assert qa.dialog.GetTitle() == "Document Q&A - report.pdf"
    assert qa.spoken[-1].startswith("Loaded report.pdf")  # type: ignore[attr-defined]


def test_a_question_waits_for_the_file_being_read(
    qa: AIDocumentQADialog, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    worker = _install(monkeypatch, qa_mod)
    _qa_reads(monkeypatch)
    asked: list[str] = []
    monkeypatch.setattr(qa._context, "ask", lambda q, *_a: asked.append(q))

    qa._load_file(tmp_path / "report.pdf")
    qa._question_ctrl.SetValue("What does it say?")
    qa._on_ask(None)

    assert asked == []  # not sent against the previous document
    assert qa._status_label.GetLabel() == "Still reading report.pdf. Ask when it is loaded."
    assert not qa._working
    worker.run()


def test_the_newest_file_wins_whatever_order_the_reads_finish(
    qa: AIDocumentQADialog, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    worker = _install(monkeypatch, qa_mod)
    _qa_reads(monkeypatch)
    qa._load_file(tmp_path / "first.pdf")
    qa._load_file(tmp_path / "second.pdf")
    worker.run(1)
    worker.run(0)
    assert qa._context.document_text == "Text of second.pdf."
    assert qa.dialog.GetTitle() == "Document Q&A - second.pdf"


def test_a_failed_read_says_which_document_questions_still_go_to(
    qa: AIDocumentQADialog, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    worker = _install(monkeypatch, qa_mod)
    _qa_reads(monkeypatch)
    qa._load_file(tmp_path / "bad.bin")
    worker.run()
    assert qa._context.document_text == "The editor document."
    said = qa.spoken[-1]  # type: ignore[attr-defined]
    assert said.startswith("Could not open bad.bin: bad.bin is not a text document.")
    assert said.endswith("Questions still go to Editor.")
    assert qa._loading == ""


def test_use_current_document_drops_a_file_still_being_read(
    qa: AIDocumentQADialog, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    worker = _install(monkeypatch, qa_mod)
    _qa_reads(monkeypatch)
    qa._load_file(tmp_path / "report.pdf")
    qa._on_use_editor(None)
    worker.run()
    assert qa._context.document_text == "The editor document."
    assert qa._loading == ""


def test_no_other_file_is_read_while_an_answer_is_on_its_way(
    qa: AIDocumentQADialog, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    worker = _install(monkeypatch, qa_mod)
    read = _qa_reads(monkeypatch)
    qa._working = True
    qa._load_file(tmp_path / "report.pdf")
    assert worker.jobs == [] and read == []
    assert qa.spoken[-1] == "Wait for the answer before choosing another document."  # type: ignore[attr-defined]


def test_a_file_finishing_after_the_dialog_closed_touches_nothing(
    qa: AIDocumentQADialog, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    worker = _install(monkeypatch, qa_mod)
    _qa_reads(monkeypatch)
    qa._load_file(tmp_path / "report.pdf")
    qa.dialog.Destroy()
    worker.run()  # must not raise on a destroyed widget


def test_use_current_document_restores_the_editor_text_after_a_browse(
    qa: AIDocumentQADialog, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    worker = _install(monkeypatch, qa_mod)
    _qa_reads(monkeypatch)
    qa._load_file(tmp_path / "report.pdf")
    worker.run()
    assert qa._context.document_text == "Text of report.pdf."

    qa._on_use_editor(None)

    assert qa._context.document_text == "The editor document."
    assert qa.dialog.GetTitle() == "Document Q&A - Editor"
    assert qa.spoken[-1].startswith("Using current document (20 characters)")  # type: ignore[attr-defined]


def test_use_current_document_does_not_claim_text_that_was_never_attached(
    wx_session_app: Any, frame: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    spoken: list[str] = []
    monkeypatch.setattr(AIDocumentQADialog, "_announce_status", lambda _s, m: spoken.append(m))
    dialog = AIDocumentQADialog(
        frame,
        "",
        "Editor",
        show_modal_dialog=lambda *_a, **_k: None,
        connection=object(),
        api_key="",
    )
    try:
        dialog._on_use_editor(None)
        assert spoken[-1].startswith("There is no current document text to use.")
        assert "Using current document" not in spoken[-1]
    finally:
        dialog.dialog.Destroy()
