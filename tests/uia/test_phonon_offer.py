"""Native keyboard check for an installed engine on a clean Windows profile.

This test never confirms a download, plays audio or reads any speech trace.
"""

from __future__ import annotations

import pytest

from tests.uia.a11y_scan import scan_window, summarize, unnamed_focusable

pytestmark = pytest.mark.uia


def test_phonon_pack_can_be_declined_by_keyboard(recording_app) -> None:
    """Enter from Voices, then Escape. Never press Enter on the confirmation."""
    from pywinauto import Desktop
    from pywinauto.timings import wait_until

    # Pin each owned dialog by its native handle. UIA can expose a Win32
    # modal as a child of its disabled owner rather than a desktop child.
    process = recording_app.process.pid
    native = Desktop(backend="win32")
    main = native.window(process=process, title_re=".*QUILL for All.*")
    editor = Desktop(backend="uia").window(handle=main.handle)
    main.menu_select("Tools->Speech->Speech and Dictation...")
    hub = native.window(process=process, title="Speech Settings")
    hub.wait("visible enabled", timeout=15)
    dialog = Desktop(backend="uia").window(handle=hub.handle)
    radio = dialog.child_window(title_re="Phonon .*", control_type="RadioButton")
    radio.wait("exists visible enabled", timeout=8)
    radio.select()
    voices = dialog.child_window(title_re="^Voices\\b.*", control_type="List", visible_only=True)
    voices.wait("exists visible", timeout=5)
    rows = voices.descendants(control_type="ListItem")
    assert rows
    label = rows[0].element_info.name
    if "not downloaded" not in label:
        dialog.type_keys("{ESC}")
        pytest.skip("Requires a profile without bundled or downloaded voices on an AVX2 CPU")
    assert "75 MB" in label
    voices.set_focus()
    wait_until(5, 0.1, lambda: voices.has_keyboard_focus() or rows[0].has_keyboard_focus())
    voices.type_keys("{ENTER}", set_foreground=False)
    prompt = native.window(process=process, title="Download Phonon English")
    prompt.wait("visible enabled", timeout=10)
    offer = Desktop(backend="uia").window(handle=prompt.handle)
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
        offer.type_keys("{ESC}", set_foreground=False)
    prompt.wait_not("exists", timeout=5)
    wait_until(5, 0.1, lambda: any(c.has_keyboard_focus() for c in editor.descendants()))
