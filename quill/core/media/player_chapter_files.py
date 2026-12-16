"""Verify chapter edits on private files and keep the first original in Backups."""

from __future__ import annotations

import hashlib
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

from quill.core.audio.chapter_plan import vorbis_chapter_comments, write_cue_beside
from quill.core.file_lock import guarded_write
from quill.core.media.player_chapters import ChapterDraft, title_text
from quill.core.media.player_edits import Revision, _lock, prepare_edit, revision
from quill.core.media.player_remux import MUXED, remux_chapters
from quill.core.paths import app_data_dir
from quill.core.speech.chapter_io import parse_cue_pairs
from quill.core.speech.chapters import Chapter, read_mp3_chapters, write_mp3_chapters

_COMMENTS = {".ogg", ".oga", ".opus", ".flac", ".spx"}
_MARKER = "REM QUILL PLAYER CHAPTERS 1\n"
_TIME = re.compile(r"(\d+):([0-5]\d):([0-5]\d)(?:\.(\d{1,3}))?")


@dataclass(frozen=True, slots=True)
class ChapterSave:
    destination: Path
    backup: Path | None
    original: Revision
    cue_original: Revision | None
    rows: tuple[Chapter, ...]

    def message(self) -> str:
        count = len(self.rows)
        text = f"Saved {count} chapter{'s' if count != 1 else ''} "
        if self.cue_original:
            text += f"in the CUE sheet {self.destination.name}. The recording is unchanged."
        else:
            text += f"into {self.destination.name}."
        if self.backup:
            text += f" The original is in {self.backup.parent}."
        return text


def _publish_new(temp: Path, dest: Path) -> None:
    """Expose only a complete new file. Never replace an unexpected sibling."""
    if os.name == "nt":
        os.rename(temp, dest)  # Windows rename fails on an existing destination
    else:
        os.link(temp, dest)
        temp.unlink()


def _backup(path: Path, expected: Revision) -> Path:
    root = app_data_dir() / "Backups"
    root.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(os.fsencode(os.path.normcase(path.absolute()))).hexdigest()[:20]
    with guarded_write(path, lock_path=_lock(path), require_lock=True):
        if revision(path) != expected:
            raise OSError("The source changed before the backup.")
        for stored in root.glob(f"*-{key}-*"):
            if stored.is_symlink() or not stored.is_file() or stored.stat().st_size == 0:
                raise OSError("Check the existing backup before saving chapters.")
            with stored.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256")
            if not stored.stem.endswith(f"-{key}-{digest.hexdigest()[:20]}"):
                raise OSError("The existing backup has changed. Check Backups first.")
            return stored
        with tempfile.TemporaryDirectory(dir=root, prefix=".player-") as folder:
            temp = Path(folder) / "original"
            digest = hashlib.sha256()
            with path.open("rb") as source, temp.open("xb") as output:
                while data := source.read(1024 * 1024):
                    digest.update(data)
                    output.write(data)
                output.flush()
                os.fsync(output.fileno())
            if revision(path) != expected or temp.stat().st_size != expected.size:
                raise OSError("The recording changed during backup.")
            backup = root / f"{path.stem[:50]}-{key}-{digest.hexdigest()[:20]}{path.suffix}"
            _publish_new(temp, backup)
            return backup


def _from_pairs(pairs: list[tuple[int, str]], duration: int) -> list[Chapter]:
    return [
        Chapter(i, title, start, pairs[i + 1][0] if i + 1 < len(pairs) else duration)
        for i, (start, title) in enumerate(pairs)
    ]


def _comments(path: Path, rows: list[Chapter] | None = None) -> list[Chapter]:
    import mutagen

    audio = mutagen.File(str(path))
    if audio is None:
        raise ValueError("Cannot read this recording's tags.")
    if rows is not None:
        if audio.tags is None:
            audio.add_tags()
        for key in list(audio.tags.keys()):
            if re.fullmatch(r"CHAPTER\d+(?:NAME)?", key.upper()):
                del audio.tags[key]
        for key, value in vorbis_chapter_comments(rows).items():
            audio.tags[key] = [value]
        audio.save()
        return _comments(path)
    tags = audio.tags or {}
    pairs = []
    for key in tags.keys():
        if not re.fullmatch(r"CHAPTER\d+", key.upper()):
            continue
        match = _TIME.fullmatch(tags[key][0])
        if not match:
            raise ValueError("Check the existing chapter times before editing.")
        h, m, s, ms = match.groups()
        start = (int(h) * 3600 + int(m) * 60 + int(s)) * 1000 + int((ms or "").ljust(3, "0"))
        name = tags.get(key + "NAME", [f"Chapter {int(key[7:])}"])[0]
        pairs.append((start, name))
    return _from_pairs(sorted(pairs), round(audio.info.length * 1000))


