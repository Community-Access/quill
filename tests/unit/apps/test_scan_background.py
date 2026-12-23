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


class Queued(Idle):
    """Idle with the durable queue; reading a page fails until told otherwise."""

    def __init__(self, pages, queue, reasons):
        super().__init__(pages)
        self.recognition_jobs, self.background_job = queue, None
        self.ocr = SimpleNamespace(engine="windows", language="eng")
        self.reasons, self.read = reasons, []

    def recognize_page(self, record):
        self.read.append(record)
        record.problem = self.reasons.pop(0) if self.reasons else ""
        record.attempted = not record.problem
        self.finish_background_job()


def test_a_failed_page_is_tried_three_times_then_kept_as_a_failed_job(tmp_path):
    """#5103: after its first failure a page was dropped, so no job ever reached failed."""
    from quill.io.scanning.recognition_jobs import MAX_ATTEMPTS, RecognitionJobQueue

    queue = RecognitionJobQueue(tmp_path / "jobs.sqlite3")
    try:
        stubborn = page()
        window = Queued([stubborn], queue, ["Unreadable."] * MAX_ATTEMPTS)
        for _tick in range(MAX_ATTEMPTS + 2):
            window.read_when_idle()
        assert window.read == [stubborn] * MAX_ATTEMPTS
        [failed] = queue.failed_jobs()
        assert failed.page_id == stubborn.page_id and failed.error == "Unreadable."
        assert failed.failed_at
    finally:
        queue.close()


def test_a_page_that_reads_on_its_second_try_leaves_no_failed_job(tmp_path):
    from quill.io.scanning.recognition_jobs import RecognitionJobQueue

    queue = RecognitionJobQueue(tmp_path / "jobs.sqlite3")
    try:
        flaky = page()
        window = Queued([flaky], queue, ["Busy engine."])
        for _tick in range(4):
            window.read_when_idle()
        assert window.read == [flaky, flaky] and flaky.attempted
        assert queue.failed_jobs() == () and queue.waiting() == 0
    finally:
        queue.close()
