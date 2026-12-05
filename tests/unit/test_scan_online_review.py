from io import BytesIO

import pytest
from PIL import Image, PngImagePlugin

from quill.io.scanning.document import ScanPage
from quill.io.scanning.online_review import review_pdf, review_scan


def test_explicit_non_sensitive_only_and_clean_pixels(tmp_path):
    source = tmp_path / "private-file-name.png"
    metadata = PngImagePlugin.PngInfo()
    metadata.add_text("private", "fictional hidden phrase")
    Image.new("RGBA", (64, 32), (255, 0, 0, 0)).save(source, pnginfo=metadata)
    page = ScanPage(source, corrected="private correction")
    with pytest.raises(ValueError):
        review_scan(page, confirmed_non_sensitive=False)
    raster = review_scan(page, confirmed_non_sensitive=True)
    with Image.open(BytesIO(raster.pixels)) as visible:
        assert not visible.info
        assert visible.getpixel((0, 0)) == (255, 255, 255)
    page.pair_id = "sensitive"
    with pytest.raises(ValueError):
        review_scan(page, confirmed_non_sensitive=True)


def test_only_selected_pdf_pages_in_document_order(tmp_path):
    canvas = pytest.importorskip("reportlab.pdfgen.canvas")
    pytest.importorskip("pypdfium2")
    path = tmp_path / "fiction.pdf"
    pdf = canvas.Canvas(str(path), pagesize=(144, 100))
    for shade in (0.8, 0.4, 0.2):
        pdf.setFillGray(shade)
        pdf.rect(0, 0, 144, 100, fill=True, stroke=False)
        pdf.showPage()
    pdf.save()
    pages = review_pdf(path, (3, 1), confirmed_non_sensitive=True)
    assert len(pages) == 2
    assert [Image.open(BytesIO(p.pixels)).getpixel((50, 50))[0] for p in pages] == [204, 51]
