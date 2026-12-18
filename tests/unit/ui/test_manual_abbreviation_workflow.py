"""Manual abbreviation expansion uses the normal resolved workflow (#4509)."""

from pathlib import Path


def _source() -> str:
    return Path("quill/ui/main_frame_abbreviations.py").read_text(encoding="utf-8")


def test_manual_and_automatic_expansion_share_the_finish_path() -> None:
    source = _source()
    assert source.count("apply_abbreviation_expansion(") >= 2
    assert "_resolve_fields_into(match, _clipboard)" in source
    assert "clipboard_provider=_clipboard" in source
    helper = Path("quill/ui/abbreviation_expansion_apply.py").read_text(encoding="utf-8")
    assert "_record_abbreviation_use(entry.id)" in helper
    assert 'fire("abbreviation.expanded"' in helper
    assert "_pending_undo =" in helper


def test_manual_expansion_cannot_bypass_cancellation_or_undo() -> None:
    source = _source()
    start = source.index("def expand_abbreviation_at_cursor")
    body = source[start : source.index("def open_abbreviation_manager")]
    assert "if not self._resolve_fields_into(match, _clipboard):" in body
    assert "return" in body
    assert "original_abbr = text[" in body
    assert "apply_abbreviation_expansion(" in body
