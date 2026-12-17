from types import SimpleNamespace
from unittest.mock import Mock

from quill.apps import scan_context
from quill.apps.scan_context import ScanContext, unique_access_keys


def test_popup_rows_never_advertise_one_access_key_twice():
    labels = unique_access_keys([
        "Quick &scan and read\tF5",
        "Save scan &session...",
        "&Undo",
        "Plain row",
    ])
    assert labels == ["Quick &scan and read\tF5", "Save scan session...", "&Undo", "Plain row"]


def _context(control, selected=None):
    frame = SimpleNamespace(
        scanners=object(),
        page_list=object(),
        editor=object(),
        devices=[],
        current=None,
        commands={},
    )
    frame.scanners = SimpleNamespace(GetSelection=lambda: -1)
    context = ScanContext.__new__(ScanContext)
    context.frame = frame
    control.GetPopupMenuSelectionFromUser = Mock(return_value=selected)
    control.SetFocus = Mock()
    return context


def test_dismissed_menu_returns_focus_to_the_control_it_opened_from(wx_session_app, monkeypatch):
    import wx

    control = SimpleNamespace()
    context = _context(control, selected=wx.ID_NONE)
    monkeypatch.setattr(scan_context.wx.Window, "FindFocus", staticmethod(lambda: None))
    context.popup(control, wx.DefaultPosition)
    control.GetPopupMenuSelectionFromUser.assert_called_once()
    control.SetFocus.assert_called_once_with()


def test_dismissed_menu_leaves_focus_alone_when_it_never_moved(wx_session_app, monkeypatch):
    import wx

    control = SimpleNamespace()
    context = _context(control, selected=wx.ID_NONE)
    monkeypatch.setattr(scan_context.wx.Window, "FindFocus", staticmethod(lambda: control))
    context.popup(control, wx.DefaultPosition)
    control.SetFocus.assert_not_called()


def _page_context(monkeypatch, *, ready, engine="windows", current=True, busy=False):
    monkeypatch.setattr(scan_context, "available_engines", lambda prefs: ready)
    frame = SimpleNamespace(
        ocr=SimpleNamespace(engine=engine),
        current=object() if current else None,
        busy=busy,
        commands={},
        read=[],
    )
    frame.recognize_page = lambda record, retry=False, model=None: frame.read.append((
        record,
        retry,
        model,
    ))
    context = ScanContext.__new__(ScanContext)
    context.frame = frame
    return context


def test_read_again_with_lists_only_ready_models_and_marks_the_one_in_use(monkeypatch):
    from quill.io.scanning.models import TESSERACT_ID, WINDOWS_ID

    context = _page_context(monkeypatch, ready=(WINDOWS_ID, TESSERACT_ID), engine=WINDOWS_ID)
    label, enabled, models = context.read_with_row()
    assert label == "Read this page again &with" and enabled
    names = [name for name, _run in models]
    assert len(names) == 2 and names[0].endswith(", in use")
    assert "Tesseract" in names[1] and "in use" not in names[1]


def test_choosing_a_model_reads_this_page_once_with_it(monkeypatch):
    from quill.io.scanning.models import TESSERACT_ID, WINDOWS_ID

    context = _page_context(monkeypatch, ready=(WINDOWS_ID, TESSERACT_ID))
    _label, _enabled, models = context.read_with_row()
    models[1][1]()
    assert context.frame.read == [(context.frame.current, True, TESSERACT_ID)]
    assert context.frame.ocr.engine == "windows"  # the chosen model for every page is unchanged


def test_read_again_with_is_off_without_a_page_or_while_busy(monkeypatch):
    from quill.io.scanning.models import WINDOWS_ID

    assert not _page_context(monkeypatch, ready=(WINDOWS_ID,), current=False).read_with_row()[1]
    busy = _page_context(monkeypatch, ready=(WINDOWS_ID,), busy=True)
    assert not busy.read_with_row()[1]
    busy.read_with(WINDOWS_ID)
    assert busy.frame.read == []
