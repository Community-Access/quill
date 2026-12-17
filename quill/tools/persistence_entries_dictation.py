"""Dictation's reviewed persistence sites.

Split from :mod:`quill.tools.persistence_audit` under GATE-11 -- extract, never
rebaseline -- when the family's shared dictation settings (dict.md D-13,
2026-10-16) needed three more entries. The seam is real: every site here is a
file dictation keeps for itself or for the family's dictating programs.
"""

from __future__ import annotations

DICTATION_ENTRIES: dict[str, str] = {
    # Each document's context (2026-10-05, schema-stamped, additive), the
    # one-shot hand-off to Quill Inkwell (read once, deleted), D-2's open review.
    "core/windows_dictation/contexts.py::save": "content",
    "core/windows_dictation/anywhere.py::write_handoff": "cache",
    "core/windows_dictation/review_session.py::save_rescue": "content",
    # D-5 (2026-10-16): words not written, sealed, deleted on delivery; and the
    # opt-in text history, sealed, schema-stamped (rescue.py).
    "core/windows_dictation/rescue.py::keep": "content",
    "core/windows_dictation/rescue.py::_write_history": "content",
    # D-13 (2026-10-16): the family's shared dictation settings, schema-stamped
    # and keeping the fields a newer build wrote; the one-time copy of a
    # program's own settings before it first shares; and the word list's move
    # record (old file -> time and size), which only decides whether to merge.
    "core/windows_dictation/family_store.py::publish_fields": "versioned",
    "core/windows_dictation/family_store.py::_back_up_once": "content",
    "core/windows_dictation/family_words.py::bring_over": "marker",
    # 2026-11-25: recording-transcription jobs survive restart. The versioned
    # queue keeps unknown fields for newer siblings; the companion runner token
    # is a stale-checked process marker, not user data.
    "core/windows_dictation/file_queue.py::_write": "content",
    "core/windows_dictation/file_queue.py::try_acquire": "marker",
    # Reader sidecars hold edits; display/output choices are preferences, not content.
    "core/transcription/reader_store.py::save": "content",
    "core/transcription/reader_store.py::save_options": "needs-versioning",
    "core/transcription/reader_store.py::remember_format": "needs-versioning",
    "core/transcription/reader_store.py::remember_cast_speakers": "needs-versioning",
    # Provider choices and region only; keys live in the credential store.
    "core/windows_dictation/cloud_files.py::_write_config": "needs-versioning",
    # The shared job ledger includes pending stop/pause requests, not just history.
    "core/work_progress_store.py::_write": "marker",
    "core/work_progress_store.py::remove": "marker",
    # 2026-10-22: which removed models' one-time notice is due or said; an
    # unreadable file reads as none, which costs at most one missed sentence.
    "core/windows_dictation/removed_models.py::_write": "marker",
    # 2026-10-23: whether the one-time Spanish model tip has been said.
    "core/windows_dictation/spanish_tip.py::_write": "marker",
}

__all__ = ["DICTATION_ENTRIES"]
