"""A .docx nested thousands of content controls deep is a plain outcome (#4697 R70).

It used to raise RecursionError out of the reader, which the open path does not
expect from a document. Disposable fixtures only, built in ``tmp_path``.
"""

from __future__ import annotations

from zipfile import ZipFile

import pytest

from quill.io import office_word
from quill.io.office_text import OfficeReadError, read_office_text


def _docx(path, body: str):
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "word/document.xml",
            f'<w:document xmlns:w="{office_word._W}"><w:body>{body}</w:body></w:document>',
        )
    return path


def _nested_block(depth: int) -> str:
    return (
        "<w:sdt><w:sdtContent>" * depth
        + "<w:p><w:r><w:t>DEEP</w:t></w:r></w:p>"
        + "</w:sdtContent></w:sdt>" * depth
    )


def _nested_inline(depth: int) -> str:
    return (
        "<w:p><w:r><w:t>top</w:t></w:r>"
        + "<w:sdt><w:sdtContent>" * depth
        + "<w:r><w:t>DEEP</w:t></w:r>"
        + "</w:sdtContent></w:sdt>" * depth
        + "</w:p>"
    )


@pytest.mark.parametrize("make", [_nested_block, _nested_inline], ids=["block", "inline"])
def test_ordinary_nesting_is_still_read(tmp_path, make) -> None:
    found = read_office_text(_docx(tmp_path / "ok.docx", make(10)))
    assert "DEEP" in found.text


@pytest.mark.parametrize("make", [_nested_block, _nested_inline], ids=["block", "inline"])
def test_excessive_nesting_is_a_plain_read_error(tmp_path, make) -> None:
    path = _docx(tmp_path / "deep.docx", make(3000))
    with pytest.raises(OfficeReadError, match="nested too deeply") as caught:
        read_office_text(path)
    assert caught.value.code == "QUILL-IO-OFFICE-UNREADABLE"
    assert "RecursionError" not in str(caught.value)
