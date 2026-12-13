"""Dispatch late Station Browser replies only to the view that requested them."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.radio.models import RadioStation
from quill.ui.surface_lifetime import window_is_going


def _alive(host: Any) -> bool:
    if getattr(host, "_browser_closed", False):
        return False
    for field in ("_win", "_surface"):
        window = getattr(host, field, None)
        if window is not None and window_is_going(window):
            return False
    return True


def begin_browse(host: Any) -> int:
    """New category, tree or genre refresh. Sibling folders share one tree generation."""
    cancel_scan(host)
    host._browse_request = getattr(host, "_browse_request", 0) + 1
    return int(host._browse_request)


def post_browse(host: Any, request: int, apply: Callable, *args: Any) -> None:
    """SurfaceTasks has checked the first dispatch. Check again inside wx.CallAfter."""

    def deliver() -> None:
        if request == getattr(host, "_browse_request", 0) and _alive(host):
            apply(*args)

    host._wx.CallAfter(deliver)


def begin_search(host: Any) -> int:
    """Website URLs and ordinary queries compete for the same results list."""
    host._scan_request = None
    host._search_request = getattr(host, "_search_request", 0) + 1
    return int(host._search_request)


def cancel_scan(host: Any) -> None:
    if getattr(host, "_scan_request", None) is not None:
        begin_search(host)
        host._search_btn.Enable(True)
        host._status.SetLabel("")


def scan_website(host: Any, url: str) -> None:
    """Scan *url* for streams and show them as ``source="Website"`` results,
    folding the website finder into the one search box."""
    request = begin_search(host)
    host._scan_request = request
    host._status.SetLabel(f"Scanning {url} for streams...")
    host._search_btn.Enable(False)
    host._more_btn.Enable(False)

    def _do_scan(**_kwargs: Any) -> list[RadioStation]:
        from quill.core.radio import link_finder

        try:
            result = link_finder.scan_page_for_streams(
                url, safe_mode=host._safe_mode, check_live=True
            )
        except link_finder.LinkFinderError:
            return []
        return [
            RadioStation(
                name=candidate.stream_name
                or candidate.label
                or candidate.reason
                or "Website stream",
                stream_url=candidate.url,
                homepage=url,
                source="Website",
            )
            for candidate in result.candidates
        ]

    def deliver(stations: list[RadioStation], error: BaseException | None) -> None:
        if request != host._search_request or not _alive(host):
            return
        host._scan_request = None
        if error is None:
            host._search_query, host._search_tag, host._search_country = url, "", ""
            host._search_offset = 0
        host._on_website_scan_done(stations, error)

    host._task_manager.submit(
        "radio-website-scan",
        _do_scan,
        on_success=lambda _op, stations: host._wx.CallAfter(deliver, stations, None),
        on_failure=lambda _op, exc: host._wx.CallAfter(deliver, [], exc),
    )
