"""B13: a dictation recovery record refers only to its own files in the
recovery folder; a record whose metadata names another session, or a path
outside the folder, leaves everything else unchanged and says what is wrong.

Hostile sidecars are written by hand into a temporary recovery folder; no
microphone and no engine. The Dictation History window's own Discard path is
exercised through the repository it calls (``repo.delete(session_id)``).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core.speech.dictation.recovery import (
    INCONSISTENT_RECORD,
    DictationRecoveryRepository,
    state_words,
)
from quill.core.speech.dictation.session import (
    DictationSession,
    InsertionContext,
    is_safe_session_id,
)


def _recording(repo: DictationRecoveryRepository, words: str) -> DictationSession:
    session = DictationSession(context=InsertionContext(), started_at=1000.0)
    repo.save_metadata(session)
    repo.audio_path(session.session_id).write_bytes(b"RIFF....WAVE")
    repo.save_transcript(session, words)
    return session


def _sidecar(root: Path, stem: str, **fields: object) -> Path:
    data = DictationSession(context=InsertionContext(), started_at=2000.0).to_dict()
    data.update(fields)
    path = root / f"{stem}.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_plain_ids_are_safe_and_anything_that_could_leave_the_folder_is_not() -> None:
    assert is_safe_session_id(DictationSession().session_id)
    for bad in ("", "..", "../x", "a/b", "a\\b", "C:x", "x.wav", "a" * 65, None, 7):
        assert not is_safe_session_id(bad)


@pytest.mark.parametrize("bad", ["../outside", "..\\outside", "/abs/outside", "C:outside"])
def test_no_path_can_be_built_outside_the_recovery_folder(tmp_path: Path, bad: str) -> None:
    repo = DictationRecoveryRepository(tmp_path / "recovery")
    for build in (repo.audio_path, repo.metadata_path, repo.transcript_path):
        with pytest.raises(ValueError):
            build(bad)


def test_delete_with_a_traversing_id_deletes_nothing(tmp_path: Path) -> None:
    root = tmp_path / "recovery"
    root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("a document", encoding="utf-8")
    DictationRecoveryRepository(root).delete("../outside")
    assert outside.read_text(encoding="utf-8") == "a document"


def test_a_sidecar_with_a_traversing_id_is_bound_to_its_own_name(tmp_path: Path) -> None:
    root = tmp_path / "recovery"
    root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("a document", encoding="utf-8")
    _sidecar(root, "abc123", session_id="../outside")
    repo = DictationRecoveryRepository(root)

    [item] = repo.list_incomplete()
    assert item.session.session_id == "abc123"
    assert item.session.error == INCONSISTENT_RECORD
    assert item.transcript_path is None  # never ../outside.txt
    repo.delete(item.session.session_id)  # Discard in Dictation History
    assert outside.read_text(encoding="utf-8") == "a document"
    assert list(root.iterdir()) == []


def test_a_sidecar_naming_another_session_leaves_that_session_alone(tmp_path: Path) -> None:
    root = tmp_path / "recovery"
    repo = DictationRecoveryRepository(root)
    victim = _recording(repo, "the words that matter")
    _sidecar(root, "f00d", session_id=victim.session_id)

    items = {item.session.session_id: item for item in repo.list_incomplete()}
    assert set(items) == {victim.session_id, "f00d"}
    stray = items["f00d"]
    # Listed under its own name, with its own (absent) files, never the victim's.
    assert stray.transcript_path is None and stray.audio_path is None
    assert stray.metadata_path == root / "f00d.json"
    # Useful feedback in the review window's State column.
    assert "did not match" in state_words(stray.session)

    repo.delete(stray.session.session_id)
    assert repo.audio_path(victim.session_id).exists()
    assert repo.transcript_path(victim.session_id).read_text(encoding="utf-8") == (
        "the words that matter"
    )
    [left] = repo.list_incomplete()
    assert left.session.session_id == victim.session_id
    assert left.session.error is None


def test_stored_paths_outside_the_folder_are_dropped(tmp_path: Path) -> None:
    root = tmp_path / "recovery"
    root.mkdir()
    elsewhere = str(tmp_path / "Documents" / "report.docx")
    _sidecar(root, "beef", session_id="beef", audio_path=elsewhere, transcript_path=elsewhere)
    [item] = DictationRecoveryRepository(root).list_incomplete()
    assert item.session.audio_path is None and item.session.transcript_path is None
    assert item.session.error is None  # the id itself matched


def test_cleanup_never_follows_a_sidecar_to_another_sessions_files(tmp_path: Path) -> None:
    root = tmp_path / "recovery"
    repo = DictationRecoveryRepository(root)
    victim = _recording(repo, "still waiting to be inserted")
    _sidecar(root, "cafe", session_id=victim.session_id, insertion_state="inserted")
    assert repo.cleanup_expired(retain_seconds=0.0, now=10_000.0) == 1
    assert not (root / "cafe.json").exists()
    assert repo.audio_path(victim.session_id).exists()
    assert repo.metadata_path(victim.session_id).exists()


def test_a_sidecar_with_an_unusable_file_name_is_skipped(tmp_path: Path) -> None:
    root = tmp_path / "recovery"
    root.mkdir()
    _sidecar(root, "has.dots", session_id="has.dots")
    assert DictationRecoveryRepository(root).list_incomplete() == []
    assert (root / "has.dots.json").exists()  # left alone, not deleted
