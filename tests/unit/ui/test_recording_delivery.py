"""Activate actual Progress and notification targets with a synthetic editor."""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest

from quill.core import notification_targets, work_progress
from quill.core.transcription import reader_source, reader_store
from quill.core.transcription.recording_output import Episode
from quill.core.windows_dictation.file_queue import TranscriptionJob, TranscriptionQueue
from quill.core.windows_dictation.file_transcribe import FileJob, FileTranscript, Paragraph, Phrase
from quill.ui import transcript_reader_save
from quill.ui.transcribe_options import OutputChoice
from quill.ui.transcription_queue_host import save_transcript
from quill.ui.windows_dictation_transcribe import DictationTranscribeMixin
from quill.ui.work_progress_sources import WorkSource


class Control:
    editable = True

    def __init__(self, value=""):
        self.value = value
        self.selection = (0, 0)

    def GetSelection(self):
        return self.selection

    def GetRange(self, start, end):
        return self.value[start:end]

    def IsEditable(self):
        return self.editable

    def SetInsertionPoint(self, point):
        self.selection = (point, point)

    def WriteText(self, text):
        a, b = self.selection
        self.value = self.value[:a] + text + self.value[b:]
        self.SetInsertionPoint(a + len(text))


class Host(DictationTranscribeMixin):
    app_name = "QUILL"
    wrapper = None

    def __init__(self, folder):
        self.folder = folder
        self.control = Control("keep this. keep that.")
        self.control.selection = (0, 10)
        self.new = []
        self.said = []

    def _dictation_data_dir(self):
        return self.folder

    def _dictation_control(self):
        return self.control

    def _dictation_app_name(self):
        return self.app_name

    def _dictation_parent(self):
        return self

    def _dictation_run_modal(self, *args):
        raise AssertionError(args)

    def _host_rich_wrapper(self):
        return self.wrapper

    def _dictation_say(self, msg):
        self.said.append(msg)

    def _dictation_open_transcript_document(self):
        self.new.append(Control())
        return self, self.new[-1]


@pytest.fixture(autouse=True)
def isolate(tmp_path, monkeypatch):
    monkeypatch.setattr(reader_store, "_data_dir", lambda: tmp_path)


def _finished(host, destination, fmt="document"):
    from quill.core.windows_dictation import file_queue

    output = replace(
        OutputChoice.defaults(host.app_name).output,
        format=fmt,
        sections="none",
        timestamps="turn",
        show_speakers=False,
    )
    job = FileJob(host.folder / "talk", "offline", destination=destination, output=output)
    result = FileTranscript(
        (
            Paragraph(0, "Trees.", (Phrase(0, 1, "Trees.", "Speaker 1"),)),
            Paragraph(1, "Grass.", (Phrase(1, 2, "Grass.", "Speaker 2"),)),
        ),
        2,
        1,
    )
    text = result.text()
    identifier = save_transcript(host.folder, text)
    path = host.folder / "dictation" / "transcripts" / f"{identifier}.txt"
    reader_source.save_result(path, text, result, "🌱 Talk", job)
    row = TranscriptionJob(
        state=file_queue.DONE,
        destination=destination,
        source_path=str(job.path),
        app=host.app_name,
        output_id=identifier,
        output_path=str(path),
        output=output.to_mapping(),
    )
    TranscriptionQueue(host.folder).add([row])
    return row


def _activate(host, row, route):
    if route == "progress":
        item = SimpleNamespace(
            kind=work_progress.KIND_TRANSCRIPTION,
            state=work_progress.DONE,
            progress=SimpleNamespace(output_path=row.output_path),
        )
        assert WorkSource(host).open_result(item) == ""
    else:
        host.open_notification_target(notification_targets.for_transcript(row.output_id, row.id))


@pytest.mark.parametrize("route", ["notification", "progress"])
@pytest.mark.parametrize("app", ["QUILL", "QUILL Lite"])
def test_cursor_insertion_preserves_a_selection_and_the_following_words(tmp_path, route, app):
    host = Host(tmp_path)
    host.app_name = app
    row = _finished(host, "cursor")
    assert host.control.value == "keep this. keep that." and not host.new
    _activate(host, row, route)
    assert host.control.value.startswith("keep this.\n# 🌱 Talk\n")
    assert "(0:00) Trees." in host.control.value and "(0:01) Grass." in host.control.value
    assert "Speaker 1" not in host.control.value
    assert host.control.value.endswith(" keep that.") and not host.new


@pytest.mark.parametrize("route", ["notification", "progress"])
def test_read_only_and_different_apps_never_receive_cursor_insertions(tmp_path, route):
    host = Host(tmp_path)
    row = _finished(host, "cursor")
    host.control.editable = False
    _activate(host, row, route)
    assert "read-only" in host.said[-1] and not host.new
    host.control.editable = True
    host.app_name = "QUILL Lite"
    _activate(host, row, route)
    assert host.control.value == "keep this. keep that."
    assert len(host.new) == 1 and host.new[0].value.startswith("# 🌱 Talk")


def test_rich_heading_and_save_choice_on_activation(tmp_path, monkeypatch):
    host = Host(tmp_path)
    headings, saved = [], []
    host.wrapper = SimpleNamespace(set_heading_at=lambda *args: headings.append(args))
    monkeypatch.setattr(transcript_reader_save, "save_as", lambda *args, **kw: saved.append(kw))
    row = _finished(host, "new", "docx")
    assert not saved
    _activate(host, row, "progress")
    assert headings == [(0, 1)]
    assert host.new[0].value.startswith("🌱 Talk\n") and host.new[0].selection == (0, 0)
    assert saved[0]["default"] == "docx" and saved[0]["app"] == "QUILL"


