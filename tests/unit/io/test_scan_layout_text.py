"""PP-OCRv5 boxes become the page's rows and paragraphs (reported 2026-12-09).

Scan's recognized text came back a few words at a time, one detection box per
line, so each Down Arrow said a fragment.
"""

from __future__ import annotations

from types import SimpleNamespace

from quill.apps.scan_proofread import doubtful_spans
from quill.io.ocr import OcrLine
from quill.io.scanning.attempts import ScanRecognitionLine
from quill.io.scanning.layout_text import in_reading_order, merge_rows, reflow
from quill.io.scanning.rapidocr_engine import result_from_rapidocr
from quill.io.scanning.summary import reading_order

H = 20  # one printed line's height in pixels


def box(text, left, top, right, confidence=95.0, height=H):
    return OcrLine(text, confidence, (left, top, right, top + height))


def row_top(n):
    return 100 + n * 30


def test_fragments_on_one_printed_line_become_one_row_left_to_right():
    lines = [
        box("jumps over", 300, row_top(0), 420),
        box("The quick brown fox", 40, row_top(0) + 2, 280),
        box("the lazy dog.", 440, row_top(0) - 1, 600),
    ]
    rows = merge_rows(lines, OcrLine)
    assert [row.text for row in rows] == ["The quick brown fox jumps over the lazy dog."]
    assert rows[0].bounds == (40, row_top(0) - 1, 600, row_top(0) + 2 + H)


def test_right_to_left_fragments_and_columns_read_in_script_order():
    rows = merge_rows(
        [box("left", 40, 100, 100), box("right", 110, 100, 180)],
        OcrLine,
        right_to_left=True,
    )
    assert rows[0].text == "right left"
    columns = [
        box("left one", 40, 100, 200),
        box("right one", 400, 100, 560),
        box("left two", 40, 130, 200),
        box("right two", 400, 130, 560),
    ]
    ordered = in_reading_order(columns, right_to_left=True)
    assert [row.text for row in ordered] == ["right one", "right two", "left one", "left two"]
    assert reflow(ordered, right_to_left=True) == "right one right two\nleft one left two"


def test_a_row_takes_its_least_certain_box_so_one_doubtful_word_still_flags_it():
    rows = merge_rows(
        [box("Total due", 40, row_top(0), 200), box("$1O.5O", 220, row_top(0), 300, 41.0)],
        OcrLine,
    )
    assert rows[0].confidence == 41.0


def test_a_column_gutter_is_never_bridged():
    rows = merge_rows(
        [box("left column", 40, row_top(0), 280), box("right column", 340, row_top(0), 580)],
        OcrLine,
    )
    assert [row.text for row in rows] == ["left column", "right column"]


def test_running_prose_reads_as_one_paragraph_and_a_short_last_line_ends_it():
    rows = [
        box("It was a bright cold day in April, and the", 40, row_top(0), 600),
        box("clocks were striking thirteen. Winston Smith", 40, row_top(1), 598),
        box("slipped quickly through.", 40, row_top(2), 330),
        box("Outside, even through the shut window", 40, row_top(3) + 15, 600),
    ]
    assert reflow(rows) == (
        "It was a bright cold day in April, and the clocks were striking thirteen. "
        "Winston Smith slipped quickly through.\n"
        "Outside, even through the shut window"
    )


def test_an_address_keeps_its_lines():
    rows = [
        box("Jane Smith", 40, row_top(0), 190),
        box("12 Elm Street", 40, row_top(1), 220),
        box("Springfield, IL 62704", 40, row_top(2), 330),
        box("Dear Jane, thank you for your letter of the twelfth, which", 40, row_top(4), 900),
    ]
    assert reflow(rows).split("\n")[:3] == ["Jane Smith", "12 Elm Street", "Springfield, IL 62704"]


def test_an_indented_row_starts_a_paragraph():
    rows = [
        box("and so the first paragraph runs on to the very edge", 40, row_top(0), 600),
        box("A second paragraph begins indented on the next line", 90, row_top(1), 600),
    ]
    assert len(reflow(rows).split("\n")) == 2


def test_a_line_end_hyphen_joins_the_word_only_when_the_row_was_read_confidently():
    sure = [
        box("the experi-", 40, row_top(0), 600),
        box("ment worked", 40, row_top(1), 300),
    ]
    assert reflow(sure) == "the experiment worked"
    unsure = [
        box("the experi-", 40, row_top(0), 600, 30.0),
        box("ment worked", 40, row_top(1), 300),
    ]
    assert reflow(unsure) == "the experi- ment worked"


