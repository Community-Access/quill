"""Pagination source-contract coverage for Rich Edit document ends (#4562)."""

from quill.ui import richedit_printing


def test_exact_fit_offset_is_not_a_new_page_start() -> None:
    assert richedit_printing._offset_is_document_end(500, 500)


def test_real_page_start_precedes_the_document_end() -> None:
    assert not richedit_printing._offset_is_document_end(200, 500)


def test_unknown_document_length_preserves_format_range_fallback() -> None:
    assert not richedit_printing._offset_is_document_end(500, None)
