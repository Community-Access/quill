"""RTF and MOBI readers/writers on hostile numeric text (#4697 rows 71 to 74)."""

from __future__ import annotations

import pytest

from quill.io.mobi_html import kindle_html_to_markdown
from quill.io.rtf import markdown_to_rtf, rtf_to_markdown
from quill.io.rtf_model import _coerce_size, markdown_to_rich, rich_to_rtf
from quill.io.rtf_tables import pipe_rows_to_rtf_tables

SUPERSCRIPT_TWO = "²"  # "²".isdigit() is True and int("²") raises


# --- row 71: the RTF tokenizer -------------------------------------------------


def test_minus_without_digits_is_not_a_parameter() -> None:
    assert "hi" in rtf_to_markdown(r"{\rtf1 \fs- hi}")


def test_superscript_digit_after_a_control_word_does_not_crash() -> None:
    assert "x" in rtf_to_markdown("{\\rtf1 \\fs" + SUPERSCRIPT_TWO + " x}")


def test_a_parameter_too_long_for_int_does_not_crash() -> None:
    assert "x" in rtf_to_markdown("{\\rtf1 \\fs" + "9" * 6000 + " x}")


@pytest.mark.parametrize("value", ["99999999", "-70000", "1114112"])
def test_out_of_range_unicode_becomes_a_replacement_character(value: str) -> None:
    # "?" is the one fallback character \u skips (\uc1).
    text = rtf_to_markdown("{\\rtf1 before \\u" + value + " ?after}")
    assert "�" in text
    assert "before" in text and "after" in text


def test_in_range_unicode_still_reads() -> None:
    assert "é" in rtf_to_markdown(r"{\rtf1 caf\u233?}")


# --- row 72: RTF save and MOBI open ---------------------------------------------


def test_rtf_save_ignores_a_superscript_font_size() -> None:
    rtf = markdown_to_rtf(f'[x]{{font-size="{SUPERSCRIPT_TWO}"}}')
    assert "x" in rtf


def test_rtf_save_ignores_superscript_block_spacing() -> None:
    # Paragraph block attributes (space-before etc.) take the same path.
    markdown = f'::: {{space-before="{SUPERSCRIPT_TWO}" indent="{SUPERSCRIPT_TWO}"}}\nbody\n:::'
    assert "body" in markdown_to_rtf(markdown)


def test_rtf_save_still_writes_an_ordinary_font_size() -> None:
    assert "\\fs24 x" in markdown_to_rtf('[x]{font-size="12"}')


@pytest.mark.parametrize("size", [SUPERSCRIPT_TWO, "+" + SUPERSCRIPT_TWO, "9" * 6000])
def test_mobi_open_ignores_an_unusable_font_size(size: str) -> None:
    markdown, _headings = kindle_html_to_markdown(
        f'<p><font size="{size}">Body text</font></p>', lambda _index: None
    )
    assert "Body text" in markdown


def test_mobi_open_ignores_a_superscript_picture_index() -> None:
    calls: list[int] = []

    def link(index: int) -> str | None:
        calls.append(index)
        return None

    markdown, _ = kindle_html_to_markdown(f'<p>Text</p><img recindex="{SUPERSCRIPT_TWO}">', link)
    assert "Text" in markdown
    assert calls == []


# --- row 73: rich-model font sizes ----------------------------------------------


@pytest.mark.parametrize("value", ["inf", "-inf", "nan", "1e400"])
def test_coerce_size_rejects_unrepresentable_values(value: str) -> None:
    assert _coerce_size(value) is None


def test_infinite_font_size_does_not_break_rich_export() -> None:
    document = markdown_to_rich('[big]{font-size="inf"} text')
    assert "big" in rich_to_rtf(document)


# --- row 74: RTF tables ---------------------------------------------------------


def test_malformed_hex_escape_in_a_table_row_is_dropped() -> None:
    rtf = r"{\rtf1 \pard | a\'zz | b |\par \pard | c | d |\par}"
    out = pipe_rows_to_rtf_tables(rtf)
    assert "\\trowd" in out
    assert "{c}\\cell" in out and "{d}\\cell" in out


def test_truncated_hex_escape_at_end_of_a_cell_is_dropped() -> None:
    rtf = r"{\rtf1 \pard | a | b\'4 |\par \pard | c | d |\par}"
    assert "\\trowd" in pipe_rows_to_rtf_tables(rtf)


def test_open_consumes_all_digits_of_an_unsupported_size(tmp_path):
    from quill.io.rtf import read_rtf_document

    path = tmp_path / "size.rtf"
    path.write_text(r"{\rtf1 before \fs123456789012 after}", encoding="ascii")
    text = read_rtf_document(path).text
    assert "before" in text and "after" in text and "12" not in text
