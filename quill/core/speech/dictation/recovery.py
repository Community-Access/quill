"""Dictation recovery repository (PRD §22).

Every dictation is treated as a recoverable transaction: the audio is saved to
disk *before* transcription begins, alongside a JSON sidecar of session metadata
and (once available) the transcript text. If QUILL crashes or is suspended mid
session, the next launch can discover the orphaned files and offer to transcribe,
review, or discard them (PRD §22.4) — speech is never silently lost.

Storage layout (PRD §22.1)::

    <app data>/recovery/dictation/
        <session-id>.wav    raw captured audio (16 kHz mono PCM)
        <session-id>.json   session metadata (small anchor context only)
        <session-id>.txt    transcript, written once transcription succeeds

This module is wx-free and does no audio capture itself: the caller hands it the
already-captured WAV bytes (or a path to move) and the session record.
"""

from __future__ import annotations

import shutil
import time
from dataclasses import dataclass
from pathlib import Path

from quill.core.paths import app_data_dir
from quill.core.speech.dictation.session import DictationSession, is_safe_session_id
from quill.core.storage import read_json, write_json_atomic


@dataclass(frozen=True, slots=True)
class RecoveredSession:
    """An incomplete session discovered at startup (PRD §22.4)."""

    session: DictationSession
    audio_path: Path | None
    transcript_path: Path | None
    metadata_path: Path


#: The error a record carries when its sidecar named another session's files
#: (B13): it is listed by its own file name and only its own files are used.
INCONSISTENT_RECORD = "inconsistent recovery record"

#: Where the review window is, by the menu's own labels (FUX-05).
HISTORY_MENU_PATH = "Tools, Speech, Locked Dictation, Dictation History and Review"


def state_words(session: DictationSession) -> str:
    """What happened to this recording, in words rather than the stored codes.

    The window listed ``done / deferred``; nobody should have to know what
    the repository calls a state to decide what to do with their own speech.
    """
    if getattr(session, "error", None) == INCONSISTENT_RECORD:
        return "Record did not match its files; only its own are used"
    transcribed = session.transcription_state
    if transcribed in ("pending", "running"):
        return "Not transcribed yet"
    if transcribed == "failed":
        return "Transcription failed"
    if transcribed == "empty":
        return "No speech heard"
    if session.insertion_state == "failed":
        return "Transcribed, could not be inserted"
    return "Transcribed, not inserted yet"


def when_words(started_at: float, now: float | None = None) -> str:
    """``today at 14:05`` or ``on 13 November at 14:05``: when it was said."""
    moment = time.localtime(started_at)
    today = time.localtime(time.time() if now is None else now)
    clock = time.strftime("%H:%M", moment)
    if moment[:3] == today[:3]:
        return f"today at {clock}"
    return f"on {moment.tm_mday} {time.strftime('%B', moment)} at {clock}"


def _transcript_of(item: RecoveredSession) -> str:
    """The words of a waiting recording, from its transcript file when there is one."""
    if item.transcript_path is not None:
        try:
            with item.transcript_path.open(encoding="utf-8", errors="replace") as handle:
                return handle.read(2000)
        except OSError:
            pass
    return item.session.transcript or ""


def startup_sentence(pending: list[RecoveredSession], now: float | None = None) -> str:
    """Said once at launch when recordings wait (FUX-05): what, when, and where.

    Names the newest recording by when it was made and how it begins, so the
    person can tell which dictation this is without opening anything; the menu
    path is the menu's own, so following it arrives.
    """
    if not pending:
        return ""
    newest = pending[0]  # list_incomplete is newest first
    when = when_words(newest.session.started_at, now)
    words = " ".join(_transcript_of(newest).split()[:8])
    begins = f', beginning "{words}"' if words else ""
    if len(pending) == 1:
        return (
            f"A dictation recording from {when}{begins} was never inserted. "
            f"{HISTORY_MENU_PATH} has it."
        )
    return (
        f"{len(pending)} dictation recordings were never inserted; the newest is from "
        f"{when}{begins}. {HISTORY_MENU_PATH} lists them."
    )


def recovery_root() -> Path:
    """The ``recovery/dictation`` directory under the QUILL data dir."""
    return app_data_dir() / "recovery" / "dictation"


