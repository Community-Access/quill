"""The service the UI calls: recording, wipe on disable, paste recent, marks, append, keys."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.clipboard_history import commands
from quill.core.clipboard_history.clipman import ClipmanEntry
from quill.core.clipboard_history.config import ClipboardHistoryConfig, load_config
from quill.core.clipboard_history.keys import ClashKind
from quill.core.clipboard_history.privacy import CaptureContext, ClipboardCapture, SkipReason
from quill.core.clipboard_history.service import CLIPMAN_QUESTION, ClipboardHistoryService
from quill.core.clipboard_history.store import HISTORY_FILENAME
from quill.core.copy_tray import CopyTray
from tests.unit.core.clipboard_history.cliphist_fakes import FakeClipboard, FakeProtector

PLAIN = CaptureContext(owner_process="notepad.exe")


def _service(tmp_path: Path, *, on: bool = True, clip: FakeClipboard | None = None):
    service = ClipboardHistoryService(
        tmp_path,
        protector=FakeProtector(),
        clipboard=clip or FakeClipboard(),
        tray=CopyTray(tmp_path),
    )
    if on:
        service.set_enabled(True)
    return service


def _copy(service: ClipboardHistoryService, clip: FakeClipboard, text: str, ctx=PLAIN):
    sequence = clip.copy(text)
    return service.on_clipboard_change(ClipboardCapture(text=text, sequence=sequence), ctx)


def test_off_by_default_and_nothing_recorded(tmp_path: Path) -> None:
    clip = FakeClipboard()
    service = _service(tmp_path, on=False, clip=clip)
    assert service.config.enabled is False
    outcome = _copy(service, clip, "not kept")
    assert (outcome.recorded, outcome.reason) == (False, SkipReason.DISABLED)
    assert not (tmp_path / HISTORY_FILENAME).exists()


def test_turning_on_records_and_turning_off_wipes_disk_and_memory(tmp_path: Path) -> None:
    clip = FakeClipboard()
    service = _service(tmp_path, clip=clip)
    assert _copy(service, clip, "remember me").recorded
    assert (tmp_path / HISTORY_FILENAME).exists()
    service.mark(service.store.entries()[0].entry_id)
    sentence = service.set_enabled(False)
    assert sentence == "Clipboard history off. Everything it kept has been deleted."
    assert len(service.store) == 0 and len(service.marks) == 0
    assert not (tmp_path / HISTORY_FILENAME).exists()
    assert load_config(tmp_path).enabled is False


def test_a_history_file_left_while_off_is_wiped_at_start(tmp_path: Path) -> None:
    clip = FakeClipboard()
    service = _service(tmp_path, clip=clip)
    _copy(service, clip, "left behind")
    # Simulate a build that saved "off" but died before wiping.
    (tmp_path / "clipboard_history_settings.json").write_text('{"enabled": false}', "utf-8")
    again = _service(tmp_path, on=False)
    assert len(again.store) == 0
    assert not (tmp_path / HISTORY_FILENAME).exists()


def test_own_writes_are_not_recorded(tmp_path: Path) -> None:
    clip = FakeClipboard()
    service = _service(tmp_path, clip=clip)
    _copy(service, clip, "first")
    _copy(service, clip, "second")
    entry_id = service.store.recent(2).entry_id  # type: ignore[union-attr]
    assert service.copy_back(entry_id).startswith("Copied:")
    outcome = service.on_clipboard_change(
        ClipboardCapture(text="first", sequence=clip.sequence), PLAIN
    )
    assert outcome.reason is SkipReason.OWN_WRITE
    assert [e.text for e in service.store.entries()] == ["second", "first"]


def test_paste_recent_gives_text_and_a_sentence(tmp_path: Path) -> None:
    clip = FakeClipboard()
    service = _service(tmp_path, clip=clip)
    for text in ("oldest", "middle", "newest words here"):
        _copy(service, clip, text)
    offer = service.paste_recent(1)
    assert offer.text == "newest words here"
    assert offer.sentence == "1: Text, 1 line: newest words here"
    assert service.paste_recent(3).text == "oldest"
    assert service.paste_recent(5).sentence == "Nothing at 5. The history holds 3 entries."
    assert service.command_for_key("Alt+Shift+3") == commands.recent_command(3)


def test_paste_recent_with_history_off_explains(tmp_path: Path) -> None:
    service = _service(tmp_path, on=False)
    offer = service.paste_recent(1)
    assert offer.text == "" and "history is off" in offer.sentence
    # Its keys are not taken while the history is off.
    assert commands.recent_command(1) not in service.key_bindings()
    # The slots have no keys until chosen; a chosen one works with the history off.
    assert "clipboard.slot_paste_1" not in service.key_bindings()
    keys = ("Alt+Shift+F4",) + ("",) * 11
    service.update_config(service.config.with_changes(slot_paste_keys=keys))
    assert service.key_bindings()["clipboard.slot_paste_1"] == "Alt+Shift+F4"


def test_pin_name_delete_clear_and_search(tmp_path: Path) -> None:
    clip = FakeClipboard()
    service = _service(tmp_path, clip=clip)
    _copy(service, clip, "12 High Street")
    _copy(service, clip, "other")
    entry_id = service.store.recent(2).entry_id  # type: ignore[union-attr]
    assert service.rename(entry_id, "Address") == "Named Address."
    assert service.set_pinned(entry_id, True).startswith("Pinned")
    assert [e.name for e in service.search("address")] == ["Address"]
    assert service.clear_all(keep_pinned=True) == "Cleared 1 entry. Pinned entries were kept."
    assert service.delete(entry_id) == "Deleted."
    assert service.delete(entry_id) == "That entry is no longer in the history."
    assert service.clear_all() == "The clipboard history was already empty."


def test_mark_then_paste_in_order_and_combine(tmp_path: Path) -> None:
    clip = FakeClipboard()
    service = _service(tmp_path, clip=clip)
    for text in ("Sam Smith", "12 High Street", "Leeds"):
        _copy(service, clip, text)
    by_text = {e.text: e.entry_id for e in service.store.entries()}
    for text in ("Sam Smith", "12 High Street", "Leeds"):
        service.mark(by_text[text])
    assert service.start_paste_in_order().startswith("Paste in order: 3 entries")
    assert service.paste_in_order_active
    first = service.paste_next_marked()
    second = service.paste_next_marked()
    third = service.paste_next_marked()
    assert [s.text for s in (first, second, third) if s] == ["Sam Smith", "12 High Street", "Leeds"]
    assert third is not None and third.sentence == "3 of 3, the last one"
    assert service.paste_next_marked() is None
    assert service.combine_marked(", ") == "Sam Smith, 12 High Street, Leeds"


def test_append_mode_writes_the_joined_text_and_records_each_piece(tmp_path: Path) -> None:
    clip = FakeClipboard("start")
    service = _service(tmp_path, clip=clip)
    assert service.toggle_append_mode().startswith("Append mode on")
    outcome = _copy(service, clip, "more")
    assert outcome.appended and outcome.recorded
    assert clip.text == "start\nmore"
    # Inkwell's own write of the joined text comes back as a change: ignored.
    echo = service.on_clipboard_change(
        ClipboardCapture(text=clip.text, sequence=clip.sequence), PLAIN
    )
    assert echo.reason is SkipReason.OWN_WRITE and not echo.appended
    _copy(service, clip, "end")
    assert clip.text == "start\nmore\nend"
    assert [e.text for e in service.store.entries()] == ["end", "more"]
    assert service.toggle_append_mode().startswith("Append mode off")


def test_append_mode_never_carries_a_private_copy_along(tmp_path: Path) -> None:
    clip = FakeClipboard("start")
    service = _service(tmp_path, clip=clip)
    service.toggle_append_mode()
    secret = _copy(service, clip, "hunter2", CaptureContext(owner_process="keepass.exe"))
    assert not secret.appended and secret.reason is SkipReason.PASSWORD_MANAGER
    assert clip.text == "hunter2"  # left exactly as the password manager put it
    marked = _copy(service, clip, "token", CaptureContext(marked_private=True))
    assert not marked.appended


def test_append_mode_works_with_the_history_off(tmp_path: Path) -> None:
    clip = FakeClipboard("a")
    service = _service(tmp_path, on=False, clip=clip)
    service.toggle_append_mode()
    outcome = _copy(service, clip, "b")
    assert outcome.appended and not outcome.recorded
    assert clip.text == "a\nb"


def test_clear_after_paste_only_when_chosen(tmp_path: Path) -> None:
    clip = FakeClipboard("x")
    service = _service(tmp_path, clip=clip)
    assert service.after_paste() == ""
    assert clip.text == "x"
    service.update_config(service.config.with_changes(clear_after_paste=True))
    assert service.after_paste() == "Clipboard cleared after pasting."
    assert clip.text == ""


def test_speak_and_clear_the_clipboard(tmp_path: Path) -> None:
    clip = FakeClipboard("read me")
    service = _service(tmp_path, on=False, clip=clip)
    assert service.speak_clipboard() == "Clipboard, text, 1 line: read me"
    assert service.clear_clipboard() == "Clipboard cleared."
    assert clip.text == ""
    clip.busy = True
    assert "Could not read" in service.speak_clipboard()
    assert "Could not clear" in service.clear_clipboard()


def test_clip_slots_from_the_clipboard(tmp_path: Path) -> None:
    clip = FakeClipboard("slot text")
    service = _service(tmp_path, on=False, clip=clip)
    assert service.store_slot(5) == "Stored in slot 5: slot text"
    assert service.paste_slot(5).text == "slot text"
    assert service.speak_slot(5) == "Slot 5: slot text"
    assert CopyTray(tmp_path).paste_from(5) == "slot text"


def test_key_clashes_cover_the_whole_key_set(tmp_path: Path) -> None:
    service = _service(tmp_path, on=False)
    chosen = service.config.with_changes(
        speak_clipboard_key="Alt+Shift+1",
        slot_paste_keys=tuple(f"Alt+Shift+F{n}" for n in range(1, 13)),
    )
    clashes = service.key_clashes(
        chosen,
        taken_elsewhere=lambda chord: chord == "Alt+Shift+F3",
        held_by_us=[],
    )
    kinds = {(c.command, c.kind) for c in clashes}
    assert ("clipboard.speak", ClashKind.DUPLICATE) in kinds
    assert ("clipboard.slot_paste_3", ClashKind.ANOTHER_PROGRAM) in kinds
    other = next(c for c in clashes if c.kind is ClashKind.ANOTHER_PROGRAM)
    assert other.sentence == (
        "Alt+Shift+F3 for Paste from clip slot 3: another program is already using that key."
    )


def test_every_command_has_a_label() -> None:
    bindings = commands.key_bindings(ClipboardHistoryConfig(enabled=True), live_only=False)
    assert set(bindings) <= set(commands.COMMAND_LABELS)
    assert commands.COMMAND_LABELS[commands.recent_command(10)] == (
        "Paste 10th most recent clipboard entry"
    )


def test_the_clipman_question_defaults_to_keeping_clipman(tmp_path: Path) -> None:
    service = _service(tmp_path, on=False)
    assert service.needs_clipman_question(clipman_running=True)
    assert not service.needs_clipman_question(clipman_running=False)
    assert "Keep using Clipman" in CLIPMAN_QUESTION
    sentence = service.answer_clipman_question(keep_inkwell_too=False)
    assert "stays off" in sentence and service.config.enabled is False
    assert not service.needs_clipman_question(clipman_running=True)
    assert service.answer_clipman_question(keep_inkwell_too=True).startswith("Clipboard history on")
    assert service.config.enabled and service.config.clipman_choice == "both"


def test_import_clipman_keeps_names_pins_and_skips_repeats(tmp_path: Path) -> None:
    clip = FakeClipboard()
    service = _service(tmp_path, clip=clip)
    _copy(service, clip, "already here")
    entries = [
        ClipmanEntry("1", "newest", name="Greeting", pinned=True),
        ClipmanEntry("2", "already here"),
        ClipmanEntry("3", "oldest", group="Work"),
    ]
    assert service.import_clipman(entries) == (
        "Imported 2 Clipman entries. 1 was already in the history."
    )
    texts = [e.text for e in service.store.entries()]
    assert texts[0] == "newest"
    newest = service.store.recent(1)
    assert newest is not None and (newest.name, newest.pinned, newest.origin) == (
        "Greeting",
        True,
        "clipman",
    )
    off = _service(tmp_path / "off", on=False)
    assert "Turn on clipboard history first" in off.import_clipman(entries)


def test_clipman_view_stores_nothing(tmp_path: Path) -> None:
    service = _service(tmp_path)
    rows = service.clipman_view([ClipmanEntry("ab", "text", name="N")])
    assert rows[0].entry_id == "clipman:ab" and rows[0].name == "N"
    assert len(service.store) == 0


@pytest.mark.parametrize("position", [0, 11])
def test_paste_recent_out_of_range(tmp_path: Path, position: int) -> None:
    clip = FakeClipboard()
    service = _service(tmp_path, clip=clip)
    _copy(service, clip, "x")
    assert service.paste_recent(position).text == ""
