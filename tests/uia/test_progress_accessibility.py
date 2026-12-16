"""Drive Progress from the editor on a clean UIA profile. No speech trace required."""

from __future__ import annotations

import pytest

from tests.uia.a11y_scan import scan_window, summarize, unnamed_focusable

pytestmark = pytest.mark.uia


def test_progress_keyboard_round_trip(quill_app) -> None:
    from pywinauto import Desktop
    from pywinauto.timings import wait_until

    main = quill_app.main_window
    main.set_focus()
    main.type_keys("^+{PGUP}")
    window = Desktop(backend="uia").window(
        process=quill_app.process.pid,
        title_re="Progress - .*",
        control_type="Window",
    )
    window.wait("visible enabled ready", timeout=10)
    records = scan_window(window)
    assert records
    offenders = unnamed_focusable(records)
    assert not offenders, summarize(offenders)
    assert all(record.control_type for record in records if record.focusable)

    def focused(parent) -> str:
        for control in parent.descendants():
            if control.has_keyboard_focus():
                return control.element_info.name
        return ""

    # An empty queue has only one placeholder. Native list controls may put
    # UIA focus on the item or on the list itself.
    wait_until(5, 0.1, lambda: focused(window) in {"Jobs", "Nothing is running in the background."})
    for label in ("Details", "Minimize to Status Bar", "Settings", "Show this window", "Close"):
        window.type_keys("{TAB}", set_foreground=False)
        wait_until(4, 0.1, lambda prefix=label: focused(window).startswith(prefix))
    window.type_keys("{ESC}", set_foreground=False)
    window.wait_not("visible", timeout=5)
    wait_until(5, 0.1, lambda: any(c.has_keyboard_focus() for c in main.descendants()))
