"""Headless Scan operations. Each MCP connection owns its own working copies."""

import sys
from dataclasses import asdict, replace
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic
from typing import Literal
from uuid import uuid4

from PIL import Image

from quill.core.ai.family_tools import ToolImage
from quill.io.picture_clean_copy import publish_new_file
from quill.io.scanning import discover_flatbeds, start_flatbed
from quill.io.scanning.attempts import ScanRecognition
from quill.io.scanning.barcodes import read_codes
from quill.io.scanning.comparison import compare_page, comparison_report
from quill.io.scanning.document import ScanPage
from quill.io.scanning.export import export_all_pages
from quill.io.scanning.feeder import discover_feeders, spool_feeder
from quill.io.scanning.inbox import accepted, expand, import_image
from quill.io.scanning.page_quality import look, same_sheet
from quill.io.scanning.recognition import Preferences, available_engines, recognize
from quill.io.scanning.searchable_pdf import export_pdf
from quill.io.scanning.session import MAX_IMAGE, MAX_PAGES, MAX_SESSION, read_session, write_session
from quill.io.scanning.summary import summarize
from quill.io.scanning.text_export import write_document_text
from quill.io.scanning.working_page import working_image


def thumbnail(path):
    with Image.open(path) as image:
        if image.width * image.height > 40_000_000:
            raise ValueError("Picture too large.")
        image.thumbnail((1800, 1800))
        output = BytesIO()
        image.convert("RGB").save(output, "JPEG", quality=90)
        return ToolImage(output.getvalue(), "image/jpeg", "Local page preview")