class DictationRecoveryRepository:
    """Persist, list, and clean up dictation recovery items.

    ``root`` defaults to :func:`recovery_root` but is injectable so tests can use
    a temporary directory without touching the user's real data folder.
    """

    def __init__(self, root: Path | None = None) -> None:
        self._root = root if root is not None else recovery_root()

    @property
    def root(self) -> Path:
        return self._root

    def _ensure_root(self) -> Path:
        self._root.mkdir(parents=True, exist_ok=True)
        return self._root

    # -- paths ------------------------------------------------------------- #

    def audio_path(self, session_id: str) -> Path:
        return self._own(session_id, ".wav")

    def metadata_path(self, session_id: str) -> Path:
        return self._own(session_id, ".json")

    def transcript_path(self, session_id: str) -> Path:
        return self._own(session_id, ".txt")

    def _own(self, session_id: str, suffix: str) -> Path:
        """A recovery file of *session_id*, always directly in the recovery
        folder. Raises ``ValueError`` for an id that could name anything else
        (a separator, "..", a drive), so no record reaches outside it (B13)."""
        if not is_safe_session_id(session_id):
            raise ValueError(f"not a dictation session id: {session_id!r}")
        return self._root / f"{session_id}{suffix}"

    def _read_own(self, meta: Path) -> dict[str, object] | None:
        """A sidecar's data, bound to the files it is named for (B13).

        The file name is what identifies a record: a ``session_id`` inside it
        that names a different session would list, insert or delete *that*
        session's recording. Such a record is kept under its own name and
        marked :data:`INCONSISTENT_RECORD`, so the review window says so and
        the other session is left exactly as it was. Stored paths that are not
        this record's own files are dropped.
        """
        data = read_json(meta, default=None)
        if not isinstance(data, dict) or not is_safe_session_id(meta.stem):
            return None
        own = dict(data)
        if own.get("session_id") != meta.stem:
            own["session_id"] = meta.stem
            own["error"] = INCONSISTENT_RECORD
        for key, suffix in (("audio_path", ".wav"), ("transcript_path", ".txt")):
            stored = own.get(key)
            if stored is not None and stored != str(self._own(meta.stem, suffix)):
                own[key] = None
        return own

    # -- writes ------------------------------------------------------------ #

    def save_audio(self, session: DictationSession, source_wav: Path) -> Path:
        """Move a captured WAV into recovery storage and stamp the session.

        Returns the destination path. The session's ``audio_path`` /
        ``audio_state`` are updated in place and the sidecar is rewritten so the
        on-disk metadata always reflects "audio is saved" before any transcription
        is attempted (PRD §14.2 step 3, §22.1).
        """
        self._ensure_root()
        dest = self.audio_path(session.session_id)
        try:
            shutil.move(str(source_wav), str(dest))
        except (OSError, shutil.Error):
            # Fall back to a copy if the move crosses devices or the source is
            # locked; a readable source must still end up preserved.
            shutil.copyfile(str(source_wav), str(dest))
        session.audio_path = str(dest)
        session.audio_state = "saved"
        self.save_metadata(session)
        return dest

    def save_metadata(self, session: DictationSession) -> Path:
        """Write/refresh the JSON sidecar for ``session`` (atomic)."""
        self._ensure_root()
        path = self.metadata_path(session.session_id)
        write_json_atomic(path, session.to_dict())
        return path

    def save_transcript(self, session: DictationSession, text: str) -> Path:
        """Persist the transcript text and refresh the sidecar state."""
        self._ensure_root()
        path = self.transcript_path(session.session_id)
        path.write_text(text, encoding="utf-8", newline="\n")
        session.transcript = text
        session.transcript_path = str(path)
        session.transcription_state = "done"
        self.save_metadata(session)
        return path

    # -- discovery --------------------------------------------------------- #

    def list_incomplete(self) -> list[RecoveredSession]:
        """Return sessions whose insertion never completed, newest first.

        A session is "incomplete" (and therefore offered for recovery) when its
        sidecar exists and its ``insertion_state`` is not ``inserted`` — i.e. the
        audio/transcript was never successfully placed into a document. A take
        in which no speech was recognized is settled, not incomplete: there are
        no words waiting to go in, so it is never announced as "never inserted"
        (#3320, row 23) and :meth:`cleanup_expired` treats it like an inserted one.
        """
        if not self._root.is_dir():
            return []
        items: list[RecoveredSession] = []
        for meta in sorted(self._root.glob("*.json")):
            data = self._read_own(meta)
            if data is None:
                continue
            session = DictationSession.from_dict(data)
            if _settled(session):
                continue
            audio = self.audio_path(session.session_id)
            transcript = self.transcript_path(session.session_id)
            items.append(
                RecoveredSession(
                    session=session,
                    audio_path=audio if audio.exists() else None,
                    transcript_path=transcript if transcript.exists() else None,
                    metadata_path=meta,
                )
            )
        items.sort(key=lambda item: item.session.started_at, reverse=True)
        return items

    # -- cleanup ----------------------------------------------------------- #

    def delete(self, session_id: str) -> None:
        """Remove all recovery files for one session (PRD §22.3, §23 delete).

        An id that is not a plain session id deletes nothing (B13)."""
        if not is_safe_session_id(session_id):
            return
        for path in (
            self.audio_path(session_id),
            self.metadata_path(session_id),
            self.transcript_path(session_id),
        ):
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass

    def cleanup_expired(self, *, retain_seconds: float, now: float | None = None) -> int:
        """Delete *settled* sessions older than ``retain_seconds``.

        Only sessions whose insertion succeeded, or in which no speech was
        recognized, are eligible — incomplete sessions are kept until the user
        acts on them (PRD §22.3). A no-speech take is kept exactly as long as a
        completed one: the same deliberate retention setting, no longer. ``retain_seconds``
        of 0 means "never keep a completed recording" (delete immediately).
        Returns the number of sessions deleted. Negative ``retain_seconds`` is
        treated as "keep forever" and deletes nothing.
        """
        if retain_seconds < 0 or not self._root.is_dir():
            return 0
        clock = now if now is not None else time.time()
        removed = 0
        for meta in list(self._root.glob("*.json")):
            data = self._read_own(meta)
            if data is None:
                continue
            session = DictationSession.from_dict(data)
            if not _settled(session):
                continue
            stamp = session.stopped_at or session.started_at
            if clock - stamp >= retain_seconds:
                self.delete(session.session_id)
                removed += 1
        return removed


def _settled(session: DictationSession) -> bool:
    """Nothing is waiting to go in: the words landed, or there were none."""
    return session.insertion_state == "inserted" or session.transcription_state == "empty"
