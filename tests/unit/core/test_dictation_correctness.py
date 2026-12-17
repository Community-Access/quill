"""Dictation correctness: #2359, #2441, #2307, #2363, #2449, #2447.

Each test names the failure it guards, and fails against the code before the
fixes: a recording that stayed on disk after it was inserted, an insertion at
offsets that no longer meant anything, a recording lost to a full temp volume,
a word list truncated mid-write, a note deleted by the wrong app.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core import dictation_owner, storage
from quill.core.document import Document
from quill.core.speech import capture
from quill.core.speech.dictation import recovery
from quill.core.speech.dictation.controller import FeedbackEvent
from quill.core.speech.dictation.recovery import DictationRecoveryRepository
from quill.core.speech.dictation.session import DictationSession, InsertionContext
from quill.core.windows_dictation.words_exchange import back_up, export_words
from quill.core.windows_dictation.words_file import Entry, WordsFile, load_words, save_words
from quill.ui import main_frame_dictation_hotkeys as hotkeys

# -- #2359: a completed dictation is not kept, and is not announced ------------- #


def _saved_session(repo: DictationRecoveryRepository, tmp_path: Path) -> DictationSession:
    wav = tmp_path / "src.wav"
    wav.write_bytes(b"RIFFfake-audio")
    session = DictationSession()
    repo.save_audio(session, wav)
    return session


class _Frame:
    """Just enough of MainFrame for the services: feedback goes nowhere."""

    def __init__(self) -> None:
        self.events: list[Any] = []

    def _dictation_feedback(self, event: Any, session: Any) -> None:
        self.events.append(event)


def test_inserted_dictation_leaves_no_recording_or_pending_notice(tmp_path: Path) -> None:
    repo = DictationRecoveryRepository(tmp_path / "rec")
    session = _saved_session(repo, tmp_path)
    assert repo.list_incomplete()  # before insertion it is rightly pending

    services = hotkeys._LiveDictationServices(_Frame())  # type: ignore[arg-type]
    services._repo = repo
    session.insertion_state = "inserted"  # what the controller does just before feedback
    services.feedback(FeedbackEvent.INSERTED, session)

    assert repo.list_incomplete() == []
    assert not repo.audio_path(session.session_id).exists()  # the microphone audio is gone


def test_deferred_dictation_is_kept_for_the_user(tmp_path: Path) -> None:
    repo = DictationRecoveryRepository(tmp_path / "rec")
    session = _saved_session(repo, tmp_path)
    services = hotkeys._LiveDictationServices(_Frame())  # type: ignore[arg-type]
    services._repo = repo
    session.insertion_state = "deferred"
    services.feedback(FeedbackEvent.REVIEW, session)
    assert [item.session.session_id for item in repo.list_incomplete()] == [session.session_id]
    assert repo.audio_path(session.session_id).exists()


def test_deferred_dictation_keeps_its_transcript_text(tmp_path: Path) -> None:
    """#3315: review-deferred text is saved, not only the audio."""
    repo = DictationRecoveryRepository(tmp_path / "rec")
    session = _saved_session(repo, tmp_path)
    session.transcript = "the words that missed their insert point"
    session.insertion_state = "deferred"
    services = hotkeys._LiveDictationServices(_Frame())  # type: ignore[arg-type]
    services._repo = repo
    services.feedback(FeedbackEvent.REVIEW, session)
    (item,) = repo.list_incomplete()
    assert item.session.insertion_state == "deferred"
    assert repo.transcript_path(session.session_id).read_text(encoding="utf-8") == (
        "the words that missed their insert point"
    )


def test_startup_sweeps_inserted_sessions_before_announcing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "rec"
    monkeypatch.setattr(recovery, "recovery_root", lambda: root)
    repo = DictationRecoveryRepository(root)
    done = _saved_session(repo, tmp_path)
    done.insertion_state = "inserted"  # sidecar said so, but the audio lingered
    repo.save_metadata(done)

    spoken: list[str] = []
    fake = SimpleNamespace(_announce=lambda message, **_k: spoken.append(message))
    hotkeys.DictationHotkeysMixin.check_dictation_recovery_on_startup(fake)  # type: ignore[arg-type]

    assert spoken == []
    assert not repo.audio_path(done.session_id).exists()


# -- #2441: never insert into a document that moved ------------------------------ #


def _ctx(document: Document) -> InsertionContext:
    return InsertionContext(
        document_id=str(id(document)),
        document_revision=document.revision,
        selection_start=0,
        selection_end=0,
    )


