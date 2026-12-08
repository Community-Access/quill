"""Reading in the background and saying more on a pause (qs.md stage 11)."""

from pathlib import Path
from types import SimpleNamespace

from quill.apps import scan_background
from quill.io.scanning.document import ScanPage


def page(summary="", description="", attempted=False, problem=""):
    item = ScanPage(Path("p.png"))
    item.summary, item.description = summary, description
    item.attempted, item.problem = attempted, problem
    return item


def test_a_pause_adds_only_what_the_row_does_not_say():
    bill = page("Bill from Consumers Energy.", "A bill with a logo.")
    assert scan_background.pause_sentence(bill, ("status",)) == (
        "Bill from Consumers Energy. Description, which may be wrong: A bill with a logo."
    )
    assert scan_background.pause_sentence(bill, ("summary",)) == (
        "Description, which may be wrong: A bill with a logo."
    )
    assert scan_background.pause_sentence(page(), ("status",)) == ""


class Idle(scan_background.ScanBackground):
    def __init__(self, pages, on=True, busy=False):
        self.pages, self.busy, self.closed = pages, busy, False
        self.options = SimpleNamespace(background_read=on)
        self.started = []

    def batch_ocr(self, choose, quiet=False):
        self.started.append((choose, quiet))


def test_idle_scan_reads_only_pages_never_tried_and_only_when_switched_on():
    Idle([page(attempted=True), page(problem="failed")]).read_when_idle()
    waiting = Idle([page(attempted=True), page()])
    waiting.read_when_idle()
    assert waiting.started == [(False, True)]
    for window in (Idle([page()], on=False), Idle([page()], busy=True)):
        window.read_when_idle()
        assert window.started == []
