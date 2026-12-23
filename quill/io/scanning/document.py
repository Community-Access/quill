"""Per-page original and corrected text for a live scan document."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path
from uuid import uuid4

from quill.io.scanning.acquisition import PageSource
from quill.io.scanning.attempts import ScanRecognition
from quill.io.scanning.geometry import ImageGeometry


@dataclass(frozen=True, slots=True)
class ScanBookmark:
    name: str
    start: int
    end: int | None = None
    context: str = ""
    note: str = ""
    lost: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not 0 < len(self.name) <= 200:
            raise ValueError("Bookmark name must contain up to 200 characters.")
        if type(self.start) is not int or self.start < 0:
            raise ValueError("Bookmark start must be a non-negative offset.")
        if self.end is not None and (type(self.end) is not int or self.end < self.start):
            raise ValueError("Bookmark end must follow its start.")
        if len(self.context) > 500 or len(self.note) > 2000:
            raise ValueError("Bookmark details are too large.")
        if type(self.lost) is not bool:
            raise ValueError("Bookmark lost status must be true or false.")

    def as_json(self) -> dict:
        return {
            "name": self.name,
            "start": self.start,
            "end": self.end,
            "context": self.context,
            "note": self.note,
            "lost": self.lost,
        }

    @classmethod
    def from_json(cls, value: object) -> ScanBookmark:
        if isinstance(value, str):
            return cls(value[:200], 0, None, value[:500])
        if not isinstance(value, dict):
            raise ValueError("Invalid bookmark")
        return cls(
            value.get("name", ""),
            value.get("start", 0),
            value.get("end"),
            value.get("context", ""),
            value.get("note", ""),
            value.get("lost", False) is True,
        )


def bookmark_label(value: object) -> str:
    if isinstance(value, ScanBookmark):
        return value.name
    return value if isinstance(value, str) else ""


def reanchor_bookmarks(page: ScanPage, text: str) -> None:
    """Relocate saved marks by their context after recognition changes."""
    reanchored = []
    for bookmark in page.bookmarks:
        if not isinstance(bookmark, ScanBookmark):
            if isinstance(bookmark, str) and bookmark:
                bookmark = ScanBookmark(bookmark, 0, None, bookmark)
            else:
                continue
        clue = bookmark.context.strip()
        found = text.find(clue[:40]) if clue else -1
        if found >= 0:
            length = max(0, (bookmark.end or bookmark.start) - bookmark.start)
            reanchored.append(
                replace(
                    bookmark,
                    start=found,
                    end=found + length if length else None,
                    lost=False,
                )
            )
        else:
            reanchored.append(replace(bookmark, start=0, end=None, lost=True))
    page.bookmarks = tuple(reanchored)


@dataclass(frozen=True)
class WorkingImageUndo:
    replacement: Path | None
    turns: int
    history: tuple[int, ...]
    candidate: str | None
    import_evidence: str
    problem: str
    original: str
    corrected: str
    attempted: bool
    reading: ScanRecognition | None
    comparison: tuple[ScanRecognition, ...]
    text_image_stale: bool
    summary: str
    notes: tuple[str, ...]
    geometry: ImageGeometry | None = None
    mail_review: dict[str, str] | None = None
    table_review: dict | None = None
    table_review_stale: bool = False

    @classmethod
    def of(cls, page: ScanPage) -> WorkingImageUndo:
        """Everything a picture change replaces on *page*, to put back on undo."""
        return cls(
            page.replacement,
            page.turns,
            page.history,
            page.candidate,
            page.import_evidence,
            page.problem,
            page.original,
            page.corrected,
            page.attempted,
            page.reading,
            tuple(page.comparison),
            page.text_image_stale,
            page.summary,
            page.notes,
            page.geometry,
            page.mail_review,
            page.table_review,
            page.table_review_stale,
        )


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
    # Text remains available, but has not been accepted from this working image.
    text_image_stale: bool = False
    image_undo: WorkingImageUndo | None = None
    geometry: ImageGeometry | None = None
    #: Editable local review fields for letters, bills and receipts. Values
    #: are plain strings because session JSON remains bounded and portable.
    mail_review: dict[str, str] | None = None
    table_review: dict | None = None
    table_review_stale: bool = False
    tags: tuple[str, ...] = ()
    metadata: dict[str, str] = field(default_factory=dict)
    bookmarks: tuple[ScanBookmark, ...] = ()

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
        self.reading = attempt
        self.edited = False
        self.candidate = None
        self.problem = ""
        self.selection = (0, 0)
        self.text_image_stale = False

    def recognize(self, text: str) -> None:
        self.attempted = True
        self.original = text
        if not self.edited:
            self.corrected = text
            self.text_image_stale = False
