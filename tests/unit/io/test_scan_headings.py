"""Which lines of a read page are headings (qs.md Part 5, item 5)."""

from quill.io.scanning.attempts import ScanRecognitionLine as Line
from quill.io.scanning.headings import heading_lines, heading_spans


def boxed(text, top, height=20):
    return Line(text, 90, (10, top, 400, top + height))


def test_a_taller_short_line_is_a_heading():
    lines = [
        boxed("Your December bill", 0, height=34),
        boxed("Thank you for being a customer of ours.", 40),
        boxed("Your usage went down this month, which", 62),
        boxed("Payment options", 90, height=30),
        boxed("Pay online or by phone any time.", 124),
    ]
    assert heading_lines(lines) == ["Your December bill", "Payment options"]


def test_capitals_count_without_line_positions():
    lines = [Line("INTRODUCTION"), Line("This report covers the year."), Line("It is short.")]
    assert heading_lines(lines) == ["INTRODUCTION"]


def test_sentences_and_long_lines_are_not_headings():
    lines = [
        Line("PLEASE READ THIS NOTICE CAREFULLY."),
        Line("A short line"),
        Line("THIS LINE HAS FAR TOO MANY WORDS TO BE A HEADING OF ANY KIND AT ALL"),
    ]
    assert heading_lines(lines) == []


def test_a_page_all_in_capitals_has_no_headings():
    assert heading_lines([Line("ONE"), Line("TWO WAYS"), Line("THREE")]) == []


def test_spans_follow_the_text_in_order_and_skip_a_corrected_heading():
    lines = [Line("NOTES"), Line("First body line."), Line("MORE NOTES"), Line("Second.")]
    text = "NOTES\nFirst body line.\nMore notes\nSecond."
    assert heading_spans(text, lines) == [(0, 5, "NOTES")]