def test_defaults_are_per_app_and_never_remember_cursor_or_episode(tmp_path):
    episode = Episode("show", "id", "Part", start_ms=6000, end_ms=9000)
    choices = {
        "QUILL": "document",
        "QUILL Lite": "document",
        "QUILL Transcribe": "docx",
        "QUILL Cast": "md",
    }

    def get(app):
        return OutputChoice.defaults(app, episode if app == "QUILL Cast" else None)

    for app, fmt in choices.items():
        assert get(app).output.format == fmt and get(app).output.timestamps == "headings"
    assert get("QUILL Cast").duration(300) == 3
    assert reader_store.remember_format("QUILL Cast", "vtt")
    assert reader_store.remember_format("QUILL Lite", "html")
    assert not reader_store.remember_format("QUILL", "../not-a-format")
    assert get("QUILL Cast").output.format == "vtt"
    assert get("QUILL Lite").output.format == "html" and get("QUILL Lite").destination == "new"
    assert get("QUILL").output.format == "document"
    assert get("QUILL Transcribe").output.format == "docx"
    assert "Part" not in reader_store._preferences_path().read_text(encoding="utf-8")


@pytest.mark.parametrize("rich", [True, False])
def test_document_keeps_reviewed_summary_and_lists_before_turns(tmp_path, rich):
    from pathlib import Path

    from quill.ui.recording_delivery import _document

    row = _finished(Host(tmp_path), "new")
    session = reader_source.from_file(Path(row.output_path))
    extras = replace(session.doc.extras, summary="A walk in the park.", actions=("Bring water.",))
    session.apply_outline(replace(session.doc, extras=extras))
    body, headings = _document(session, rich=rich)
    assert body.index("Summary") < body.index("A walk") < body.index("Trees.")
    assert body.index("Actions") < body.index("Bring water.") < body.index("Trees.")
    assert [level for _, level in headings] == [1, 2, 2]
    if rich:
        assert (
            body.encode("utf-16-le")[headings[2][0] * 2 :].decode("utf-16-le").startswith("Actions")
        )


def test_output_dialog_purpose_is_available_in_each_surface_catalogue():
    from quill.core import lite_surface_help
    from quill.core.podcasts import surface_help as cast
    from quill.core.transcribe import surface_help as transcribe
    from quill.ui.transcribe_options import TITLE

    for help_module in (cast, lite_surface_help, transcribe):
        assert "Alt+U" in help_module.purpose_for_title("Transcribe a Recording")
        assert "Escape" in help_module.purpose_for_title(TITLE)


@pytest.mark.parametrize("fmt", tuple(transcript_reader_save.FORMATS))
def test_progress_opens_the_chosen_format_and_saved_file_round_trips(tmp_path, monkeypatch, fmt):
    """Only the native file picker is a stand-in. Exercise Progress and real writers."""
    import wx

    from tests.docx_checks import assert_accessible_docx

    host = Host(tmp_path)
    job = _finished(host, "new", fmt)
    destination = tmp_path / f"result.{fmt}"
    seen = []

    class Picker:
        def __init__(self, parent, title, **kwargs):
            assert title == "Save Transcript As" and kwargs["defaultFile"].endswith("." + fmt)
            self.index = None

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def GetPath(self):
            return str(destination)

        def SetFilterIndex(self, index):
            self.index = index
            seen.append(tuple(transcript_reader_save.FORMATS)[index])

        def GetFilterIndex(self):
            return self.index

    monkeypatch.setattr(wx, "FileDialog", Picker)
    host._dictation_run_modal = lambda picker, title: wx.ID_OK
    monkeypatch.setattr(
        transcript_reader_save,
        "choose",
        lambda parent, title, prompt, labels, selected, **kwargs: selected,
    )
    _activate(host, job, "progress")
    assert seen == [fmt] and destination.is_file(), host.said
    assert reader_store.recording_format("QUILL", "document") == fmt
    if fmt == "docx":
        doc = assert_accessible_docx(destination)
        assert "Talk" in doc.core_properties.title
        assert any("Grass." in p.text for p in doc.paragraphs)
    elif fmt in ("srt", "vtt", "json"):
        reread = reader_source.from_file(destination)
        assert [c.text for c in reread.cues] == ["Trees.", "Grass."]
        assert [(c.start_ms, c.end_ms) for c in reread.cues] == [(0, 1000), (1000, 2000)]
    else:
        text = destination.read_text(encoding="utf-8")
        assert "Trees." in text and "Grass." in text
        if fmt == "html":
            assert "<h1" in text and 'lang="en' in text


@pytest.mark.parametrize("route", ["progress", "notification"])
@pytest.mark.parametrize(
    ("data", "hint"),
    [(b"unreadable\xff", "UTF-8"), (b"\x00", "readable text"), (b"x" * 65, "32 MB")],
)
def test_damaged_result_cannot_insert_stale_speech_into_the_editor(
    tmp_path, monkeypatch, route, data, hint
):
    from pathlib import Path

    host = Host(tmp_path)
    row = _finished(host, "cursor")
    path = Path(row.output_path)
    path.write_bytes(data)
    before = {p.name: p.read_bytes() for p in path.parent.iterdir()}
    monkeypatch.setattr(reader_source, "MAX_FILE_BYTES", 64)
    _activate(host, row, route)
    assert host.control.value == "keep this. keep that." and not host.new
    assert host.control.selection == (0, 10)
    [message] = host.said
    assert hint in message and row.output_id not in message
    assert {p.name: p.read_bytes() for p in path.parent.iterdir()} == before
