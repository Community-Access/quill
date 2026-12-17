"""Per-page original and corrected text for a live scan document."""

from dataclasses import dataclass, field
from pathlib import Path
from uuid import uuid4

from quill.io.scanning.acquisition import PageSource
from quill.io.scanning.attempts import ScanRecognition


@dataclass
class ScanPage:
    image: Path
    original: str = ""
    corrected: str = ""
    selection: tuple[int, int] = (0, 0)
    edited: bool = False

    turns: int = 0
    history: tuple[int, ...] = ()
    candidate: str | None = None
    attempted: bool = False
    problem: str = ""

    alt_short: str = ""
    alt_extended: str = ""
    alt_version: str = ""
    alt_concise: str = ""
    alt_medium: str = ""
    #: Why the picture is there ("" for Informative); "Decorative" means its
    #: alternative text is empty on purpose, whatever words are kept.
    alt_purpose: str = ""
    import_evidence: str = ""

    page_id: str = field(default_factory=lambda: uuid4().hex)
    replacement: Path | None = None

    pair_id: str = ""
    side: str = ""

    # The last OCR comparison run on this page, one attempt per model.
    comparison: list[ScanRecognition] = field(default_factory=list)

    # The reading the page's text came from, with its line confidences: what
    # "next line to check" walks and Page information reports (qs.md Parts 4-6).
    reading: ScanRecognition | None = None
    # A short local summary (who from, date, amount due), a picture description
    # the person asked for, and what Scan did on its own ("Turned upside down").
    summary: str = ""
    description: str = ""
    notes: tuple[str, ...] = ()
    # The picture file on this computer the page was added from (a selfie, a
    # phone photo, a picture chosen or dropped), or "" for a scan, a PDF page or
    # a camera page. Removing the page can also send this file to the Recycle Bin.
    source_file: str = ""
    # The Perspective Connect job this page came from ("" for every other page):
    # which pages' text is sent back when the job is finished (scan_connect).
    connect_job: str = ""
    # The picture's fingerprint when it was scanned (page_quality), for noticing
    # the same sheet twice in a row. Not saved: it only compares neighbours.
    fingerprint: int = 0
    # How the page reached Scan (a scanner and what Scan asked it for, the camera
    # or a file), for Diagnose blank page. Not saved either: a reopened session
    # knows only ``source_file``.
    acquired: PageSource | None = None

    def label(self, number: int) -> str:
        return f"Page {number}, sensitive {self.side}" if self.side else f"Page {number}"

    @property
    def working_source(self) -> Path:
        return self.replacement or self.image

    def orient(self, action: str) -> None:
        if action == "undo":
            if self.history:
                self.turns, self.history = self.history[-1], self.history[:-1]
            return
        turns = (
            0
            if action == "reset"
            else (self.turns + {"left": -1, "right": 1, "half": 2}[action]) % 4
        )
        if turns != self.turns:
            self.history = (*self.history[-63:], self.turns)
            self.turns = turns

    def use_attempt(self, attempt: ScanRecognition) -> None:
        """Make a compared result the page's OCR and its text, by explicit choice."""
        self.attempted = True
        self.original = self.corrected = attempt.text
        self.edited = False
        self.candidate = None
        self.problem = ""
        self.selection = (0, 0)

    def recognize(self, text: str) -> None:
        self.attempted = True
        self.original = text
        if not self.edited:
            self.corrected = text
