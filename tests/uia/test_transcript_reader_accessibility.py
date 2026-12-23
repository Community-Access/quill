"""Read a synthetic transcript entirely by keyboard in the packaged editor."""

from __future__ import annotations

import pytest

from tests.uia.a11y_scan import scan_window, summarize, unnamed_focusable, wait_focus
from tests.uia.test_dialog_accessibility import _open_dialog_via_keys

pytestmark = pytest.mark.uia


def test_local_transcript_reader_keyboard_and_return(recording_app, tmp_path):
    _reader_keys(recording_app, tmp_path, "%thie")


def test_lite_local_transcript_reader_keyboard_and_return(lite_recording_app, tmp_path):
    _reader_keys(lite_recording_app, tmp_path, "%tde")


def _reader_keys(app, tmp_path, keys):
    from pywinauto.timings import wait_until

    path = tmp_path / "ReaderExample.vtt"
    path.write_text(
        "WEBVTT\n\n00:00.000 --> 00:03.000\n<v Ada>Welcome.</v>\n\n"
        "00:04.000 --> 00:08.000\n<v Ben>Good day.</v>\n",
        encoding="utf-8",
    )
    main = app.main_window
    picker = _open_dialog_via_keys(app, keys, "Read Transcript")
    filename = picker.child_window(control_type="Edit", auto_id="1148")
    filename.wait("visible enabled", timeout=5)
    filename.set_edit_text(str(path))
    filename.type_keys("{ENTER}", set_foreground=False)
    reader = main.child_window(control_type="Window", title_re="Transcript: ReaderExample.*")
    reader.wait("visible enabled", timeout=8)
    records = scan_window(reader)
    assert records
    offenders = unnamed_focusable(records)
    assert not offenders, summarize(offenders)
    assert all(r.control_type for r in records if r.focusable)

    def focus():
        return next(
            (c.element_info.name for c in reader.descendants() if c.has_keyboard_focus()), ""
        )

    wait_until(5, 0.1, lambda: focus().startswith("Transcript"))
    # Escape first clears the filter, then closes. No external player or audio needed.
    # Reader shortcuts use key codes in EVT_CHAR_HOOK. A Unicode text
    # packet leaves the filter off, so Escape would close the whole window.
    reader.type_keys("sf{ESC}", set_foreground=False, vk_packet=False)
    assert reader.is_visible()
    wait_until(5, 0.1, lambda: focus().startswith("Transcript"))
    # The first Escape only leaves Key Describer. A cancelled rename
    # should likewise return to the source line, without an edit file.
    reader.type_keys("ds{ESC}", set_foreground=False, vk_packet=False)
    assert reader.is_visible()
    wait_until(5, 0.1, lambda: focus().startswith("Transcript"))
    reader.type_keys("{F2}", set_foreground=False)
    rename = reader.child_window(title="Rename Speaker", control_type="Window")
    rename.wait("enabled visible", timeout=5)
    rename.type_keys("{ESC}", set_foreground=False)
    rename.wait_not("visible", timeout=5)
    wait_until(5, 0.1, lambda: focus().startswith("Transcript"))
    assert not path.with_suffix(".vtt.quill-transcript.json").exists()
    for label in (
        "Navigate",
        "Find",
        "Copy",
        # The button's visible label. Its SetName ("List every web address in
        # this transcript") reaches VoiceOver only; wxMSW never reads it.
        "Links",
        "Save As",
        "Open in QUILL",
        "Close",
    ):
        reader.type_keys("{TAB}", set_foreground=False)
        wait_focus(lambda prefix=label: focus().startswith(prefix), label, timeout=4)
    reader.type_keys("{ESC}", set_foreground=False)
    reader.wait_not("visible", timeout=5)
    wait_until(5, 0.1, lambda: any(c.has_keyboard_focus() for c in main.descendants()))