def test_a_notice_beside_a_label_never_runs_into_it_and_each_keeps_its_own_print_size():
    # The first real page tried (2026-12-09): a large-print notice on the left,
    # a small-print shipping label on the right. Rows sorted down the page
    # interleave the two, and the label's lines read into the notice
    # ("0001 CALIFORNIA BUREAU OF").
    big, small = 34, 17
    rows = [
        box("THIS ARTICLE MEETS ALL", 120, 440, 500, height=big),
        box("0001", 1250, 470, 1330, height=small),
        box("REQUIREMENTS OF THE", 130, 480, 495, height=big),
        box("Jane Sender", 745, 500, 870, height=small),
        box("BUREAU OF HOME GOODS.", 125, 520, 498, height=big),
        box("1 Fictional Way", 745, 520, 900, height=small),
        box("Springfield ZZ 00000", 745, 540, 968, height=small),
    ]
    text = reflow(in_reading_order(rows))
    assert "THIS ARTICLE MEETS ALL REQUIREMENTS OF THE BUREAU OF HOME GOODS." in text.split("\n")
    assert "0001" in text.split("\n")
    assert {"Jane Sender", "1 Fictional Way"} <= set(text.split("\n"))
    assert [row.text for row in in_reading_order(rows)][:3] == [
        "THIS ARTICLE MEETS ALL",
        "REQUIREMENTS OF THE",
        "BUREAU OF HOME GOODS.",
    ]


def test_lines_without_bounds_are_left_as_the_engine_gave_them():
    rows = [OcrLine("one"), OcrLine("two")]
    assert merge_rows(rows, OcrLine) == rows
    assert reflow(rows) == "one\ntwo"


def test_rapidocr_result_is_paragraphs_and_its_lines_are_rows():
    def quad(left, top, right):
        return [(left, top), (right, top), (right, top + H), (left, top + H)]

    output = SimpleNamespace(
        txts=["It was a bright", "cold day in April, and", "the clocks were", "striking thirteen."],
        scores=[0.99, 0.98, 0.97, 0.96],
        boxes=[
            quad(40, row_top(0), 220),
            quad(240, row_top(0), 600),
            quad(40, row_top(1), 230),
            quad(250, row_top(1), 420),
        ],
    )
    result = result_from_rapidocr(output, model_id="m", engine_name="RapidOCR")
    assert (
        result.text == "It was a bright cold day in April, and the clocks were striking thirteen.\n"
    )
    assert [line.text for line in result.lines] == [
        "It was a bright cold day in April, and",
        "the clocks were striking thirteen.",
    ]


def test_every_doubtful_row_is_still_found_in_the_reflowed_text_for_f7():
    rows = [
        box("The meeting is on", 40, row_top(0), 600),
        box("Tuesday at 1O o'clock in the", 40, row_top(1), 600, 40.0),
        box("main hall.", 40, row_top(2), 200),
    ]
    text = reflow(rows)
    reading = SimpleNamespace(lines=rows)
    assert [words for _s, _e, words in doubtful_spans(text, reading)] == [
        "Tuesday at 1O o'clock in the"
    ]


def test_two_columns_read_left_column_first_each_as_paragraphs():
    def line(text, left, n, right):
        return ScanRecognitionLine(text, 95.0, (left, row_top(n), right, row_top(n) + H))

    lines = [
        line("Left column words that run", 40, 0, 300),
        line("Right column words run on", 360, 0, 620),
        line("all the way to its edge", 40, 1, 300),
        line("to the edge here as well", 360, 1, 620),
        line("and stop.", 40, 2, 130),
        line("and stop too.", 360, 2, 480),
    ]
    assert reading_order(lines) == (
        "Left column words that run all the way to its edge and stop.\n"
        "Right column words run on to the edge here as well and stop too."
    )


def test_a_narrow_gutter_seen_down_the_page_is_never_bridged():
    """Ten-point columns a line and a half apart (code review, 2026-12-09)."""
    h = 12
    lines = []
    for n in range(5):
        top = n * 18
        lines += [
            box(f"left{n} aaa bbb", 0, top, 250, height=h),
            box(f"right{n} ccc ddd", 268, top, 518, height=h),
        ]
    rows = merge_rows(lines, OcrLine)
    assert len(rows) == 10
    text = reflow(in_reading_order(rows))
    assert text.index("left4") < text.index("right0")  # the left column first, whole


def test_a_full_width_title_above_two_columns_leaves_the_left_column_prose():
    title = [box("A Title Across The Page", 0, 0, 1000, height=30)]
    left = [box(f"left words running on {n}", 0, 50 + n * 25, 450) for n in range(4)]
    right = [box(f"right words running on {n}", 550, 50 + n * 25, 1000) for n in range(4)]
    text = reflow(in_reading_order(merge_rows(title + left + right, OcrLine)))
    assert "left words running on 0 left words running on 1" in text
