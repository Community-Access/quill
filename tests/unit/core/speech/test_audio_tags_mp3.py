"""MP3 tag edits keep what the editor does not own (#2877, #3281, #3305).

Driven through QUILL's adapter (:mod:`quill.core.speech.audio_tags` and
:mod:`quill.core.speech.chapters`), which is what the Tag Editor, Converter's
Edit Tags, Studio's Edit Tags Only and the Chapter Workbench all call. The
vendored ``audio_tags_core`` is deliberately untouched (``TestVendoring``).
"""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("mutagen")

from mutagen.id3 import APIC, COMM, ID3, TIT2, TPE1, USLT  # noqa: E402

from quill.core.speech import audio_tags  # noqa: E402
from quill.core.speech.chapters import Chapter, write_mp3_chapters  # noqa: E402


@pytest.fixture
def mp3(tmp_path: Path) -> Path:
    """A silent MP3 carrying what real files carry beside the edited frames."""
    path = tmp_path / "song.mp3"
    path.write_bytes((b"\xff\xfb\x90\x00" + b"\x00" * 413) * 4)
    id3 = ID3()
    id3.add(TIT2(encoding=3, text=["Original title"]))
    id3.add(TPE1(encoding=3, text=["Someone"]))
    # The gapless data first, so a reader taking "the first comment" is wrong.
    id3.add(COMM(encoding=3, lang="eng", desc="iTunSMPB", text=["gapless offsets"]))
    id3.add(COMM(encoding=3, lang="eng", desc="iTunNORM", text=["loudness"]))
    id3.add(COMM(encoding=3, lang="eng", desc="", text=["My note"]))
    id3.add(COMM(encoding=3, lang="deu", desc="Notiz", text=["Eine Notiz"]))
    id3.add(USLT(encoding=3, lang="eng", desc="", text="la la"))
    id3.add(USLT(encoding=3, lang="deu", desc="Deutsch", text="lalala"))
    id3.add(APIC(encoding=3, mime="image/png", type=4, desc="back", data=b"back-cover"))
    id3.add(APIC(encoding=3, mime="image/png", type=3, desc="", data=b"front-cover"))
    id3.save(str(path), v2_version=3)
    return path


def _comments(path: Path) -> dict[tuple[str, str], str]:
    return {(c.desc, c.lang): str(c.text[0]) for c in ID3(str(path)).getall("COMM")}


def _lyrics(path: Path) -> dict[tuple[str, str], str]:
    return {(u.desc, u.lang): str(u.text) for u in ID3(str(path)).getall("USLT")}


def _pictures(path: Path) -> dict[str, bytes]:
    return {p.desc: bytes(p.data) for p in ID3(str(path)).getall("APIC")}


def test_reading_shows_the_users_comment_lyrics_and_front_cover(mp3: Path) -> None:
    tags = audio_tags.read_tags(mp3)
    assert tags.get("comment") == "My note"
    assert tags.get("lyrics") == "la la"
    assert tags.cover is not None and tags.cover.data == b"front-cover"


def test_editing_the_title_keeps_every_other_comment_lyric_and_picture(mp3: Path) -> None:
    tags = audio_tags.read_tags(mp3)
    tags.set("title", "New title")
    audio_tags.write_tags(mp3, tags)

    assert str(ID3(str(mp3))["TIT2"].text[0]) == "New title"
    assert _comments(mp3) == {
        ("iTunSMPB", "eng"): "gapless offsets",
        ("iTunNORM", "eng"): "loudness",
        ("", "eng"): "My note",
        ("Notiz", "deu"): "Eine Notiz",
    }
    assert _lyrics(mp3) == {("", "eng"): "la la", ("Deutsch", "deu"): "lalala"}
    assert _pictures(mp3) == {"back": b"back-cover", "": b"front-cover"}


def test_editing_the_comment_lyrics_and_cover_replaces_only_those(mp3: Path) -> None:
    tags = audio_tags.read_tags(mp3)
    tags.set("comment", "Edited note")
    tags.set("lyrics", "new words")
    tags.cover = audio_tags.CoverArt(data=b"new-front", mime="image/png")
    audio_tags.write_tags(mp3, tags)

    assert _comments(mp3) == {
        ("iTunSMPB", "eng"): "gapless offsets",
        ("iTunNORM", "eng"): "loudness",
        ("", "eng"): "Edited note",
        ("Notiz", "deu"): "Eine Notiz",
    }
    assert _lyrics(mp3) == {("", "eng"): "new words", ("Deutsch", "deu"): "lalala"}
    assert _pictures(mp3) == {"back": b"back-cover", "": b"new-front"}


def test_a_replaced_comment_keeps_its_language(mp3: Path) -> None:
    id3 = ID3(str(mp3))
    id3.delall("COMM")
    id3.add(COMM(encoding=3, lang="fra", desc="", text=["Ma note"]))
    id3.save(str(mp3), v2_version=3)
    tags = audio_tags.read_tags(mp3)
    tags.set("comment", "Une autre note")
    audio_tags.write_tags(mp3, tags)
    assert _comments(mp3) == {("", "fra"): "Une autre note"}


