"""Tests for opening and saving existing chaptered audiobooks (MP3 path)."""

from __future__ import annotations

from pathlib import Path

import pytest

mutagen = pytest.importorskip("mutagen")

from quill.core.speech.book_file import (  # noqa: E402
    BookFile,
    BookReadError,
    build_m4b_remux_command,
    read_book,
    save_mp3_book,
)
from quill.core.speech.chapters import Chapter, write_mp3_chapters  # noqa: E402
from quill.core.speech.ffmpeg import AudioMetadata  # noqa: E402


@pytest.fixture
def silent_mp3(tmp_path: Path) -> Path:
    """A minimal valid MP3 (silent frames) to tag in place."""
    path = tmp_path / "book.mp3"
    frame = b"\xff\xfb\x90\x00" + b"\x00" * 413
    path.write_bytes(frame * 4)
    return path


def _chapters() -> list[Chapter]:
    return [
        Chapter(index=0, title="Intro", start_ms=0, end_ms=60_000),
        Chapter(index=1, title="Body", start_ms=60_000, end_ms=180_000),
    ]


def test_read_book_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(BookReadError):
        read_book(tmp_path / "nope.mp3")


def test_mp3_book_round_trip(silent_mp3: Path) -> None:
    write_mp3_chapters(silent_mp3, _chapters())
    book = read_book(silent_mp3)
    assert [c.title for c in book.chapters] == ["Intro", "Body"]
    assert book.kind == "mp3"

    # Edit: rename a chapter, set tags, save in place, read back.
    book.chapters[1].title = "The Long Road"
    book.tags = AudioMetadata(
        album="My Book", artist="Jane Doe", album_artist="Sam Reader", genre="Fiction", year="2026"
    )
    save_mp3_book(book)
    again = read_book(silent_mp3)
    assert [c.title for c in again.chapters] == ["Intro", "The Long Road"]
    assert again.tags.album == "My Book"
    assert again.tags.artist == "Jane Doe"
    assert again.tags.album_artist == "Sam Reader"
    assert again.tags.genre == "Fiction"
    assert again.tags.year == "2026"


def test_mp3_without_chapters_opens_as_single_chapter(silent_mp3: Path, monkeypatch) -> None:
    # No CHAP frames and no ffprobe: duration comes from the chapter fallback.
    import quill.core.speech.book_file as book_file

    monkeypatch.setattr("quill.core.speech.ffmpeg.probe_duration_ms", lambda _p, **_k: 120_000)
    book = book_file.read_book(silent_mp3)
    assert len(book.chapters) == 1
    assert book.chapters[0].start_ms == 0
    assert book.chapters[0].end_ms == 120_000
    assert book.chapters[0].title == "book"


def test_m4b_remux_command_is_lossless_copy() -> None:
    args = build_m4b_remux_command("ffmpeg", Path("in.m4b"), Path("meta.ffmeta"), Path("out.m4b"))
    assert args[args.index("-c") + 1] == "copy"
    assert "-map_chapters" in args and "-map_metadata" in args
    assert args[args.index("-f") + 1] == "ipod"
    assert args[-1] == "out.m4b"


def test_m4b_remux_command_maps_audio_and_video_only() -> None:
    """Never `-map 0`: a stray data/subtitle stream on a real source file
    breaks the ipod muxer ("Tag text incompatible with output codec id"),
    found via a real end-to-end save. Only audio + optional video (cover)."""
    args = build_m4b_remux_command("ffmpeg", Path("in.m4b"), Path("meta.ffmeta"), Path("out.m4b"))
    map_indices = [i for i, a in enumerate(args) if a == "-map"]
    mapped = [args[i + 1] for i in map_indices]
    assert mapped == ["0:a", "0:v?"]


