"""A crafted /ToUnicode CMap cannot exhaust memory through QUILL's PDF reader.

Dependabot alerts #135 and #136 (pypdf < 7.2.0, "excessive memory use through
crafted CMap entries"): pypdf split a CMap line into one token per entry
*before* checking the entry count against its 100,000-mapping limit, so a
single line of millions of entries -- a few kilobytes once compressed -- became
millions of Python objects. pypdf 7.2.0 bounds the split (#4531).

The file is built here, in memory and in ``tmp_path``: a two-page PDF whose
first page uses a font with a one-line bfrange of four million entries, and
whose second page is ordinary text. It goes through ``extract_pdf_text``, the
reader behind Open and Import, with pypdf as the reader (pdfplumber and
MarkItDown stood down so the test measures pypdf alone). The outcome must be an
ordinary result -- pypdf 7.2.0 skips the oversized line with a warning, and
both pages come back -- within a bounded time and a bounded amount of memory,
not a hang.
"""

from __future__ import annotations

import io
import logging
import time
import tracemalloc
import zlib
from pathlib import Path

import pytest

pytest.importorskip("pypdf")

from quill.io import pdf as pdf_module  # noqa: E402
from quill.io.pdf_select import ENGINE_PYPDF  # noqa: E402

#: Entries on the one hostile line: forty times pypdf's mapping limit.
_ENTRIES = 4_000_000
#: The decompressed CMap is about 20 MB. pypdf 6.21.4 peaks near 295 MB on it
#: (one bytes object per entry); 7.2.0 peaks near 105 MB (a few whole-stream
#: copies). The ceiling sits between the two with room either side.
_PEAK_CEILING = 200_000_000
#: 7.2.0 reads it in about a second; the ceiling only has to tell a bounded
#: read from a runaway one on a slow CI runner.
_SECONDS_CEILING = 30.0


def _hostile_cmap() -> bytes:
    # 3-byte source codes, so the range itself never overflows: only the entry
    # count is out of bounds. Bare hex tokens keep pypdf's CMap preparation
    # (which splits on "<") cheap, so what is measured is the line split.
    return (
        b"/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n"
        b"1 begincodespacerange\n<000000> <FFFFFF>\nendcodespacerange\n"
        b"1 beginbfrange\n<000000> <FFFFFF> [" + b" 0041" * _ENTRIES + b" ]\nendbfrange\n"
        b"endcmap\nend\nend\n"
    )


def _stream(data: bytes, *, compress: bool = False) -> bytes:
    head = b"<< /Length %d >>\nstream\n"
    if compress:
        data = zlib.compress(data, 9)
        head = b"<< /Length %d /Filter /FlateDecode >>\nstream\n"
    return head % len(data) + data + b"\nendstream"


def _hostile_pdf(path: Path) -> Path:
    page = (
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 %d 0 R >> >> /Contents %d 0 R >>"
    )
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>",
        page % (7, 5),
        page % (8, 6),
        _stream(b"BT /F1 12 Tf 72 720 Td (AB) Tj ET"),
        _stream(
            b"BT /F1 12 Tf 72 720 Td (The second page reads normally after the hostile one.) Tj ET"
        ),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /ToUnicode 9 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        _stream(_hostile_cmap(), compress=True),
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(out.tell())
        out.write(b"%d 0 obj\n" % number + body + b"\nendobj\n")
    xref = out.tell()
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1))
    for offset in offsets:
        out.write(b"%010d 00000 n \n" % offset)
    trailer = b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n"
    out.write(trailer % (len(objects) + 1, xref))
    path.write_bytes(out.getvalue())
    return path


@pytest.fixture
def pypdf_only(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    # pypdf's warning quotes the whole skipped line (20 MB here); keep it out of
    # the captured log so a failure report stays readable.
    caplog.set_level(logging.ERROR, logger="pypdf")

    def _absent(*_args: object, **_kwargs: object) -> object:
        raise ModuleNotFoundError("pdfplumber stood down for this test")

    def _no_markitdown(_path: Path) -> str:
        raise ImportError("MarkItDown stood down for this test")

    monkeypatch.setattr(pdf_module, "_open_pdfplumber", _absent)
    monkeypatch.setattr(pdf_module, "convert_with_markitdown", _no_markitdown)


def _read(path: Path) -> pdf_module.PdfExtractionResult:
    return pdf_module.extract_pdf_text(path)


def _assert_ordinary_result(result: pdf_module.PdfExtractionResult) -> None:
    assert result.page_count == 2
    assert all(engine.startswith(ENGINE_PYPDF) for engine in result.page_engines)
    assert "second page reads normally" in result.text


@pytest.mark.usefixtures("pypdf_only")
def test_a_crafted_cmap_is_read_within_a_bounded_time(tmp_path: Path) -> None:
    path = _hostile_pdf(tmp_path / "hostile-cmap.pdf")
    assert path.stat().st_size < 100_000  # tiny on disk: the cost is all in parsing
    started = time.perf_counter()
    result = _read(path)
    elapsed = time.perf_counter() - started
    _assert_ordinary_result(result)
    assert elapsed < _SECONDS_CEILING


@pytest.mark.usefixtures("pypdf_only")
def test_a_crafted_cmap_is_read_within_a_bounded_amount_of_memory(tmp_path: Path) -> None:
    path = _hostile_pdf(tmp_path / "hostile-cmap.pdf")
    # Measured separately from the time: a read under tracemalloc runs slower.
    tracemalloc.start()
    try:
        result = _read(path)
        _current, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    _assert_ordinary_result(result)
    assert peak < _PEAK_CEILING, f"reading the crafted CMap peaked at {peak / 1e6:.0f} MB"