def test_clearing_the_comment_lyrics_and_cover_removes_only_those(mp3: Path) -> None:
    tags = audio_tags.read_tags(mp3)
    tags.set("comment", "")
    tags.set("lyrics", "")
    tags.cover = None
    audio_tags.write_tags(mp3, tags)

    assert _comments(mp3) == {
        ("iTunSMPB", "eng"): "gapless offsets",
        ("iTunNORM", "eng"): "loudness",
        ("Notiz", "deu"): "Eine Notiz",
    }
    assert _lyrics(mp3) == {("Deutsch", "deu"): "lalala"}
    assert _pictures(mp3) == {"back": b"back-cover"}
    again = audio_tags.read_tags(mp3)
    # Described frames are never shown as the comment, so the field stays empty.
    assert again.get("comment") == ""
    assert again.get("lyrics") == ""
    # With the front cover gone, the back cover is the one the editor shows.
    assert again.cover is not None and again.cover.data == b"back-cover"


def test_an_emptied_title_stays_empty(mp3: Path) -> None:
    tags = audio_tags.read_tags(mp3)
    tags.set("title", "")
    tags.set("album", "An album")
    audio_tags.write_tags(mp3, tags)
    assert "TIT2" not in ID3(str(mp3))
    again = audio_tags.read_tags(mp3)
    assert again.get("title") == ""
    assert again.get("album") == "An album"


def test_a_bare_year_keeps_id3_v2_3_as_tyer(mp3: Path) -> None:
    tags = audio_tags.read_tags(mp3)
    tags.set("year", "1999")
    tags.set("original_date", "1975")
    assert audio_tags.preferred_id3_version(tags) == 3
    audio_tags.write_tags(mp3, tags)

    assert ID3(str(mp3)).version[:2] == (2, 3)
    raw = mp3.read_bytes()
    assert b"TYER" in raw and b"TDRC" not in raw
    again = audio_tags.read_tags(mp3)
    assert again.get("year") == "1999"
    assert again.get("original_date") == "1975"


@pytest.mark.parametrize(
    ("key", "value"),
    [("year", "1999-05-12"), ("original_date", "1975-02"), ("artist_sort", "Doe, Jane")],
)
def test_only_genuinely_v2_4_values_move_the_file(mp3: Path, key: str, value: str) -> None:
    tags = audio_tags.read_tags(mp3)
    tags.set("year", "2001")
    tags.set(key, value)
    assert audio_tags.preferred_id3_version(tags) == 4
    audio_tags.write_tags(mp3, tags)
    assert ID3(str(mp3)).version[:2] == (2, 4)
    assert audio_tags.read_tags(mp3).get(key) == value


def test_chapters_keep_a_bare_year_file_at_v2_3(mp3: Path) -> None:
    tags = audio_tags.read_tags(mp3)
    tags.set("year", "1999")
    audio_tags.write_tags(mp3, tags)
    write_mp3_chapters(mp3, [Chapter(index=0, title="One", start_ms=0, end_ms=1000)])

    id3 = ID3(str(mp3))
    assert id3.version[:2] == (2, 3)
    assert b"TYER" in mp3.read_bytes() and b"TDRC" not in mp3.read_bytes()
    assert [c.element_id for c in id3.getall("CHAP")] == ["ch0"]
    assert audio_tags.read_tags(mp3).get("year") == "1999"
    assert ("iTunSMPB", "eng") in _comments(mp3)


def test_tags_on_a_file_with_chapters_keep_the_chapters(mp3: Path) -> None:
    write_mp3_chapters(mp3, [Chapter(index=0, title="One", start_ms=0, end_ms=1000)])
    tags = audio_tags.read_tags(mp3)
    tags.set("title", "Retitled")
    audio_tags.write_tags(mp3, tags)
    assert len(ID3(str(mp3)).getall("CHAP")) == 1


def test_a_missing_mp3_is_refused_with_the_coded_error(tmp_path: Path) -> None:
    with pytest.raises(audio_tags.TagWriteError):
        audio_tags.write_tags(tmp_path / "gone.mp3", audio_tags.AudioTags())
    assert not (tmp_path / "gone.mp3").exists()


def test_chapters_still_reach_the_writer_when_the_version_pre_read_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Choosing the ID3 version is best effort: it must never skip the write."""
    from quill.core.speech import audio_tags_core, chapters

    def unreadable(_path):
        raise audio_tags_core.TagReadError("cannot read")

    seen: list[object] = []

    def writer(path, chapter_list, **kwargs):
        seen.append(kwargs.get("v2_version"))

    monkeypatch.setattr(chapters, "read_mp3_tags", unreadable)
    monkeypatch.setattr(audio_tags_core, "write_mp3_chapters", writer)
    write_mp3_chapters(tmp_path / "x.mp3", [Chapter(index=0, title="A", start_ms=0, end_ms=10)])
    assert seen == [None]
