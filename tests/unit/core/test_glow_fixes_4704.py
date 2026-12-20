"""GLOW's automatic fixes keep meaning intact (#4704 Rows 8, 9 and 10)."""

from __future__ import annotations

from quill.core import glow


def test_a_hashtag_line_is_not_made_a_heading() -> None:
    result = glow.fix_text("#accessibility #a11y\n", "markdown")
    assert result.text == "#accessibility #a11y\n"


def test_a_heading_without_its_space_is_still_fixed() -> None:
    result = glow.fix_text("##Setup steps\n", "markdown")
    assert result.text == "## Setup steps\n"


def test_fenced_code_is_left_alone() -> None:
    text = "```c\n#include <stdio.h>\nint x;   \n```\n"
    assert glow.fix_text(text, "markdown").text == text


def test_a_markdown_hard_break_survives_the_trim() -> None:
    text = "first line  \nsecond line\nloose   \n"
    fixed = glow.fix_text(text, "markdown").text
    assert fixed == "first line  \nsecond line\nloose\n"


def test_plain_text_still_trims_everything() -> None:
    assert glow.fix_text("a  \nb\n", "plain").text == "a\nb\n"


def test_alt_goes_inside_a_self_closing_img() -> None:
    fixed = glow.fix_text('<img src="a.png" />', "html").text
    assert fixed == '<img src="a.png" alt="" />'


def test_data_alt_is_not_alt() -> None:
    fixed = glow.fix_text('<img src="a.png" data-alt="x">', "html").text
    assert fixed == '<img src="a.png" data-alt="x" alt="">'
    kept = '<img alt="Cat" src="a.png">'
    assert glow.fix_text(kept, "html").text == kept


def test_a_dense_paragraph_is_reported_on_its_own_line() -> None:
    dense = " ".join(["word"] * 400)
    text = "Intro line\nsecond intro line\n\n" + dense + "\n"
    findings = [f for f in glow.audit_text(text, "plain") if f.rule_id == "GLOW-DENSE-PARAGRAPH"]
    assert [f.line for f in findings] == [4]
