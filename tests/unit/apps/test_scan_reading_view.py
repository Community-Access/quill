"""QUILL Scan's page heading: what it says above the recognized text (2026-12-09)."""

from pathlib import Path
from types import SimpleNamespace

from quill.apps.scan_reading_view import page_heading


def page(**kw):
    base = {"reading": None, "attempted": False, "notes": (), "edited": False}
    return SimpleNamespace(**{**base, **kw})


def test_no_pages_says_how_to_begin():
    assert page_heading([], None) == (
        "No pages yet",
        "Scan a page with F5, or add pictures from the Batch menu.",
    )


def test_a_read_page_says_its_place_its_reader_and_what_to_check():
    reading = SimpleNamespace(engine="RapidOCR", low_confidence_count=3)
    first, second = (
        page(),
        page(
            reading=reading,
            attempted=True,
            notes=("Two columns, read left column first.",),
            edited=True,
        ),
    )
    assert page_heading([first, second], second) == (
        "Page 2 of 2",
        "Read by RapidOCR · 3 lines worth checking · Two columns, read left column first · Edited",
    )


def test_a_page_not_read_yet_says_so_and_one_line_is_singular():
    assert page_heading([page()], None)[0] == "No pages yet"
    only = page()
    assert page_heading([only], only) == ("Page 1 of 1", "Not read yet")
    one = page(reading=SimpleNamespace(engine="Tesseract", low_confidence_count=1), attempted=True)
    assert page_heading([one], one)[1] == "Read by Tesseract · 1 line worth checking"


def test_before_any_page_the_text_box_itself_says_how_to_begin(wx_session_app):
    """Tab reached a blank read-only box: the "No pages yet" heading is for eyes
    only (GATE-13). The box now holds the sentence, read when it takes focus,
    and a page's text replaces it; it is never a page's text."""
    import wx

    from quill.apps.scan_reading_view import NO_PAGES_TEXT, ScanReadingView
    from quill.io.scanning.document import ScanPage

    class Window(ScanReadingView, wx.Frame):
        def __init__(self):
            wx.Frame.__init__(self, None)
            self.pages, self.current = [], None
            panel = wx.Panel(self)
            layout = wx.BoxSizer(wx.VERTICAL)
            self.build_reading_view(panel, layout)
            panel.SetSizer(layout)

    window = Window()
    try:
        assert window.editor.GetValue() == NO_PAGES_TEXT
        assert not window.editor.IsEditable()
        page = ScanPage(Path("p.png"), "Dear reader", "Dear reader")
        window.pages, window.current = [page], page
        window.editor.ChangeValue(page.corrected)  # what select_page does
        window.editor.SetEditable(True)
        window.update_heading()
        assert window.editor.GetValue() == "Dear reader" and window.editor.IsEditable()
        window.pages, window.current = [], None  # the last page removed
        window.editor.ChangeValue("")
        window.update_heading()
        assert window.editor.GetValue() == NO_PAGES_TEXT and not window.editor.IsEditable()
    finally:
        window.Destroy()


def test_the_no_pages_sentence_is_never_copied_or_saved_as_page_text():
    from quill.apps import scan_why_not as why_not
    from quill.apps.scan_context import ScanContext

    said, copied = [], []
    context = ScanContext.__new__(ScanContext)
    context.frame = SimpleNamespace(current=None, say=said.append)
    context.copy = copied.append
    context.copy_page_text()
    assert copied == [] and said == ["There is no page yet. Press F5 to scan one."]
    # Save page text and Copy page text explain instead of running (scan_why_not).
    no_page = SimpleNamespace(current=None)
    assert not why_not.CONDITIONS["text"][0](no_page)
    assert why_not.CONDITIONS["text"][0](SimpleNamespace(current=page(corrected="Hello")))
