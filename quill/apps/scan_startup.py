"""Optional Scan services start after the first window or tray is ready.

The constructor binds controls and takes ownership of its recovery checkpoint:
that is required before any page can be acquired. Device discovery, the
durable recognition queue and watching folders are independent services.
None may start after a close, and failure of one must not prevent the others.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from quill.io.scanning import scan_paths
from quill.ui.startup_launch import defer_product_startup_tasks

_log = logging.getLogger(__name__)


def defer_scan_startup(host: Any, wx_module: Any) -> None:
    """Queue each service once for the next GUI event turn."""
    if host.closed or getattr(host, "_scan_startup_queued", False):
        return
    host._scan_startup_queued = True

    def while_open(action: Callable[[], object]) -> Callable[[], None]:
        def run() -> None:
            if not host.closed:
                action()

        return run

    def start_watch() -> None:
        host.initialize_scan_watch(
            scan_paths.recovery_root().parent / "watch",
            delivery_callback=host.deliver_watch_item,
        )

    def failed(label: str) -> None:
        _log.exception("Scan startup service failed: %s", label)
        if not host.closed:
            host.say(f"Could not start {label.removeprefix('quillscan: ')}. See the Scan log.")

    defer_product_startup_tasks(
        "quillscan",
        wx_module,
        (
            ("background recognition queue", while_open(host.start_background_queue)),
            ("scanner discovery", while_open(host.refresh)),
            ("watch folders", while_open(start_watch)),
        ),
        on_failure=failed,
    )
