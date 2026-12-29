"""QUILL Transcribe's insert by voice: abbreviations and clips while dictating (IW-TXT-4).

"QUILL insert abbreviation sig" types what *sig* expands to, and "QUILL insert
clip 3" (or a slot's name) types that clip, into the program you are
dictating into. Quill Inkwell has no dictation, so this is where its entries
are said aloud; what is typed and which entry wins are decided by
:mod:`quill.core.windows_dictation.insert_by_voice`, the same way Inkwell
decides them, whether or not Inkwell is running.

**Never waiting on the disk.** The shared files are read on a worker
(``QuillTaskManager``) into a snapshot
(:mod:`quill.core.windows_dictation.voice_library`): once at start-up, when
dictation starts, after every insert command and, at most every few seconds,
after a dictated phrase. Each look compares a few file times and reads again
only when one changed, so an abbreviation added in Inkwell is there by the
next phrase. The command itself only matches against the snapshot in memory.

**Read-only.** Nothing is written to Inkwell's or QUILL's files: no usage
counts, no remembered answers, no repairs.

**The switch** (``insert_by_voice``, Options > Insert Abbreviations and Clips
by Voice, on by default): off, every insert command -- snippets too -- says it
is off and types nothing.

The typing itself is dictation's own (the locked external document), so the
keys carry the injection signature Quill Inkwell ignores: an inserted
expansion is never expanded a second time, nor learned from.
"""

from __future__ import annotations

import time
from typing import Any

__all__ = ["OFF_SENTENCE", "TranscribeInsertVoiceMixin"]

OFF_SENTENCE = (
    "Insert by voice is off. Turn on Insert Abbreviations and Clips by Voice in the Options menu."
)
#: A dictated phrase looks at the files at most this often.
_PHRASE_LOOK_SECONDS = 5.0


class TranscribeInsertVoiceMixin:
    """On ``QuillTranscribeFrame``: the snapshot, the switch, the library port."""

    _settings: Any
    _data_dir: Any
    _safe_mode: bool
    _task_manager: Any

    def insert_by_voice_on(self) -> bool:
        return bool(getattr(self._settings, "insert_by_voice", True))

    def _voice_library(self) -> Any:
        """The library the dictation controller's insert commands reach."""
        from quill.ui.windows_dictation_anywhere_library import AnywhereLibrary

        if not self.insert_by_voice_on():
            return AnywhereLibrary(lambda: None, off_sentence=OFF_SENTENCE)
        self._refresh_voice_library()  # for the next command; this one uses what is read
        return AnywhereLibrary(lambda: getattr(self, "_voice_snapshot", None))

    def set_insert_by_voice(self, on: bool) -> None:
        """Options > Insert Abbreviations and Clips by Voice."""
        self.set_option("insert_by_voice", on)  # type: ignore[attr-defined]
        if on:
            self._refresh_voice_library()
        else:
            self._voice_snapshot = None  # nothing kept in memory while it is off
        self._announce(  # type: ignore[attr-defined]
            "Insert by voice on." if on else "Insert by voice off."
        )

    def _voice_library_phrase(self) -> None:
        """A phrase was typed: look at the files, unless that was just done."""
        last = float(getattr(self, "_voice_looked_at", 0.0) or 0.0)
        if time.monotonic() - last >= _PHRASE_LOOK_SECONDS:
            self._refresh_voice_library()

    def _refresh_voice_library(self) -> None:
        """Read the shared files again on a worker, if they changed. One at a time."""
        if self._safe_mode or not self.insert_by_voice_on():
            return
        if getattr(self, "_voice_reading", False):
            return
        manager = getattr(self, "_task_manager", None)
        if manager is None:
            return
        from quill.core.windows_dictation.voice_library import fresh_voice_library

        snapshot = getattr(self, "_voice_snapshot", None)
        known = snapshot.stamp if snapshot is not None else None
        data_dir = self._data_dir
        self._voice_reading = True
        self._voice_looked_at = time.monotonic()

        def work(**_kwargs: Any) -> Any:
            return fresh_voice_library(data_dir, known)

        try:
            manager.submit(
                "Read abbreviations and clips for insert by voice",
                work,
                on_success=self._voice_library_read,
                on_failure=self._voice_library_failed,
            )
        except Exception:  # noqa: BLE001 - shutting down: the next command tries again
            self._voice_reading = False

    def _voice_library_read(self, _operation_id: str, snapshot: Any) -> None:
        """UI thread: the worker's snapshot, or ``None`` when nothing changed."""
        self._voice_reading = False
        if snapshot is not None and self.insert_by_voice_on():
            self._voice_snapshot = snapshot

    def _voice_library_failed(self, _operation_id: str, error: BaseException) -> None:
        """UI thread: the files could not be read. The snapshot kept is used,
        and the next command tries again; a damaged file is Inkwell's to report."""
        import logging

        self._voice_reading = False
        logging.getLogger(__name__).warning(
            "insert by voice: the shared files could not be read (%s)", type(error).__name__
        )
