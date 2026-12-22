"""Windows text entry: restore after the paste, never time out between erase and type.

#4700 / #3467: the clipboard comes back only once the target has taken the
paste; a paste nobody saw land is reported for review, never as success; a
newer clipboard is kept; cancellation is a clear outcome.

#4714 row 44: the time limit is decided before the typed abbreviation is
erased. Once it is gone, the expansion is typed (or pasted) -- the person's
text is never left erased because a clock ran out.

Synthetic only: a fake target, clipboard, SendInput and clock. Nothing here
touches the real clipboard or sends a real key.
"""

from __future__ import annotations

from collections.abc import Sequence

from quill.core.expansion.destination import held_offer, refusal_sentence
from quill.core.external_text import (
    ExternalTextReason,
    OperationResult,
    OperationStatus,
    SelectionSnapshot,
    TargetSnapshot,
    TargetState,
    TextCapability,
    TextReplacement,
)
from quill.platform.windows import text_transaction
from quill.platform.windows.clipboard_transaction import (
    CF_UNICODETEXT,
    ClipboardItem,
    ClipboardSnapshot,
)
from quill.platform.windows.text_injector import MODIFIER_WAIT_S, InjectionResult
from quill.platform.windows.text_transaction import TextTransaction

_BEFORE = (ClipboardItem(CF_UNICODETEXT, b"before\x00\x00"),)


class FakeClock:
    """Moves only when told to, or when the injected sleep is called."""

    def __init__(self) -> None:
        self.value = 0.0

    def __call__(self) -> float:
        return self.value

    def sleep(self, seconds: float) -> None:
        self.value += seconds


class FakeClipboard:
    def __init__(self, events: list[str]) -> None:
        self.sequence = 7
        self.owner = 41
        self.items = _BEFORE
        self.events = events

    def capture(self, format_ids: Sequence[int], *, max_bytes: int) -> ClipboardSnapshot | None:
        del format_ids, max_bytes
        return ClipboardSnapshot(self.items, self.sequence, self.owner)

    def current_sequence(self) -> int:
        return self.sequence

    def current_owner(self) -> int:
        return self.owner

    def write(self, items: Sequence[ClipboardItem]) -> bool:
        self.events.append("restore" if tuple(items) == _BEFORE else "write")
        self.items = tuple(items)
        self.sequence += 1
        return True

    def copy_by_person(self, data: bytes) -> None:
        self.items = (ClipboardItem(CF_UNICODETEXT, data),)
        self.sequence += 1
        self.owner = 99


def _target() -> TargetSnapshot:
    return TargetSnapshot(
        target_id="target",
        window_handle=11,
        process_id=22,
        control_id="class:edit",
        state=TargetState.SUPPORTED,
        privilege_match=True,
        capabilities=frozenset({TextCapability.INSERT_TEXT, TextCapability.REPLACE_SELECTION}),
    )


def _transaction(
    events: list[str], clipboard: FakeClipboard, clock: FakeClock, **extra: object
) -> TextTransaction:
    options: dict[str, object] = {
        "clipboard": clipboard,
        "send_backspaces": lambda count: events.append(f"erase {count}") or InjectionResult(6, 6),
        "send_text": lambda text: events.append(f"type {text}") or InjectionResult(6, 6),
        "send_paste": lambda: events.append("paste") or InjectionResult(4, 4),
        "clock": clock,
        "sleep": clock.sleep,
        "timeout_s": 1.0,
        "paste_settle_s": 0.3,
    }
    options.update(extra)
    return TextTransaction(_target, **options)  # type: ignore[arg-type]


# --- #4700 / #3467: the paste is consumed before the clipboard comes back -------


def test_selection_paste_restores_only_after_the_selection_is_seen_to_change() -> None:
    # The production probe (no paste_consumed injected): the selection that held
    # the source collapses once the target has taken the paste.
    events: list[str] = []
    clipboard = FakeClipboard(events)
    clock = FakeClock()
    target = _target()
    polls = {"n": 0}

    def capture(_target_snapshot: TargetSnapshot) -> SelectionSnapshot:
        pasted = "paste" in events
        if pasted:
            polls["n"] += 1
        landed = pasted and polls["n"] >= 3  # the target is slow to read it
        events.append("poll" if pasted else "read")
        return SelectionSnapshot(source_target=target, selected_text="" if landed else "old")

    transaction = TextTransaction(
        lambda: target,
        capture,
        clipboard=clipboard,
        send_paste=lambda: events.append("paste") or InjectionResult(4, 4),
        clock=clock,
        sleep=clock.sleep,
        timeout_s=5.0,
        paste_settle_s=1.0,
    )
    result = transaction.replace_selection(TextReplacement("old", "new"), use_clipboard=True)

    assert result.status is OperationStatus.APPLIED
    assert events[-5:] == ["paste", "poll", "poll", "poll", "restore"]
    assert clipboard.items == _BEFORE


