"""Where the transcript reader keeps what you change, and its one setting.

**Speaker names survive reopening.** Renaming "Speaker 2" to "Dana Lee" in the
reader (F2) is work somebody did, and opening the same transcript tomorrow to
find "Speaker 2" again would throw it away. So the corrected transcript is
saved, as the model's own JSON (:meth:`TranscriptDocument.to_dict`):

* **A transcript file that is already QUILL's JSON** is saved in place: it is
  the transcript's store.
* **Any other transcript file** (WebVTT, SubRip, a podcast's JSON) gets a
  sidecar beside it, ``<name>.quill-transcript.json``. The original is never
  rewritten: a caption file is what a player reads, and a reader that edited
  it would be a reader you could not trust with one.
* **A transcript with no file** (a podcast episode's or a video's, fetched)
  is kept in the app's data folder under ``transcript-edits``, named for the
  episode or video.

Every saved copy carries ``source_sha256``, a fingerprint of the transcript it
was made from. A sidecar whose source has since changed is ignored rather than
laid over different words, so a publisher's corrected transcript wins over a
stale set of names.

**The setting**, "Say the speaker's name on every paragraph" (off), lives in
``transcript-reader.json`` in the data folder: one file every app reads, so it
is the same in QUILL, QUILL Lite, QUILL Transcribe, QUILL Cast and Quill Radio.

wx-free. Writes are atomic (``write_json_atomic``).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from quill.core.storage import write_json_atomic
from quill.core.transcription.document import TranscriptDocument, TranscriptFormatError

__all__ = [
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
    from quill.core.paths import running_app_data_dir

    return running_app_data_dir()


@dataclass(frozen=True)
class TranscriptStore:
    """One transcript's saved copy: where it goes, and what it was made from."""

    path: Path
    #: The source's fingerprint; "" for a store that *is* the source.
    source: str = ""

    def load(self) -> TranscriptDocument | None:
        """The saved transcript, or None when there is none or it is stale."""
        if not self.source:
            return None  # the source itself: whoever opened it has it already
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(data, dict) or data.get("source_sha256") != self.source:
            return None
        try:
            return TranscriptDocument.from_dict(data)
        except TranscriptFormatError:
            return None

    def save(self, doc: TranscriptDocument) -> None:
        """Write *doc* here. Raises :class:`OSError` when it cannot be written."""
        data = doc.to_dict()
        if self.source:
            data["source_sha256"] = self.source
        self.path.parent.mkdir(parents=True, exist_ok=True)
        write_json_atomic(self.path, data, sort_keys=False)


def _is_model_json(text: str) -> bool:
    try:
        data = json.loads(text)
    except ValueError:
        return False
    return isinstance(data, dict) and "schema" in data and "turns" in data


def for_file(path: Path, content: str) -> TranscriptStore:
    """The store for a transcript opened from *path*, whose text is *content*."""
    if _is_model_json(content):
        return TranscriptStore(path)
    return TranscriptStore(path.with_name(path.name + SIDECAR_SUFFIX), fingerprint(content))


def for_key(key: str, content: str) -> TranscriptStore:
    """The store for a fetched transcript, named by *key* (an episode, a video)."""
    name = hashlib.sha256(key.encode("utf-8")).hexdigest()[:32] + ".json"
    return TranscriptStore(_data_dir() / EDITS_FOLDER / name, fingerprint(content))


def _preferences_path() -> Path:
    return _data_dir() / PREFERENCES_FILE


def load_repeat_speaker() -> bool:
    """Whether every paragraph starts with the speaker's name (default off)."""
    try:
        data = json.loads(_preferences_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return bool(data.get("repeat_speaker", False)) if isinstance(data, dict) else False


def save_repeat_speaker(on: bool) -> None:
    """Keep the setting for every transcript. Raises :class:`OSError` on failure."""
    path = _preferences_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(path, {"repeat_speaker": bool(on)})
