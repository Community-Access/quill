"""Batch speech: one stop lifecycle (#2379) and an honest chapter review (#3602).

#2379: Cancel, Escape and the close box must all ask the run to stop the same
way, the progress window must not be destroyed while the work still posts to
it, and Cancel must stop a long document at its next audio chunk rather than
only between documents.

#3602: a chapter-review dialog that fails to open must end the wait and be
reported as a failure -- never as the person's deliberate cancel.
"""

from __future__ import annotations

import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
import wx

from tests.unit.ui.test_batch_speech_runner import (
    _cancel_test_frame,
    _FakeProgressDialog,
    _req,
)

# --- #2379: Cancel stops a document mid-way ----------------------------------------


def _patch_progress(monkeypatch: pytest.MonkeyPatch) -> None:
    import quill.ui.ai_transcribe_dialog as ai_transcribe_dialog

    _FakeProgressDialog.instances = []
    monkeypatch.setattr(ai_transcribe_dialog, "AIProgressDialog", _FakeProgressDialog)


def test_cancel_stops_the_document_in_flight_at_its_next_chunk(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.speech.document_speech as document_speech
    from quill.ui.batch_speech_runner import run_batch_export_to_speech

    (tmp_path / "a.md").write_text("# A\n\nFirst.\n", encoding="utf-8")
    (tmp_path / "b.md").write_text("# B\n\nSecond.\n", encoding="utf-8")
    _patch_progress(monkeypatch)
    chunks: list[int] = []
    started: list[str] = []
    staged_dirs: list[Path] = []

    def _fake_synth(src, staged, spec, opts, *, on_progress=None, **kw):
        started.append(src.name)
        staged_dirs.append(staged.parent)
        staged.parent.mkdir(parents=True, exist_ok=True)
        for part in range(1, 4):
            staged.write_bytes(b"partial")
            on_progress(part, 3)
            chunks.append(part)
            if part == 1:
                _FakeProgressDialog.instances[-1].on_cancel()  # Cancel mid-document
        raise AssertionError("the document should have stopped at its next chunk")

    monkeypatch.setattr(document_speech, "synthesize_document_to_chaptered_file", _fake_synth)
    import quill.ui.audio_studio as audio_studio

    monkeypatch.setattr(audio_studio, "show_audio_studio", lambda _f: _req(tmp_path))
    import quill.ui.batch_speech_runner as runner

    for name in ("_remember_sources", "_persist_choices", "_save_project_profile"):
        monkeypatch.setattr(runner, name, lambda *_a: None)
    frame = _cancel_test_frame()
    frame._set_status_quiet = lambda _m: None
    frame._announce = frame.announced.append

    run_batch_export_to_speech(frame)

    assert started == ["a.md"]  # b.md never started
    assert chunks == [1]  # the second chunk of a.md never ran
    assert not (tmp_path / "a.mp3").exists()  # nothing partial reached the output
    assert all(not d.exists() for d in staged_dirs)  # its scratch is gone
    assert frame.announced and frame.announced[0].startswith("Stopped after 0 of 2")
    assert _FakeProgressDialog.instances[0].kwargs.get("stay_open_until_done") is True
    log = next(tmp_path.glob("quill-batch-speech-*.log")).read_text(encoding="utf-8")
    assert "Cancelled during a.md" in log


def test_cancel_stops_separate_article_files_mid_document(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.speech.document_speech as document_speech
    from quill.ui.batch_speech_runner import _run

    (tmp_path / "a.md").write_text("# A\n\nFirst.\n", encoding="utf-8")
    (tmp_path / "b.md").write_text("# B\n\nSecond.\n", encoding="utf-8")
    _patch_progress(monkeypatch)
    started: list[str] = []

    def _fake_separate(src, out_dir, spec, opts, *, on_progress=None, **kw):
        started.append(src.name)
        on_progress(0, 2)
        _FakeProgressDialog.instances[-1].on_cancel()
        on_progress(1, 2)  # the next chunk: the run stops here
        raise AssertionError("the document should have stopped")

    monkeypatch.setattr(document_speech, "synthesize_document_to_separate_files", _fake_separate)
    frame = _cancel_test_frame()
    frame._announce = frame.announced.append

    _run(frame, _req(tmp_path, chapter_mode="separate"))

    assert started == ["a.md"]
    assert frame.announced[0].startswith("Stopped after 0 of 2")


def test_separate_files_forwards_progress_to_each_article(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The core passes the cancel check down to every article it assembles."""
    import quill.core.speech.document_speech as ds

    src = tmp_path / "doc.md"
    src.write_text("# One\n\nAlpha.\n\n# Two\n\nBeta.\n", encoding="utf-8")
    seen: list[object] = []

    def _fake_assemble(sections, out, synth, options, *, work_dir, on_progress=None, **kw):
        seen.append(on_progress)
        on_progress(1, 1)
        return SimpleNamespace(output_path=out)

    class _Stop(Exception):
        pass

    def _stop(*_a: object) -> None:
        if len(seen) == 2:
            raise _Stop

    monkeypatch.setattr(ds, "assemble_chaptered_audio", _fake_assemble)
    monkeypatch.setattr(ds, "make_synthesizer", lambda _spec: lambda _t, _o: None)
    spec = ds.SynthesisSpec(engine="sapi5")
    with pytest.raises(_Stop):
        ds.synthesize_document_to_separate_files(
            src,
            tmp_path / "out",
            spec,
            ds.ChapterAssembleOptions(output_format="wav"),
            work_dir=tmp_path / "w",
            on_progress=_stop,
        )
    assert seen == [_stop, _stop]  # stopped at the second article


# --- #2379: the progress window's close box joins Cancel and Escape ----------------


def test_close_box_while_working_asks_to_stop_and_keeps_the_window(wx_session_app) -> None:
    from quill.ui.ai_transcribe_dialog import AIProgressDialog

    frame = wx.Frame(None)
    cancelled: list[bool] = []
    progress = AIProgressDialog(
        frame,
        "Batch Export to Speech Audio",
        "Preparing...",
        on_cancel=lambda: cancelled.append(True),
        stay_open_until_done=True,
    )
    progress.dialog.Close()  # the close box / Alt+F4
    assert cancelled == [True]
    assert progress.dialog  # still alive: the worker may still post to it
    btn = progress._cancel_btn  # Escape is routed to this button (ID_CANCEL)
    btn.Command(wx.CommandEvent(wx.wxEVT_COMMAND_BUTTON_CLICKED, btn.GetId()))
    progress.dialog.Close()
    assert cancelled == [True]  # asked to stop once, however it was asked
    assert progress.dialog
    progress.set_progress(40, "late update")  # a worker post still lands safely
    wx_session_app.ProcessPendingEvents()
    progress.close()  # the work stopped: now the window goes
    wx_session_app.ProcessPendingEvents()
    wx.Yield()
    assert not progress.dialog
    frame.Destroy()


def test_close_box_after_the_work_finished_closes_normally(wx_session_app) -> None:
    from quill.ui.ai_transcribe_dialog import AIProgressDialog

    frame = wx.Frame(None)
    cancelled: list[bool] = []
    progress = AIProgressDialog(
        frame,
        "Batch Export to Speech Audio",
        "Preparing...",
        on_cancel=lambda: cancelled.append(True),
        stay_open_until_done=True,
    )
    progress.switch_to_ok("Done.")
    wx_session_app.ProcessPendingEvents()
    progress.dialog.Close()
    wx.Yield()
    assert cancelled == []
    assert not progress.dialog
    frame.Destroy()


# --- #3602: a chapter-review error is a failure, and the wait ends -------------------


def test_chapter_review_error_raises_instead_of_reading_as_cancel(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.ui.audiobook_chapter_editor_dialog as editor
    from quill.ui.batch_speech_runner import _ChapterReviewFailed, _prompt_chapter_plan_sync

    def _broken(*_a, **_k):
        raise RuntimeError("editor exploded")

    monkeypatch.setattr(editor, "ChapterEditorDialog", _broken)
    frame = SimpleNamespace(
        frame=None,
        _wx=SimpleNamespace(CallAfter=lambda fn, *a: fn(*a)),
        _show_modal_dialog=lambda *_a, **_k: None,
    )
    with pytest.raises(_ChapterReviewFailed, match="editor exploded"):
        _prompt_chapter_plan_sync(frame, [tmp_path / "01.wav"])


def test_chapter_review_wait_ends_when_the_ui_cannot_take_it(tmp_path: Path) -> None:
    from quill.ui.batch_speech_runner import _ChapterReviewFailed, _prompt_chapter_plan_sync

    def _no_ui(*_a, **_k):
        raise RuntimeError("no application")

    frame = SimpleNamespace(frame=None, _wx=SimpleNamespace(CallAfter=_no_ui))
    with pytest.raises(_ChapterReviewFailed, match="no application"):
        _prompt_chapter_plan_sync(frame, [tmp_path / "01.wav"])


def test_chapter_review_wait_ends_when_the_run_is_cancelled(tmp_path: Path) -> None:
    from quill.ui.batch_speech_runner import _prompt_chapter_plan_sync

    cancel = threading.Event()
    cancel.set()
    # CallAfter accepts the dialog but it never runs (the UI is busy or closing).
    frame = SimpleNamespace(frame=None, _wx=SimpleNamespace(CallAfter=lambda fn, *a: None))
    assert _prompt_chapter_plan_sync(frame, [tmp_path / "01.wav"], cancel) is None


def test_run_reports_a_chapter_review_error_as_a_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.ui.audio_studio.run_result as run_result
    import quill.ui.audiobook_chapter_editor_dialog as editor
    from quill.ui.batch_speech_runner import _run

    (tmp_path / "01 Opening.wav").write_bytes(b"RIFF")
    _patch_progress(monkeypatch)

    def _broken(*_a, **_k):
        raise RuntimeError("editor exploded")

    monkeypatch.setattr(editor, "ChapterEditorDialog", _broken)
    reports: list[tuple[str, bool]] = []
    monkeypatch.setattr(
        run_result, "report_run", lambda _f, said, **kw: reports.append((said, kw["problem"]))
    )
    frame = _cancel_test_frame()
    frame._show_modal_dialog = lambda *_a, **_k: None

    _run(frame, _req(tmp_path, make_book=True, book_format="m4b"))

    assert len(reports) == 1
    said, problem = reports[0]
    assert problem
    assert "cancelled" not in said.lower()
    log = next(tmp_path.glob("quill-batch-speech-*.log")).read_text(encoding="utf-8")
    assert "audiobook failed: the chapter review could not open: editor exploded" in log
    assert "cancelled at chapter review" not in log
