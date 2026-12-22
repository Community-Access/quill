"""QUILL Scan's status cells and F9 say what is true for the chosen source (2026-12-09).

The Scanner and Acquisition cells said "No scanner selected" and "Flatbed, 300
DPI grayscale" with the camera, the phone or files chosen, and the Page cell said
"Page 0 of 0" before there was a page. A mask was spoken as a Python tuple.
"""

from concurrent.futures import Future
from types import SimpleNamespace

from quill.apps import scan_context, scan_regions
from quill.apps.scan_context import ScanContext, page_cell, percent_box, source_cells
from quill.io.scanning.recognition import Preferences


def frame(choice, scanner="", pages=(), current=None):
    return SimpleNamespace(
        source=SimpleNamespace(choice=choice),
        scanners=SimpleNamespace(GetStringSelection=lambda: scanner),
        ocr=Preferences(),
        state="Ready.",
        pages=list(pages),
        current=current,
        unsaved=False,
    )


def refreshed(window, monkeypatch):
    monkeypatch.setattr(scan_context, "native_status_text", lambda values: " | ".join(values))
    context = ScanContext.__new__(ScanContext)
    context.frame = window
    context.cells = SimpleNamespace(refresh=lambda: None)
    context.refresh()
    return context.values, window.status


def test_the_cells_follow_the_chosen_source(monkeypatch):
    values, status = refreshed(frame("camera"), monkeypatch)
    assert values[:2] == ["Camera", "Camera picture"]
    assert "No scanner selected" not in status and "Flatbed" not in status
    values, _status = refreshed(frame("phone"), monkeypatch)
    assert values[:2] == ["Phone over Wi-Fi", "Pictures sent from your phone"]
    values, _status = refreshed(frame("files"), monkeypatch)
    assert values[:2] == ["Pictures or PDFs on this computer", "Pictures or PDFs you choose"]
    values, _status = refreshed(frame("flatbed", "Canon LiDE 300"), monkeypatch)
    assert values[:2] == ["Canon LiDE 300", "Flatbed, 300 DPI grayscale"]
    assert source_cells("flatbed", "") == ("No scanner selected", "Flatbed, 300 DPI grayscale")


def test_the_page_cell_says_no_pages_rather_than_page_0_of_0(monkeypatch):
    values, status = refreshed(frame("flatbed"), monkeypatch)
    assert values[4] == "No pages" and "Page 0" not in status
    first, second = object(), object()
    assert page_cell([first, second], second) == "Page 2 of 2"
    assert page_cell([first, second], None) == "2 pages, none selected"


def test_a_mask_is_spoken_as_words_not_a_tuple(monkeypatch):
    assert percent_box((0, 50, 100, 50)) == "left 0, top 50, width 100 and height 50 percent"

    page = SimpleNamespace(pair_id="pair-1", side="Back", turns=0, working_source="b.png")
    page.page_id = "page-1"

    class Window(scan_regions.RegionCommands):
        busy, current = False, page

        def __init__(self):
            self.said = []
            self.page_list = SimpleNamespace(SetFocus=lambda: None)

        def say(self, message):
            self.said.append(message)

        def finish(self, message):
            self.say(message)

        def remember(self, _undo):
            pass

        def worker(self, task, callback):
            future = Future()
            future.set_result(SimpleNamespace(card=None, stripe=None, version="v1"))
            callback(future)

    monkeypatch.setattr(scan_regions, "edit_region", lambda *_args: (0, 50, 100, 50))
    window = Window()
    window.suggest_mask()
    assert window.said[-1] == (
        "Back. Mask accepted at left 0, top 50, width 100 and height 50 percent, "
        "for the safe copy only."
    )
    assert "(" not in window.said[-1]


def test_the_page_context_menu_offers_scribe():
    """The page's context menu is complete: Scribe is on it (2026-12-09)."""
    from quill.apps.scan_context import PAGE

    assert "scribe_page" in PAGE and "retry" in PAGE and "alt_text" in PAGE


def test_scan_ai_cell_matches_which_ai_and_opens_chooser(monkeypatch):
    opened = []
    window = frame("files")
    window.ai_status_text = lambda: "AI: Automatic: ChatGPT plan"
    window.cmd_ai_choose = lambda: opened.append(True)
    cell = scan_context.ai_cell(window)
    assert cell.key == "AI" and cell.text() == "Automatic: ChatGPT plan"
    assert "Choose Your AI" in cell.help
    assert cell.spoken() == "AI, Automatic: ChatGPT plan"
    cell.activate()
    assert opened == [True]
    values, status = refreshed(window, monkeypatch)
    assert len(values) == len(scan_context.CELLS)
    assert status.endswith("AI: Automatic: ChatGPT plan")
