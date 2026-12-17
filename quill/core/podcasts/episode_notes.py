"""Timestamped notes on a moment in a podcast episode.

The most QUILL-native idea in the Podcasts feature set -- no mainstream
podcast app does this, and it follows directly from QUILL already being a
notes-and-writing tool, not just a player. Deliberately its own small
atomic-JSON store rather than a literal reuse of Sticky Notes (freeform,
no anchor at all) or Inline Notes (anchored to a text quote): a moment in
an audio timeline is a different kind of anchor than either of those, so
forcing it into one would mean bolting an audio-position concept onto a
system that was never shaped for it. Same storage shape as both, though --
one atomic-JSON file, one dataclass, no surprises.

wx-free, strict-typed.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock

from quill.core.paths import app_data_dir
from quill.core.podcasts.library_transaction import _exclusive
from quill.core.podcasts.models_queue import coerce_int
from quill.core.storage import (
    StoreUnreadableError,
    read_json,
    read_json_strict,
    retry_on_transient_lock,
    write_json_atomic,
)

_FILENAME = "podcast_episode_notes.json"
# Local edits can queue directly behind the current writer. Polling the
# filesystem instead spends the OS retry budget on our own active commit.
_LOCAL_WRITER = Lock()
#: How long a second local note waits for the one being saved before saying so.
LOCAL_WAIT_SECONDS = 0.6


@dataclass(frozen=True, slots=True)
class EpisodeNote:
    note_id: str
    show_id: str
    episode_guid: str
    position_ms: int
    text: str
    created_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "note_id": self.note_id,
            "show_id": self.show_id,
            "episode_guid": self.episode_guid,
            "position_ms": self.position_ms,
            "text": self.text,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> EpisodeNote | None:
        note_id = str(data.get("note_id", "")).strip()
        show_id = str(data.get("show_id", "")).strip()
        episode_guid = str(data.get("episode_guid", "")).strip()
        text = str(data.get("text", "")).strip()
        # The text is optional (list.md 4.2). A note with nothing written on
        # it is a **bookmark** -- "I was here" -- which is the most common
        # kind, and demanding a sentence for it was demanding a sentence.
        # The three ids are still required: a note anchored to nothing is not
        # a bookmark, it is a row that cannot be jumped to.
        if not note_id or not show_id or not episode_guid:
            return None
        position_ms = data.get("position_ms")
        return cls(
            note_id=note_id,
            show_id=show_id,
            episode_guid=episode_guid,
            position_ms=coerce_int(position_ms, 0) if isinstance(position_ms, (int, float)) else 0,
            text=text,
            created_at=str(data.get("created_at", "")),
        )


def episode_notes_path() -> Path:
    return app_data_dir() / _FILENAME


def load_episode_notes() -> list[EpisodeNote]:
    raw = read_json(episode_notes_path(), default=[])
    if not isinstance(raw, list):
        return []
    notes: list[EpisodeNote] = []
    for entry in raw:
        if isinstance(entry, dict):
            note = EpisodeNote.from_dict(entry)
            if note is not None:
                notes.append(note)
    return notes


def save_episode_notes(notes: list[EpisodeNote]) -> None:
    write_json_atomic(episode_notes_path(), [note.to_dict() for note in notes])


@contextmanager
def _edit_notes() -> Iterator[list[EpisodeNote]]:
    """Hold a sibling lock from the strict read through replacement across processes."""
    path = episode_notes_path()
    with ExitStack() as stack:
        if not _LOCAL_WRITER.acquire(timeout=LOCAL_WAIT_SECONDS):
            raise TimeoutError("Another episode note is still saving. Please try again.")
        stack.callback(_LOCAL_WRITER.release)
        retry_on_transient_lock(lambda: stack.enter_context(_exclusive(path)))
        raw = read_json_strict(path, default=[])
        if not isinstance(raw, list):
            raise StoreUnreadableError("The notes file has an unexpected format.", damaged=True)
        originals: dict[str, dict[str, object]] = {}
        notes: list[EpisodeNote] = []
        for entry in raw:
            note = EpisodeNote.from_dict(entry) if isinstance(entry, dict) else None
            if note is None or note.note_id in originals:
                raise StoreUnreadableError("The notes file has an invalid entry.", damaged=True)
            originals[note.note_id] = entry
            notes.append(note)
        before = notes.copy()
        yield notes
        if notes != before:
            # Keep unrelated records byte-for-field, including unknown metadata.
            rows = [originals.get(note.note_id, note.to_dict()) for note in notes]
            write_json_atomic(path, rows)


def notes_for_episode(
    notes: list[EpisodeNote], show_id: str, episode_guid: str
) -> list[EpisodeNote]:
    """This episode's notes, earliest timestamp first."""
    matching = [n for n in notes if n.show_id == show_id and n.episode_guid == episode_guid]
    return sorted(matching, key=lambda n: n.position_ms)


