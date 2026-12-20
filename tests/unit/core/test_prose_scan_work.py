"""Shared live spelling and full-document scans should reuse complete token boundaries."""

from unittest.mock import Mock

from quill.core import spellcheck_spans as spans


def test_skip_patterns_start_at_complete_tokens():
    for token in ("example@sample.org", "https://example.org/path", "notes.txt"):
        text = "ordinary " + token + " word"
        start = text.index(token)
        end = start + len(token)
        assert spans.skipped_prose_ranges(text) == [(start, end)]
        assert not spans.word_is_checkable(text, start, start + 3)
        assert spans.word_is_checkable(text, 0, 8)
        pattern = spans._FILE_NAME if token.endswith(".txt") else spans._PROSE_SKIP
        assert pattern.match(text, start + 1) is None


def test_live_checks_reuse_fences_until_edit_or_reset(monkeypatch):
    spans.reset_caches()
    scan = Mock(wraps=spans._markdown_fence_ranges)
    monkeypatch.setattr(spans, "_markdown_fence_ranges", scan)
    text = "~~~\ninside\nsecond\n~~~\noutside"
    try:
        for word in ("inside", "second", "outside"):
            pos = text.index(word)
            assert spans.word_is_checkable(text, pos, pos + len(word), "a.md") == (
                word == "outside"
            )
        assert scan.call_count == 1
        edited = text.replace("~~~", "---")
        assert spans.word_is_checkable(edited, 4, 10, "a.md")
        spans.reset_caches()
        assert not spans.word_is_checkable(text, 4, 10, "a.md")
        assert scan.call_count == 3
    finally:
        spans.reset_caches()
