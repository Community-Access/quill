from __future__ import annotations

from collections.abc import Sequence

import pytest

from quill.platform.windows.clipboard_transaction import (
    CF_UNICODETEXT,
    ClipboardItem,
    ClipboardSnapshot,
    ClipboardStatus,
    ClipboardTransaction,
    _capture_every_format,
)


class FakeClipboard:
    def __init__(self) -> None:
        self.sequence = 7
        self.owner = 41
        self.items = (ClipboardItem(CF_UNICODETEXT, b"before\x00\x00"),)
        self.writes: list[tuple[ClipboardItem, ...]] = []

    def capture(self, format_ids: Sequence[int], *, max_bytes: int) -> ClipboardSnapshot | None:
        del format_ids, max_bytes
        return ClipboardSnapshot(self.items, self.sequence, owner=self.owner)

    def current_sequence(self) -> int:
        return self.sequence

    def current_owner(self) -> int:
        return self.owner

    def write(self, items: Sequence[ClipboardItem]) -> bool:
        written = tuple(items)
        self.writes.append(written)
        self.items = written
        self.sequence += 1
        return True


def test_paste_restores_original_clipboard_formats() -> None:
    clipboard = FakeClipboard()
    transaction = ClipboardTransaction(clipboard)

    outcome = transaction.paste_and_restore("replacement", lambda: True)

    assert outcome.status is ClipboardStatus.RESTORED
    assert outcome.paste_completed
    assert len(clipboard.writes) == 2
    assert clipboard.writes[0][0].format_id == CF_UNICODETEXT
    assert clipboard.writes[1] == (ClipboardItem(CF_UNICODETEXT, b"before\x00\x00"),)


def test_clipboard_change_before_write_aborts_without_mutation() -> None:
    clipboard = FakeClipboard()
    transaction = ClipboardTransaction(clipboard)
    assert transaction.capture().status is ClipboardStatus.READY

    clipboard.sequence += 1
    outcome = transaction.write_text("replacement")

    assert outcome.status is ClipboardStatus.CHANGED
    assert not clipboard.writes


def test_clipboard_change_after_paste_skips_restore() -> None:
    clipboard = FakeClipboard()
    transaction = ClipboardTransaction(clipboard)

    def paste_then_external_change() -> bool:
        clipboard.sequence += 1
        return True

    outcome = transaction.paste_and_restore("replacement", paste_then_external_change)

    assert outcome.status is ClipboardStatus.CHANGED
    assert outcome.paste_completed
    assert len(clipboard.writes) == 1


def test_failed_paste_still_restores_when_clipboard_is_ours() -> None:
    clipboard = FakeClipboard()
    transaction = ClipboardTransaction(clipboard)

    outcome = transaction.paste_and_restore("replacement", lambda: False)

    assert outcome.status is ClipboardStatus.FAILED
    assert not outcome.paste_completed
    assert len(clipboard.writes) == 2


def test_text_larger_than_bound_is_not_written() -> None:
    clipboard = FakeClipboard()
    transaction = ClipboardTransaction(clipboard, max_bytes=4)

    outcome = transaction.write_text("too large")

    assert outcome.status is ClipboardStatus.TOO_LARGE
    assert not clipboard.writes


def test_transient_capture_contention_is_retried() -> None:
    clipboard = FakeClipboard()
    attempts = 0

    def capture(format_ids: Sequence[int], *, max_bytes: int) -> ClipboardSnapshot | None:
        nonlocal attempts
        del format_ids, max_bytes
        attempts += 1
        if attempts < 3:
            return None
        return ClipboardSnapshot(clipboard.items, clipboard.sequence, clipboard.owner)

    clipboard.capture = capture  # type: ignore[method-assign]
    transaction = ClipboardTransaction(clipboard, max_attempts=3, retry_delay_s=0)

    outcome = transaction.capture()

    assert outcome.status is ClipboardStatus.READY
    assert attempts == 3


def test_owner_change_aborts_even_when_sequence_is_unchanged() -> None:
    clipboard = FakeClipboard()
    transaction = ClipboardTransaction(clipboard)
    assert transaction.capture().status is ClipboardStatus.READY

    clipboard.owner = 99
    outcome = transaction.write_text("replacement")

    assert outcome.status is ClipboardStatus.CHANGED
    assert not clipboard.writes


CF_BITMAP = 2
CF_HDROP = 15
CF_ENHMETAFILE = 14
HDROP_BYTES = b"\x14\x00\x00\x00C:\\a.txt\x00\x00"


class RichClipboard(FakeClipboard):
    """Holds a copied file (CF_HDROP) as well as text, and knows write_private."""

    def __init__(self) -> None:
        super().__init__()
        self.items = (
            ClipboardItem(CF_UNICODETEXT, b"before\x00\x00"),
            ClipboardItem(CF_HDROP, HDROP_BYTES),
        )
        self.private_writes: list[tuple[ClipboardItem, ...]] = []

    def write_private(self, items: Sequence[ClipboardItem]) -> bool:
        self.private_writes.append(tuple(items))
        return self.write(items)


