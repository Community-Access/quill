"""The outline, Style Headings and Tune-Up must agree on literal source."""

from quill.core.accessibility_agent import apply_plan, build_plan
from quill.core.heading_styles import HeadingStyle, apply_heading_style
from quill.core.outline import extract_outline_entries
from quill.core.section_tree import parse_heading_blocks

LITERALS = (
    "---\r\n# Metadata\r\n---\r\n"
    "#hashtag\r\n#!/bin/sh\r\n####### Seven\r\n"
    "~~~~python\r\n# Example  \r\n~~~\r\n### Still code\r\n~~~~\r\n"
    "```txt\r\n#Heading\r\n![](x) [click here](x)\r\n```\r\n"
    "Use ``![](x) ` [click here](x)`` here.\r\n"
)
SOURCE = LITERALS + "# Real\r\n### Child\r\n"


def test_outline_uses_the_document_offsets_after_literal_lines():
    entries = extract_outline_entries(SOURCE, "markdown")
    assert [(item.title, item.position) for item in entries] == [
        ("Real", SOURCE.index("# Real")),
        ("Child", SOURCE.index("### Child")),
    ]
    assert [b.title for b in parse_heading_blocks(SOURCE, "markdown")] == ["Real", "Child"]


def test_style_headings_preserves_literal_lines_and_line_endings():
    text, count = apply_heading_style(
        SOURCE, markup_kind="markdown", style=HeadingStyle(text_align="center")
    )
    assert count == 2
    assert text.startswith(LITERALS)
    assert text.count("\r\n") == SOURCE.count("\r\n")


def test_tune_up_accept_all_preserves_code_and_tags_and_reports_the_real_jump():
    source = SOURCE.replace("\r\n", "\n")
    plan = build_plan("example.md", source, "markdown")
    assert [(step.title, step.line) for step in plan.steps] == [
        ("Heading level jumps by more than one", len(source.splitlines()))
    ]
    assert apply_plan(plan, source, {step.step_id for step in plan.steps}).text == source


def test_tune_up_ignores_hash_numbers_and_ordinary_tags_but_keeps_heading_repair():
    source = "#1 priority\n#hashtag\n#Heading\n"
    plan = build_plan("example.md", source, "markdown")
    assert [step.line for step in plan.steps] == [3]
    result = apply_plan(plan, source, {step.step_id for step in plan.steps})
    assert result.text == "#1 priority\n#hashtag\n# Heading\n"


def test_tune_up_trims_prose_without_trimming_a_fenced_example():
    source = LITERALS + "Plain text.  \r\n"
    plan = build_plan("example.md", source, "markdown")
    result = apply_plan(plan, source, {step.step_id for step in plan.steps})
    assert result.text == LITERALS + "Plain text.\r\n"
