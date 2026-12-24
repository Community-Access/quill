"""Try online OCR on a PDF page: the paid transcription is kept, and slips are re-asked.

A stand-in window with an inline worker and a stand-in provider; nothing leaves
this computer. Every modal is answered by a recorder patched where
``quill.apps.scan_online`` imported it.
"""

from concurrent.futures import Future
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image

from quill.io.scanning.online_review import ReviewedRaster

ROUTE = ("OpenAI", "https://api.openai.com", "test-model")


def inline(task, callback):
    future = Future()
    try:
        future.set_result(task())
    except Exception as error:  # noqa: BLE001 - delivered like the pool does
        future.set_exception(error)
    callback(future)


def png(tmp_path):
    path = tmp_path / "pixels.png"
    Image.new("RGB", (30, 20), "white").save(path)
    return path.read_bytes()


@pytest.fixture
def scan(wx_app, tmp_path, monkeypatch):
    import wx

    from quill.apps import scan_online

    storage = tmp_path / "storage"
    storage.mkdir()

    class Pages(list):
        def Append(self, label):  # noqa: N802 - wx's name
            self.append(label)

    class Window(scan_online.OnlineOcrCommands, wx.Frame):
        def __init__(self):
            wx.Frame.__init__(self, None)
            self.pages, self.current, self.busy, self.unsaved = [], None, False, False
            self.said, self.page_list = [], Pages()
            self.storage = SimpleNamespace(name=str(storage))
            self.online_handler = SimpleNamespace(transcribe=lambda pixels, route: "Dear Sam")
            self.worker = inline

        def online_route(self):
            return ROUTE

        def say(self, message):
            self.said.append(message)

        def finish(self, message):
            self.busy = False
            self.said.append(message)

        def select_page(self, index):
            self.current = self.pages[index]

    raster = ReviewedRaster(png(tmp_path), "v1")
    pdf = tmp_path / "letter.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(scan_online, "review_pdf", lambda *a, **k: (raster,))
    monkeypatch.setattr(scan_online, "selected_pdf_text", lambda path, number: "")
    window = Window()
    window.pdf, window.raster = pdf, raster
    yield window
    window.Destroy()


@pytest.fixture
def modals(monkeypatch, scan):
    import wx

    from quill.apps import scan_online

    seen = SimpleNamespace(shown=[], numbers=["1"], reviews=[], copied=[])

    def show(dialog, _title):
        seen.shown.append(type(dialog).__name__)
        if isinstance(dialog, wx.SingleChoiceDialog):
            dialog.SetSelection(1)
        elif isinstance(dialog, wx.FileDialog):
            dialog.SetPath(str(scan.pdf))
        elif isinstance(dialog, wx.TextEntryDialog):
            labels = [c.GetLabel() for c in dialog.GetChildren() if isinstance(c, wx.StaticText)]
            seen.shown[-1] = ("TextEntryDialog", " ".join(labels))
            if not seen.numbers:
                return wx.ID_CANCEL
            dialog.SetValue(seen.numbers.pop(0))
        return wx.ID_OK

    def review(frame, title, description, **kwargs):
        seen.reviews.append((title, kwargs))
        return seen.answers.pop(0)

    import quill.apps.scan_context as context

    monkeypatch.setattr(scan_online, "show_modal_dialog", show)
    monkeypatch.setattr(scan_online, "review_dialog", review)
    monkeypatch.setattr(context, "copy_text", lambda text: seen.copied.append(text) or True)
    return seen


def test_the_pdf_transcription_can_be_added_as_a_page(scan, modals):
    modals.answers = [True, True]  # send it; then Add as a page
    scan.try_online_ocr()
    title, offered = modals.reviews[-1]
    assert title == "Compare online OCR"
    assert offered["accept_label"] == "Add as a page"
    assert offered["cancel_label"] == "Copy text and close"
    assert scan.said[-1] == "Added page 1 with the online text."
    page = scan.pages[0]
    assert page.corrected == "Dear Sam" and not page.edited
    assert page.notes == ("Text from online OCR of PDF page 1 of letter.pdf.",)
    assert Path(page.image).read_bytes() == scan.raster.pixels
    assert scan.current is page and scan.unsaved


def test_closing_the_comparison_keeps_the_paid_text_on_the_clipboard(scan, modals):
    modals.answers = [True, False]
    scan.try_online_ocr()
    assert scan.pages == []
    assert modals.copied == ["Dear Sam"]
    assert scan.said[-1] == "No page added. The online text is on the clipboard."


def test_a_page_number_that_is_not_one_is_asked_again(scan, modals):
    modals.numbers = ["two", "0", "2"]
    modals.answers = [False]
    scan.try_online_ocr()
    asked = [s for s in modals.shown if isinstance(s, tuple)]
    assert len(asked) == 3
    assert asked[1][1] == "Enter the page number as a whole number, such as 1."
    assert scan.said[-1] == "Online OCR declined. No page sent."
    assert not any("invalid literal" in said for said in scan.said)


def test_page_number_reads_only_whole_numbers_above_zero():
    from quill.apps.scan_online import page_number

    assert page_number(" 3 ") == 3
    assert [page_number(t) for t in ("", "0", "-1", "1.5", "two")] == [None] * 5


def test_consent_is_something_a_listener_can_truthfully_say(wx_app):
    import inspect

    from quill.apps import scan_card_check, scan_online

    assert scan_online.CONSENT == (
        "I approve sending this page. It holds nothing private that I know of."
    )
    default = inspect.signature(scan_online.review_dialog).parameters["consent_label"].default
    assert default == scan_online.CONSENT
    card = inspect.getsource(scan_card_check)
    assert "I approve sending this redacted copy." in card and "I reviewed" not in card


def test_the_comparison_buttons_name_what_they_do(wx_app, monkeypatch):
    import wx

    from quill.apps import scan_online

    seen = {}

    def show(dialog, _title):
        seen.update(
            ok=dialog.FindWindowById(wx.ID_OK).GetLabel(),
            cancel=dialog.FindWindowById(wx.ID_CANCEL).GetLabel(),
        )
        return wx.ID_CANCEL

    monkeypatch.setattr(scan_online, "show_modal_dialog", show)
    frame = wx.Frame(None)
    try:
        chosen = scan_online.review_dialog(
            frame,
            "Compare online OCR",
            "PDF page 1",
            comparison=[("Online transcription", "Dear Sam", "What the service read.")],
            accept_label="Add as a page",
            cancel_label="Copy text and close",
        )
    finally:
        frame.Destroy()
    assert chosen is False
    assert seen == {"ok": "Add as a page", "cancel": "Copy text and close"}
