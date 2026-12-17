"""Through the recording queue to both Cast stores, without a decoder or provider."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.podcasts import chapter_audio, chapter_segment, chapter_sources, transcripts
from quill.core.podcasts.chapters import PodcastChapter
from quill.core.transcription import reader_source, reader_store, recording_result
from quill.core.transcription.recording_output import Episode, RecordingOutput
from quill.core.windows_dictation import cloud_file_consent as consent
from quill.core.windows_dictation import cloud_files
from quill.core.windows_dictation.file_queue import FAILED, TranscriptionJob, TranscriptionQueue
from quill.core.windows_dictation.file_transcribe import (
    FileTranscriber,
    FileTranscript,
    Paragraph,
    Phrase,
    TranscriptionCancelled,
)
from quill.ui.dictation_transcribe_dialog import TranscribeChoice, job_for
from quill.ui.transcription_queue_record import stored_job

EPISODE = Episode("show", "guid", "Gardens", "Green", ((0, "Seeds"), (8000, "Roots")))
CHAPTER = replace(EPISODE, title="Roots", start_ms=8000, end_ms=20000)
HOST = SimpleNamespace(_dictation_app_name=lambda: "QUILL Cast")
RESULT = FileTranscript(
    (
        Paragraph(0.5, "A tiny seed.", (Phrase(0.5, 1, "A tiny seed.", "Speaker 1"),)),
        Paragraph(9, "New roots.", (Phrase(9, 11, "New roots.", "Speaker 2"),)),
    ),
    12,
    1,
)


@pytest.fixture(autouse=True)
def local(monkeypatch, tmp_path):
    monkeypatch.setattr(reader_store, "_data_dir", lambda: tmp_path)
    monkeypatch.setattr(transcripts, "_cache_dir", lambda: tmp_path / "cache")
    monkeypatch.setattr(consent, "_destination", lambda model: "test region")
    monkeypatch.setattr(consent, "_credential", lambda model: "test-only-account")


def _job(tmp_path, destination="chapter", episode=CHAPTER, **options):
    path = tmp_path / "recording.test"
    if not path.exists():
        path.write_bytes(b"synthetic")
    choice = TranscribeChoice(
        (path,),
        SimpleNamespace(id=cloud_files.AZURE_MAI_MODEL),
        "en",
        False,
        False,
        find_speakers=True,
        speaker_count=2,
        destination=destination,
        output=RecordingOutput(episode=episode, **options),
    )
    return job_for(choice, path, SimpleNamespace(remove_fillers=False, dash="em"))


@pytest.mark.parametrize(
    ("destination", "episode"),
    [
        ("episode", EPISODE),
        ("chapter", CHAPTER),
        ("new", None),
        ("cursor", None),
        ("review", None),
    ],
)
def test_choices_survive_a_real_queue_reload_and_retry(tmp_path, destination, episode):
    job = _job(
        tmp_path,
        destination,
        episode,
        timestamps="interval",
        interval_minutes=3,
        format="docx",
        show_speakers=False,
    )
    scope = consent.approval_scope(job)
    row = stored_job(job, HOST, batch="", cloud_approved=True, cloud_scope=scope)
    queue = TranscriptionQueue(tmp_path)
    queue.add([row])
    stored = TranscriptionQueue(tmp_path).get(row.id)
    assert stored.file_job() == job
    assert consent.can_send(stored, job)
    queue.update(row.id, state=FAILED)
    assert queue.retry(row.id, cloud_scope=scope)
    assert queue.get(row.id).file_job() == job


def test_existing_receipt_does_not_permit_a_different_or_missing_chapter(tmp_path):
    job = _job(tmp_path)
    stored = stored_job(
        job, HOST, batch="", cloud_approved=True, cloud_scope=consent.approval_scope(job)
    )
    assert consent.can_send(stored, job)
    for changed in (replace(CHAPTER, start_ms=0), replace(CHAPTER, end_ms=0)):
        assert not consent.can_send(stored, _job(tmp_path, "chapter", changed))
    assert not consent.can_send(stored, _job(tmp_path, "episode", EPISODE))
    assert not consent.can_send(stored, _job(tmp_path, "new", None))
    _, prompt = consent.question(job)
    assert "Only the chapter from 8 seconds to 20 seconds" in prompt
    assert "test region" in prompt


@pytest.mark.parametrize("damage", ["range", "missing", "target", "type", "negative", "truncated"])
def test_broken_chapter_never_becomes_the_whole_recording(tmp_path, damage):
    row = stored_job(_job(tmp_path), HOST, batch="", cloud_approved=True, cloud_scope="old")
    data = json.loads(json.dumps(row.to_mapping()))
    clip = data["output"]["episode"]
    if damage == "range":
        clip["end_ms"] = clip["start_ms"]
    elif damage == "missing":
        del data["output"]
    elif damage == "target":
        data["destination"] = "episode"
    elif damage == "type":
        clip["start_ms"] = True
    elif damage == "negative":
        clip["start_ms"] = -2
    else:
        del clip["end_ms"]
    bad = TranscriptionJob.from_mapping(data)
    assert bad.state == FAILED and not bad.cloud_scope
    with pytest.raises(ValueError, match="Start a new transcription"):
        bad.file_job()


def test_old_jobs_still_open_and_future_fields_survive():
    row = TranscriptionJob.from_mapping({"id": "legacy", "source_path": "a", "future": "intact"})
    assert row.file_job().destination == "new" and row.file_job().output is None
    assert row.to_mapping()["future"] == "intact"


@pytest.mark.parametrize("cancel", [False, True])
def test_selected_model_only_receives_the_clip_and_scratch_is_always_removed(
    tmp_path, monkeypatch, cancel
):
    job = _job(tmp_path)
    clips = []
    seen = []

    def cut(args, **kwargs):
        assert args[args.index("-i") + 1] == str(job.path)
        assert args[args.index("-ss") + 1] == "8.000"
        assert args[args.index("-to") + 1] == "20.000"
        assert args[args.index("-map_metadata") + 1] == "-1"
        clips.append(Path(args[-1]))
        clips[0].write_bytes(b"cut")

    def record(self, *args):
        assert self.job.model == job.model and self.job.path == clips[0]
        assert self.job.path.read_bytes() == b"cut"
        seen.append(self.job)
        return RESULT

    monkeypatch.setattr(chapter_audio, "_find_ffmpeg", lambda: "synthetic")
    monkeypatch.setattr(chapter_audio, "_default_runner", lambda: cut)
    monkeypatch.setattr(FileTranscriber, "_recording", record)
    if cancel:
        with pytest.raises(TranscriptionCancelled):
            FileTranscriber(job).run(cancelled=lambda: bool(clips))
        assert not seen
    else:
        assert FileTranscriber(job).run() is RESULT and len(seen) == 1
    assert not clips[0].exists()


@pytest.mark.parametrize(
    ("destination", "episode", "starts"),
    [("chapter", CHAPTER, [8500, 17000]), ("episode", EPISODE, [500, 9000])],
)
def test_both_caches_and_private_result_keep_episode_time(tmp_path, destination, episode, starts):
    path = tmp_path / "saved.txt"
    path.write_text(RESULT.text(), encoding="utf-8")
    job = _job(tmp_path, destination, episode)
    reader_source.save_result(path, RESULT.text(), RESULT, "Private", job)
    assert "New roots." in transcripts.load_cached_transcript("show", episode.key)
    vtt = transcripts.load_cached_transcript_vtt("show", episode.key)
    assert [c.start_ms for c in transcripts.parse_vtt_or_srt_cues(vtt)] == starts
    session = reader_source.from_file(path)
    doc, cues, _store = recording_result.cast_recording("show", episode.key, vtt)
    assert session.doc == doc and session.cues == cues
    assert doc.meta.title == episode.title and doc.meta.automatic and doc.meta.show == "Green"
    assert [s.title for s in doc.sections] == (
        ["Roots"] if destination == "chapter" else ["Seeds", "Roots"]
    )
    assert [cue.start_ms for cue in cues] == starts
    if destination == "chapter":
        assert not transcripts.load_cached_transcript_vtt("show", "guid")
    assert recording_result.cast_recording("show", episode.key, vtt + "changed")[0] is None


@pytest.mark.parametrize("kind", ["chapters", "find", "none"])
def test_editor_and_review_use_cast_chapter_sources(tmp_path, kind, monkeypatch):
    path = tmp_path / "saved.txt"
    seen = []

    def find(cues, *, total_ms):
        assert [(c.start_ms, c.end_ms) for c in cues] == [(500, 1000), (9000, 11000)]
        assert total_ms == 12000
        seen.append("find")
        return [PodcastChapter(start_ms=0, title="Found")]

    def read(path):
        seen.append("chapters")
        return [PodcastChapter(start_ms=0, title="Included")]

    monkeypatch.setattr(chapter_segment, "segment_transcript", find)
    monkeypatch.setattr(chapter_sources, "read_file_chapters", read)
    for destination in ("new", "cursor", "review"):
        seen.clear()
        job = _job(tmp_path, destination, None, sections=kind)
        reader_source.save_result(path, RESULT.text(), RESULT, "Demo", job)
        doc = reader_store.for_file(path, RESULT.text()).load()
        assert [s.title for s in doc.sections] == {
            "none": [],
            "find": ["Found"],
            "chapters": ["Included"],
        }[kind]
        assert seen == ([] if kind == "none" else [kind])


@pytest.mark.parametrize("writer", ["save_cached_transcript", "save_cached_transcript_vtt"])
def test_cache_write_failure_is_visible_and_private_copy_survives(tmp_path, monkeypatch, writer):
    monkeypatch.setattr(transcripts, writer, lambda *args: None)
    path = tmp_path / "saved.txt"
    with pytest.raises(OSError, match="Cast"):
        reader_source.save_result(path, RESULT.text(), RESULT, "Demo", _job(tmp_path))
    assert reader_store.for_file(path, RESULT.text()).load().turns


@pytest.mark.parametrize("end_ms,tenths", [(400, 2), (0, 3)])
def test_real_chapter_cut_and_cleanup_with_only_synthetic_pcm(
    tmp_path, monkeypatch, end_ms, tenths
):
    """Each tenth of a second has a distinct constant sample. No recording or network."""
    import shutil
    import struct
    import wave

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        pytest.skip("FFmpeg required to check the actual clip boundaries")
    job = _job(tmp_path, "chapter", replace(CHAPTER, start_ms=200, end_ms=end_ms))
    samples = [struct.pack("<h", n) * 1600 for n in range(5)]
    with wave.open(str(job.path), "wb") as file:
        file.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        file.writeframes(b"".join(samples))
    monkeypatch.setattr(chapter_audio, "_find_ffmpeg", lambda: ffmpeg)
    seen = []

    def inspect(self, *args):
        seen.append(self.job.path)
        assert self.job.path != job.path
        with wave.open(str(self.job.path), "rb") as clip:
            assert clip.getnframes() == 1600 * tenths
            assert clip.readframes(clip.getnframes()) == b"".join(samples[2 : 2 + tenths])
        return RESULT

    monkeypatch.setattr(FileTranscriber, "_recording", inspect)
    stages = []
    assert FileTranscriber(job).run(stage=stages.append) is RESULT
    assert stages == ["Preparing chapter audio"]
    assert len(seen) == 1 and not seen[0].exists()