def _uses_cue(path: Path) -> bool:
    ext = path.suffix.lower()
    return ext not in _COMMENTS and ext not in MUXED and ext != ".mp3"


def _own_cue(path: Path) -> list[tuple[int, str]]:
    cue = path.with_suffix(".cue")
    if cue.is_symlink() or cue.stat().st_size > 4 * 1024 * 1024:
        raise ValueError("Keep the existing CUE sheet in its own editor.")
    text = cue.read_text(encoding="utf-8")
    if not text.startswith(_MARKER + f'FILE "{path.name}" ') or text.count("\nFILE ") != 1:
        raise ValueError("Keep the existing CUE sheet in its own editor.")
    return parse_cue_pairs(text.splitlines())


def cue_revision(path: Path) -> Revision | None:
    if not _uses_cue(path):
        return None
    target = path.with_suffix(".cue")
    if not target.exists():
        return None
    current = revision(target)
    _own_cue(path)
    return current


def read_track_chapters(path: Path) -> list[Chapter]:
    """Ordinary playback also discovers Player's own CUE sheets and Vorbis markers."""
    if path.suffix.lower() in _COMMENTS:
        return _comments(path)
    if _uses_cue(path) and path.with_suffix(".cue").is_file():
        from quill.core.speech.ffmpeg import probe_duration_ms

        try:
            pairs = _own_cue(path)
        except (OSError, ValueError):
            pass
        else:
            return _from_pairs(pairs, probe_duration_ms(path) or 0)
    from quill.core.speech.audiobook import read_chapters

    return read_chapters(path)


def _verify(want: list[Chapter], actual: list[Chapter], tolerance: int = 0) -> None:
    if len(want) != len(actual) or any(
        left.title != right.title or abs(left.start_ms - right.start_ms) > tolerance
        for left, right in zip(want, actual, strict=True)
    ):
        raise OSError("The saved chapters do not match the draft. The original is safe.")


def _save_cue(draft: ChapterDraft, rows: list[Chapter]) -> ChapterSave:
    path = draft.path
    target = path.with_suffix(".cue")
    if '"' in path.name or not path.name.isprintable() or any('"' in row.title for row in rows):
        raise ValueError("Use names without double quotes for a CUE sheet.")
    if target == path or cue_revision(path) != draft.cue_original:
        raise OSError("The CUE sheet changed. Reopen the recording.")
    backup = None
    with tempfile.TemporaryDirectory(dir=path.parent, prefix=".quill-cue-") as folder:
        fake = Path(folder) / path.name
        staged = write_cue_beside(fake, rows)
        text = _MARKER + staged.read_text(encoding="utf-8")
        with staged.open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        actual = _from_pairs(_own_cue(fake), draft.duration)
        _verify(rows, actual, 7)
        if draft.cue_original:
            backup = _backup(target, draft.cue_original)
        with guarded_write(target, lock_path=_lock(target), require_lock=True):
            if revision(path) != draft.original or cue_revision(path) != draft.cue_original:
                raise OSError("The recording or CUE sheet changed before save.")
            if draft.cue_original:
                os.replace(staged, target)
            else:
                _publish_new(staged, target)
    return ChapterSave(target, backup, draft.original, revision(target), tuple(actual))


def save_chapters(draft: ChapterDraft) -> ChapterSave:
    """Run on the background task manager after release. Do not mutate the draft."""
    path = draft.path
    if not draft.changed or revision(path) != draft.original:
        raise OSError("Check the recording and the unsaved changes before saving.")
    # The file may have changed after it was loaded, before the first keystroke.
    # Compare its on-disk markers as well as the revision captured at that keystroke.
    _verify(list(draft.saved), read_track_chapters(path), 7 if _uses_cue(path) else 1)
    rows = list(draft.rows)
    previous = -1
    for row in rows:
        if (
            title_text(row.title) != row.title
            or not previous < row.start_ms < row.end_ms
            or row.end_ms > draft.duration
        ):
            raise ValueError("Check chapter names and times before saving.")
        previous = row.start_ms
    if _uses_cue(path):
        return _save_cue(draft, rows)

    def update(staged: Path) -> bool:
        ext = path.suffix.lower()
        if ext == ".mp3":
            write_mp3_chapters(staged, rows)
            checked = read_mp3_chapters(staged)
        elif ext in _COMMENTS:
            checked = _comments(staged, rows)
        else:
            checked = remux_chapters(staged, rows)
        _verify(rows, checked, 1 if ext in MUXED else 0)
        return True

    edit = prepare_edit(path, draft.original, update)
    if edit is None:
        raise OSError("Could not prepare the edited recording.")
    try:
        backup = _backup(path, draft.original)
        if not edit.install():
            raise OSError("Close other programs using this file and save again.")
    finally:
        edit.discard()
    return ChapterSave(path, backup, revision(path), None, tuple(rows))
