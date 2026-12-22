from __future__ import annotations

from collections.abc import Sequence

import pytest

from quill.core.external_text import (
    ExternalTextReason,
    OperationStatus,
    SelectionSnapshot,
    TargetSnapshot,
    TargetState,
    TextCapability,
    TextReplacement,
)
from quill.platform.windows.clipboard_transaction import (
    CF_UNICODETEXT,
    ClipboardItem,
    ClipboardSnapshot,
)
from quill.platform.windows.text_injector import InjectionResult
from quill.platform.windows.text_transaction import TextTransaction


class FakeClock:
    def __init__(self) -> None:
        self.value = 0.0

    def __call__(self) -> float:
        return self.value


class FakeClipboard:
    def __init__(self, *, change_after_capture: bool = False) -> None:
        self.sequence = 7
        self.owner = 41
        self.items = (ClipboardItem(CF_UNICODETEXT, b"before\x00\x00"),)
        self.writes: list[tuple[ClipboardItem, ...]] = []
        self.change_after_capture = change_after_capture

    def capture(self, format_ids: Sequence[int], *, max_bytes: int) -> ClipboardSnapshot | None:
        del format_ids, max_bytes
        snapshot = ClipboardSnapshot(self.items, self.sequence, self.owner)
        if self.change_after_capture:
            self.sequence += 1
        return snapshot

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


def _target(*, target_id: str = "target") -> TargetSnapshot:
    return TargetSnapshot(
        target_id=target_id,
        window_handle=11,
        process_id=22,
        control_id="class:edit",
        state=TargetState.SUPPORTED,
        privilege_match=True,
        capabilities=frozenset({
            TextCapability.INSERT_TEXT,
            TextCapability.REPLACE_SELECTION,
        }),
    )


def _selection(target: TargetSnapshot, text: str, *, revision: str = "1") -> SelectionSnapshot:
    return SelectionSnapshot(
        source_target=target,
        selected_text=text,
        full_text="prefix " + text,
        selection_start=7,
        selection_end=7 + len(text),
        caret_position=7 + len(text),
        revision=revision,
    )


def test_insert_aborts_when_focus_changes_before_mutation() -> None:
    first = _target()
    second = _target(target_id="other")
    calls = iter((first, second))
    delivered: list[str] = []

    transaction = TextTransaction(
        lambda: next(calls),
        send_text=lambda text: delivered.append(text) or InjectionResult(2, 2),
    )

    result = transaction.insert_text("new")

    assert result.status is OperationStatus.STALE
    assert result.reason is ExternalTextReason.STALE_TARGET
    assert not delivered


def test_typed_prefix_replacement_deletes_then_types_one_payload() -> None:
    target = _target()
    events: list[tuple[str, object]] = []

    transaction = TextTransaction(
        lambda: target,
        send_backspaces=lambda count: events.append(("backspaces", count)) or InjectionResult(4, 4),
        send_text=lambda text: events.append(("text", text)) or InjectionResult(8, 8),
        move_caret=lambda steps: events.append(("caret", steps)) or InjectionResult(2, 2),
    )

    result = transaction.replace_typed_text(
        "replacement",
        backspace_count=3,
        trailing_text=". ",
        caret_from_end=4,
    )

    assert result.status is OperationStatus.APPLIED
    assert events == [("backspaces", 3), ("text", "replacement. "), ("caret", 6)]


def test_typed_prefix_replacement_stops_after_partial_deletion() -> None:
    target = _target()
    typed: list[str] = []

    transaction = TextTransaction(
        lambda: target,
        send_backspaces=lambda _count: InjectionResult(4, 2),
        send_text=lambda text: typed.append(text) or InjectionResult(2, 2),
    )

    result = transaction.replace_typed_text("replacement", backspace_count=3)

    assert result.status is OperationStatus.FAILED
    assert result.reason is ExternalTextReason.PARTIAL_INJECTION
    assert typed == []


def test_replace_aborts_when_source_text_changes() -> None:
    target = _target()
    selections = iter((_selection(target, "old"), _selection(target, "new")))
    delivered: list[str] = []

    transaction = TextTransaction(
        lambda: target,
        lambda _target: next(selections),
        send_text=lambda text: delivered.append(text) or InjectionResult(2, 2),
    )

    result = transaction.replace_selection(
        TextReplacement(expected_source="old", replacement_text="new")
    )

    assert result.status is OperationStatus.STALE
    assert result.reason is ExternalTextReason.SOURCE_CHANGED
    assert not delivered


