"""Privacy and safety: what is never kept, size caps, encryption at rest, and the store."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from quill.core.clipboard_history.config import ClipboardHistoryConfig
from quill.core.clipboard_history.model import EntryKind
from quill.core.clipboard_history.privacy import (
    CaptureContext,
    ClipboardCapture,
    SkipReason,
    screen,
    sensitive_match,
)
from quill.core.clipboard_history.store import HISTORY_FILENAME, HistoryStore
from tests.unit.core.clipboard_history.cliphist_fakes import FakeProtector, OtherAccountProtector

ON = ClipboardHistoryConfig(enabled=True)
TEXT = ClipboardCapture(text="hello world", sequence=5)


def _ctx(**kw: object) -> CaptureContext:
    return CaptureContext(**kw)  # type: ignore[arg-type]


# -- screen --


def test_nothing_is_kept_while_history_is_off_which_is_the_default() -> None:
    assert ClipboardHistoryConfig().enabled is False
    assert screen(TEXT, _ctx(), ClipboardHistoryConfig()) is SkipReason.DISABLED


def test_an_ordinary_copy_is_kept() -> None:
    assert screen(TEXT, _ctx(owner_process="notepad.exe"), ON) is None


def test_paused_and_own_writes_are_not_kept() -> None:
    assert screen(TEXT, _ctx(), ON, paused=True) is SkipReason.PAUSED
    assert screen(TEXT, _ctx(own_write=True), ON) is SkipReason.OWN_WRITE


def test_excluded_formats_mark_a_copy_private() -> None:
    # ExcludeClipboardContentFromMonitorProcessing, CanIncludeInClipboardHistory=0
    # and CanUploadToCloudClipboard=0 all arrive as marked_private (the probe is
    # quill.core.private_clipboard.is_private_clipboard, tested below).
    assert screen(TEXT, _ctx(marked_private=True), ON) is SkipReason.PRIVATE_MARKER


@pytest.mark.parametrize(
    ("formats", "dwords", "private"),
    [
        ({"ExcludeClipboardContentFromMonitorProcessing"}, {}, True),
        ({"CanIncludeInClipboardHistory"}, {"CanIncludeInClipboardHistory": 0}, True),
        ({"CanUploadToCloudClipboard"}, {"CanUploadToCloudClipboard": 0}, True),
        ({"CanIncludeInClipboardHistory"}, {"CanIncludeInClipboardHistory": 1}, False),
        (set(), {}, False),
    ],
)
def test_the_marker_rule_the_history_relies_on(
    formats: set[str], dwords: dict[str, int], private: bool
) -> None:
    from quill.core.private_clipboard import is_private_clipboard

    assert is_private_clipboard(lambda name: name in formats, dwords.get) is private


@pytest.mark.parametrize(
    "context",
    [
        _ctx(owner_process="KeePass.exe"),
        _ctx(owner_process="C:\\Program Files\\Bitwarden\\Bitwarden.exe"),
        _ctx(foreground_process="1password.exe"),
        _ctx(foreground_process="credentialuibroker.exe"),
        _ctx(foreground_process="chrome.exe", foreground_title="Windows Security"),
    ],
)
def test_password_managers_and_sign_in_windows_are_never_kept(context: CaptureContext) -> None:
    assert screen(TEXT, context, ON) is SkipReason.PASSWORD_MANAGER


def test_a_password_field_in_front_is_never_kept() -> None:
    assert screen(TEXT, _ctx(password_field=True), ON) is SkipReason.PASSWORD_FIELD
    assert screen(TEXT, _ctx(password_field=None), ON) is None


def test_the_exclude_list_matches_program_file_names() -> None:
    config = ON.with_changes(exclude_programs=["Banking"])
    assert screen(TEXT, _ctx(owner_process="banking.exe"), config) is SkipReason.EXCLUDED_PROGRAM
    assert (
        screen(TEXT, _ctx(foreground_process="BANKING.EXE"), config) is SkipReason.EXCLUDED_PROGRAM
    )
    assert screen(TEXT, _ctx(foreground_title="banking.exe notes"), config) is None


def test_size_caps_skip_rather_than_cut() -> None:
    config = ON.with_changes(max_item_chars=10)
    assert screen(ClipboardCapture(text="x" * 11), _ctx(), config) is SkipReason.TOO_LARGE
    measured = ClipboardCapture(text="", text_chars=50)  # measured, never loaded
    assert screen(measured, _ctx(), config) is SkipReason.TOO_LARGE
    assert screen(ClipboardCapture(text="x" * 10), _ctx(), config) is None
    assert screen(ClipboardCapture(text="   "), _ctx(), ON) is SkipReason.EMPTY


def test_file_lists_are_kept_unless_off_or_too_many() -> None:
    files = ClipboardCapture(files=("C:\\a.txt", "C:\\b.txt"))
    assert screen(files, _ctx(), ON) is None
    assert screen(files, _ctx(), ON.with_changes(record_files=False)) is SkipReason.FILES_OFF
    many = ClipboardCapture(files=tuple(f"C:\\{n}" for n in range(1001)))
    assert screen(many, _ctx(), ON) is SkipReason.TOO_MANY_FILES


def test_optional_sensitive_patterns() -> None:
    config = ON.with_changes(sensitive_patterns=["card_number", "one_time_code", "long_key"])
    assert (
        screen(ClipboardCapture(text="4111 1111 1111 1111"), _ctx(), config) is SkipReason.SENSITIVE
    )
    assert screen(ClipboardCapture(text=" 482913 "), _ctx(), config) is SkipReason.SENSITIVE
    key = "sk_live_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6"
    assert screen(ClipboardCapture(text=key), _ctx(), config) is SkipReason.SENSITIVE
    # Off unless chosen, and not fooled by ordinary text.
    assert screen(ClipboardCapture(text="4111 1111 1111 1111"), _ctx(), ON) is None
    assert sensitive_match("4111 1111 1111 1112", ("card_number",)) == ""  # fails Luhn
    assert sensitive_match("call me on 482913 later", ("one_time_code",)) == ""
    assert sensitive_match("https://example.com/" + "a1" * 30, ("long_key",)) == ""


def test_ignore_switch_still_applies_every_privacy_rule() -> None:
    off = ClipboardHistoryConfig()
    assert screen(TEXT, _ctx(), off, ignore_switch=True) is None
    assert screen(TEXT, _ctx(marked_private=True), off, ignore_switch=True) is (
        SkipReason.PRIVATE_MARKER
    )


def test_a_capture_never_puts_its_text_in_its_repr() -> None:
    assert "hello" not in repr(TEXT)


# -- store --


def _store(tmp_path: Path, protector: object = None, **kw: object) -> HistoryStore:
    clock = iter(range(1000, 10**9, 1000))
    kw.setdefault("max_entries", 1000)
    return HistoryStore(
        tmp_path / HISTORY_FILENAME,
        protector if protector is not None else FakeProtector(),  # type: ignore[arg-type]
        clock=lambda: next(clock),
        **kw,  # type: ignore[arg-type]
    )


def test_repeats_move_to_the_top_and_keep_their_name_and_pin(tmp_path: Path) -> None:
    store = _store(tmp_path)
    first = store.add("alpha").entry
    store.add("beta")
    store.rename(first.entry_id, "First")
    store.set_pinned(first.entry_id, True)
    result = store.add("alpha")
    assert (result.added, result.moved_to_top) == (False, True)
    assert [e.text for e in store.entries()] == ["alpha", "beta"]
    top = store.recent(1)
    assert top is not None and (top.name, top.pinned, top.copy_count) == ("First", True, 2)


def test_the_limit_evicts_the_oldest_unpinned_and_never_a_pin(tmp_path: Path) -> None:
    store = _store(tmp_path, max_entries=3)
    oldest = store.add("one").entry
    store.set_pinned(oldest.entry_id, True)
    for text in ("two", "three", "four", "five"):
        store.add(text)
    assert [e.text for e in store.entries()] == ["five", "four", "one"]


def test_keep_days_expires_unpinned_entries_only(tmp_path: Path) -> None:
    now = [0]
    store = HistoryStore(
        tmp_path / HISTORY_FILENAME, FakeProtector(), max_entries=100, clock=lambda: now[0]
    )
    old = store.add("old").entry
    pinned = store.add("pinned old").entry
    store.set_pinned(pinned.entry_id, True)
    now[0] = 40 * 86_400_000
    store.add("new")
    store.set_limits(max_entries=100, keep_days=30)
    texts = [e.text for e in store.entries()]
    assert "old" not in texts and "pinned old" in texts and "new" in texts
    assert store.get(old.entry_id) is None


def test_search_delete_and_clear(tmp_path: Path) -> None:
    store = _store(tmp_path)
    a = store.add("the quick brown fox").entry
    store.add("lazy dog", name="Pet")
    assert [e.text for e in store.search("fox quick")] == ["the quick brown fox"]
    assert [e.text for e in store.search("pet")] == ["lazy dog"]
    assert store.delete(a.entry_id) is True
    assert store.delete(a.entry_id) is False
    keep = store.add("keep me").entry
    store.set_pinned(keep.entry_id, True)
    assert store.clear(keep_pinned=True) == 1
    assert [e.text for e in store.entries()] == ["keep me"]
    assert store.clear() == 1
    assert len(store) == 0


def test_the_file_never_holds_plain_text_and_reloads(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add("my bank PIN is 4321", source_program="notepad.exe")
    store.add("C:\\a.txt", kind=EntryKind.FILES, files=("C:\\a.txt",))
    raw = (tmp_path / HISTORY_FILENAME).read_text(encoding="utf-8")
    assert "4321" not in raw and "bank" not in raw and "notepad" not in raw
    assert json.loads(raw)["format"] == "quill-clipboard-history"
    again = _store(tmp_path)
    assert [e.text for e in again.entries()] == ["C:\\a.txt", "my bank PIN is 4321"]
    assert again.entries()[0].files == ("C:\\a.txt",)


def test_without_a_protector_nothing_is_written(tmp_path: Path) -> None:
    store = HistoryStore(tmp_path / HISTORY_FILENAME, None, max_entries=10)
    store.add("kept in memory only")
    assert store.persistent is False
    assert len(store) == 1
    assert not (tmp_path / HISTORY_FILENAME).exists()


def test_an_unreadable_file_is_kept_aside_never_overwritten(tmp_path: Path) -> None:
    _store(tmp_path).add("written by this account")
    store = _store(tmp_path, OtherAccountProtector())
    assert len(store) == 0
    assert "QUILL-CORE-CLIPHIST-STORE-UNREADABLE" in store.load_problem
    assert not (tmp_path / HISTORY_FILENAME).exists()
    assert (tmp_path / f"{HISTORY_FILENAME}.bad-1").exists()


def test_wipe_deletes_the_file(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add("gone soon")
    store.wipe()
    assert len(store) == 0
    assert not (tmp_path / HISTORY_FILENAME).exists()


@pytest.mark.skipif(sys.platform != "win32", reason="DPAPI is Windows-only")
def test_dpapi_encryption_round_trip(tmp_path: Path) -> None:
    from quill.platform.windows.clipboard_history_windows import DpapiProtector

    store = HistoryStore(tmp_path / HISTORY_FILENAME, DpapiProtector(), max_entries=10)
    store.add("dpapi secret words")
    raw = (tmp_path / HISTORY_FILENAME).read_text(encoding="utf-8")
    assert "dpapi secret" not in raw
    again = HistoryStore(tmp_path / HISTORY_FILENAME, DpapiProtector(), max_entries=10)
    assert [e.text for e in again.entries()] == ["dpapi secret words"]
    # The history's entropy is its own: the credential entropy cannot read it.
    from quill.platform.windows.dpapi import unprotect_secret

    with pytest.raises(OSError):
        unprotect_secret(json.loads(raw)["protected"])