def add_episode_note(
    show_id: str, episode_guid: str, position_ms: int, text: str = ""
) -> list[EpisodeNote]:
    """Load, append a new note, save, and return the full updated list.

    *text* defaults to empty, which makes this the bookmark verb as well as
    the note verb -- one store, one list, one jump, and the difference is
    whether anybody had something to say.
    """
    with _edit_notes() as notes:
        notes.append(
            EpisodeNote(
                note_id=uuid.uuid4().hex,
                show_id=show_id,
                episode_guid=episode_guid,
                position_ms=max(0, position_ms),
                text=text.strip(),
                created_at=datetime.now(UTC).isoformat(),
            )
        )
    return notes


#: The one note a listener keeps *about* an episode rather than at a moment in
#: it: Now Playing's "Your note" field. Stored with the rest, at position 0,
#: under an id that says what it is, so every list and jump treats it as a note
#: at the start and this module can find it again.
EPISODE_NOTE_PREFIX = "about:"


def episode_level_note(
    notes: list[EpisodeNote], show_id: str, episode_guid: str
) -> EpisodeNote | None:
    """The episode's own note, if the listener wrote one."""
    for note in notes:
        if (
            note.show_id == show_id
            and note.episode_guid == episode_guid
            and note.note_id.startswith(EPISODE_NOTE_PREFIX)
        ):
            return note
    return None


def set_episode_level_note(show_id: str, episode_guid: str, text: str) -> bool:
    """Write, replace or (with empty *text*) remove the episode's own note.

    Returns whether anything changed, so the caller can stay quiet when the
    field was left as it was.
    """
    with _edit_notes() as notes:
        existing = episode_level_note(notes, show_id, episode_guid)
        clean = text.strip()
        if existing is None and not clean:
            return False
        if existing is not None and existing.text == clean:
            return False
        if existing is not None:
            notes.remove(existing)
        if clean:
            notes.append(
                EpisodeNote(
                    note_id=EPISODE_NOTE_PREFIX + uuid.uuid4().hex,
                    show_id=show_id,
                    episode_guid=episode_guid,
                    position_ms=0,
                    text=clean,
                    created_at=datetime.now(UTC).isoformat(),
                )
            )
    return True


def delete_episode_note(note_id: str) -> list[EpisodeNote]:
    """Load, remove *note_id* if present, save, and return the updated list."""
    with _edit_notes() as notes:
        notes[:] = [note for note in notes if note.note_id != note_id]
    return notes


def format_timestamp(position_ms: int) -> str:
    """``m:ss`` (or ``h:mm:ss``) for a position, for written text only.

    Written down it is unambiguous; **spoken** it is not, which is why every
    announcement in the podcast stack says "3 minutes 10 seconds" instead.
    This form exists for the clipboard and the notes list, where the reader
    has the surrounding words to disambiguate it.
    """
    total_seconds = max(0, position_ms) // 1000
    minutes, seconds = divmod(total_seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes}:{seconds:02d}"


def format_note_for_sharing(
    note: EpisodeNote,
    *,
    show_title: str = "",
    episode_title: str = "",
    audio_url: str = "",
) -> str:
    """One note as text somebody else can actually use.

    Sharing a bookmark is item 9 applied to a note: the useful thing to hand
    over is not the note's text alone but *where in what* it points -- so the
    episode, the show, the timestamp, the note, and the link travel together.
    Pasted into a message, that reads as a complete thought; the note text on
    its own reads as a fragment nobody can act on.

    Everything except the note itself is optional, because a note whose show
    has since been unsubscribed should still copy rather than raise. Absent
    parts are simply left out instead of appearing as empty labels.
    """
    lines: list[str] = []
    heading = " -- ".join(part for part in (episode_title, show_title) if part.strip())
    if heading:
        lines.append(heading)
    # A bookmark has no text (4.2), and "At 3:10:" with a dangling colon is
    # a sentence that promised something and did not deliver it.
    stamp = format_timestamp(note.position_ms)
    lines.append(f"At {stamp}: {note.text}".rstrip() if note.text.strip() else f"At {stamp}")
    if audio_url.strip():
        lines.append(audio_url.strip())
    return "\n".join(lines)