def test_partial_send_input_is_reported_without_clipboard_retry() -> None:
    target = _target()
    delivered: list[str] = []

    transaction = TextTransaction(
        lambda: target,
        send_text=lambda text: delivered.append(text) or InjectionResult(4, 2),
    )

    result = transaction.insert_text("new")

    assert result.status is OperationStatus.FAILED
    assert result.reason is ExternalTextReason.PARTIAL_INJECTION
    assert delivered == ["new"]


def test_clipboard_contention_aborts_before_paste() -> None:
    target = _target()
    clipboard = FakeClipboard(change_after_capture=True)
    pasted: list[bool] = []

    transaction = TextTransaction(
        lambda: target,
        clipboard=clipboard,
        send_paste=lambda: pasted.append(True) or InjectionResult(4, 4),
    )

    result = transaction.insert_text("new", use_clipboard=True)

    assert result.status is OperationStatus.STALE
    assert result.reason is ExternalTextReason.CLIPBOARD_CHANGED
    assert not pasted
    assert not clipboard.writes


def test_clipboard_fallback_pastes_and_restores() -> None:
    target = _target()
    clipboard = FakeClipboard()
    pasted: list[bool] = []

    transaction = TextTransaction(
        lambda: target,
        clipboard=clipboard,
        send_paste=lambda: pasted.append(True) or InjectionResult(4, 4),
        paste_consumed=lambda: True,
    )

    result = transaction.insert_text("new", use_clipboard=True)

    assert result.status is OperationStatus.APPLIED
    assert result.fallback == "clipboard"
    assert pasted == [True]
    assert len(clipboard.writes) == 2
    assert clipboard.writes[-1] == (ClipboardItem(CF_UNICODETEXT, b"before\x00\x00"),)


def test_timeout_aborts_before_input() -> None:
    target = _target()
    clock = FakeClock()
    calls = 0
    delivered: list[str] = []

    def probe() -> TargetSnapshot:
        nonlocal calls
        calls += 1
        if calls == 2:
            clock.value = 2.0
        return target

    transaction = TextTransaction(
        probe,
        send_text=lambda text: delivered.append(text) or InjectionResult(2, 2),
        clock=clock,
        timeout_s=1.0,
    )

    result = transaction.insert_text("new")

    assert result.status is OperationStatus.TIMEOUT
    assert result.reason is ExternalTextReason.TIMEOUT
    assert not delivered


class _RefusingClipboard(FakeClipboard):
    def write(self, items: Sequence[ClipboardItem]) -> bool:
        del items
        return False


def test_clipboard_replacement_keeps_typed_text_when_clipboard_write_fails() -> None:
    # #4711 B03: the payload is committed to the clipboard before anything is
    # erased, so a refused write leaves the typed abbreviation on screen.
    target = _target()
    clipboard = _RefusingClipboard()
    events: list[tuple[str, int]] = []

    transaction = TextTransaction(
        lambda: target,
        clipboard=clipboard,
        send_backspaces=lambda count: events.append(("backspaces", count)) or InjectionResult(2, 2),
        send_paste=lambda: events.append(("paste", 0)) or InjectionResult(4, 4),
    )

    result = transaction.replace_typed_text("replacement", backspace_count=3, use_clipboard=True)

    assert result.status is not OperationStatus.APPLIED
    assert events == []
    assert clipboard.items == (ClipboardItem(CF_UNICODETEXT, b"before\x00\x00"),)


def test_clipboard_replacement_restores_clipboard_when_erase_is_partial() -> None:
    target = _target()
    clipboard = FakeClipboard()
    pasted: list[bool] = []

    transaction = TextTransaction(
        lambda: target,
        clipboard=clipboard,
        send_backspaces=lambda _count: InjectionResult(6, 3),
        send_paste=lambda: pasted.append(True) or InjectionResult(4, 4),
    )

    result = transaction.replace_typed_text("replacement", backspace_count=3, use_clipboard=True)

    assert result.status is OperationStatus.FAILED
    assert result.reason is ExternalTextReason.PARTIAL_INJECTION
    assert not pasted
    assert clipboard.writes[-1] == (ClipboardItem(CF_UNICODETEXT, b"before\x00\x00"),)


