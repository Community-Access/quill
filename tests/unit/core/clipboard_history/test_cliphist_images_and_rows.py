"""Pictures in the clipboard history, Open Link and Open Folder, and Clipman's rows.

IW-CLIP-9 (each entry described, pictures included; Open Link and Open Folder
enabled exactly when they can act) and IW-CLIP-17 (Clipman's entries shown
beside Inkwell's, stored nowhere). Pure: a fake protector and clipboard.
"""

from __future__ import annotations

import struct
from pathlib import Path

import pytest

from quill.core.clipboard_history import images, presentation
from quill.core.clipboard_history import store as store_module
from quill.core.clipboard_history.clipman import ClipmanEntry
from quill.core.clipboard_history.config import ClipboardHistoryConfig
from quill.core.clipboard_history.images import ImageStore, dib_dimensions, size_words
from quill.core.clipboard_history.model import (
    EntryKind,
    HistoryEntry,
    describe,
    folder_target,
    link_target,
    spoken_summary,
)
from quill.core.clipboard_history.privacy import (
    CaptureContext,
    ClipboardCapture,
    SkipReason,
    screen,
)
from quill.core.clipboard_history.service import ClipboardHistoryService
from quill.core.clipboard_history.store import HISTORY_FILENAME, HistoryStore
from tests.unit.core.clipboard_history.cliphist_fakes import FakeClipboard, FakeProtector

ON = ClipboardHistoryConfig(enabled=True)
EDGE = CaptureContext(owner_process="msedge.exe")


def dib(width: int, height: int, *, top_down: bool = False, fill: int = 0) -> bytes:
    """A 32-bit device-independent bitmap of *width* by *height*."""
    pixels = bytes([fill % 256]) * (width * height * 4)
    header = struct.pack(
        "<IiiHHIIiiII",
        40,
        width,
        -height if top_down else height,
        1,
        32,
        0,
        len(pixels),
        0,
        0,
        0,
        0,
    )
    return header + pixels


def _store(tmp_path: Path, protector=None, **kw) -> HistoryStore:
    return HistoryStore(tmp_path / HISTORY_FILENAME, protector, max_entries=100, **kw)


# -- what a picture is ------------------------------------------------------- #


def test_the_dimensions_come_from_the_bitmap_header() -> None:
    assert dib_dimensions(dib(1024, 768)) == (1024, 768)
    assert dib_dimensions(dib(3, 2, top_down=True)) == (3, 2)
    core = struct.pack("<IHHHH", 12, 640, 480, 1, 24)
    assert dib_dimensions(core) == (640, 480)
    assert dib_dimensions(b"not a picture at all") is None
    assert dib_dimensions(b"") is None


def test_sizes_are_said_the_way_people_say_them() -> None:
    assert size_words(1) == "1 byte"
    assert size_words(800) == "800 bytes"
    assert size_words(12 * 1024) == "12 KB"
    assert size_words(3_250_000) == "3.1 MB"


def test_a_picture_is_described_by_shape_size_and_program() -> None:
    entry = HistoryEntry(
        "a" * 32,
        EntryKind.IMAGE,
        "",
        0,
        0,
        source_program="C:\\Program Files\\Edge\\msedge.exe",
        image_width=1024,
        image_height=768,
        image_bytes=3_250_000,
        image_digest="d",
    )
    assert describe(entry) == "Image, 1024 by 768, 3.1 MB"
    assert spoken_summary(entry) == "Image, 1024 by 768, 3.1 MB, from Edge"
    order, words, source, _pinned = presentation.row_columns(entry, 0)
    assert (order, words, source) == ("", "Image, 1024 by 768, 3.1 MB", "Edge")


def test_a_picture_entry_round_trips_without_text_and_needs_its_digest() -> None:
    entry = HistoryEntry(
        "b" * 32, EntryKind.IMAGE, "", 1, 2, image_width=5, image_height=6, image_digest="x"
    )
    again = HistoryEntry.from_mapping(entry.to_mapping())
    assert again is not None and again.image_width == 5 and again.image_digest == "x"
    raw = entry.to_mapping()
    raw["image_digest"] = ""
    assert HistoryEntry.from_mapping(raw) is None


# -- what is kept ------------------------------------------------------------ #


def test_privacy_rules_still_come_first_for_a_picture() -> None:
    picture = ClipboardCapture(image=dib(4, 4), sequence=5)
    assert screen(picture, EDGE, ON) is None
    private = CaptureContext(owner_process="msedge.exe", marked_private=True)
    assert screen(picture, private, ON) is SkipReason.PRIVATE_MARKER
    manager = CaptureContext(owner_process="keepass.exe")
    assert screen(picture, manager, ON) is SkipReason.PASSWORD_MANAGER
    excluded = ON.with_changes(exclude_programs=["msedge.exe"])
    assert screen(picture, EDGE, excluded) is SkipReason.EXCLUDED_PROGRAM


