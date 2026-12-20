"""The status cell and spoken context should agree across caret moves."""

from unittest.mock import Mock

from quill.apps.lite_window_status import DocumentStatusMixin
from quill.core import list_structure
from quill.core.structure_announce import point_from_text


def test_list_cues_share_one_scan_and_invalidate_on_same_size_edit(monkeypatch):
    scan = Mock(wraps=list_structure._scan_markdown)
    monkeypatch.setattr(list_structure, "_scan_markdown", scan)
    view = Mock()
    view.markup_surface.return_value = "markdown"
    text = "List test\n\n- fox\n- owl"
    view.control.GetInsertionPoint.return_value = text.index("fox")
    assert "1 of 2" in DocumentStatusMixin._list_text(view, text)
    point = point_from_text(text, text.index("owl"), heading_level=0, list_markup="markdown")
    assert point.list_context.index == 2
    assert scan.call_count == 1
    edited = text.replace("- fox", "  fox")
    assert DocumentStatusMixin._list_text(view, edited) == "Not in a list"
    assert scan.call_count == 2