def test_paste_restores_files_and_every_other_format() -> None:
    # #2417: the borrow used to snapshot only text and restore less than it took.
    clipboard = RichClipboard()
    transaction = ClipboardTransaction(clipboard)

    outcome = transaction.paste_and_restore("replacement", lambda: True)

    assert outcome.status is ClipboardStatus.RESTORED
    assert clipboard.items == (
        ClipboardItem(CF_UNICODETEXT, b"before\x00\x00"),
        ClipboardItem(CF_HDROP, HDROP_BYTES),
    )


def test_default_transaction_asks_for_every_format() -> None:
    seen: list[tuple[int, ...]] = []
    clipboard = FakeClipboard()
    original = clipboard.capture

    def capture(format_ids: Sequence[int], *, max_bytes: int) -> ClipboardSnapshot | None:
        seen.append(tuple(format_ids))
        return original(format_ids, max_bytes=max_bytes)

    clipboard.capture = capture  # type: ignore[method-assign]
    ClipboardTransaction(clipboard).capture()

    assert seen == [()]  # empty means "every copyable format", not "only text"


def test_clipboard_that_cannot_be_carried_is_left_alone() -> None:
    clipboard = FakeClipboard()
    clipboard.capture = lambda format_ids, *, max_bytes: ClipboardSnapshot(  # type: ignore[method-assign]
        clipboard.items, clipboard.sequence, clipboard.owner, complete=False
    )
    transaction = ClipboardTransaction(clipboard, max_attempts=3, retry_delay_s=0)

    outcome = transaction.paste_and_restore("replacement", lambda: True)

    assert outcome.status is ClipboardStatus.UNSUPPORTED
    assert not outcome.paste_completed
    assert not clipboard.writes  # nothing was emptied, nothing was written


def test_borrowed_text_and_the_restore_are_both_private() -> None:
    # #2426: the borrow must carry the do-not-record markers. IW-CLIP-4: so must
    # the restore -- the old text coming back is not a new copy, and recorded
    # again it would be moved to the top of every clipboard history.
    clipboard = RichClipboard()
    transaction = ClipboardTransaction(clipboard)

    transaction.paste_and_restore("secret passage", lambda: True)

    assert len(clipboard.writes) == 2  # the borrow and the restore
    assert len(clipboard.private_writes) == 2  # both through write_private
    assert clipboard.private_writes[0][0].format_id == CF_UNICODETEXT
    assert clipboard.private_writes[1] == (
        ClipboardItem(CF_UNICODETEXT, b"before\x00\x00"),
        ClipboardItem(CF_HDROP, HDROP_BYTES),
    )
    assert clipboard.items[0].data == b"before\x00\x00"


def test_a_port_without_private_writes_still_restores() -> None:
    clipboard = FakeClipboard()
    transaction = ClipboardTransaction(clipboard)

    outcome = transaction.paste_and_restore("replacement", lambda: True)

    assert outcome.status is ClipboardStatus.RESTORED
    assert len(clipboard.writes) == 2


def test_html_is_written_beside_the_plain_text(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows import clipboard_transaction

    monkeypatch.setattr(clipboard_transaction, "html_format_id", lambda: 0xC0DE)
    clipboard = FakeClipboard()
    transaction = ClipboardTransaction(clipboard)

    outcome = transaction.write_text("plain", html=b"<b>plain</b>")

    assert outcome.status is ClipboardStatus.WRITTEN
    assert clipboard.writes[-1] == (
        ClipboardItem(CF_UNICODETEXT, "plain".encode("utf-16-le") + b"\x00\x00"),
        ClipboardItem(0xC0DE, b"<b>plain</b>"),
    )


def test_without_an_html_format_only_the_text_is_written(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.platform.windows import clipboard_transaction

    monkeypatch.setattr(clipboard_transaction, "html_format_id", lambda: 0)
    clipboard = FakeClipboard()

    ClipboardTransaction(clipboard).write_text("plain", html=b"<b>plain</b>")

    assert [item.format_id for item in clipboard.writes[-1]] == [CF_UNICODETEXT]


class _Win32:
    """A stand-in for win32clipboard with one clipboard of named formats."""

    def __init__(self, formats: dict[int, bytes | str]) -> None:
        self.formats = formats

    def EnumClipboardFormats(self, previous: int) -> int:  # noqa: N802
        keys = list(self.formats)
        if previous == 0:
            return keys[0] if keys else 0
        index = keys.index(previous) + 1
        return keys[index] if index < len(keys) else 0

    def GetClipboardData(self, format_id: int) -> object:  # noqa: N802
        return self.formats[format_id]

    def GetClipboardDataHandle(self, format_id: int) -> int:  # noqa: N802
        raise AssertionError("memory formats are read through the handle in the real port")


def test_enumeration_flags_a_handle_only_format_as_incomplete() -> None:
    items, complete = _capture_every_format(
        _Win32({CF_UNICODETEXT: "text", CF_ENHMETAFILE: b""}), 1024
    )

    assert not complete
    assert [item.format_id for item in items] == [CF_UNICODETEXT]


def test_enumeration_skips_formats_windows_synthesizes() -> None:
    # CF_TEXT (1) and CF_OEMTEXT (7) come from Unicode text; CF_BITMAP from a DIB.
    items, complete = _capture_every_format(
        _Win32({CF_UNICODETEXT: "hello", 1: b"hello", 7: b"hello"}), 1024
    )

    assert complete
    assert [item.format_id for item in items] == [CF_UNICODETEXT]
    assert items[0].data == "hello".encode("utf-16-le") + b"\x00\x00"