def test_pictures_can_be_left_out_and_are_skipped_when_too_large() -> None:
    picture = ClipboardCapture(image=dib(4, 4))
    assert screen(picture, EDGE, ON.with_changes(record_images=False)) is SkipReason.IMAGES_OFF
    huge = ClipboardCapture(image_bytes=images.MAX_IMAGE_BYTES + 1)
    assert screen(huge, EDGE, ON) is SkipReason.TOO_LARGE
    assert presentation.skip_note(SkipReason.TOO_LARGE)
    assert screen(ClipboardCapture(image=b"junk-not-a-bitmap"), EDGE, ON) is SkipReason.EMPTY


def test_a_kept_picture_is_a_protected_file_and_goes_with_its_entry(tmp_path: Path) -> None:
    protector = FakeProtector()
    store = _store(tmp_path, protector)
    data = dib(8, 6, fill=7)
    result = store.add_image(data, width=8, height=6, source_program="msedge.exe")
    assert result is not None and result.added
    entry_id = result.entry.entry_id
    picture = tmp_path / images.IMAGES_FOLDER / f"{entry_id}.dat"
    assert picture.is_file()
    assert data not in picture.read_bytes()  # never the bytes in the clear
    assert store.image_data(entry_id) == data
    # The same picture again moves to the top instead of being kept twice.
    store.add("text after")
    again = store.add_image(data, width=8, height=6)
    assert again is not None and not again.added and store.entries()[0].entry_id == entry_id
    assert store.delete(entry_id)
    assert not picture.exists()


def test_pictures_survive_a_restart_and_orphans_are_removed(tmp_path: Path) -> None:
    protector = FakeProtector()
    store = _store(tmp_path, protector)
    kept = store.add_image(dib(2, 2), width=2, height=2)
    assert kept is not None
    orphan = tmp_path / images.IMAGES_FOLDER / ("f" * 32 + ".dat")
    orphan.write_text("left behind", encoding="utf-8")
    reopened = _store(tmp_path, protector)
    assert [e.kind for e in reopened.entries()] == [EntryKind.IMAGE]
    assert reopened.image_data(kept.entry.entry_id) == dib(2, 2)
    assert not orphan.exists()


def test_an_entry_whose_picture_is_gone_is_dropped_on_load(tmp_path: Path) -> None:
    protector = FakeProtector()
    store = _store(tmp_path, protector)
    kept = store.add_image(dib(2, 2), width=2, height=2)
    store.add("words")
    assert kept is not None
    (tmp_path / images.IMAGES_FOLDER / f"{kept.entry.entry_id}.dat").unlink()
    assert [e.text for e in _store(tmp_path, protector).entries()] == ["words"]


def test_wiping_the_history_deletes_every_picture(tmp_path: Path) -> None:
    store = _store(tmp_path, FakeProtector())
    store.add_image(dib(2, 2), width=2, height=2)
    store.wipe()
    assert not (tmp_path / images.IMAGES_FOLDER).exists()


