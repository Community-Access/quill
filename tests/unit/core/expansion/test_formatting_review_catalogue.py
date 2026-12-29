"""Formatted text (IW-TPL-17), review before typing, remembered answers and the catalogue."""

from __future__ import annotations

import datetime
import re
from pathlib import Path

import pytest

from quill.core.abbreviations import resolve_expansion
from quill.core.expansion import field_memory, formatting, review, variables
from quill.core.expansion.fields import parse_fields
from quill.core.expansion.template import FIELD_KINDS

RICH = (
    "Hi ${bold}there${end} ${link:https://example.org}our site${end}\n"
    "${bullet list}\nTea\nCake\n${end}${numbered list}\nOne\nTwo\n${end}"
)


# -- formatting ----------------------------------------------------------------


def test_the_plain_fallback_keeps_every_word() -> None:
    assert formatting.plain_text_fallback(RICH) == (
        "Hi there our site (https://example.org)\n- Tea\n- Cake\n1. One\n2. Two"
    )


def test_the_html_carries_the_formatting() -> None:
    assert formatting.to_html(RICH) == (
        '<p>Hi <strong>there</strong> <a href="https://example.org">our site</a></p>'
        "<ul><li>Tea</li><li>Cake</li></ul><ol><li>One</li><li>Two</li></ol>"
    )


def test_a_link_that_is_not_a_web_or_mail_address_is_never_clickable() -> None:
    html = formatting.to_html("${link:javascript:alert(1)}click${end}")
    assert "<a" not in html and "click" in html


def test_html_escapes_what_was_typed() -> None:
    assert formatting.to_html("${bold}<b>&${end}") == "<p><strong>&lt;b&gt;&amp;</strong></p>"


def test_text_without_marks_is_unchanged_and_documents_get_plain_text() -> None:
    assert formatting.plain_text_fallback("a ${date} b") == "a ${date} b"
    assert resolve_expansion("${italic}Note${end} done")[0] == "Note done"


def test_a_stray_end_is_kept_as_text() -> None:
    assert formatting.plain_text_fallback("${bold}x${end}${end}") == "x${end}"


# -- review before typing -------------------------------------------------------


def test_the_summary_says_lines_and_fields() -> None:
    assert review.summary("Dear ${field:Name},\nThanks\n${datefield:Due}") == (
        "3 lines, 2 fields: Name, Due"
    )
    assert review.summary("plain") == "1 line"
    assert review.summary("a${key:Tab}b").endswith("presses keys, Quick Insert only")


def test_variables_are_said_in_words() -> None:
    assert review.spoken_template("Hi ${cursor} ${date}") == (
        "Hi (cursor goes here) (today's date)"
    )


def test_review_text_says_keys_and_waits_and_fills_dates() -> None:
    now = datetime.datetime(2026, 12, 28, 9, 0)
    assert review.review_text("a${key:Tab}b${wait:200}", now=now) == (
        "a (press Tab) b (wait 200 milliseconds)"
    )
    assert review.review_text("On ${date:yyyy-MM-dd}", now=now) == "On 2026-12-28"


# -- remembered answers -----------------------------------------------------------


def test_a_remembered_answer_is_the_next_default(tmp_path: Path) -> None:
    path = tmp_path / field_memory.FILE_NAME
    specs = parse_fields("${field:Name=Ana; remember} ${field:Other}")
    field_memory.store_answers(specs, {"name": "Bea", "other": "x"}, path)
    assert field_memory.load_memory(path) == {"name": "Bea"}
    again = field_memory.apply_memory(specs, path)
    assert [(s.label, s.default) for s in again] == [("Name", "Bea"), ("Other", "")]


def test_nothing_is_written_when_no_field_remembers(tmp_path: Path) -> None:
    path = tmp_path / field_memory.FILE_NAME
    field_memory.store_answers(parse_fields("${field:Name}"), {"name": "x"}, path)
    assert not path.exists()


def test_a_damaged_memory_file_is_ignored(tmp_path: Path) -> None:
    path = tmp_path / field_memory.FILE_NAME
    path.write_text("{not json", encoding="utf-8")
    assert field_memory.load_memory(path) == {}


def test_long_answers_are_not_remembered_whole(tmp_path: Path) -> None:
    path = tmp_path / field_memory.FILE_NAME
    specs = parse_fields("${area:Notes; remember}")
    field_memory.store_answers(specs, {"notes": "x" * 5000}, path)
    assert len(field_memory.load_memory(path).get("notes", "")) <= field_memory.MAX_VALUE_CHARS


# -- the Insert Variable catalogue -------------------------------------------------


def _keyword(token: str) -> str:
    return re.split(r"[:+\-;\s}]", token, maxsplit=1)[0]


def test_every_keyword_of_the_language_has_a_catalogue_row() -> None:
    covered = {v.keyword for v in variables.CATALOGUE}
    if any("${else}" in v.pattern + v.closing for v in variables.CATALOGUE):
        covered.add("else")
    # "input" and "bullet list" are other spellings of "field" and "list".
    language = (set(FIELD_KINDS) - {"input"}) | {
        "optional",
        "if",
        "else",
        "repeat",
        "calc",
        "date",
        "time",
        "datetime",
        "abbr",
        "snippet",
        "key",
        "wait",
        "bold",
        "italic",
        "underline",
        "link",
        "list",
        "numbered list",
        "cursor",
        "clipboard",
        "username",
        "capture",
        "folder",
    }
    assert language - covered == set()


def test_every_group_has_rows_and_every_row_has_a_group() -> None:
    groups = dict(variables.by_group())
    assert all(groups[name] for name in variables.GROUPS)
    assert {v.group for v in variables.CATALOGUE} <= set(variables.GROUPS)


@pytest.mark.parametrize("variable", variables.CATALOGUE, ids=lambda v: v.name)
def test_every_row_inserts_text_the_language_reads(variable: variables.Variable) -> None:
    from quill.core.expansion.template_fill import template_problems

    before, after = variables.insert_text(variable)
    assert before.startswith("${")
    text = before + after
    if variable.keyword in ("abbr", "snippet"):
        return  # needs a library to name
    # A row may name example fields the entry has yet to ask; anything else is wrong.
    problems = [
        p for p in template_problems(text) if "never asks" not in p and "is not a field" not in p
    ]
    assert problems == [], text
    assert variable.description.endswith(".")


def test_a_section_is_inserted_open_and_closed() -> None:
    optional = next(v for v in variables.CATALOGUE if v.keyword == "optional")
    before, after = variables.insert_text(optional, {"label": "Refund"})
    assert (before, after) == ("${optional:Refund}", "${end}")
