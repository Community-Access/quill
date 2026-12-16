"""Check the real recording dialog without opening any media or starting a service."""

from __future__ import annotations

import pytest

from tests.uia.a11y_scan import scan_window, summarize, unnamed_focusable
from tests.uia.test_dialog_accessibility import _open_dialog_via_keys

pytestmark = pytest.mark.uia


def test_recording_output_keyboard_order_escape_and_return(recording_app) -> None:
    from pywinauto.timings import wait_until

    owner = _open_dialog_via_keys(recording_app, "+{F5}", "Transcribe a Recording")
    launcher = owner.child_window(control_type="Button", title_re="Output and Sections.*")
    launcher.wait("visible enabled", timeout=5)
    owner.type_keys("%u", set_foreground=False)
    dialog = owner.child_window(title="Output and Sections", control_type="Window")
    dialog.wait("visible enabled", timeout=6)
    records = scan_window(dialog)
    assert records
    offenders = unnamed_focusable(records)
    assert not offenders, summarize(offenders)
    assert all(r.control_type for r in records if r.focusable)
    # The interval control is disabled until Every N Minutes is chosen.
    expected = [
        ("ComboBox", "Put the transcript"),
        ("ComboBox", "Output format"),
        ("ComboBox", "Sections"),
        ("CheckBox", "Show speakers"),
        ("ComboBox", "Timestamps"),
        ("Button", "OK"),
        ("Button", "Cancel"),
    ]
    for i, (role, name) in enumerate(expected):
        if i:
            dialog.type_keys("{TAB}", set_foreground=False)
        control = dialog.child_window(title_re=f"^{name}:?$", control_type=role)
        control.wait("enabled visible", timeout=5)
        wait_until(5, 0.1, control.has_keyboard_focus)
    dialog.type_keys("{ESC}", set_foreground=False)
    dialog.wait_not("visible", timeout=5)
    wait_until(5, 0.1, launcher.has_keyboard_focus)
    owner.type_keys("{ESC}", set_foreground=False)
    owner.wait_not("visible", timeout=5)
    wait_until(
        5, 0.1, lambda: any(c.has_keyboard_focus() for c in recording_app.main_window.descendants())
    )