def test_only_so_many_pictures_are_kept_oldest_unpinned_first(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(store_module, "MAX_IMAGES_KEPT", 2)
    store = _store(tmp_path, FakeProtector())
    first = store.add_image(dib(1, 1, fill=1), width=1, height=1)
    assert first is not None
    store.set_pinned(first.entry.entry_id, True)
    second = store.add_image(dib(1, 1, fill=2), width=1, height=1)
    store.add("text is not counted")
    third = store.add_image(dib(1, 1, fill=3), width=1, height=1)
    assert second is not None and third is not None
    kept = {e.entry_id for e in store.entries() if e.kind is EntryKind.IMAGE}
    assert kept == {first.entry.entry_id, third.entry.entry_id}
    assert not (tmp_path / images.IMAGES_FOLDER / f"{second.entry.entry_id}.dat").exists()


def test_without_a_protector_pictures_live_in_memory_only(tmp_path: Path) -> None:
    pictures = ImageStore(tmp_path / "pics", None)
    assert pictures.put("c" * 32, b"bytes")
    assert pictures.get("c" * 32) == b"bytes" and not (tmp_path / "pics").exists()
    pictures.keep_only(set())
    assert pictures.get("c" * 32) is None


# -- the service ------------------------------------------------------------- #


def _service(tmp_path: Path) -> tuple[ClipboardHistoryService, FakeClipboard]:
    clip = FakeClipboard()
    service = ClipboardHistoryService(tmp_path, protector=FakeProtector(), clipboard=clip)
    service.set_enabled(True)
    return service, clip


def test_a_copied_picture_is_kept_and_copied_back_as_a_picture(tmp_path: Path) -> None:
    service, clip = _service(tmp_path)
    data = dib(1024, 768)
    outcome = service.on_clipboard_change(ClipboardCapture(image=data, sequence=500), EDGE)
    assert outcome.recorded and outcome.entry is not None
    entry = outcome.entry
    assert (entry.image_width, entry.image_height, entry.source_program) == (
        1024,
        768,
        "msedge.exe",
    )
    said = service.copy_back(entry.entry_id)
    assert clip.image == data and said.startswith("Copied: Image, 1024 by 768")
    assert service.is_own_write(clip.sequence)  # never recorded again


def test_paste_recent_puts_a_picture_on_the_clipboard_for_ctrl_v(tmp_path: Path) -> None:
    service, clip = _service(tmp_path)
    service.on_clipboard_change(ClipboardCapture(image=dib(3, 3), sequence=500), EDGE)
    offer = service.paste_recent(1)
    assert offer.image and offer.text == "" and clip.image == dib(3, 3)
    assert "Image, 3 by 3" in offer.sentence


def test_a_picture_cannot_be_marked(tmp_path: Path) -> None:
    service, _clip = _service(tmp_path)
    outcome = service.on_clipboard_change(ClipboardCapture(image=dib(3, 3), sequence=9), EDGE)
    assert outcome.entry is not None
    assert "cannot be marked" in service.mark(outcome.entry.entry_id)
    assert len(service.marks) == 0


def test_a_clipboard_that_cannot_take_pictures_says_so(tmp_path: Path) -> None:
    class TextOnly:
        def read_text(self) -> str:
            return ""

        def write_text(self, _text: str) -> int:
            return 1

        def clear(self) -> bool:
            return True

    service = ClipboardHistoryService(tmp_path, protector=FakeProtector(), clipboard=TextOnly())
    service.set_enabled(True)
    outcome = service.on_clipboard_change(ClipboardCapture(image=dib(2, 2), sequence=3), EDGE)
    assert outcome.entry is not None
    assert service.copy_back(outcome.entry.entry_id) == (
        "Pictures cannot be put on the clipboard here."
    )


# -- Open Link and Open Folder ----------------------------------------------- #


def _text(text: str) -> HistoryEntry:
    return HistoryEntry("e" * 32, EntryKind.TEXT, text, 0, 0)


def test_open_link_is_only_for_a_web_address() -> None:
    assert link_target(_text("https://example.com/page")) == "https://example.com/page"
    assert link_target(_text("  http://www.example.com  ")) == "http://www.example.com"
    assert link_target(_text("see https://example.com")) == ""
    assert link_target(_text("file:///C:/x.exe")) == ""
    assert link_target(_text("https://user:pw@example.com")) == ""
    assert presentation.entry_can("open_link", _text("https://example.com"))
    assert not presentation.entry_can("open_link", _text("plain words"))
    assert presentation.entry_refusal("open_link", _text("x")) == presentation.NOT_A_LINK


def test_open_folder_is_for_a_file_list_or_one_path() -> None:
    files = HistoryEntry("f" * 32, EntryKind.FILES, "C:\\a.txt\nC:\\b.txt", 0, 0,
                         files=("C:\\a.txt", "C:\\b.txt"))  # fmt: skip
    assert folder_target(files) == "C:\\a.txt"
    assert folder_target(_text('"C:\\Users\\Me\\Documents"')) == "C:\\Users\\Me\\Documents"
    assert folder_target(_text("\\\\server\\share\\x")) == "\\\\server\\share\\x"
    assert folder_target(_text("two\nlines")) == ""
    assert not presentation.entry_can("open_folder", _text("https://example.com"))
    assert not presentation.entry_can("open_folder", None)


def test_text_commands_are_not_for_a_picture() -> None:
    picture = HistoryEntry("a" * 32, EntryKind.IMAGE, "", 0, 0, image_digest="d")
    for command in ("mark", "abbreviation", "slot", "clipman", "open_link", "open_folder"):
        assert not presentation.entry_can(command, picture), command
    for command in ("paste", "copy", "pin", "name", "delete"):
        assert presentation.entry_can(command, picture), command


# -- Clipman's rows ---------------------------------------------------------- #


def test_clipmans_rows_change_nothing_and_skip_what_inkwell_lists() -> None:
    rows = ClipboardHistoryService.clipman_view([
        ClipmanEntry("1", "shared copy"),
        ClipmanEntry("2", "only in Clipman", name="Sig"),
    ])
    own = [_text("shared copy")]
    shown = presentation.clipman_rows(rows, own)
    assert [r.text for r in shown] == ["only in Clipman"]
    assert presentation.is_clipman_row(shown[0])
    assert presentation.row_columns(shown[0], 0)[2] == "Clipman"
    for command in ("pin", "name", "delete", "mark"):
        assert presentation.entry_refusal(command, shown[0]) == presentation.CLIPMAN_ROW_ONLY
    assert presentation.entry_can("paste", shown[0]) and presentation.entry_can("copy", shown[0])
    assert not presentation.entry_can("clipman", shown[0])
    assert presentation.clipman_rows(rows, own, "sig") == shown
    assert presentation.clipman_rows(rows, own, "clipman") == shown
    assert presentation.clipman_rows(rows, own, "nothing like it") == []
