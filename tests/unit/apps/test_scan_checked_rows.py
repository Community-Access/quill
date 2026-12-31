"""The selection contract is independent of the native runtime and screen reader."""

import pytest

from quill.apps.scan_checked_rows import picked_indices, unchanged_snapshot


def test_noncontiguous_selection_keeps_document_order():
    assert picked_indices([5, 0, 2, 2], 6) == (0, 2, 5)
    assert picked_indices([], 0) == ()


@pytest.mark.parametrize("bad", [(-1,), (3,), (True,), ("1",)])
def test_stale_indices_fail_closed(bad):
    with pytest.raises(ValueError, match="Select the items again"):
        picked_indices(bad, 3)


def test_reordered_or_replaced_pages_invalidates_snapshot():
    one, two = object(), object()
    assert unchanged_snapshot((one, two), [one, two])
    assert not unchanged_snapshot((one, two), [two, one])
    assert not unchanged_snapshot((one,), [two])
    assert not unchanged_snapshot((one,), [one, two])


def test_platform_guard_has_safe_fallback(monkeypatch):
    from quill.apps import scan_checked_rows as checked

    monkeypatch.setattr(checked.sys, "platform", "darwin")
    assert not checked.native_checks_available()
    monkeypatch.setattr(checked.sys, "platform", "win32")
    monkeypatch.setattr(checked.wx, "VERSION", (4, 3, 2))
    assert not checked.native_checks_available()


def test_native_page_dialog_checks_and_summary(request):
    from quill.apps import scan_checked_rows as checked

    if not checked.native_checks_available():
        pytest.skip("Windows wxPython 4.4 native report list required")
    request.getfixturevalue("wx_session_app")
    with checked.CheckedPagesDialog(
        None,
        "Read selected pages",
        "Select pages",
        ["One", "Two", "Three"],
        (0, 2),
    ) as dialog:
        assert dialog.rows.GetCheckedItems() == (0, 2)
        assert dialog.rows.GetName() == "Pages"
        assert "2 of 3 checked" in dialog.summary.GetValue()
        assert "Two" not in dialog.summary.GetValue()
        # A selected/highlighted row is not a checked row and cannot become
        # an export/OCR target merely because it has keyboard focus.
        dialog.rows.Focus(1)
        dialog.rows.Select(1)
        assert dialog.rows.GetFirstSelected() == 1
        assert not dialog.rows.IsItemChecked(1)
        assert dialog.GetSelections() == (0, 2)
        assert "Two" not in dialog.summary.GetValue()
        # Dispatch the checked/unchecked native events and verify the review follows
        # the actual native check state rather than the focused row.
        wx = checked.wx
        for checked_state, binder, expected in (
            (True, wx.EVT_LIST_ITEM_CHECKED, (0, 1, 2)),
            (False, wx.EVT_LIST_ITEM_UNCHECKED, (0, 2)),
        ):
            dialog.rows.CheckItem(1, checked_state)
            event = wx.ListEvent(binder.typeId, dialog.rows.GetId())
            event.SetIndex(1)
            dialog.rows.GetEventHandler().ProcessEvent(event)
            assert dialog.GetSelections() == expected
            assert ("Two" in dialog.summary.GetValue()) == checked_state
        for index, expected in ((0, (0, 1, 2)), (1, ()), (2, (0, 1, 2))):
            button = dialog.bulk[index]
            wx = checked.wx
            event = wx.CommandEvent(wx.EVT_BUTTON.typeId, button.GetId())
            button.GetEventHandler().ProcessEvent(event)
            assert dialog.rows.GetCheckedItems() == expected
        assert dialog.summary.GetName() == "Checked items summary"
        assert dialog.rows.GetHelpText() and dialog.summary.GetHelpText()


def test_image_export_noncontiguous_pages_preserves_original_order(monkeypatch, tmp_path):
    from concurrent.futures import Future

    from quill.apps import scan_text_export as export

    class Choice:
        def __init__(self, *_a, **_kw):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_a):
            pass

        def GetSelection(self):
            return 0

        def GetPath(self):
            return str(tmp_path)

    class Window(export.DocumentTextExport):
        busy = False

        def __init__(self):
            self.pages = [object() for _ in range(5)]
            self.messages = []

        def say(self, message):
            self.messages.append(message)

        finish = say

        def worker(self, task, done):
            result = Future()
            result.set_result(task())
            done(result)

    window = Window()
    saved = []
    monkeypatch.setattr(export, "select_pages", lambda *_a, **_kw: (1, 4))
    monkeypatch.setattr(export.wx, "SingleChoiceDialog", Choice)
    monkeypatch.setattr(export.wx, "DirDialog", Choice)
    monkeypatch.setattr(export, "show_modal_dialog", lambda *_a: export.wx.ID_OK)

    def write(path, chosen, **settings):
        saved.extend(chosen)
        assert path == tmp_path
        assert settings == {"kind": "png", "original": False}
        return ["image1.png", "image2.png"]

    monkeypatch.setattr(export, "export_page_images", write)
    window.export_page_images()
    assert saved == [window.pages[1], window.pages[4]]
    assert window.messages[-1].startswith("Saved 2 page images")
