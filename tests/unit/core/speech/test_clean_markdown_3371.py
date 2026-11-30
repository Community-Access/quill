"""#3371: Read Aloud must not eat asterisks or underscores in ordinary text."""

from __future__ import annotations

import pytest

from quill.core.speech.text_polish import clean_markdown_text


@pytest.mark.parametrize(
    "text",
    [
        "compute 5 * 3 * 2 = 30",
        "open my_file_name.txt then call snake_case_func now",
        "x * y",
    ],
)
def test_ordinary_text_is_unchanged(text: str) -> None:
    assert clean_markdown_text(text) == text


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("a **bold** and *it* word", "a bold and it word"),
        ("***both*** here", "both here"),
        ("**bold with *nested* inside**", "bold with nested inside"),
        ("this is _quite_ nice", "this is quite nice"),
    ],
)
def test_real_emphasis_is_still_stripped(text: str, expected: str) -> None:
    assert clean_markdown_text(text) == expected
