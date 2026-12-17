"""The OCR not-installed messages name a menu path that exists (#3988).

They used to send people to "Tools > OCR and Document Conversion", and there
is no such item on the Tools menu: the submenu is under Reading and
Dictation. This walks the real menu source, so a future move of the submenu
fails here instead of in a tester's hands.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from quill.io import docconvert, tesseract_ocr
from quill.io.tesseract_ocr import INSTALL_OCR_MENU_PATH

_MENU_SOURCE = Path(__file__).resolve().parents[3] / "quill" / "ui" / "main_frame_menu.py"


def _submenu_parent(source: str, title: str) -> str:
    """The variable a submenu titled *title* is appended to."""
    for match in re.finditer(r"(\w+)\.AppendSubMenu\(\s*[\w.()]+,\s*_\(\"([^\"]+)\"\)", source):
        if match.group(2).replace("&", "") == title:
            return match.group(1)
    raise AssertionError(f"no submenu titled {title!r}")


def test_the_path_is_the_real_menu() -> None:
    source = _MENU_SOURCE.read_text(encoding="utf-8")
    top, reading, conversion, item = INSTALL_OCR_MENU_PATH.split(" > ")
    assert top == "Tools"
    assert _submenu_parent(source, reading) == "tools_menu"
    assert _submenu_parent(source, conversion) == "reading_menu"
    labels = {label.replace("&", "") for label in re.findall(r'_\("([^"]+)"\)', source)}
    assert f"{item}..." in labels


def test_the_tesseract_message_names_the_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tesseract_ocr, "discover_tesseract_executable", lambda *a, **k: None)
    with pytest.raises(tesseract_ocr.OcrUnavailableError) as caught:
        tesseract_ocr.ocr_image_with_tesseract(Path("page.png"))
    assert INSTALL_OCR_MENU_PATH in str(caught.value)


def test_the_import_message_names_the_path(tmp_path: Path) -> None:
    image = tmp_path / "page.jpg"
    image.write_bytes(b"")
    deps = docconvert._Deps(tesseract_ready=lambda: False)
    with pytest.raises(docconvert.DocConvertError) as caught:
        docconvert.convert_with_local_ocr(image, deps=deps)
    assert INSTALL_OCR_MENU_PATH in str(caught.value)
