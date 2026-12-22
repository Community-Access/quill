"""Spool PageScan's ordered page events off its callback thread."""

from collections.abc import Callable
from dataclasses import dataclass
from importlib import import_module
from pathlib import Path
from queue import Empty, Full, Queue
from threading import Event
from uuid import uuid4

from quill.core.atomic_io import atomic_output
from quill.io.scanning import CapturedPage, ScanEvent
from quill.io.scanning.acquisition import COLOR, DPI
from quill.io.scanning.session import MAX_IMAGE


@dataclass(frozen=True)
class Feeder:
    name: str
    device: str
    source: str
    duplex: bool


def discover_feeders() -> list[Feeder]:
    return [
        Feeder(d.name, d.id, s.id, bool(s.duplex))
        for d in import_module("pagescan").list_scanners()
        for s in d.sources
        if s.kind == "feeder" and s.id and s.id.lower() not in ("auto", "flatbed")
    ]


def spool_feeder(
    feeder: Feeder,
    duplex: bool,
    folder: Path,
    slots: int,
    budget: int,
    stop: Event,
    saved: Callable[[Path], None],
    *,
    dpi: int = DPI,
    color: str = COLOR,
    timeout: float = 90.0,
) -> str:
    if feeder not in discover_feeders() or (duplex and not feeder.duplex):
        return "Selected feeder or side setting unavailable. Refresh and choose again."
    if slots <= 0 or budget <= 0 or stop.is_set():
        return "Feeder did not start. Check document limits or cancellation."
    pages: Queue[CapturedPage] = Queue(maxsize=2)
    ended = Event()
    error = ""
    accepted = 0
    terminal_count = None

    def event(e: ScanEvent) -> None:
        nonlocal accepted, error, terminal_count
        if ended.is_set():
            return
        if e.kind == "done":
            terminal_count = e.number
            if e.error and not error:
                code = e.error.code
                error = {
                    "feeder_jam": "Paper jam. Clear the feeder.",
                    "feeder_empty": "Feeder empty. Load the remaining sheets.",
                    "cancelled": "Acquisition cancelled.",
                }.get(code, str(e.error))
            ended.set()
        elif e.kind == "page" and not error:
            if e.number != accepted + 1 or e.page is None:
                error = "Unexpected page sequence."
            elif not 0 < e.page.width * e.page.height <= 40_000_000 or accepted >= slots:
                error = "Page or document limit reached."
            else:
                try:
                    pages.put_nowait(e.page)
                    accepted += 1
                except Full:
                    error = "Storage could not keep up. Check the last retained page."
            if error:
                e.scan.cancel()

    handle = import_module("pagescan").start_scan(
        feeder.device,
        event,
        source=feeder.source,
        duplex=duplex,
        dpi=dpi,
        color=color,
        timeout=timeout,
    )
    cancelled = False
    count = 0
    disk_error = ""
    while not ended.is_set() or not pages.empty():
        if stop.is_set() and not cancelled:
            handle.cancel()
            cancelled = True
        try:
            page = pages.get(timeout=0.1)
        except Empty:
            continue
        if disk_error:
            continue
        try:
            data = page.to_png()
            if not 0 < len(data) <= min(MAX_IMAGE, budget):
                raise ValueError("Encoded page exceeds available document budget.")
            path = folder / f"feeder-{uuid4().hex}.png"
            with atomic_output(path, require_nonempty=True) as temp:
                temp.write_bytes(data)
            budget -= len(data)
            count += 1
            saved(path)
        except (OSError, ValueError, RuntimeError) as exc:
            disk_error = f"Could not store the next page: {exc}"
            handle.cancel()
    reason = disk_error or error
    if not reason and terminal_count != count:
        reason = "Driver page count differed from the retained count."
    return f"{count} feeder pages retained in delivery order. " + (
        reason or "Acquisition complete."
    )