class Scan:
    def __init__(self, project, scratch, editor, confirm):
        self.project = project
        self.scratch = scratch
        self.editor = editor
        self.confirm = confirm
        self.pages = []
        self.stop = Event()
        self.prefs = Preferences(engine="windows-ocr" if sys.platform == "win32" else "tesseract")

    def _page(self, page):
        if not 1 <= page <= len(self.pages):
            raise ValueError("Choose a page from scan_status. Page numbers start at 1.")
        return self.pages[page - 1]

    def _new(self):
        return self.scratch / f"{uuid4().hex}.png"

    def _remaining(self):
        return MAX_SESSION - sum(p.image.stat().st_size for p in self.pages)

    def scan_status(self):
        """List working pages, OCR state and available local engines. No AI keys needed."""
        return dict(
            root=str(self.project.root),
            engines=available_engines(self.prefs),
            default_engine=self.prefs.engine,
            pages=[
                dict(
                    page=i,
                    characters=len(p.corrected),
                    edited=p.edited,
                    turns=p.turns,
                    attempted=p.attempted,
                    problem=p.problem,
                )
                for i, p in enumerate(self.pages, 1)
            ],
        )

    def scan_devices(self):
        """List available Windows flatbeds, feeders and cameras without capturing."""
        if sys.platform != "win32":
            return {"message": "Use the Windows server for hardware."}
        from quill.io.scanning.camera_devices import list_cameras

        result = {}
        for key, discover in (
            ("flatbeds", discover_flatbeds),
            ("feeders", discover_feeders),
            ("cameras", list_cameras),
        ):
            try:
                result[key] = [
                    dict(name=d[0], device=d[1], source=d[2]) if key == "flatbeds" else asdict(d)
                    for d in discover()
                ]
            except Exception as exc:
                result[key] = {"unavailable": str(exc)}
        return result

    def scan_import(
        self, paths: list[str], ocr: bool = True, engine: str = "", pages: list[int] | None = None
    ):
        """Append images, PDFs or Kurzweil 1000 documents (.kes), preserving their text.
        For one PDF, pages selects
        one-based source pages in order (e.g. [1, 2000, 4213]). Up to 500 session pages.
        Read the returned session page numbers with scan_text. The original is unchanged.
        """
        sources = [self.project.resolve(p) for p in paths]
        if not sources or not all(p.is_file() and accepted(p) for p in sources):
            raise ValueError(
                "Choose existing pictures, PDFs or Kurzweil documents inside the workspace."
            )
        start = len(self.pages)
        remaining = self._remaining()
        new = []
        with TemporaryDirectory(dir=self.scratch) as tmp:
            if pages is not None:
                if len(sources) != 1 or sources[0].suffix.lower() != ".pdf":
                    raise ValueError("Page selection requires exactly one PDF.")
                if not pages or len(pages) > MAX_PAGES - start:
                    raise ValueError(f"Choose 1 to {MAX_PAGES - start} PDF pages for this session.")
                import pypdfium2 as pdfium

                selected = Path(tmp) / "selected.pdf"
                with pdfium.PdfDocument(str(sources[0])) as original:
                    if any(type(i) is not int or not 1 <= i <= len(original) for i in pages):
                        raise ValueError(f"PDF page numbers must be between 1 and {len(original)}.")
                    with pdfium.PdfDocument.new() as subset:
                        subset.import_pages(original, [i - 1 for i in pages])
                        subset.save(str(selected))
                sources = [selected]
            for source in sources:
                for item in expand([source], Path(tmp) / uuid4().hex, self.stop.is_set):
                    if start + len(new) >= MAX_PAGES:
                        raise ValueError("Too many pages for one session.")
                    page = ScanPage(self._new())
                    page.import_evidence = import_image(item.picture, page.image, remaining)
                    remaining -= page.image.stat().st_size
                    if item.taken_from:
                        page.recognize(item.text)
                    page.notes = item.notes
                    new.append(page)
        self.pages.extend(new)
        result = self._added(start, ocr, engine)
        if pages is not None:
            if ocr:
                for row, number in zip(result, pages, strict=False):
                    row["source_page"] = number
            else:
                result["source_pages"] = pages[: len(new)]
        return result

    def _added(self, start, ocr, engine=""):
        numbers = list(range(start + 1, len(self.pages) + 1))
        if not numbers:
            raise ValueError("No pages were received.")
        if ocr:
            return self.scan_recognize(numbers, engine, False)
        return {"pages": numbers}

    def scan_capture(self, device: str, source: str, duplex: bool = False, ocr: bool = True):
        """With consent, scan a Windows flatbed or feeder from scan_devices. Load paper first."""
        start = len(self.pages)
        budget = self._remaining()
        if start >= MAX_PAGES or budget <= 0:
            raise ValueError("Document limit reached.")
        feeder = next(
            (f for f in discover_feeders() if (f.device, f.source) == (device, source)), None
        )
        flatbed = None
        if feeder is None:
            flatbed = next((d for d in discover_flatbeds() if d[1:] == (device, source)), None)
            if duplex or flatbed is None:
                raise ValueError("Choose a listed flatbed or feeder and supported sides.")
        # A scanner reads whatever paper is in it, exactly as the camera reads
        # what is in front of it, so it needs the same approval.
        name = feeder.name if feeder else flatbed[0]
        if not self.confirm(f"Scan from {name} for the connected agent?"):
            raise ValueError("Scanning declined.")
        if feeder:
            paths = []
            status = spool_feeder(
                feeder, duplex, self.scratch, MAX_PAGES - start, budget, self.stop, paths.append
            )
            self.pages.extend(ScanPage(p) for p in paths)
            if not paths:
                raise ValueError(status)
            return dict(status=status, result=self._added(start, ocr))
        done = Event()
        outcome = []

        def finished(page, issue):
            outcome.append((page, issue))
            done.set()

        handle = start_flatbed(device, source, finished)
        if not done.wait(120):
            handle.cancel()
            raise TimeoutError("Flatbed timed out.")
        page, issue = outcome[0]
        if issue or page is None:
            raise ValueError(issue or "No page received.")
        self._capture_bytes(page.to_png())
        return self._added(start, ocr)

    def _capture_bytes(self, data):
        if not data or len(data) > MAX_IMAGE or len(self.pages) >= MAX_PAGES:
            raise ValueError("Capture empty or exceeded document limits.")
        path = self._new()
        with TemporaryDirectory(dir=self.scratch) as folder:
            source = Path(folder) / "capture.png"
            source.write_bytes(data)
            import_image(source, path, self._remaining())
        self.pages.append(ScanPage(path))

    def scan_camera(self, number: int, ocr: bool = True):
        """With consent, take one picture from a listed Windows camera (1-based)."""
        from quill.io.scanning.camera_devices import list_cameras, opener_for

        cameras = list_cameras()
        if not 1 <= number <= len(cameras):
            raise ValueError("Choose a camera from scan_devices.")
        choice = cameras[number - 1]
        if not self.confirm(f"Capture a still from {choice.name} for the connected agent?"):
            raise ValueError("Camera declined.")
        camera = opener_for(choice)()
        if camera is None:
            raise ValueError("Camera unavailable.")
        try:
            self._capture_bytes(camera.still())
        finally:
            camera.close()
        return self._added(len(self.pages) - 1, ocr)

    def scan_clipboard(self):
        """With consent, recognize a picture copied to this host's clipboard."""
        from PIL import ImageGrab

        if not self.confirm("Read the current clipboard picture with local OCR?"):
            raise ValueError("Clipboard declined.")
        image = ImageGrab.grabclipboard()
        if not isinstance(image, Image.Image):
            raise ValueError("Copy a picture first. An SSH session may lack clipboard access.")
        output = BytesIO()
        image.save(output, "PNG")
        self._capture_bytes(output.getvalue())
        return self._added(len(self.pages) - 1, True)

    def scan_recognize(self, pages: list[int] | None = None, engine: str = "", force: bool = True):
        """OCR pages locally. Omit pages for all. Edited text survives. Read with scan_text."""
        chosen = pages if pages is not None else list(range(1, len(self.pages) + 1))
        prefs = replace(self.prefs, engine=engine or self.prefs.engine)
        results = []
        for i in chosen:
            p = self._page(i)
            if self.stop.is_set():
                break
            if force or not p.attempted or p.problem:
                try:
                    before = monotonic()
                    with working_image(p.working_source, p.turns) as image:
                        result = recognize(image, prefs, self.stop)
                    p.reading = ScanRecognition.from_result(
                        prefs.engine, result, elapsed_ms=int(1000 * (monotonic() - before))
                    )
                    p.recognize(result.text)
                    p.problem = ""
                except Exception as exc:
                    p.problem = str(exc) or "Recognition failed."
            results.append(
                dict(
                    page=i,
                    characters=len(p.corrected),
                    problem=p.problem,
                    preview=p.corrected[:600] if len(chosen) <= 10 else "",
                )
            )
        return results

    def scan_text(self, page: int = 1, original: bool = False, offset: int = 0, limit: int = 12000):
        """Read one page, optionally the original OCR. Continue at next_offset if present."""
        p = self._page(page)
        text = p.original if original else p.corrected
        if offset < 0 or not 1 <= limit <= 50000:
            raise ValueError("Use a nonnegative offset and a limit of 1 to 50000.")
        return dict(
            text=text[offset : offset + limit],
            problem=p.problem,
            next_offset=offset + limit if offset + limit < len(text) else None,
        )

    def scan_inspect(self, page: int):
        """Check blank, tilt, cut edges, duplicate, confidence, local summary and barcodes."""
        p = self._page(page)
        with working_image(p.working_source, p.turns) as image:
            info = look(image)
            codes = [asdict(c) for c in read_codes(image)] if not p.pair_id else []
        duplicate = False
        if page > 1:
            last = self._page(page - 1)
            with working_image(last.working_source, last.turns) as image:
                duplicate = same_sheet(info.fingerprint, look(image).fingerprint)
        return dict(
            quality=asdict(info),
            placement=info.placement_sentence(),
            codes=codes,
            duplicate_of_previous=duplicate,
            summary=asdict(summarize(p.corrected)),
            confidence=p.reading.average_confidence if p.reading else None,
            low_confidence_lines=p.reading.low_confidence_count if p.reading else None,
        )

    def scan_preview(self, page: int):
        """Return a page picture to the requesting agent for visual review or alt text."""
        p = self._page(page)
        if p.pair_id or not self.confirm("Share this page image with the connected agent?"):
            raise ValueError("Picture sharing declined or restricted.")
        with working_image(p.working_source, p.turns) as image:
            return thumbnail(image)

    def scan_compare(self, page: int, engines: list[str]):
        """Compare two or more installed OCR engines without changing the text."""
        p = self._page(page)
        with working_image(p.working_source, p.turns) as image:
            p.comparison = compare_page(
                lambda name: recognize(image, replace(self.prefs, engine=name), self.stop),
                engines,
                self.stop,
            )
        return comparison_report(p.comparison, page_number=page)

    def scan_rotate(self, page: int, direction: Literal["left", "right", "half", "undo", "reset"]):
        """Rotate the working picture. Use scan_recognize to reread it."""
        p = self._page(page)
        p.orient(direction)
        return {"quarter_turns": p.turns}

    def scan_arrange(self, order: list[int]):
        """Reorder or omit working pages by 1-based number. Source files remain intact."""
        if not order or len(set(order)) != len(order):
            raise ValueError("Choose a nonempty list of distinct page numbers.")
        self.pages = [self._page(i) for i in order]
        return len(self.pages)

    def scan_correct(self, page: int, text: str, expected: str):
        """Correct a working page if expected matches its current text. Keep original OCR."""
        p = self._page(page)
        if p.corrected != expected:
            raise ValueError("Text changed. Read scan_text again.")
        p.corrected = text
        p.edited = True
        p.selection = (0, 0)
        return len(text)

    def scan_to_editor(self, pages: list[int] | None = None):
        """Copy corrected text to the temporary Quill editor for the doc tools."""
        selected = self.pages if pages is None else [self._page(i) for i in pages]
        return self.editor.doc_new("\n\n".join(p.corrected for p in selected))

    def scan_open_session(self, path: str):
        """Load a saved .qscan session as working copies, replacing the current pages."""
        source = self.project.resolve(path)
        if source.suffix.lower() != ".qscan":
            raise ValueError("Choose a .qscan file.")
        dest = self.scratch / uuid4().hex
        dest.mkdir()
        pages, current = read_session(source, dest)
        if any(p.pair_id for p in pages):
            raise ValueError("Sensitive card sessions require the Scan app.")
        self.pages = pages
        return {"pages": len(pages), "current": current + 1}

    def scan_export(self, path: str, pages: list[int] | None = None):
        """Create a new .txt, .png (one page), .qscan, .zip or searchable .pdf (Tesseract)."""
        target = self.project.resolve(path)
        if target.exists():
            raise FileExistsError("Choose a new name.")
        chosen = self.pages if pages is None else [self._page(i) for i in pages]
        if not chosen:
            raise ValueError("Select at least one page.")
        with TemporaryDirectory(dir=target.parent) as tmp:
            out = Path(tmp) / target.name
            match target.suffix.lower():
                case ".txt":
                    write_document_text(out, tuple(p.corrected for p in chosen))
                case ".qscan":
                    write_session(out, chosen, 0)
                case ".zip":
                    export_all_pages(out, chosen)
                case ".pdf":
                    export_pdf(
                        tuple((p.working_source, p.turns) for p in chosen),
                        out,
                        replace(self.prefs, engine="tesseract"),
                        self.stop,
                    )
                case ".png" if len(chosen) == 1:
                    p = chosen[0]
                    with working_image(p.working_source, p.turns) as image:
                        out.write_bytes(image.read_bytes())
                case _:
                    raise ValueError("Choose .txt, .qscan, .zip, .pdf or a single .png.")
            publish_new_file(out, target)
        return path

    def scan_clear(self):
        """Forget all working pages. Export wanted results before clearing or disconnecting."""
        self.pages.clear()
        return "Workspace cleared."