def test_paste_not_seen_before_the_settle_bound_is_restored_and_reported_unconfirmed() -> None:
    events: list[str] = []
    clipboard = FakeClipboard(events)
    clock = FakeClock()
    transaction = _transaction(events, clipboard, clock, paste_consumed=lambda: False)

    result = transaction.replace_typed_text("new", backspace_count=3, use_clipboard=True)

    assert result.status is OperationStatus.NEEDS_REVIEW
    assert result.reason is ExternalTextReason.PASTE_UNCONFIRMED
    assert 0.3 <= clock.value < 0.4  # waited the bound, and no longer
    assert events == ["write", "erase 3", "paste", "restore"]
    assert clipboard.items == _BEFORE
    # Never retried: Insert could put the text there twice.
    offer = held_offer(result)
    assert offer is not None and offer.can_insert is False
    assert "check the text" in refusal_sentence(result, action="expanded")


def test_a_copy_the_person_made_after_the_paste_landed_is_kept_and_it_is_still_applied() -> None:
    events: list[str] = []
    clipboard = FakeClipboard(events)
    clock = FakeClock()

    def consumed() -> bool:
        clipboard.copy_by_person(b"theirs")
        return True

    transaction = _transaction(events, clipboard, clock, paste_consumed=consumed)
    result = transaction.insert_text("new", use_clipboard=True)

    assert result.status is OperationStatus.APPLIED
    assert clipboard.items == (ClipboardItem(CF_UNICODETEXT, b"theirs"),)
    assert "restore" not in events


def test_a_copy_the_person_made_while_waiting_is_kept_and_the_paste_is_unconfirmed() -> None:
    events: list[str] = []
    clipboard = FakeClipboard(events)
    clock = FakeClock()

    def sleep_then_copy(seconds: float) -> None:
        clock.sleep(seconds)
        clipboard.copy_by_person(b"theirs")

    transaction = _transaction(events, clipboard, clock, sleep=sleep_then_copy)
    result = transaction.insert_text("new", use_clipboard=True)

    assert result.status is OperationStatus.NEEDS_REVIEW
    assert result.reason is ExternalTextReason.PASTE_UNCONFIRMED
    assert clipboard.items == (ClipboardItem(CF_UNICODETEXT, b"theirs"),)
    assert "restore" not in events


def test_cancellation_is_a_clear_outcome_and_puts_the_clipboard_back() -> None:
    events: list[str] = []
    clipboard = FakeClipboard(events)
    clock = FakeClock()
    transaction = _transaction(events, clipboard, clock, cancelled=lambda: True)

    result = transaction.insert_text("new", use_clipboard=True)

    assert result.status is OperationStatus.CANCELLED
    assert result.reason is ExternalTextReason.CANCELLED
    assert "check the text" in result.message
    assert clock.value == 0.0
    assert clipboard.items == _BEFORE


def test_a_paste_that_landed_is_not_reported_as_cancelled() -> None:
    events: list[str] = []
    clipboard = FakeClipboard(events)
    clock = FakeClock()
    transaction = _transaction(
        events, clipboard, clock, paste_consumed=lambda: True, cancelled=lambda: True
    )

    result = transaction.insert_text("new", use_clipboard=True)

    assert result.status is OperationStatus.APPLIED
    assert clipboard.items == _BEFORE


# --- #4714 row 44: never time out between erase and type ----------------------


def test_default_time_limit_covers_the_modifier_wait() -> None:
    assert text_transaction._DEFAULT_TIMEOUT_S > MODIFIER_WAIT_S


def test_keyboard_expansion_completes_when_the_clock_expires_after_the_erase() -> None:
    events: list[str] = []
    clock = FakeClock()

    def erase_slowly(count: int) -> InjectionResult:
        events.append(f"erase {count}")
        clock.value = 10.0  # far past the 1.0 s limit, after the erase
        return InjectionResult(6, 6)

    transaction = _transaction(events, FakeClipboard([]), clock, send_backspaces=erase_slowly)
    result = transaction.replace_typed_text("expansion", backspace_count=3, trailing_text=" ")

    assert result.status is OperationStatus.APPLIED
    assert events == ["erase 3", "type expansion "]


def test_clipboard_expansion_completes_when_the_clock_expires_after_the_erase() -> None:
    events: list[str] = []
    clipboard = FakeClipboard(events)
    clock = FakeClock()

    def erase_slowly(count: int) -> InjectionResult:
        events.append(f"erase {count}")
        clock.value = 10.0
        return InjectionResult(6, 6)

    transaction = _transaction(
        events, clipboard, clock, send_backspaces=erase_slowly, paste_consumed=lambda: True
    )
    result = transaction.replace_typed_text("expansion", backspace_count=3, use_clipboard=True)

    assert result.status is OperationStatus.APPLIED
    assert events == ["write", "erase 3", "paste", "restore"]
    assert clipboard.items == _BEFORE


def test_expiry_before_the_erase_leaves_the_typed_text_and_clipboard_alone() -> None:
    for use_clipboard in (False, True):
        events: list[str] = []
        clipboard = FakeClipboard(events)
        clock = FakeClock()
        calls = {"n": 0}

        def probe(calls: dict[str, int] = calls, clock: FakeClock = clock) -> TargetSnapshot:
            calls["n"] += 1
            if calls["n"] == 2:  # the revalidation just before the erase
                clock.value = 10.0
            return _target()

        transaction = _transaction(events, clipboard, clock)
        transaction._target_probe = probe
        result: OperationResult = transaction.replace_typed_text(
            "expansion", backspace_count=3, use_clipboard=use_clipboard
        )

        assert result.status is OperationStatus.TIMEOUT
        assert not [event for event in events if event.startswith(("erase", "type", "paste"))]
        assert clipboard.items == _BEFORE
