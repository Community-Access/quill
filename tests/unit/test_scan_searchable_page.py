"""Exercise the real local PDF renderer when its optional dependencies exist."""

import io
import shutil
from threading import Event

import pytest
from PIL import Image, ImageDraw, ImageFont

from quill.io.scanning.recognition import Preferences, searchable_page


def test_real_renderer_preserves_unicode_and_page_dimensions(tmp_path):
    reader = pytest.importorskip("pypdf").PdfReader
    executable = shutil.which("tesseract")
    if not executable:
        pytest.skip("Local Tesseract is unavailable")
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 72)
    except OSError:
        pytest.skip("Unicode fixture font is unavailable")
    source = tmp_path / "fiction.png"
    with Image.new("RGB", (1200, 400), "white") as image:
        ImageDraw.Draw(image).text((90, 100), "Café résumé", fill="black", font=font)
        image.save(source)
    rendered = searchable_page(source, Preferences(executable=executable), Event())
    pdf = reader(io.BytesIO(rendered), strict=True)
    assert len(pdf.pages) == 1
    assert pdf.pages[0].extract_text().strip() == "Café résumé"
    assert tuple(pdf.pages[0].mediabox) == (0, 0, 288, 96)
