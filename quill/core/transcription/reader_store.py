"""Where the transcript reader keeps your speaker edits and display settings.

**Speaker names survive reopening.** Renaming "Speaker 2" to "Dana Lee" in the
reader (F2) is work somebody did, and opening the same transcript tomorrow to
find "Speaker 2" again would throw it away. So the corrected transcript is
saved, as the model's own JSON (:meth:`TranscriptDocument.to_dict`):

* **A local transcript** gets a sidecar, including when the source itself
  is structured JSON. A reader must not replace a published caption file
  or discard fields from a document written by a newer version.
* **A transcript with no file** (a podcast episode's or a video's, fetched)
  is kept in the app's data folder under ``transcript-edits``, named for the
  episode or video.

Every saved copy carries ``source_sha256``, a fingerprint of the transcript it
was made from. A sidecar whose source has since changed is ignored rather than
laid over different words, so a publisher's corrected transcript wins over a
stale set of names.

Speaker display, repeated names, timestamp placement and interval are
shared across the recording readers. The first opening can use the host's
legacy detail setting. A choice made just for an export is never saved.

wx-free. Writes are atomic (``write_json_atomic``).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, replace
from pathlib import Path

from quill.core.podcasts.transcripts import TranscriptCue
from quill.core.storage import write_json_atomic
from quill.core.transcription.document import TranscriptDocument, TranscriptFormatError
from quill.core.transcription.options import (
    TIMESTAMP_CHOICES,
    TranscriptRenderOptions,
    from_legacy_detail,
)

__all__ = [
    "load_options",
    "save_options",
    "recording_format",
    "remember_format",
    "cast_find_speakers",
    "remember_cast_speakers",
    "visible_timestamps",
    "EDITS_FOLDER",
    "PREFERENCES_FILE",
    "SIDECAR_SUFFIX",
    "TranscriptStore",
    "fingerprint",
    "for_file",
    "for_key",
    "load_repeat_speaker",
    "save_repeat_speaker",
]

SIDECAR_SUFFIX = ".quill-transcript.json"
EDITS_FOLDER = "transcript-edits"
PREFERENCES_FILE = "transcript-reader.json"


def fingerprint(content: str | bytes) -> str:
    """A SHA-256 of the transcript a saved copy was made from."""
    data = content.encode("utf-8") if isinstance(content, str) else content
    return hashlib.sha256(data).hexdigest()


def _data_dir() -> Path:
    from quill.core.paths import app_data_dir

    return app_data_dir()


@dataclass(frozen=True)
class TranscriptStore:
    """One transcript's saved copy: where it goes, and what it was made from."""

    path: Path
    #: The source's fingerprint; "" for a store that *is* the source.
    source: str = ""

    def load_source(self) -> tuple[TranscriptDocument | None, tuple[TranscriptCue, ...]]:
        """Read the verified companion document and any original source timings."""
        if not self.source:
            return None, ()
        try:
            if self.path.stat().st_size > 64 * 1024 * 1024:
                return None, ()
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or data.get("source_sha256") != self.source:
                return None, ()
            doc = TranscriptDocument.from_dict(data)
            if not doc.turns:
                return None, ()
            cues = tuple(
                TranscriptCue(int(start), int(end), str(words), str(speaker))
                for start, end, words, speaker in data.get("source_cues", ())
            )
            if any(c.start_ms < 0 or c.end_ms < c.start_ms for c in cues):
                return None, ()
            return doc, cues
        except (
            OSError,
            ValueError,
            TypeError,
            OverflowError,
            RecursionError,
            TranscriptFormatError,
        ):
            return None, ()

    def load(self) -> TranscriptDocument | None:
        return self.load_source()[0]

    def save(self, doc: TranscriptDocument, *, cues: tuple[TranscriptCue, ...] = ()) -> None:
        """Write *doc* here. Include phrase timings for a queue's plain-text source."""
        data = doc.to_dict()
        if self.source:
            data["source_sha256"] = self.source
        if cues:
            data["source_cues"] = [[c.start_ms, c.end_ms, c.text, c.speaker] for c in cues]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        write_json_atomic(self.path, data, sort_keys=False)