class _Editor:
    def __init__(self, text: str) -> None:
        self.text = text

    def GetValue(self) -> str:  # noqa: N802 - wx name
        return self.text

    def GetInsertionPoint(self) -> int:  # noqa: N802
        return 0


class _InsertFrame:
    def __init__(self, document: Document) -> None:
        self.document = document
        self.editor = _Editor(document.text)
        self.replaced: list[tuple[int, int, str]] = []

    def _document_is_read_only(self) -> bool:
        return False

    def _atomic_replace(self, start: int, end: int, text: str) -> None:
        self.replaced.append((start, end, text))
        self.editor.text = self.editor.text[:start] + text + self.editor.text[end:]


def _insert(frame: _InsertFrame, ctx: InsertionContext) -> bool:
    services = hotkeys._LiveDictationServices(frame)  # type: ignore[arg-type]
    return services.insert(DictationSession(context=ctx), "hello")


def test_insert_goes_ahead_when_the_document_is_unchanged() -> None:
    document = Document()
    document.set_text("abc")
    frame = _InsertFrame(document)
    assert _insert(frame, _ctx(document)) is True
    assert frame.replaced == [(0, 0, "hello")]


def test_insert_defers_when_the_user_switched_to_another_document() -> None:
    first, second = Document(), Document()
    first.set_text("abc")
    second.set_text("abc")
    ctx = _ctx(first)
    frame = _InsertFrame(second)  # another tab is in front now
    assert _insert(frame, ctx) is False
    assert frame.replaced == []


def test_insert_defers_when_the_text_changed_during_transcription() -> None:
    document = Document()
    document.set_text("abc")
    ctx = _ctx(document)
    document.set_text("typed meanwhile abc")  # offsets no longer mean the same thing
    frame = _InsertFrame(document)
    assert _insert(frame, ctx) is False
    assert frame.replaced == []


# -- #2307: a failed WAV write must not lose the recording ----------------------- #


