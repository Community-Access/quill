from quill.core.navigation import (
    estimate_page_count,
    estimate_page_for_position,
    estimate_page_start_for_number,
    estimate_page_starts,
    next_block_start,
    next_heading_start,
    page_start_for_number,
    page_starts,
    parse_line_column,
    previous_block_start,
    previous_heading_start,
)


def test_page_starts_from_form_feed_markers() -> None:
    text = "page1\fpage2\fpage3"
    assert page_starts(text) == [0, 6, 12]


def test_page_start_for_number_validates_range() -> None:
    text = "a\fb"
    assert page_start_for_number(text, 1) == 0
    assert page_start_for_number(text, 2) == 2
    assert page_start_for_number(text, 3) is None


def test_markdown_heading_navigation() -> None:
    text = "# One\npara\n\n## Two\nbody\n\n### Three\n"
    second = text.index("## Two")
    third = text.index("### Three")
    assert next_heading_start(text, 0, "markdown") == second
    assert next_heading_start(text, second + 1, "markdown") == third
    assert previous_heading_start(text, third, "markdown") == second
    assert previous_heading_start(text, 12, "markdown") == 0


def test_html_heading_navigation() -> None:
    text = "<h1>One</h1>\n<p>x</p>\n\n<h2 class='a'>Two</h2>\n"
    second = text.index("<h2")
    assert next_heading_start(text, 0, "html") == second
    assert previous_heading_start(text, second, "html") == 0


def test_block_navigation() -> None:
    text = "first\nline\n\nsecond\n\nthird\n"
    second = text.index("second")
    third = text.index("third")
    assert next_block_start(text, 0) == second
    assert next_block_start(text, second) == third
    assert previous_block_start(text, third) == second


def test_parse_line_column_supports_optional_column() -> None:
    assert parse_line_column("42") == (42, None)
    assert parse_line_column("42,7") == (42, 7)


def test_estimate_page_count_empty_text_is_one_page() -> None:
    assert estimate_page_count("", 300) == 1


def test_estimate_page_count_rounds_up() -> None:
    text = " ".join(["word"] * 301)  # 301 words, 300/page -> 2 pages
    assert estimate_page_count(text, 300) == 2


def test_estimate_page_count_exact_multiple() -> None:
    text = " ".join(["word"] * 600)  # exactly 2 pages at 300/page
    assert estimate_page_count(text, 300) == 2


def test_estimate_page_for_position_start_of_document_is_page_one() -> None:
    text = " ".join(["word"] * 900)  # 3 pages at 300/page
    assert estimate_page_for_position(text, 0, 300) == 1


def test_estimate_page_for_position_tracks_caret_forward() -> None:
    words = ["word"] * 900  # 3 pages at 300/page
    text = " ".join(words)
    # Position at the start of the 301st word (i.e. into page 2).
    page_1_text = " ".join(words[:300]) + " "
    position = len(page_1_text)
    assert estimate_page_for_position(text, position, 300) == 2


def test_estimate_page_for_position_clamps_to_final_page() -> None:
    text = " ".join(["word"] * 10)  # 1 page at 300/page
    assert estimate_page_for_position(text, len(text), 300) == 1


def test_estimate_page_start_for_number_page_one_is_zero() -> None:
    text = " ".join(["word"] * 900)
    assert estimate_page_start_for_number(text, 1, 300) == 0


def test_estimate_page_start_for_number_matches_word_boundary() -> None:
    words = ["word"] * 900
    text = " ".join(words)
    expected = len(" ".join(words[:300]) + " ")
    assert estimate_page_start_for_number(text, 2, 300) == expected


def test_estimate_page_start_for_number_out_of_range_is_none() -> None:
    text = " ".join(["word"] * 10)  # 1 page at 300/page
    assert estimate_page_start_for_number(text, 2, 300) is None
    assert estimate_page_start_for_number(text, 0, 300) is None


def test_estimate_page_starts_matches_per_page_helper_offsets() -> None:
    words = ["word"] * 900
    text = " ".join(words)
    positions = estimate_page_starts(text, 300, 10)
    assert positions == [
        estimate_page_start_for_number(text, number, 300) for number in range(1, 4)
    ]


def test_line_numbers_at_matches_counting_from_the_start_and_is_one_pass() -> None:
    import random
    import time

    from quill.core.navigation import line_numbers_at

    rng = random.Random(7)
    text = "".join(rng.choice("ab\n") for _ in range(400))
    offsets = [rng.randint(-5, len(text) + 5) for _ in range(120)]  # unsorted, out of range
    expected = [text.count("\n", 0, max(0, min(o, len(text)))) + 1 for o in offsets]
    assert line_numbers_at(text, offsets) == expected
    assert line_numbers_at(text, sorted(offsets)) == sorted(expected)
    assert line_numbers_at("", [0, 3]) == [1, 1]

    big = "heading\n" * 200_000
    starts = list(range(0, len(big), 8))
    started = time.perf_counter()
    lines = line_numbers_at(big, starts)
    assert time.perf_counter() - started < 2.0
    assert lines[:3] == [1, 2, 3] and lines[-1] == 200_000
