"""The clipboard comes back only once the target has taken the paste (#4700 / #3467)."""

from __future__ import annotations

from collections.abc import Sequence

from quill.core.external_text import (
    ExternalTextReason,
    OperationStatus,
    TargetSnapshot,
    TargetState,
    TextCapability,
)
from quill.platform.windows.clipboard_transaction import (
    CF_UNICODETEXT,
    ClipboardItem,
    ClipboardSnapshot,
)
from quill.platform.windows.text_injector import InjectionResult
from quill.platform.windows.text_transaction import TextTransaction


class FakeClipboard:
    def __init__(self) -> None:
        self.sequence = 7
        self.owner = 41
        self.items = (ClipboardItem(CF_UNICODETEXT, b"before\x00\x00"),)

    def capture(self, format_ids: Sequence[int], *, max_bytes: int) -> ClipboardSnapshot | None:
        del format_ids, max_bytes
        return ClipboardSnapshot(self.items, self.sequence, self.owner)

    def current_sequence(self) -> int:
        return self.sequence

    def current_owner(self) -> int:
        return self.owner

    def write(self, items: Sequence[ClipboardItem]) -> bool:
        self.items = tuple(items)
        self.sequence += 1
        return True


def _target() -> TargetSnapshot:
    return TargetSnapshot(
        target_id="target",
        window_handle=11,
        process_id=22,
        control_id="class:edit",
        state=TargetState.SUPPORTED,
        privilege_match=True,
        capabilities=frozenset({TextCapability.INSERT_TEXT}),
    )


class _TickClock:
    """A clock that moves only when the injected sleep is called."""

    def __init__(self) -> None:
        self.value = 0.0

    def __call__(self) -> float:
        return self.value

    def sleep(self, seconds: float) -> None:
        self.value += seconds


def _paste_transaction(
    clipboard: FakeClipboard, clock: _TickClock, events: list[str], **extra: object
) -> TextTransaction:
    class _Recording(type(clipboard)):  # type: ignore[misc]
        def write(self, items: Sequence[ClipboardItem]) -> bool:
            events.append("restore" if items == clipboard_before else "write")
            return super().write(items)

    clipboard_before = clipboard.items
    clipboard.__class__ = _Recording
    return TextTransaction(
        lambda: _target(),
        clipboard=clipboard,
        send_backspaces=lambda _count: InjectionResult(6, 6),
        send_paste=lambda: events.append("paste") or InjectionResult(4, 4),
        clock=clock,
        sleep=clock.sleep,
        **extra,  # type: ignore[arg-type]
    )


def test_clipboard_is_not_restored_until_the_target_has_taken_the_paste() -> None:
    clipboard = FakeClipboard()
    clock = _TickClock()
    events: list[str] = []
    polls = {"n": 0}

    def consumed() -> bool:
        polls["n"] += 1
        events.append("poll")
        return polls["n"] >= 3

    transaction = _paste_transaction(
        clipboard, clock, events, paste_consumed=consumed, timeout_s=5.0
    )
    result = transaction.replace_typed_text("new", backspace_count=3, use_clipboard=True)

    assert result.status is OperationStatus.APPLIED
    assert events == ["write", "paste", "poll", "poll", "poll", "restore"]
    assert clipboard.items == (ClipboardItem(CF_UNICODETEXT, b"before\x00\x00"),)


def test_restore_waits_a_bounded_settle_time_when_consumption_cannot_be_seen() -> None:
    clipboard = FakeClipboard()
    clock = _TickClock()
    events: list[str] = []
    transaction = _paste_transaction(clipboard, clock, events, paste_settle_s=0.3, timeout_s=5.0)

    result = transaction.replace_typed_text("new", backspace_count=3, use_clipboard=True)

    # Nothing saw the paste land, so it is reported for review, never as success.
    assert result.status is OperationStatus.NEEDS_REVIEW
    assert result.reason is ExternalTextReason.PASTE_UNCONFIRMED
    assert clock.value >= 0.3  # it waited before restoring, and no longer than the bound
    assert clock.value < 0.4
    assert events == ["write", "paste", "restore"]


def test_clipboard_the_person_copied_meanwhile_is_never_overwritten() -> None:
    clipboard = FakeClipboard()
    clock = _TickClock()
    copied = (ClipboardItem(CF_UNICODETEXT, b"copied meanwhile"),)
    events: list[str] = []
    transaction = _paste_transaction(clipboard, clock, events, paste_settle_s=0.5, timeout_s=5.0)
    original_sleep = transaction._sleep

    def sleep_then_copy(seconds: float) -> None:
        original_sleep(seconds)
        clipboard.items = copied
        clipboard.sequence += 1

    transaction._sleep = sleep_then_copy
    result = transaction.replace_typed_text("new", backspace_count=3, use_clipboard=True)

    assert result.status is OperationStatus.NEEDS_REVIEW
    assert result.reason is ExternalTextReason.PASTE_UNCONFIRMED
    assert clipboard.items == copied
    assert "restore" not in events


def test_cancellation_stops_the_wait_and_still_puts_the_clipboard_back() -> None:
    clipboard = FakeClipboard()
    clock = _TickClock()
    events: list[str] = []
    transaction = _paste_transaction(
        clipboard, clock, events, paste_settle_s=0.5, cancelled=lambda: True, timeout_s=5.0
    )

    result = transaction.replace_typed_text("new", backspace_count=3, use_clipboard=True)

    assert result.status is OperationStatus.CANCELLED
    assert clock.value == 0.0  # did not wait once cancelled
    assert clipboard.items == (ClipboardItem(CF_UNICODETEXT, b"before\x00\x00"),)
