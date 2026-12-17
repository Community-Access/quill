"""Diagnose blank page: the measurements, the report and the saved files (QUILL Scan 1.1).

Every picture here is drawn, never a photograph: a pure white sheet (what a
scanner's driver handed Scan in the case that started this), a near-white sheet
with one faint mark, and a page of dark text lines.
"""

import json
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw

from quill.io.scanning.acquisition import API, COLOR, DPI, TWAIN_API, PageSource
from quill.io.scanning.blank_diagnosis import diagnose, measure, next_steps, report, save_files

SCANNER = PageSource("flatbed", "Canon LiDE 120", dpi=DPI, color=COLOR, api=API)


def white(tmp_path, name="white.png", mode="L"):
    path = tmp_path / name
    Image.new(mode, (200, 300), "white").save(path, dpi=(300, 300))
    return path


def faint(tmp_path):
    path = tmp_path / "faint.png"
    image = Image.new("L", (200, 300), 255)
    ImageDraw.Draw(image).rectangle((40, 40, 60, 42), fill=252)
    image.save(path)
    return path


def text_page(tmp_path):
    path = tmp_path / "text.png"
    image = Image.new("L", (200, 300), 255)
    draw = ImageDraw.Draw(image)
    for top in range(30, 270, 20):
        draw.rectangle((20, top, 180, top + 6), fill=20)
    image.save(path)
    return path


def found_for(path, source=SCANNER, skipped=True):
    return diagnose(
        path,
        page_number=3,
        skipped=skipped,
        source=source,
        engine="RapidOCR v6 Small",
        app_version="1.1.0 (build 1)",
        windows="Windows 11 (version 10.0.26100)",
    )


def test_a_pure_white_page_is_measured_as_blank(tmp_path):
    m = measure(white(tmp_path))
    assert (m.mode, m.width, m.height, m.dpi) == ("L", 200, 300, 300)
    assert [(c.name, c.minimum, c.maximum, c.mean) for c in m.channels] == [("L", 255, 255, 255)]
    assert (m.below_white, m.below_ink) == (0.0, 0.0)
    assert m.blank and m.checkable and m.pure_white


def test_a_faint_mark_is_measured_but_still_blank_by_the_check(tmp_path):
    m = measure(faint(tmp_path))
    assert m.blank and not m.pure_white
    assert m.channels[0].minimum == 252
    assert m.below_white == 0.0  # 252 is not darker than 251


def test_a_text_page_is_not_blank_and_its_ink_is_counted(tmp_path):
    m = measure(text_page(tmp_path))
    assert not m.blank
    assert m.channels[0].minimum == 20
    assert 0.1 < m.below_white < 0.5
    assert m.below_ink == m.below_white


def test_a_yellow_highlight_counts_in_its_blue_channel(tmp_path):
    path = tmp_path / "highlight.png"
    image = Image.new("RGB", (100, 100), "white")
    ImageDraw.Draw(image).rectangle((10, 10, 90, 20), fill=(255, 255, 120))
    image.save(path)
    m = measure(path)
    assert not m.blank
    assert [c.name for c in m.channels] == ["R", "G", "B"]
    assert m.channels[2].minimum == 120
    assert m.below_white > 0 and m.below_ink == 0


def test_a_transparent_picture_is_never_judged_blank(tmp_path):
    m = measure(white(tmp_path, "clear.png", "RGBA"))
    assert not m.checkable and not m.blank


def test_the_report_states_the_facts(tmp_path):
    text = report(found_for(white(tmp_path)))
    for fact in (
        "Blank page diagnosis, page 3",
        "Scan judged this page blank and skipped it before reading.",
        "Judged by: Scan's own blank check, not a reading model.",
        "251 or brighter",
        "Picture: 200 by 300 pixels, greyscale (mode L).",
        "Resolution: 300 dots per inch.",
        "Channel L: darkest 255, brightest 255, average 255.00.",
        "Pixels darker than 251, the blank limit: 0.00 percent (0 of 60,000 pixels).",
        "Pixels at 110 or darker, what Scan counts as ink: 0.00 percent",
        "Source: Flatbed scanner Canon LiDE 120; Scan asked for 300 dots per inch in "
        "greyscale, through PageScan, through Windows Image Acquisition (WIA).",
        "Reading model selected: RapidOCR v6 Small. It never ran",
        "QUILL Scan 1.1.0 (build 1), on Windows 11 (version 10.0.26100).",
        "What to try next",
    ):
        assert fact in text, fact


def test_a_white_scan_points_at_the_driver_and_names_real_commands(tmp_path):
    steps = " ".join(next_steps(found_for(white(tmp_path))))
    assert "completely white picture" in steps
    assert "Windows Scan, or Windows Fax and Scan, in greyscale at 300 dots per inch" in steps
    assert "Close the scanner maker's own scanning program" in steps
    assert "USB" in steps and "press F4" in steps
    assert "Batch, Add files (Ctrl+Shift+O)" in steps and "Ctrl+Shift+V" in steps
    assert "Read it anyway" in steps
    assert "Scan, Scanning options, Skip blank pages" in steps


def test_a_white_file_is_not_blamed_on_a_scanner(tmp_path):
    source = PageSource("file", file_name="letter.png")
    found = found_for(white(tmp_path), source=source)
    steps = " ".join(next_steps(found))
    assert "Open the file in another program" in steps
    assert "WIA" not in steps
    assert "Source: An imported file: letter.png." in report(found)


def test_a_faint_page_is_called_faint_and_kept_pages_read_again(tmp_path):
    steps = " ".join(next_steps(found_for(faint(tmp_path), skipped=False)))
    assert "not pure white: its darkest pixels are 252" in steps
    assert "Read, Read this page again" in steps


def test_files_are_saved_without_the_picture_unless_asked(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    page = white(tmp_path)
    when = datetime(2026, 12, 12, 9, 30, 0)
    first = save_files(out, found_for(page), now=when)
    assert sorted(p.name for p in first.iterdir()) == ["measurements.json", "report.txt"]
    data = json.loads((first / "measurements.json").read_text(encoding="utf-8"))
    assert data["measurements"]["blank"] is True
    assert data["blank_check"]["paper_white"] == 251
    second = save_files(out, found_for(page), picture=page, now=when)
    assert second != first  # never replaces a folder already there
    assert (second / "page 3.png").read_bytes() == page.read_bytes()


def test_saved_files_hide_the_home_folder(tmp_path):
    home = str(Path.home())
    source = PageSource("file", file_name=f"{home}\\Pictures\\scan.png")
    out = tmp_path / "out"
    out.mkdir()
    written = save_files(out, found_for(white(tmp_path), source=source))
    for name in ("report.txt", "measurements.json"):
        assert home not in (written / name).read_text(encoding="utf-8")
        assert "[PATH]" in (written / name).read_text(encoding="utf-8")


def test_a_white_wia_scan_suggests_the_twain_entry_and_a_twain_scan_the_wia_one(tmp_path):
    steps = " ".join(next_steps(found_for(white(tmp_path))))
    assert "Try the scanner's TWAIN entry in the F4 list" in steps
    assert "not yet been tested on real scanners" in steps
    twain = PageSource("flatbed", "Epson V39", dpi=DPI, color=COLOR, api=TWAIN_API)
    found = found_for(white(tmp_path), source=twain)
    steps = " ".join(next_steps(found))
    assert "the same scanner marked Windows scanning, WIA" in steps
    assert "TWAIN Data Source Manager" in report(found)