def for_file(path: Path, content: str) -> TranscriptStore:
    """The saved version of a local transcript, separate from the original."""
    return TranscriptStore(path.with_name(path.name + SIDECAR_SUFFIX), fingerprint(content))


def for_key(key: str, content: str) -> TranscriptStore:
    """The store for a fetched transcript, named by *key* (an episode, a video)."""
    name = hashlib.sha256(key.encode("utf-8")).hexdigest()[:32] + ".json"
    return TranscriptStore(_data_dir() / EDITS_FOLDER / name, fingerprint(content))


def _preferences_path() -> Path:
    return _data_dir() / PREFERENCES_FILE


def _read_options() -> dict[str, object]:
    try:
        data = json.loads(_preferences_path().read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def load_options(legacy: str = "") -> TranscriptRenderOptions:
    """Start with the previous Cast/Radio setting until a reader choice is made."""
    base = from_legacy_detail(legacy) if legacy else TranscriptRenderOptions()
    data = _read_options()
    show = data.get("show_speakers", base.show_speakers)
    times = data.get("timestamps")
    minutes = data.get("interval_minutes")
    return replace(
        base,
        show_speakers=show if isinstance(show, bool) else base.show_speakers,
        repeat_speaker_on_continuation=data.get("repeat_speaker") is True,
        timestamps=str(times) if times in TIMESTAMP_CHOICES else base.timestamps,
        interval_minutes=minutes if type(minutes) is int and 1 <= minutes <= 1440 else 5,
    )


def visible_timestamps() -> str:
    """The last display mode to restore with Shift+T."""
    saved = _read_options().get("visible_timestamps")
    return str(saved) if saved in TIMESTAMP_CHOICES and saved != "none" else "headings"


def save_options(options: TranscriptRenderOptions) -> None:
    """Write all reader settings in one atomic replacement, preserving unknown fields."""
    path = _preferences_path()
    data = _read_options()
    data.update(
        show_speakers=options.show_speakers,
        repeat_speaker=options.repeat_speaker_on_continuation,
        timestamps=options.timestamps,
        interval_minutes=options.interval_minutes,
    )
    if options.timestamps != "none":
        data["visible_timestamps"] = options.timestamps
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(path, data)


def load_repeat_speaker() -> bool:
    return load_options().repeat_speaker_on_continuation


def save_repeat_speaker(on: bool) -> None:
    save_options(replace(load_options(), repeat_speaker_on_continuation=bool(on)))


def recording_format(app: str, default: str) -> str:
    """Remember only the last chosen format, separately in each host."""
    from quill.core.transcription.recording_output import FORMATS

    formats = _read_options().get("recording_formats")
    fmt = formats.get(app) if isinstance(formats, dict) else None
    if fmt in FORMATS and (default == "document" or fmt != "document"):
        return str(fmt)
    return default


def remember_format(app: str, fmt: str) -> bool:
    """Never remember the cursor destination, a source path, speaker count or media."""
    from quill.core.transcription.recording_output import FORMATS

    if not app or fmt not in FORMATS:
        return False
    data = _read_options()
    formats = data.get("recording_formats")
    chosen = dict(formats) if isinstance(formats, dict) else {}
    if chosen.get(app) == fmt:
        return True
    chosen[app] = fmt
    data["recording_formats"] = chosen
    path = _preferences_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        write_json_atomic(path, data)
    except OSError:
        return False
    return True


def cast_find_speakers() -> bool:
    """Cast has no editor dictation profile. Its switch is local to Cast."""
    return _read_options().get("cast_find_speakers") is not False


def remember_cast_speakers(value: bool) -> None:
    data = _read_options()
    data["cast_find_speakers"] = bool(value)
    path = _preferences_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(path, data)
