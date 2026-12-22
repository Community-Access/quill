"""Read a previous download in Activity with a clean profile and no network."""

from __future__ import annotations

import pytest

from quill.core.work_progress import FAILED, KIND_MODEL_DOWNLOAD
from quill.core.work_progress_store import WorkStore
from tests.uia.a11y_scan import scan_window, summarize, unnamed_focusable
from tests.uia.test_dialog_accessibility import _open_dialog_via_keys

pytestmark = pytest.mark.uia


def test_saved_download_keyboard_round_trip(quill_app) -> None:
    from pywinauto.timings import wait_until

    record = WorkStore(quill_app.data_dir).begin(KIND_MODEL_DOWNLOAD, "Example model")
    record.finish(FAILED, failure="Synthetic test error")
    dialog = _open_dialog_via_keys(quill_app, "+{F9}", "Activity")
    controls = scan_window(dialog)
    assert controls
    offenders = unnamed_focusable(controls)
    assert not offenders, summarize(offenders)
    # Named by its label, colon included; SetName is inert on Windows.
    results = dialog.child_window(title_re="^What happened:?$", control_type="List")
    results.wait("visible enabled", timeout=5)
    item = results.child_window(title_re=".*Example model.*", control_type="ListItem")
    item.wait("visible", timeout=5)
    wait_until(5, 0.1, lambda: item.is_selected())
    wait_until(5, 0.1, lambda: item.has_keyboard_focus() or results.has_keyboard_focus())
    dialog.type_keys("{ESC}", set_foreground=False)
    dialog.wait_not("visible", timeout=5)
    main = quill_app.main_window
    wait_until(5, 0.1, lambda: any(c.has_keyboard_focus() for c in main.descendants()))
