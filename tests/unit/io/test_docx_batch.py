"""Save real in-memory DOCX files with a deterministic Pandoc substitute."""

from io import BytesIO
from unittest.mock import patch
from zipfile import ZipFile

from quill.io import docx_math, docx_writer
from quill.io.rtf_model import markdown_to_rich


def _save(partial):
    calls = []

    def convert(source, target, **kwargs):
        calls.append(source.read_text(encoding="utf-8"))
        equations = "".join(
            f"<m:oMath><m:r><m:t>{word}</m:t></m:r></m:oMath>"
            for word in ("alpha", "beta")
            if f"${word}$" in calls[-1] and (not partial or word == "alpha")
        )
        with ZipFile(target, "w") as archive:
            archive.writestr(
                "word/document.xml",
                f'<root xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">{equations}</root>',
            )

    docx_math.omml_fragment_for_latex.cache_clear()
    try:
        with patch.object(docx_math, "convert_file_with_pandoc", convert):
            rich = markdown_to_rich(r"First \(alpha\) next \(beta\) again \(alpha\)")
            data = docx_writer.rich_to_docx_bytes(rich)
        with ZipFile(BytesIO(data)) as archive:
            return calls, archive.read("word/document.xml").decode()
    finally:
        docx_math.omml_fragment_for_latex.cache_clear()


def test_save_batches_distinct_equations_and_preserves_order():
    calls, xml = _save(False)
    assert len(calls) == 1, calls
    assert xml.count(">alpha<") == 2
    assert xml.index(">alpha<") < xml.index(">beta<") < xml.rindex(">alpha<")


def test_incomplete_batch_preserves_literal_equations():
    _, xml = _save(True)
    assert r"\(alpha\)" in xml and r"\(beta\)" in xml
