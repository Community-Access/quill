"""Inspect Shift+F5 and move the keyboard without initiating any download."""

from __future__ import annotations

import pytest

from tests.uia.a11y_scan import scan_window, summarize, unnamed_focusable, wait_focus
from tests.uia.test_dialog_accessibility import _open_dialog_via_keys

pytestmark = pytest.mark.uia


def test_find_speakers_is_named_unchecked_and_followed_by_a_disabled_count(recording_app) -> None:
    from pywinauto.timings import wait_until

    dialog = _open_dialog_via_keys(recording_app, "+{F5}", "Transcribe a Recording")
    box = dialog.child_window(control_type="CheckBox", title="Find speakers")
    box.wait("visible enabled", timeout=5)
    assert box.get_toggle_state() == 0
    # UIA names a native combo box from the label before it, colon included:
    # wx's SetName is inert on Windows (quill/ui/accessible_names.py).
    count = dialog.child_window(control_type="ComboBox", title_re="^How many speakers:?$")
    count.wait("visible", timeout=5)
    assert not count.is_enabled()
    records = scan_window(dialog)
    assert records
    offenders = unnamed_focusable(records)
    assert not offenders, summarize(offenders)
    # Alt+F would toggle and could offer a download. Tab to it instead.
    for _ in range(30):
        if box.has_keyboard_focus():
            break
        dialog.type_keys("{TAB}", set_foreground=False)
    wait_focus(box.has_keyboard_focus, "Find speakers", timeout=2)
    dialog.type_keys("{ESC}", set_foreground=False)
    dialog.wait_not("visible", timeout=5)
    main = recording_app.main_window
    wait_until(5, 0.1, lambda: any(c.has_keyboard_focus() for c in main.descendants()))
