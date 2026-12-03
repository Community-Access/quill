"""Single flatbed acquisition using the optional PageScan 0.1.0 GUI API."""

from collections.abc import Callable
from importlib import import_module
from typing import Any


def discover_flatbeds() -> list[tuple[str, str, str]]:
    """Return friendly names and explicit source IDs. Run on a worker."""
    backend = import_module("pagescan")
    return [
        (device.name, device.id, source.id)
        for device in backend.list_scanners()
        for source in device.sources
        if source.kind == "flatbed"
    ]


def start_flatbed(
    device_id: str,
    source_id: str,
    finished: Callable[[Any | None, str], None],
) -> Any:
    """Deliver one terminal callback with the retained page and safe status.

    PageScan serializes events. Keep just one decoded page until done; the
    caller must schedule encoding and recognition outside the event callback.
    """
    backend = import_module("pagescan")
    page = None
    issue = ""
    done = False

    def on_event(event: Any) -> None:
        nonlocal page, issue, done
        if done:
            return
        if event.kind == "page":
            if page is not None or event.number != 1:
                issue = "Unexpected additional page. Check the selected source."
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
                }.get(event.error.code, "Scanner error. Check the connection and refresh scanners.")
            if not issue and (page is None or event.number != 1):
                issue = "Incomplete acquisition. Check the scanner."
            finished(page, issue)

    return backend.start_scan(device_id, on_event, source=source_id, dpi=300, color="gray")
