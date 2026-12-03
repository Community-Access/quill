"""Local document conversion protects files and reports omitted resources."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Event, Thread
from zipfile import ZipFile

import pytest

from quill.core import convert_formats
from quill.core.converter_documents import DocumentConversionError, convert_document
from quill.core.external_tools import get_external_tool_status
from quill.io.pandoc import PandocCancelledError


def _pandoc_or_skip() -> None:
    if not get_external_tool_status("pandoc").installed:
        pytest.skip("Pandoc is not installed")
    if "docx" not in convert_formats.runtime_output_formats():
        pytest.skip("Pandoc does not provide the docx writer")


def test_real_document_conversion_reports_missing_resource(tmp_path: Path) -> None:
    _pandoc_or_skip()
    source = tmp_path / "source.md"
    output = tmp_path / "result.docx"
    source.write_text("# A heading\n\n![missing](missing.png)\n", encoding="utf-8")
    result = convert_document(source, output, "docx")
    with ZipFile(output) as document:
        assert b"A heading" in document.read("word/document.xml")
    assert any("missing.png" in diagnostic for diagnostic in result.diagnostics)
    assert source.read_text(encoding="utf-8").startswith("# A heading")


def test_existing_output_is_not_replaced(tmp_path: Path) -> None:
    _pandoc_or_skip()
    source = tmp_path / "source.md"
    output = tmp_path / "result.docx"
    source.write_text("# Hello", encoding="utf-8")
    output.write_bytes(b"existing")
    with pytest.raises(DocumentConversionError, match="no existing file was replaced"):
        convert_document(source, output, "docx")
    assert output.read_bytes() == b"existing"
    assert not list(tmp_path.glob(".quill-document-*"))


def test_sandbox_does_not_fetch_remote_resources(tmp_path: Path) -> None:
    _pandoc_or_skip()
    requests: list[str] = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802 - standard library handler
            requests.append(self.path)
            self.send_response(404)
            self.end_headers()

        def log_message(self, _format: str, *args: object) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        source = tmp_path / "source.md"
        source.write_text(
            f"![image](http://127.0.0.1:{server.server_port}/image.png)", encoding="utf-8"
        )
        result = convert_document(source, tmp_path / "out.docx", "docx")
        assert not requests
        assert any("image.png" in diagnostic for diagnostic in result.diagnostics)
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_cancel_and_pdf_output_do_not_publish(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "source.md"
    source.write_text("# Hello", encoding="utf-8")
    output = tmp_path / "result.pdf"
    monkeypatch.setattr(convert_formats, "runtime_output_formats", lambda: ["pdf", "docx"])
    with pytest.raises(DocumentConversionError, match="not available"):
        convert_document(source, output, "pdf")
    cancel = Event()
    cancel.set()
    with pytest.raises(PandocCancelledError):
        convert_document(source, output.with_suffix(".docx"), "docx", cancel=cancel)
    assert not output.exists()
    assert not output.with_suffix(".docx").exists()


def test_pdf_input_is_explicitly_unsupported_by_local_pandoc(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "source.pdf"
    source.write_bytes(b"%PDF-1.7\n")
    output = tmp_path / "result.docx"
    monkeypatch.setattr(convert_formats, "runtime_output_formats", lambda: ["docx"])

    with pytest.raises(DocumentConversionError, match="PDF input is not supported"):
        convert_document(source, output, "docx")

    assert not output.exists()
    assert not list(tmp_path.glob(".quill-document-*"))
