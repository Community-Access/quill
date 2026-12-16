"""Read Transcript from the product entry points with a mocked chooser and no network."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
import wx

from quill.core.transcription import reader_store
from quill.ui import transcript_reader_open as opening
from quill.ui import windows_dictation_commands as shared


@pytest.fixture
def local_file(tmp_path, monkeypatch):
    monkeypatch.setattr(reader_store, "_data_dir", lambda: tmp_path)
    path = tmp_path / "Lecture.srt"
    path.write_text(
        "1\n00:00:01,100 --> 00:00:05,300\nWelcome\n\n2\n00:00:07,000 --> 00:00:08,100\nEnd\n",
        encoding="utf-8",
    )
    picker = MagicMock()
    picker.__enter__.return_value = picker
    picker.GetPath.return_value = str(path)
    monkeypatch.setattr(wx, "FileDialog", lambda *args, **kwargs: picker)
    shown = []
    monkeypatch.setattr(
        opening,
        "TranscriptReader",
        lambda parent, **kwargs: SimpleNamespace(show=lambda: shown.append((parent, kwargs))),
    )
    return path, picker, shown


def test_cmd_read_transcript_in_lite_leaves_the_open_editor_alone(
    local_file, lite_window, monkeypatch
):
    path, picker, shown = local_file
    win = lite_window("my draft")
    modals = []
    monkeypatch.setattr(
        shared.WindowsDictationMixin,
        "_dictation_run_modal",
        lambda self, d, title: modals.append((d, title)) or wx.ID_OK,
    )
    win.cmd_read_transcript()
    assert modals == [(picker, "Read Transcript")]
    assert win.control.GetValue() == "my draft"
    [(parent, options)] = shown
    assert parent is win._dictation_parent()
    assert options["title"] == path.stem
    assert options["session"].time_at(options["session"].view.text.index("End")) == 7000
    assert callable(options["on_send_to_quill"])
    assert not reader_store.for_file(path, path.read_text()).path.exists()


def test_editor_file_picker_cancel_and_activate_use_the_same_handler(local_file):
    from quill.core.lite.commands_dictation import DICTATION_ROWS
    from quill.core.lite.parity import COMMAND_EQUIVALENTS
    from quill.ui.main_frame_windows_dictation import _ROWS, WindowsDictationCommandsMixin

    path, picker, shown = local_file
    host = WindowsDictationCommandsMixin.__new__(WindowsDictationCommandsMixin)
    host.frame = object()
    host._dictation_run_modal = MagicMock(side_effect=[wx.ID_CANCEL, wx.ID_OK])
    row = next(r for r in _ROWS if r[0] == "tools.read_transcript")
    lite = next(r for r in DICTATION_ROWS if r[3] == "cmd_read_transcript")
    assert lite[1] == row[1] and lite[3] == row[3]
    assert COMMAND_EQUIVALENTS[lite[3]] == row[0]
    getattr(host, row[3])()
    assert not shown and not picker.GetPath.called
    host.cmd_read_transcript()
    assert shown[0][0] is host.frame and shown[0][1]["title"] == path.stem
    assert callable(shown[0][1]["on_send_to_quill"])


def test_progress_reads_only_finished_jobs_without_launching_an_editor(local_file):
    from quill.core.work_progress import DONE, KIND_TRANSCRIPTION, RUNNING
    from quill.ui.work_progress_actions import ProgressActions

    path, _, shown = local_file
    speech = []
    host = SimpleNamespace(_dictation_say=speech.append)
    job = SimpleNamespace(
        kind=KIND_TRANSCRIPTION, state=RUNNING, progress=SimpleNamespace(output_path=str(path))
    )
    progress = SimpleNamespace(_host=host, selected=lambda: job)
    ProgressActions._read(progress)
    assert not shown and speech == ["Choose a finished transcript to read."]
    job.state = DONE
    ProgressActions._read(progress)
    assert len(shown) == 1 and shown[0][0] is progress
    path.unlink()
    ProgressActions._read(progress)
    assert len(shown) == 1
    assert speech == [
        "Choose a finished transcript to read.",
        "That transcript is no longer available.",
    ]


def test_saved_result_retains_phrases_through_a_name_edit(local_file):
    from quill.core.transcription.reader_source import from_file, save_result
    from quill.core.windows_dictation.file_transcript import FileTranscript, Paragraph, Phrase

    source, _, _ = local_file
    result = FileTranscript(
        (
            Paragraph(
                0,
                "One two",
                (Phrase(0, 3, "One", "Speaker 1"), Phrase(4, 6, "two", "Speaker 1")),
                "Speaker 1",
            ),
            Paragraph(10, "Other", speaker="Speaker 2"),
        ),
        15,
        2,
    )
    path = source.with_suffix(".txt")
    original = result.text()
    path.write_text(original)
    save_result(path, original, result, "Meeting")
    first = from_file(path)
    assert first.doc.meta.automatic and first.doc.meta.title == "Meeting"
    assert first.time_at(first.view.text.index("two")) == 4000
    first.rename("s1", "Sam")
    second = from_file(path)
    assert second.doc.display_name("s1") == "Sam" and second.cues == result.cues()
    assert path.read_text() == original
    assert "Sam" in second.export("vtt")


def test_file_export_override_keeps_the_readers_display(local_file, monkeypatch):
    from quill.core.transcription.reader_source import from_file
    from quill.ui import outcome_report
    from quill.ui import transcript_reader_save as saving

    path, picker, _ = local_file
    session = from_file(path)
    old = session.options
    target = path.with_suffix(".docx")
    picker.GetPath.return_value = str(target)
    picker.GetFilterIndex.return_value = list(saving.FORMATS).index("docx")
    answers = iter((None, 7))
    monkeypatch.setattr(saving, "choose", lambda *a, **kw: next(answers))
    monkeypatch.setattr(outcome_report, "keep_outcome", lambda *a, **kw: None)
    spoken = []

    def save():
        return saving.save_as(
            None, session, spoken.append, modal=lambda *a: wx.ID_OK, default="docx"
        )

    assert save() == "" and not target.exists()
    assert save() == str(target) and target.read_bytes().startswith(b"PK")
    from docx import Document

    body = "\n".join(p.text for p in Document(target).paragraphs)
    assert "Welcome" in body and "End" in body
    assert session.options == old and reader_store.load_options() == old
    assert len(spoken) == 1 and "Lecture.docx" in spoken[0]
    picker.SetFilterIndex.assert_called_with(list(saving.FORMATS).index("docx"))
