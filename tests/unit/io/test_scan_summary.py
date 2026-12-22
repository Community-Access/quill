"""A summary, a suggested name, reading order and a handwriting hint (qs.md stage 7)."""

from datetime import date

from quill.io.scanning.attempts import ScanRecognition, ScanRecognitionLine
from quill.io.scanning.summary import (
    Summary,
    may_be_handwriting,
    reading_order,
    suggested_name,
    summarize,
)

BILL = """Consumers Energy
PO Box 740309, Cincinnati OH 45274
Statement date December 1, 2026
Account number 1000 2345 6789
Amount due $84.12
Please pay by December 20, 2026
"""

RECEIPT = """Corner Grocery
123 Main Street
12/05/2026
Milk 3.49
Subtotal 10.47
Total $11.11
Thank you for your purchase
"""

LETTER = """From: Lansing Public Library
November 30, 2026
Dear Jeff,
Your hold is ready.
"""


def test_a_bill_is_summarized_in_one_sentence():
    summary = summarize(BILL)
    assert summary.kind == "bill" and summary.sender == "Consumers Energy"
    assert summary.sentence() == (
        "Bill from Consumers Energy, December 1, 2026. Amount due $84.12 by December 20, 2026."
    )


def test_a_receipt_says_total():
    summary = summarize(RECEIPT)
    assert summary.kind == "receipt" and summary.sender == "Corner Grocery"
    assert summary.sentence() == "Receipt from Corner Grocery, 12/05/2026. Total $11.11."


def test_a_letter_uses_its_from_line():
    summary = summarize(LETTER)
    assert summary.sentence() == "Letter from Lansing Public Library, November 30, 2026."


def test_mail_summary_keeps_signer_recipient_and_minimum():
    text = (
        "Consumers Energy\nTo: Jeff Bishop\n"
        "Amount due $84.12\nMinimum payment $20.00\n"
        "Sincerely,\nTaylor Smith"
    )
    summary = summarize(text)
    assert summary.recipient == "Jeff Bishop"
    assert summary.minimum == "$20.00"
    assert summary.signed == "Taylor Smith"
    assert "Minimum payment $20.00" in summary.sentence()


def test_ordinary_text_has_no_summary():
    assert not summarize("Chapter One\nIt was a bright cold day in April.")
    assert summarize("Chapter One").sentence() == ""


def test_suggested_names():
    today = date(2026, 12, 7)
    assert suggested_name(summarize(BILL), today) == "2026-12-07 Consumers Energy bill"
    assert suggested_name(Summary(), today) == "2026-12-07 Scanned page"
    odd = Summary(kind="letter", sender='A/B: "Co"?')
    assert suggested_name(odd, today) == "2026-12-07 AB Co letter"


def line(text, left, top, right=None):
    right = right if right is not None else left + 380
    return ScanRecognitionLine(text, 90.0, (left, top, right, top + 20))


def test_two_columns_are_read_left_column_first_under_a_title():
    lines = [line("Town News", 100, 20, 900)]
    for row in range(3):
        lines.append(line(f"left {row}", 100, 100 + row * 30))
        lines.append(line(f"right {row}", 540, 100 + row * 30, 900))
    # Each column's rows run to its edge, so each reads as one paragraph
    # (layout_text.reflow): Down Arrow says a column's sentence, not a fragment.
    assert reading_order(lines) == "\n".join([
        "Town News",
        "left 0 left 1 left 2",
        "right 0 right 1 right 2",
    ])


def test_one_column_or_no_bounds_is_left_alone():
    single = [line(f"row {i}", 100, i * 30, 900) for i in range(8)]
    assert reading_order(single) is None
    unboxed = [ScanRecognitionLine(f"row {i}", 90.0) for i in range(8)]
    assert reading_order(unboxed) is None


def reading(*pairs):
    lines = tuple(ScanRecognitionLine(text, conf) for text, conf in pairs)
    return ScanRecognition("w", "x", text="\n".join(t for t, _c in pairs), lines=lines)


def test_handwriting_is_suspected_only_from_unsure_fragments():
    scrawl = reading(("lo ve yo u mo m", 30), ("se e yo u so on", 35), ("xx ab q", 25))
    assert may_be_handwriting(scrawl)
    poor_print = reading(("The quarterly report", 40), ("shows growth", 45), ("in sales", 30))
    assert not may_be_handwriting(poor_print)
    sure = reading(("lo ve yo u", 95), ("a b c", 95), ("d e f", 95))
    assert not may_be_handwriting(sure)