def test_failed_wav_write_keeps_the_audio_and_cleans_up(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_mkstemp = capture.tempfile.mkstemp
    monkeypatch.setattr(
        capture.tempfile, "mkstemp", lambda **kw: real_mkstemp(**{**kw, "dir": tmp_path})
    )
    real_write = capture.write_wav_pcm16

    def full_disk(path: Path, frames: bytes, **kw: Any) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(capture, "write_wav_pcm16", full_disk)
    recorder = capture.MicRecorder()
    recorder._chunks = [b"\x01\x00\x02\x00", b"\x03\x00"]

    with pytest.raises(capture.CaptureWriteError):
        recorder.stop()
    assert list(tmp_path.iterdir()) == []  # no zero-byte temp file left behind
    assert recorder.captured_frames() == b"\x01\x00\x02\x00\x03\x00"  # still ours
    assert recorder.has_unsaved_audio is True
    with pytest.raises(capture.CaptureWriteError, match="unsaved recording"):
        recorder.start()

    monkeypatch.setattr(capture, "write_wav_pcm16", real_write)  # space freed; try again
    path = recorder.stop()
    assert path.is_file() and path.stat().st_size > 44
    assert recorder.has_unsaved_audio is False


def test_discard_releases_capture_frames_left_by_a_failed_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def full_disk(path: Path, frames: bytes, **kw: Any) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(capture, "write_wav_pcm16", full_disk)
    recorder = capture.MicRecorder()
    recorder._chunks = [b"\x01\x00"]

    with pytest.raises(capture.CaptureWriteError):
        recorder.stop()
    recorder.discard()

    assert recorder.has_unsaved_audio is False
    assert recorder.captured_frames() == b""


def test_dictation_falls_back_to_the_recovery_store_when_temp_is_full(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(recovery, "recovery_root", lambda: tmp_path / "rec")

    class _Recorder:
        def stop(self) -> Path:
            raise capture.CaptureWriteError("disk full")

        def captured_frames(self) -> bytes:
            return b"\x01\x00" * 100

    services = hotkeys._LiveDictationServices(_Frame())  # type: ignore[arg-type]
    services._recorder = _Recorder()
    session = DictationSession()
    path = services.stop_capture(session)
    assert path is not None and path.is_file() and path.parent == tmp_path / "rec"


# -- #2363: the words dictated are not written to the log ------------------------ #


def test_transcription_log_line_does_not_carry_the_transcript() -> None:
    source = (Path(hotkeys.__file__).parent / "dictation_transcription.py").read_text("utf-8")
    assert "text[:120]" not in source
    assert "transcription ok" in source


# -- #2449: the words file is written atomically --------------------------------- #


def _break_the_final_swap(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_a: Any, **_k: Any) -> None:
        raise OSError("interrupted before the swap")

    monkeypatch.setattr(storage, "_atomic_replace", refuse)


def _words(spoken: str) -> WordsFile:
    words = WordsFile()
    words.add(Entry("word", spoken))
    return words


def test_save_words_interrupted_leaves_the_previous_list(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "dictation.md"
    save_words(path, _words("alpha"))
    before = path.read_bytes()
    _break_the_final_swap(monkeypatch)
    with pytest.raises(OSError):
        save_words(path, _words("beta"))
    assert path.read_bytes() == before
    assert [e.spoken for e in load_words(path).entries()] == ["alpha"]
    assert [p.name for p in tmp_path.iterdir()] == ["dictation.md"]  # no stray temp


def test_export_interrupted_leaves_the_previous_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "out.csv"
    target.write_text("previous", encoding="utf-8")
    _break_the_final_swap(monkeypatch)
    with pytest.raises(OSError):
        export_words(_words("beta"), target)
    assert target.read_text("utf-8") == "previous"


def test_back_up_interrupted_keeps_the_older_backup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "dictation.md"
    path.write_text("current", encoding="utf-8")
    first = back_up(path)
    assert first is not None and first.read_text("utf-8") == "current"
    path.write_text("newer", encoding="utf-8")

    def refuse(*_a: Any, **_k: Any) -> None:
        raise OSError("interrupted")

    monkeypatch.setattr(os, "replace", refuse)
    with pytest.raises(OSError):
        back_up(path)
    monkeypatch.undo()
    assert first.read_text("utf-8") == "current"
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(["dictation.md", first.name])


# -- #2447: the owner lock's note and request file -------------------------------- #


def test_release_leaves_a_note_that_names_another_process(tmp_path: Path) -> None:
    lock = dictation_owner.OwnerLock("transcribe", folder=tmp_path)
    assert lock.claim()
    note = tmp_path / dictation_owner._OWNER_NAME
    note.write_text(json.dumps({"app": "inkwell", "pid": os.getpid() + 1}), encoding="utf-8")
    lock.release()  # the next holder's note, not ours to delete
    assert json.loads(note.read_text("utf-8"))["app"] == "inkwell"


def test_release_removes_its_own_note(tmp_path: Path) -> None:
    lock = dictation_owner.OwnerLock("transcribe", folder=tmp_path)
    assert lock.claim()
    lock.release()
    assert not (tmp_path / dictation_owner._OWNER_NAME).exists()


def test_probing_a_free_microphone_writes_no_note_and_blocks_nobody(tmp_path: Path) -> None:
    assert dictation_owner.microphone_holder(folder=tmp_path) is None
    assert not (tmp_path / dictation_owner._MICROPHONE_NOTE_NAME).exists()
    assert dictation_owner.MicrophoneLock("quill", folder=tmp_path).claim()


def test_probing_a_held_microphone_names_the_real_holder(tmp_path: Path) -> None:
    holder = dictation_owner.MicrophoneLock("quill", folder=tmp_path)
    assert holder.claim()
    assert dictation_owner.microphone_holder(folder=tmp_path) == "quill"
    note = json.loads((tmp_path / dictation_owner._MICROPHONE_NOTE_NAME).read_text("utf-8"))
    assert note["app"] == "quill"  # the probe did not overwrite it
    holder.release()


def test_a_request_sent_while_taking_is_not_dropped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert dictation_owner.send_request("toggle", sender="inkwell", folder=tmp_path)
    real_read = Path.read_text
    sent: list[bool] = []

    def read_then_get_interrupted(self: Path, *args: Any, **kwargs: Any) -> str:
        text = real_read(self, *args, **kwargs)
        if not sent and dictation_owner._REQUESTS_NAME in self.name:
            sent.append(dictation_owner.send_request("stop", sender="inkwell", folder=tmp_path))
        return text

    monkeypatch.setattr(Path, "read_text", read_then_get_interrupted)
    first = dictation_owner.take_requests(folder=tmp_path)
    monkeypatch.undo()
    assert [r.command for r in first] == ["toggle"]
    assert sent == [True]
    assert [r.command for r in dictation_owner.take_requests(folder=tmp_path)] == ["stop"]
