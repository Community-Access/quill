"""The Tag Editor's save keeps the frames it does not show (#2877, #3281).

``open_tags_in_editor`` is the route Converter's Edit Tags (Ctrl+T), Studio's
Edit Tags Only and Audio Studio share; the Chapter Workbench's full Tag Editor
writes through ``_write_all_tags``. Both are driven here against a real MP3,
with only the modal dialog replaced.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
import wx

pytest.importorskip("mutagen")

from mutagen.id3 import APIC, COMM, ID3, TIT2, USLT  # noqa: E402

from quill.core.speech import audio_tags  # noqa: E402
from quill.core.speech.ffmpeg import AudioMetadata  # noqa: E402


@pytest.fixture
def mp3(tmp_path: Path) -> Path:
    path = tmp_path / "Music" / "song.mp3"
    path.parent.mkdir()
    path.write_bytes((b"\xff\xfb\x90\x00" + b"\x00" * 413) * 4)
    id3 = ID3()
    id3.add(TIT2(encoding=3, text=["Original"]))
    id3.add(COMM(encoding=3, lang="eng", desc="iTunSMPB", text=["gapless offsets"]))
    id3.add(COMM(encoding=3, lang="eng", desc="", text=["My note"]))
    id3.add(USLT(encoding=3, lang="deu", desc="Deutsch", text="lalala"))
    id3.add(APIC(encoding=3, mime="image/png", type=4, desc="back", data=b"back-cover"))
    id3.add(APIC(encoding=3, mime="image/png", type=3, desc="", data=b"front-cover"))
    id3.save(str(path), v2_version=3)
    return path


def _assert_kept(path: Path) -> None:
    id3 = ID3(str(path))
    assert id3.version[:2] == (2, 3)
    assert {c.desc for c in id3.getall("COMM")} >= {"iTunSMPB"}
    assert "Deutsch" in [u.desc for u in id3.getall("USLT")]
    assert {p.desc: bytes(p.data) for p in id3.getall("APIC")}["back"] == b"back-cover"


def test_saving_in_the_tag_editor_keeps_unrelated_frames(monkeypatch, mp3: Path) -> None:
    from quill.ui.audio_studio import tag_editor

    def edit(_parent, tags, **_kwargs):
        edited = tags.copy()
        edited.set("title", "Fixed")
        edited.set("year", "1999")
        edited.set("comment", "")
        return SimpleNamespace(result=lambda: edited, Destroy=lambda: None)

    monkeypatch.setattr(tag_editor, "TagEditorDialog", edit)
    monkeypatch.setattr("quill.ui.outcome_report.keep_outcome", lambda *_a, **_k: None)
    spoken: list[str] = []
    frame = SimpleNamespace(
        frame=None, _announce=spoken.append, _show_modal_dialog=lambda *_a: wx.ID_OK
    )
    tag_editor.open_tags_in_editor(frame, mp3)

    assert spoken and spoken[0].startswith("Saved the tags of song.mp3")
    _assert_kept(mp3)
    id3 = ID3(str(mp3))
    assert str(id3["TIT2"].text[0]) == "Fixed"
    assert b"TYER" in mp3.read_bytes()
    # Clearing the comment removed the comment, and only the comment.
    assert [c.desc for c in id3.getall("COMM")] == ["iTunSMPB"]
    assert {p.desc for p in id3.getall("APIC")} == {"back", ""}


def test_the_workbench_tag_write_keeps_unrelated_frames(mp3: Path) -> None:
    from quill.core.speech.book_file import BookFile
    from quill.ui.audio_studio.chapter_workbench_edits import ChapterEditsMixin

    full = audio_tags.read_tags(mp3)
    full.set("lyrics", "new words")
    book = BookFile(
        path=mp3,
        tags=AudioMetadata(title="", album="A book", year="2001", comment="My note"),
        chapters=[],
        total_ms=0,
    )
    ChapterEditsMixin._write_all_tags(mp3, full, book)

    _assert_kept(mp3)
    again = audio_tags.read_tags(mp3)
    assert again.get("title") == ""
    assert again.get("year") == "2001"
    assert again.get("lyrics") == "new words"
    assert again.get("comment") == "My note"