def test_clipboard_replacement_writes_before_erasing_then_pastes() -> None:
    target = _target()
    events: list[str] = []

    class _RecordingClipboard(FakeClipboard):
        def write(self, items: Sequence[ClipboardItem]) -> bool:
            events.append("write")
            return super().write(items)

    clipboard = _RecordingClipboard()
    transaction = TextTransaction(
        lambda: target,
        clipboard=clipboard,
        send_backspaces=lambda _count: events.append("erase") or InjectionResult(6, 6),
        send_paste=lambda: events.append("paste") or InjectionResult(4, 4),
        paste_consumed=lambda: True,
    )

    result = transaction.replace_typed_text("replacement", backspace_count=3, use_clipboard=True)

    assert result.status is OperationStatus.APPLIED
    assert events == ["write", "erase", "paste", "write"]
    assert clipboard.items == (ClipboardItem(CF_UNICODETEXT, b"before\x00\x00"),)


@pytest.mark.parametrize("use_clipboard", [False, True])
def test_unencodable_replacement_leaves_typed_text_and_clipboard_untouched(
    use_clipboard: bool,
) -> None:
    clipboard = FakeClipboard()
    actions: list[str] = []
    transaction = TextTransaction(
        _target,
        clipboard=clipboard,
        send_backspaces=lambda _count: actions.append("erase") or InjectionResult(6, 6),
        send_text=lambda _text: actions.append("type") or InjectionResult(2, 2),
        send_paste=lambda: actions.append("paste") or InjectionResult(4, 4),
    )
    result = transaction.replace_typed_text(
        "invalid \ud800", backspace_count=3, use_clipboard=use_clipboard
    )
    assert result.status is OperationStatus.FAILED
    assert actions == []
    assert clipboard.writes == []


def test_clipboard_replacement_refuses_new_clipboard_before_erasing() -> None:
    clipboard = FakeClipboard()
    copied = (ClipboardItem(CF_UNICODETEXT, b"new user content"),)
    actions: list[str] = []

    def probe() -> TargetSnapshot:
        if len(clipboard.writes) == 1:
            clipboard.write(copied)
        return _target()

    transaction = TextTransaction(
        probe,
        clipboard=clipboard,
        send_backspaces=lambda _count: actions.append("erase") or InjectionResult(6, 6),
        send_paste=lambda: actions.append("paste") or InjectionResult(4, 4),
    )

    result = transaction.replace_typed_text("new", backspace_count=3, use_clipboard=True)

    assert result.status is OperationStatus.STALE
    assert result.reason is ExternalTextReason.CLIPBOARD_CHANGED
    assert actions == []
    assert clipboard.items == copied


def test_clipboard_replacement_never_pastes_new_user_copy_after_erase() -> None:
    # The person's copy is neither pasted nor restored over; and because the
    # abbreviation is already erased, the expansion is typed instead (#4714 row 44).
    clipboard = FakeClipboard()
    copied = (ClipboardItem(CF_UNICODETEXT, b"new user content"),)
    pasted: list[bool] = []
    typed: list[str] = []

    def backspaces(_count: int) -> InjectionResult:
        clipboard.write(copied)
        return InjectionResult(6, 6)

    transaction = TextTransaction(
        _target,
        clipboard=clipboard,
        send_backspaces=backspaces,
        send_text=lambda text: typed.append(text) or InjectionResult(6, 6),
        send_paste=lambda: pasted.append(True) or InjectionResult(4, 4),
    )

    result = transaction.replace_typed_text("new", backspace_count=3, use_clipboard=True)

    assert result.status is OperationStatus.APPLIED
    assert typed == ["new"]
    assert not pasted
    assert clipboard.items == copied


def test_clipboard_replacement_restores_original_when_backspace_dispatch_raises() -> None:
    clipboard = FakeClipboard()
    pasted: list[bool] = []

    def fail_to_dispatch(_count: int) -> InjectionResult:
        raise OSError("fake keyboard transport failure")

    transaction = TextTransaction(
        _target,
        clipboard=clipboard,
        send_backspaces=fail_to_dispatch,
        send_paste=lambda: pasted.append(True) or InjectionResult(4, 4),
    )

    result = transaction.replace_typed_text("new", backspace_count=3, use_clipboard=True)

    assert result.status is OperationStatus.FAILED
    assert result.reason is ExternalTextReason.PARTIAL_INJECTION
    assert not pasted
    assert clipboard.items == (ClipboardItem(CF_UNICODETEXT, b"before\x00\x00"),)
