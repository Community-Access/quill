"""Native keyboard check for an installed engine on a clean Windows profile.

This test never confirms a download, plays audio or reads any speech trace.
"""

from __future__ import annotations

import pytest

from tests.uia.a11y_scan import scan_window, summarize, unnamed_focusable
from tests.uia.test_dialog_accessibility import _open_dialog_via_keys

pytestmark = pytest.mark.uia


def test_phonon_pack_can_be_declined_by_keyboard(quill_app) -> None:
    """Enter from Voices, then Escape. Never press Enter on the confirmation."""
    from pywinauto import Desktop
    from pywinauto.timings import wait_until

    dialog = _open_dialog_via_keys(quill_app, "%ths", "Speech Settings")
    radio = dialog.child_window(title_re="Phonon .*", control_type="RadioButton")
    radio.wait("exists visible enabled", timeout=8)
    radio.select()
    voices = dialog.child_window(title="Voices", control_type="List")
    voices.wait("exists visible", timeout=5)
    rows = voices.descendants(control_type="ListItem")
    assert rows
    label = rows[0].element_info.name
    if "not downloaded" not in label:
        dialog.type_keys("{ESC}")
        pytest.skip("Requires a profile without bundled or downloaded voices on an AVX2 CPU")
    assert "75 MB" in label
    voices.set_focus()
    voices.type_keys("{ENTER}")
    offer = Desktop(backend="uia").window(
        process=quill_app.process.pid, title="Download Phonon English", control_type="Window"
    )
    offer.wait("visible enabled", timeout=10)
    try:
        records = scan_window(offer)
        assert records
        unnamed = unnamed_focusable(records)
        assert not unnamed, summarize(unnamed)
        text = " ".join(c.window_text() for c in offer.descendants(control_type="Text"))
        for word in ("75 MB", "Apache 2.0", "huggingface.co", "37 English"):
            assert word in text
        assert offer.child_window(title="No", control_type="Button").has_keyboard_focus()
    finally:
        offer.type_keys("{ESC}")
    offer.wait_not("visible", timeout=5)
    wait_until(
        5, 0.1, lambda: any(c.has_keyboard_focus() for c in quill_app.main_window.descendants())
    )
