"""Single flatbed acquisition using the optional PageScan 0.1.1 GUI API."""

from collections.abc import Callable
from importlib import import_module
from typing import Protocol, cast

from quill.io.scanning.acquisition import COLOR, DPI

Flatbed = tuple[str, str, str]


class CapturedPage(Protocol):
    @property
    def width(self) -> int: ...
    @property
    def height(self) -> int: ...
    def to_png(self) -> bytes: ...


class ScanHandle(Protocol):
    def cancel(self) -> None: ...


class ScanError(Protocol):
    code: str


class ScanEvent(Protocol):
    kind: str
    number: int | None
    error: ScanError | None
    page: CapturedPage | None
    scan: ScanHandle


def discover_flatbeds() -> list[Flatbed]:
    """Return friendly names and explicit source IDs. Run on a worker."""
    from quill.io.scanning.wia_recovery import FLATBED_SOURCE, reconcile, wia_scanners

    backend = import_module("pagescan")
    devices = list(backend.list_scanners())
    # PageScan can hide a USB scanner as a network scanner's twin (#4423): ask
    # Windows which scanners exist, restore any hidden one, drop the real twin.
    drop, restore = reconcile([(device.id, device.name) for device in devices], wia_scanners())
    rows = [
        (device.name, device.id, source.id)
        for device in devices
        if device.id.casefold() not in drop
        for source in device.sources
        if source.kind == "flatbed"
    ]
    return rows + [(name, device_id, FLATBED_SOURCE) for device_id, name in restore]


def start_flatbed(
    device_id: str,
    source_id: str,
    finished: Callable[[CapturedPage | None, str], None],
    *,
    dpi: int = DPI,
    color: str = COLOR,
    timeout: float = 90.0,
) -> ScanHandle:
    """Deliver one terminal callback with the retained page and safe status.

    PageScan serializes events. Keep just one decoded page until done; the
    caller must schedule encoding and recognition outside the event callback.
    """
    from quill.io.scanning import twain

    if twain.is_twain(device_id, source_id):
        if dpi != DPI or color != COLOR:
            raise ValueError("The selected TWAIN source currently supports 300 DPI grayscale.")
        return twain.Acquisition(device_id, finished)
    backend = import_module("pagescan")
    page: CapturedPage | None = None
    issue = ""
    done = False

    def on_event(event: ScanEvent) -> None:
        nonlocal page, issue, done
        if done:
            return
        if event.kind == "page":
            if page is not None or event.number != 1:
                issue = "Unexpected additional page. Check the selected source."
            elif event.page is None:
                issue = "Missing page image. Check the scanner."
            elif not (0 < event.page.width * event.page.height <= 40_000_000):
                issue = "Page exceeds the flatbed image size limit."
            else:
                page = event.page
            if issue:
                event.scan.cancel()
        elif event.kind == "done":
            done = True
            if event.error and not issue:
                issue = {
                    "cancelled": "Scanning stopped.",
                    "feeder_jam": "Paper jam. Check the scanner.",
                    "feeder_empty": "Feeder empty. Check the scanner source.",
                    # PageScan 0.1.1: off, asleep, unplugged, or back under a new ID.
                    "not_found": "Scanner not found. Turn it on, then refresh scanners.",
                }.get(event.error.code, "Scanner error. Check the connection and refresh scanners.")
            if not issue and (page is None or event.number != 1):
                issue = "Incomplete acquisition. Check the scanner."
            finished(page, issue)

    return cast(
        ScanHandle,
        backend.start_scan(
            device_id,
            on_event,
            **{
                "source": source_id,
                "dpi": dpi,
                "color": color,
                **({"timeout": timeout} if timeout != 90.0 else {}),
            },
        ),
    )
