"""#235 (BR-012): BRF/BRL save path round-trips byte-for-byte with a soft warning."""

from __future__ import annotations

from pathlib import Path

from quill.core.document import Document
from quill.io.open_read import read_open_document
from quill.io.text import set_save_warning_hook, write_text_document

_CORPUS = Path(__file__).resolve().parents[2] / "corpus" / "braille" / "one_crazy_night.brf"


def test_corpus_brf_round_trips_byte_for_byte(tmp_path: Path) -> None:
    original = _CORPUS.read_bytes()
    document, _book = read_open_document(_CORPUS, _CORPUS.suffix)

    out = tmp_path / "out.brf"
    write_text_document(document, out)

    # Form feeds, CRLF line endings, and trailing spaces must all survive.
    assert out.read_bytes() == original


def test_brf_save_does_not_normalize_mixed_line_endings(tmp_path: Path) -> None:
    text = "alpha\r\nbeta\ngamma\rdelta\x0c"  # CRLF, LF, CR, and a form feed
    document = Document(text=text, path=tmp_path / "m.brf", encoding="ascii")

    out = write_text_document(document, tmp_path / "m.brf")

    assert out.read_bytes() == text.encode("ascii")


def test_brf_unicode_braille_saves_unchanged_and_warns(tmp_path: Path) -> None:
    warnings: list[str] = []
    set_save_warning_hook(warnings.append)
    try:
        text = "hello⠀world\x0c"  # U+2800 BRAILLE PATTERN BLANK is non-NABCC
        document = Document(text=text, path=tmp_path / "u.brf", encoding="utf-8")

        out = write_text_document(document, tmp_path / "u.brf")

        assert out.read_bytes() == text.encode("utf-8")  # saved unchanged
        assert warnings, "a non-NABCC save must record a warning"
        assert "non-braille-ASCII" in warnings[0]
    finally:
        set_save_warning_hook(None)


def test_clean_brf_save_emits_no_warning(tmp_path: Path) -> None:
    warnings: list[str] = []
    set_save_warning_hook(warnings.append)
    try:
        document = Document(text="clean nabcc text\x0c", path=tmp_path / "c.brf", encoding="ascii")
        write_text_document(document, tmp_path / "c.brf")
        assert warnings == []
    finally:
        set_save_warning_hook(None)


def test_legacy_braille_files_keep_every_original_byte_after_editing(tmp_path, monkeypatch):
    from quill.io import text
    from quill.io.export import write_document_as

    notices = []
    monkeypatch.setattr(text, "_save_warning_hook", notices.append)
    for suffix in (".brf", ".brl", ".ueb"):
        for prefix in (b"", b"\xef\xbb\xbf"):
            src = tmp_path / f"legacy{suffix}"
            body = b"START\r\nA\xe9\xa0\xff\x80   \n\x0cLAST\r"
            src.write_bytes(prefix + body)
            doc, _ = read_open_document(src, suffix)
            assert "\ufffd" not in doc.text and not doc.text.startswith("\ufeff")
            assert doc.encoding == "latin-1"
            assert doc.source_metadata["brf_non_ascii_count"] == 4
            write_document_as(doc)
            assert src.read_bytes() == prefix + body
            doc.set_text(doc.text.replace("LAST", "END"))
            write_document_as(doc)
            assert src.read_bytes() == prefix + body.replace(b"LAST", b"END")
            assert not doc.modified
    assert len(notices) == 12
    assert all("4 non-braille-ASCII characters" in msg for msg in notices)


def test_valid_utf8_braille_stays_unicode_and_a_real_replacement_character_survives(tmp_path):
    from quill.io.export import write_document_as

    path = tmp_path / "unicode.ueb"
    original = "\u2801\ufffd\r\n\x0c"
    for prefix in (b"", b"\xef\xbb\xbf"):
        path.write_bytes(prefix + original.encode("utf-8"))
        doc, _ = read_open_document(path, ".ueb")
        assert doc.text == original and doc.encoding == "utf-8"
        write_document_as(doc)
        assert path.read_bytes() == prefix + original.encode("utf-8")


def test_saving_a_deliberately_reencoded_copy_keeps_the_legacy_source(tmp_path):
    from quill.io.export import write_document_as

    path = tmp_path / "legacy.brf"
    path.write_bytes(b"\xe9A")
    doc, _ = read_open_document(path, ".brf")
    doc.set_text(doc.text + "\u2801")
    doc.encoding = "utf-8"
    out = tmp_path / "copy.brf"
    write_document_as(doc, out)
    assert out.read_bytes() == "\u00e9A\u2801".encode("utf-8")
    assert path.read_bytes() == b"\xe9A"


def test_a_failed_atomic_write_does_not_announce_preservation(tmp_path, monkeypatch):
    import pytest

    from quill.io import text
    from quill.io.export import write_document_as

    notices = []
    path = tmp_path / "draft.brl"
    path.write_bytes(b"A\xff")
    doc, _ = read_open_document(path, ".brl")
    doc.set_text(doc.text + " B")

    def refuse(*args, **kwargs):
        raise PermissionError

    monkeypatch.setattr(text, "_save_warning_hook", notices.append)
    monkeypatch.setattr(text, "write_text_atomic", refuse)
    with pytest.raises(PermissionError):
        write_document_as(doc)
    assert notices == []
    assert doc.modified and path.read_bytes() == b"A\xff"
