"""Large document navigation budgets for QUILL and QUILL Lite (#4713)."""

from time import perf_counter

import pytest

from quill.core import line_ops, navigation

pytestmark = pytest.mark.perf


def test_repeated_status_reads_use_the_existing_page_index():
    text = ("a" * 4095 + "\f") * 2048
    assert navigation.page_position(text, 0) == (1, 2049)
    start = perf_counter()
    for position in range(0, len(text), 4096):
        assert navigation.page_position(text, position) == (position // 4096 + 1, 2049)
    assert perf_counter() - start < 1.0


def test_word_location_on_long_lines():
    text = ("a" * 255 + " ") * 16384
    start = perf_counter()
    assert navigation.estimate_page_start_for_number(text, 16, 1024) == 15 * 1024 * 256
    assert perf_counter() - start < 1.0


def test_line_location_after_a_long_unbroken_line():
    text = "a" * (8 * 1024 * 1024) + "\nend"
    start = perf_counter()
    for _ in range(8):
        assert line_ops._line_start(text, 1) == len(text) - 3
    assert perf_counter() - start < 1.0
