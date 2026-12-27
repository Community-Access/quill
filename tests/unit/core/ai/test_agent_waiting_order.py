"""Cross-window routing follows actual unresolved broker queue order."""

from quill.core.ai.activity_stream import PendingQueue, oldest_waiting_queue


def test_oldest_waiting_not_window_order_or_latest_activity() -> None:
    early, late = PendingQueue(), PendingQueue()
    first = early.add("Review first file")
    second = late.add("Review second file")
    early.add("Review third file")
    assert oldest_waiting_queue([late, early]) is early
    early.resolve(first, "Allowed once")
    assert oldest_waiting_queue([early, late]) is late
    assert second.waiting
    late.withdraw_all()
    assert oldest_waiting_queue([late, early]) is early
    early.withdraw_all()
    assert oldest_waiting_queue([late, early]) is None