def test_save_m4b_refuses_same_path(tmp_path: Path, monkeypatch) -> None:
    from quill.core.speech.book_file import save_m4b_book_as
    from quill.core.speech.ffmpeg import TranscodeError

    src = tmp_path / "book.m4b"
    src.write_bytes(b"stub")
    book = BookFile(path=src, tags=AudioMetadata(), chapters=_chapters(), total_ms=180_000)
    monkeypatch.setattr("quill.core.speech.book_file.find_ffmpeg", lambda: "ffmpeg")
    with pytest.raises(TranscodeError):
        save_m4b_book_as(book, src)


def test_real_corpus_sample_round_trips() -> None:
    """The committed real-audio fixture opens with its known chapters and tags."""
    sample = Path(__file__).parents[3] / "corpus" / "audio" / "chaptered-sample.mp3"
    assert sample.is_file(), "tests/corpus/audio/chaptered-sample.mp3 is missing"
    book = read_book(sample)
    assert [c.title for c in book.chapters] == ["Opening", "Address", "Closing"]
    assert book.tags.album == "Challenger Address (chaptered sample)"
    assert book.tags.genre == "Speech"


def _with_foreign_comments(path: Path) -> None:
    """Tags a real file carries beside the user's comment (#2877, #3305)."""
    from mutagen.id3 import APIC, COMM, ID3, TIT2

    id3 = ID3()
    id3.add(TIT2(encoding=3, text=["Original title"]))
    id3.add(COMM(encoding=3, lang="eng", desc="", text=["My note"]))
    id3.add(COMM(encoding=3, lang="eng", desc="iTunSMPB", text=["gapless offsets"]))
    id3.add(COMM(encoding=3, lang="deu", desc="Notiz", text=["Eine Notiz"]))
    id3.add(APIC(encoding=3, mime="image/png", type=4, desc="back", data=b"back-cover"))
    id3.save(str(path), v2_version=3)


def test_saving_a_book_keeps_comments_it_does_not_show(silent_mp3: Path) -> None:
    from mutagen.id3 import ID3

    _with_foreign_comments(silent_mp3)
    write_mp3_chapters(silent_mp3, _chapters())
    book = read_book(silent_mp3)
    assert book.tags.comment == "My note"
    book.tags.comment = "Edited note"
    save_mp3_book(book)

    id3 = ID3(str(silent_mp3))
    comments = {(c.desc, c.lang): str(c.text[0]) for c in id3.getall("COMM")}
    assert comments == {
        ("", "eng"): "Edited note",
        ("iTunSMPB", "eng"): "gapless offsets",
        ("Notiz", "deu"): "Eine Notiz",
    }
    assert [bytes(p.data) for p in id3.getall("APIC")] == [b"back-cover"]
    assert read_book(silent_mp3).tags.comment == "Edited note"


def test_clearing_the_comment_removes_only_that_comment(silent_mp3: Path) -> None:
    from mutagen.id3 import ID3

    _with_foreign_comments(silent_mp3)
    write_mp3_chapters(silent_mp3, _chapters())
    book = read_book(silent_mp3)
    book.tags.comment = ""
    save_mp3_book(book)

    id3 = ID3(str(silent_mp3))
    assert sorted(c.desc for c in id3.getall("COMM")) == ["Notiz", "iTunSMPB"]
    # A described comment (gapless data, a note) is never shown as the comment,
    # so the cleared field reopens empty.
    assert read_book(silent_mp3).tags.comment == ""


def test_an_emptied_title_stays_empty_rather_than_becoming_the_album(silent_mp3: Path) -> None:
    from mutagen.id3 import ID3

    _with_foreign_comments(silent_mp3)
    write_mp3_chapters(silent_mp3, _chapters())
    book = read_book(silent_mp3)
    assert book.tags.title == "Original title"
    book.tags.title = ""
    book.tags.album = "My Book"
    save_mp3_book(book)

    assert "TIT2" not in ID3(str(silent_mp3))
    again = read_book(silent_mp3)
    assert again.tags.title == ""
    assert again.tags.album == "My Book"
