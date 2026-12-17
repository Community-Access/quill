"""Reach Cloud Setup by keyboard without saving or testing a provider key."""

from __future__ import annotations

import pytest

from tests.uia.a11y_scan import scan_window, summarize, unnamed_focusable
from tests.uia.test_dialog_accessibility import _open_dialog_via_keys

pytestmark = pytest.mark.uia


def test_recording_setup_tab_order_azure_location_and_return(recording_app) -> None:
    from pywinauto.timings import wait_until

    owner = _open_dialog_via_keys(recording_app, "+{F5}", "Transcribe a Recording")
    owner.type_keys("%v", set_foreground=False)
    setup = owner.child_window(title="Set Up Cloud Transcription", control_type="Window")
    setup.wait("visible enabled", timeout=6)
    service = setup.child_window(title_re="^Service:?$", control_type="ComboBox")
    service.wait("visible enabled", timeout=5)
    wait_until(5, 0.1, service.has_keyboard_focus)
    # The temporary key store is empty. Remove stays disabled. Only Azure
    # offers a region. Do not type into Key or activate any account action.
    region = setup.child_window(title_re="^Region or endpoint:?$", control_type="Edit")
    assert not region.exists(timeout=0.2) or not region.is_visible()
    setup.type_keys("{END}", set_foreground=False)
    region.wait("visible enabled", timeout=5)
    records = scan_window(setup)
    assert records
    offenders = unnamed_focusable(records)
    assert not offenders, summarize(offenders)
    assert all(row.control_type for row in records if row.focusable)
    remove = setup.child_window(title="Remove", control_type="Button")
    remove.wait("visible", timeout=5)
    assert not remove.is_enabled()
    for role, name in [
        ("Edit", "About this service"),
        ("Edit", "Privacy"),
        ("Edit", "Key"),
        ("Button", "Paste Key"),
        ("Edit", "Region or endpoint"),
        ("Button", "Get a Key.*"),
        ("Button", "Test"),
        ("Button", "Save"),
        ("Button", "Close"),
    ]:
        setup.type_keys("{TAB}", set_foreground=False)
        # Close is a direct child of this dialog. The title bar also has a
        # Close button, which must never satisfy the in-dialog Tab check.
        scope = {"depth": 1} if name == "Close" else {}
        control = setup.child_window(title_re=f"^{name}:?$", control_type=role, **scope)
        control.wait("visible enabled", timeout=5)
        wait_until(5, 0.1, control.has_keyboard_focus)

    setup.type_keys("{ESC}", set_foreground=False)
    setup.wait_not("visible", timeout=5)
    picker = owner.child_window(title_re="^Speech model:?$", control_type="ComboBox")
    wait_until(5, 0.1, picker.has_keyboard_focus)
    owner.type_keys("{ESC}", set_foreground=False)
    owner.wait_not("visible", timeout=5)
    wait_until(
        5, 0.1, lambda: any(c.has_keyboard_focus() for c in recording_app.main_window.descendants())
    )
