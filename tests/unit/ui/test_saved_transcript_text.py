"""Reach the saved-text checks from Progress and the five notification hosts."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.apps.transcribe_files import TranscribeFilesMixin
from quill.core import notification_targets, work_progress
from quill.core.transcription import reader_source, reader_store
from quill.ui import notification_open, transcript_reader
from quill.ui.transcription_queue_host import save_transcript
from quill.ui.windows_dictation_transcribe import DictationTranscribeMixin
from quill.ui.work_progress_actions import ProgressActions
from quill.ui.work_progress_sources import WorkSource


@pytest.fixture(autouse=True)
def _offline_reader(tmp_path, monkeypatch):
    monkeypatch.setattr(notification_open, "_data_dir", lambda: tmp_path)
    monkeypatch.setattr(reader_store, "_data_dir", lambda: tmp_path)
    monkeypatch.setattr(reader_source, "MAX_FILE_BYTES", 64)


def _open(tmp_path, monkeypatch, route, data):
    identifier = save_transcript(tmp_path, "Local copy")
    path = tmp_path / "dictation" / "transcripts" / f"{identifier}.txt"
    path.write_bytes(data)
    notice = notification_targets.for_transcript(identifier, "job-now-removed")
    said = []
    opened = []

    def announce(value, **kwargs):
        said.append(value)

    class Editor(DictationTranscribeMixin):
        def _dictation_app_name(self):
            return route

        def _dictation_data_dir(self):
            return tmp_path

        def _dictation_say(self, value):
            announce(value)

        def _dictation_new_document(self, text, name):
            opened.append(text)

    class Transcribe(TranscribeFilesMixin):
        _announce = staticmethod(announce)

        def _dictation_data_dir(self):
            return tmp_path

        def _review_transcript(self, text, name, **kwargs):
            opened.append(text)

    if route in {"QUILL Cast", "Quill Radio"}:
        reader = Mock()
        monkeypatch.setattr(transcript_reader, "TranscriptReader", reader)
        opener = (
            notification_open.open_in_cast
            if route == "QUILL Cast"
            else notification_open.open_in_radio
        )
        opener(SimpleNamespace(_announce=announce, frame=None), notice)
        if reader.called:
            reader.return_value.show.assert_called_once_with()
            opened.append("\n".join(c.text for c in reader.call_args.kwargs["cues"]))
    elif route == "Progress":
        item = SimpleNamespace(
            kind=work_progress.KIND_TRANSCRIPTION,
            state=work_progress.DONE,
            progress=SimpleNamespace(output_path=str(path)),
        )
        assert WorkSource(Transcribe()).open_result(item) == ""
    elif route == "QUILL Transcribe":
        Transcribe().open_notification_target(notice)
    else:
        Editor().open_notification_target(notice)
    assert path.read_bytes() == data
    assert list(path.parent.iterdir()) == [path]
    return said, opened


@pytest.mark.parametrize(
    "route", ["QUILL", "QUILL Lite", "QUILL Transcribe", "QUILL Cast", "Quill Radio", "Progress"]
)
@pytest.mark.parametrize(
    ("data", "hint"),
    [
        (b"private words\x96", "UTF-8"),
        (b" \t\r\n", "readable text"),
        (b"private words\x00wrong format", "readable text"),
        (b"A" * 65, "32 MB"),
    ],
)
def test_unreadable_saved_text_is_spoken_once_and_never_opened(
    tmp_path, monkeypatch, route, data, hint
):
    said, opened = _open(tmp_path, monkeypatch, route, data)
    assert not opened
    [message] = said
    assert hint in message and "[QUILL-" not in message
    assert str(tmp_path) not in message and "private" not in message


@pytest.mark.parametrize(
    "route", ["QUILL", "QUILL Transcribe", "QUILL Cast", "Quill Radio", "Progress"]
)
def test_legacy_utf8_with_a_signature_opens_cleanly(tmp_path, monkeypatch, route):
    data = "Passé\r\n🎧".encode("utf-8-sig")
    said, opened = _open(tmp_path, monkeypatch, route, data)
    assert said == []
    assert opened == ["Passé\n🎧"]


def test_a_removed_progress_source_does_not_read_out_the_private_path(tmp_path: Path):
    said = []

    class Transcribe(TranscribeFilesMixin):
        def _announce(self, value, **kwargs):
            said.append(value)

    Transcribe()._dictation_open_file(tmp_path / "private-identifier.txt")
    assert said == ["That transcript is no longer available."]


@pytest.mark.parametrize("app", ["QUILL", "QUILL Lite"])
@pytest.mark.parametrize("data", [b"older recording", b"old\x96encoding"])
def test_open_result_on_an_older_editor_job_never_edits_the_private_source(tmp_path, app, data):
    from quill.core.windows_dictation.file_queue import DONE, TranscriptionJob, TranscriptionQueue

    identifier = save_transcript(tmp_path, "Original")
    path = tmp_path / "dictation" / "transcripts" / f"{identifier}.txt"
    path.write_bytes(data)
    row = TranscriptionJob(
        state=DONE, app=app, source_path="Meeting.mp3", output_id=identifier, output_path=str(path)
    )
    TranscriptionQueue(tmp_path).add([row])

    class Editor(DictationTranscribeMixin):
        _dictation_new_document = Mock()
        _dictation_open_transcript_document = Mock()
        _dictation_open_file = Mock()
        _dictation_say = Mock()

        def _dictation_data_dir(self):
            return tmp_path

        def _dictation_app_name(self):
            return app

    editor = Editor()
    item = SimpleNamespace(
        kind=work_progress.KIND_TRANSCRIPTION,
        state=work_progress.DONE,
        progress=SimpleNamespace(output_path=row.output_path),
    )
    assert WorkSource(editor).open_result(item) == ""
    editor._dictation_open_file.assert_not_called()
    if data.isascii():
        editor._dictation_new_document.assert_called_once_with("older recording", "Meeting.mp3")
        editor._dictation_say.assert_not_called()
    else:
        editor._dictation_new_document.assert_not_called()
        editor._dictation_say.assert_called_once()
        assert "UTF-8" in editor._dictation_say.call_args.args[0]
    assert path.read_bytes() == data


@pytest.mark.parametrize("command", [ProgressActions._open, ProgressActions._read])
@pytest.mark.parametrize("mode", ["unreadable", "moved", "permission", "no-output"])
def test_activating_a_finished_row_explains_an_unusable_result_once(
    tmp_path, monkeypatch, command, mode
):
    from quill.ui import scribe_app_host, transcript_reader_open

    path = tmp_path / "private-path.txt"
    path.write_bytes(b"private words\xff")
    if mode == "moved":
        path.rename(tmp_path / "elsewhere.txt")
    if mode == "permission":
        original = Path.open

        def open_unless_private(self, *args, **kwargs):
            if self == path:
                raise PermissionError(f"File is private: {path}")
            return original(self, *args, **kwargs)

        monkeypatch.setattr(Path, "open", open_unless_private)

    opened = Mock(return_value="QUILL")
    monkeypatch.setattr(scribe_app_host, "open_in_editor", opened)
    monkeypatch.setattr(transcript_reader_open, "TranscriptReader", opened)
    said = []
    item = SimpleNamespace(
        kind=work_progress.KIND_TRANSCRIPTION,
        state=work_progress.DONE,
        title="Talk",
        progress=SimpleNamespace(output_path="" if mode == "no-output" else str(path)),
    )
    host = SimpleNamespace(_announce=said.append, _dictation_data_dir=lambda: tmp_path)
    frame = SimpleNamespace(_host=host, selected=lambda: item, _source=lambda: WorkSource(host))
    command(frame)
    opened.assert_not_called()
    [message] = said
    assert "private" not in message and "[QUILL-" not in message
    assert {
        "unreadable": "UTF-8",
        "moved": "no longer available",
        "permission": "can read the file",
        "no-output": "Details",
    }[mode] in message


def test_reader_size_boundary_and_line_endings(tmp_path):
    path = tmp_path / "example.txt"
    path.write_bytes(b"A\r" + b"B" * 62)
    assert reader_source.from_file(path).view.text.splitlines() == ["A", "B" * 62]
    path.write_bytes(b"A" * 65)
    with pytest.raises(reader_source.TranscriptFormatError, match="32 MB"):
        reader_source.from_file(path)
