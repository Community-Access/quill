"""Scan's page commands say each thing once, ask again in a sentence, and never lose work.

Check this page, Use the second reading, Export as PDF, Save all text and
Safe copy to share, on a stand-in window with an inline worker. Every modal is
answered by a recorder patched where the module imported it.
"""

from concurrent.futures import Future
from types import SimpleNamespace

import pytest
from PIL import Image

from quill.io.scanning.document import ScanPage
from quill.io.scanning.options import ScanOptions


def inline(task, callback):
    future = Future()
    try:
        future.set_result(task())
    except Exception as error:  # noqa: BLE001 - delivered like the pool does
        future.set_exception(error)
    callback(future)


@pytest.fixture
def scan(wx_app, tmp_path):
    import wx

    from quill.apps.scan_page_actions import ScanPageActions

    image = tmp_path / "page-1.png"
    Image.new("RGB", (40, 20), "teal").save(image)

    class Editor:
        value = ""

        def ChangeValue(self, value):  # noqa: N802 - wx's name
            self.value = value

    class Window(ScanPageActions, wx.Frame):
        def __init__(self, page):
            wx.Frame.__init__(self, None)
            self.pages, self.current, self.busy, self.unsaved = [page], page, False, False
            self.said, self.state, self.editor = [], "", Editor()
            self.ocr = SimpleNamespace(executable="", language="eng")
            self.ocr_cancel = None
            self.worker = inline
            self.options = ScanOptions()
            self.options_path = tmp_path / "options.json"

        def say(self, message):
            self.said.append(message)

        def finish(self, message):
            self.busy = False
            self.said.append(message)

        def update(self):
            pass

        def save_dialog_defaults(self, _suffix):
            return {}

        def remember_folder(self, _target):
            pass

    window = Window(ScanPage(image, original="Dear", corrected="Dear"))
    yield window
    window.Destroy()


@pytest.fixture
def modals(monkeypatch):
    """Answer every modal from a script of (kind, answer) and record what was shown."""
    import wx

    from quill.apps import scan_checked_rows, scan_page_actions, scan_pdf_export, scan_text_export

    # The existing dialog scripts exercise the retained fallback chooser.
    monkeypatch.setattr(scan_checked_rows, "native_checks_available", lambda: False)

    seen = SimpleNamespace(shown=[], boxes=[], answers={})

    def show(dialog, _title):
        kind = type(dialog).__name__
        info = {"kind": kind}
        if isinstance(dialog, wx.FileDialog):
            info.update(
                message=dialog.GetMessage(),
                style=dialog.GetWindowStyle(),
                wildcard=dialog.GetWildcard(),
            )
        if kind == "Dialog":
            info.update(title=dialog.GetTitle())
            labels = [c.GetLabel() for c in dialog.GetChildren() if isinstance(c, wx.StaticText)]
            intro = next((label for label in labels if "will go into the PDF" in label), "")
            from quill.ui.accessible_group import GroupedRadioBox

            radio = next(
                (c for c in dialog.GetChildren() if isinstance(c, GroupedRadioBox)),
                None,
            )
            status = next(
                (
                    f"Local OCR engine: Tesseract. Status: {state}."
                    for state in ("available", "not installed")
                    if f"Status: {state}" in intro
                ),
                "",
            )
            info.update(
                heading="Export as PDF" if "Export as PDF" in labels else "",
                page_count=next(
                    (intro.split(". Choose", 1)[0] + "." for _ in (0,) if intro),
                    "",
                ),
                ocr_status=status,
                opened_on=radio.GetSelection() if radio is not None else wx.NOT_FOUND,
                choices=(
                    [radio.GetString(i) for i in range(radio.GetCount())]
                    if radio is not None
                    else []
                ),
                save_label=next(
                    (
                        button.GetLabel()
                        for button in dialog.GetChildren()
                        if isinstance(button, wx.Button) and button.GetId() == wx.ID_OK
                    ),
                    "",
                ),
            )
        if isinstance(dialog, wx.TextEntryDialog):
            labels = [c.GetLabel() for c in dialog.GetChildren() if isinstance(c, wx.StaticText)]
            info.update(message=" ".join(labels), value=dialog.GetValue())
        seen.shown.append(info)
        queue = seen.answers.get(kind, [])
        answer = queue.pop(0) if queue else wx.ID_CANCEL
        return answer(dialog, info) if callable(answer) else answer

    def box(message, title, style, _parent=None):
        seen.boxes.append((message, title))
        return seen.answers.get("box", wx.YES)

    monkeypatch.setattr(scan_pdf_export, "show_modal_dialog", show)
    for module in (scan_page_actions, scan_text_export):
        monkeypatch.setattr(module, "show_modal_dialog", show)
        monkeypatch.setattr(module, "show_message_box", box)
    return seen


def choose(path):
    import wx

    def answer(dialog, _info):
        dialog.SetPath(str(path))
        return wx.ID_OK

    return answer


def typed(text):
    import wx

    def answer(dialog, _info):
        dialog.SetValue(text)
        return wx.ID_OK

    return answer


# Check this page: the box reads the result, so nothing speaks it first (GATE-13).
def test_check_this_page_shows_the_result_once(scan, modals, monkeypatch):
    from quill.apps import scan_page_actions

    monkeypatch.setattr(scan_page_actions, "page_facts", lambda _page: "Readable, 40 by 20.")
    scan.check_page()
    assert modals.boxes == [("Readable, 40 by 20.", "Check this page")]
    assert "Readable, 40 by 20." not in scan.said
    assert scan.state == "Readable, 40 by 20." and not scan.busy


# Use the second reading: No is answered, not silent.
def test_keeping_your_text_says_so(scan, modals):
    import wx

    scan.current.candidate = "Dcar"
    modals.answers["box"] = wx.NO
    scan.review_retry()
    assert scan.said == ["Kept your text."]
    assert scan.current.corrected == "Dear"


def test_stale_text_remains_stale_until_retry_is_accepted(scan, modals):
    import wx

    scan.current.text_image_stale = True
    scan.current.candidate = "new reading"
    modals.answers["box"] = wx.NO
    scan.review_retry()
    assert scan.current.text_image_stale
    modals.answers["box"] = wx.YES
    scan.review_retry()
    assert scan.current.corrected == "new reading"
    assert not scan.current.text_image_stale


def kind_box(dialog):
    from quill.ui.accessible_group import GroupedRadioBox

    (box,) = [c for c in dialog.GetChildren() if isinstance(c, GroupedRadioBox)]
    return box


def pick(kind):
    """Answer Export as PDF's chooser with *kind* (0 searchable, 1 images only)."""
    import wx

    def answer(dialog, info):
        info["opened_on"] = kind_box(dialog).GetSelection()
        info["choices"] = [kind_box(dialog).GetString(i) for i in range(2)]
        kind_box(dialog).SetSelection(kind)
        return wx.ID_OK

    return answer


# Export as PDF: the chooser comes first, and opens on a kind that can be made.
def test_without_tesseract_the_chooser_opens_on_images_only(scan, modals, monkeypatch):
    from quill.io.scanning import recognition

    monkeypatch.setattr(recognition, "engine_available", lambda *_: False)
    modals.answers["Dialog"] = [pick(0)]
    scan.export_pdf()
    chooser = modals.shown[0]
    assert chooser["title"] == "Export as PDF"
    assert chooser["opened_on"] == 1
    assert chooser["choices"][0].endswith("(Tesseract is not installed)")
    assert chooser.get("heading") == "Export as PDF"
    assert chooser.get("page_count") == "1 page will go into the PDF."
    assert chooser.get("ocr_status") == "Local OCR engine: Tesseract. Status: not installed."
    # Searchable chosen anyway: said once, and no file dialog after it.
    assert [shown["kind"] for shown in modals.shown] == ["Dialog"]
    assert scan.said == [
        "A searchable PDF needs Tesseract, and it is not installed. "
        "Choose Read, Get Tesseract, or export an images-only PDF instead."
    ]


def test_cancelling_the_chooser_does_nothing(scan, modals, monkeypatch):
    from quill.io.scanning import recognition

    monkeypatch.setattr(recognition, "engine_available", lambda *_: True)
    scan.export_pdf()  # the recorder answers Cancel
    assert [shown["kind"] for shown in modals.shown] == ["Dialog"]
    assert scan.said == [] and not scan.busy
    assert scan.options.pdf_kind == "searchable"


def test_enter_in_chooser_opens_file_dialog(scan, modals, monkeypatch, tmp_path):
    from quill.io.scanning import recognition

    monkeypatch.setattr(recognition, "engine_available", lambda *_: True)
    target = tmp_path / "three.pdf"
    modals.answers["Dialog"] = [pick(1)]
    modals.answers["FileDialog"] = [choose(target)]
    for number in (2, 3):
        from quill.io.scanning.document import ScanPage

        image = tmp_path / f"page-{number}.png"
        Image.new("RGB", (40, 20), "navy").save(image)
        scan.pages.append(ScanPage(image, original=f"Page {number}", corrected=f"Page {number}"))
    scan.export_pdf()
    assert modals.shown[0]["opened_on"] == 0
    assert modals.shown[1]["kind"] == "FileDialog"
    assert scan.said[-1] == "Saved 3 pages as an images-only PDF, three.pdf."


def test_tesseract_present_after_first_run_opens_pdf_kind_not_yes_no(
    scan, modals, monkeypatch, tmp_path
):
    import wx

    from quill.io.scanning import recognition

    states = iter((False, True))
    monkeypatch.setattr(recognition, "engine_available", lambda *_: next(states))
    modals.answers["Dialog"] = [wx.ID_CANCEL]
    scan.export_pdf()
    assert modals.shown[0]["ocr_status"] == ("Local OCR engine: Tesseract. Status: not installed.")
    assert modals.shown[0]["opened_on"] == 1
    assert modals.shown[0]["save_label"] == "Save"
    assert modals.boxes == []

    modals.answers["Dialog"] = [pick(0)]
    modals.answers["FileDialog"] = [choose(tmp_path / "installed.pdf")]
    scan.export_pdf()
    assert modals.shown[1]["ocr_status"] == "Local OCR engine: Tesseract. Status: available."
    assert modals.shown[1]["opened_on"] == 0
    assert modals.shown[1]["choices"] == [
        "Searchable PDF: the page pictures with hidden text read by Tesseract",
        "Images-only PDF: the page pictures exactly as scanned, with no text",
    ]
    assert modals.boxes == []
    assert modals.shown[2]["kind"] == "FileDialog"


def test_first_run_with_tesseract_present_opens_searchable_and_exports_all_three(
    scan, modals, monkeypatch, tmp_path
):
    pytest.importorskip("pypdf")
    from pypdf import PdfReader, PdfWriter

    from quill.io.scanning import recognition, searchable_pdf
    from quill.io.scanning.document import ScanPage

    monkeypatch.setattr(recognition, "engine_available", lambda *_: True)
    target = tmp_path / "three-pages.pdf"
    modals.answers["Dialog"] = [pick(0)]
    modals.answers["FileDialog"] = [choose(target)]
    for number in (2, 3):
        image = tmp_path / f"page-{number}.png"
        Image.new("RGB", (40, 20), "navy").save(image)
        scan.pages.append(ScanPage(image, original=f"Page {number}", corrected=f"Page {number}"))

    def make_three(pages, output, _prefs, _stop, **_kwargs):
        writer = PdfWriter()
        for _page in pages:
            writer.add_blank_page(width=72, height=72)
        writer.write(output)

    monkeypatch.setattr(searchable_pdf, "export_pdf", make_three)
    scan.export_pdf()

    assert modals.shown[0]["opened_on"] == 0
    assert modals.shown[0]["page_count"] == "3 pages will go into the PDF."
    assert modals.shown[0]["ocr_status"] == "Local OCR engine: Tesseract. Status: available."
    assert modals.boxes == []
    assert len(PdfReader(target).pages) == 3
    assert scan.said[-1] == "Saved 3 pages as a searchable PDF, three-pages.pdf."


def test_searchable_pdf_may_replace_and_is_titled(scan, modals, monkeypatch, tmp_path):
    import wx

    pytest.importorskip("pypdf")  # in the pdf-ocr extra, not dev: CI may not have it
    from quill.io.scanning import recognition, searchable_pdf

    monkeypatch.setattr(recognition, "engine_available", lambda *_: True)
    target = tmp_path / "old.pdf"
    target.write_bytes(b"old")
    calls = []
    monkeypatch.setattr(
        searchable_pdf, "export_pdf", lambda *args, **kwargs: calls.append((args, kwargs))
    )
    modals.answers["Dialog"] = [pick(0)]
    modals.answers["FileDialog"] = [choose(target)]
    scan.export_pdf()
    assert modals.shown[0]["opened_on"] == 0  # the default kind, as before
    # The chooser says what the old question asked: corrections are not in it.
    assert modals.boxes == []
    assert modals.shown[1]["message"] == "Export as searchable PDF"
    assert modals.shown[1]["style"] & wx.FD_OVERWRITE_PROMPT
    assert calls and calls[0][1] == {"overwrite": True, "title": "old"}
    assert scan.said[-1] == "Saved 1 page as a searchable PDF, old.pdf."


def test_images_only_pdf_is_written_said_once_and_remembered(scan, modals, monkeypatch, tmp_path):
    pytest.importorskip("pypdf")
    from pypdf import PdfReader

    from quill.io.scanning import recognition

    monkeypatch.setattr(recognition, "engine_available", lambda *_: True)
    target = tmp_path / "report.pdf"
    picture = scan.current.image
    before = picture.read_bytes()
    modals.answers["Dialog"] = [pick(1)]
    modals.answers["FileDialog"] = [choose(target)]
    scan.export_pdf()
    assert modals.shown[1]["message"] == "Export as images-only PDF"
    assert scan.said == [
        "Saving an images-only PDF. Escape cancels.",
        "Saved 1 page as an images-only PDF, report.pdf.",
    ]
    reader = PdfReader(target)
    assert len(reader.pages) == 1 and len(reader.pages[0].images) == 1
    assert reader.pages[0].extract_text().strip() == ""
    assert reader.metadata.title == "report"
    # The person's own picture is read, never changed or removed.
    assert picture.read_bytes() == before
    # Remembered: the next chooser opens on images only, in this run and the next.
    assert scan.options.pdf_kind == "images"
    assert ScanOptions.load(scan.options_path).pdf_kind == "images"
    modals.answers["Dialog"] = [pick(1)]
    scan.export_pdf()
    assert modals.shown[2]["opened_on"] == 1


def test_a_failed_images_only_pdf_says_why_once(scan, modals, monkeypatch, tmp_path):
    pytest.importorskip("pypdf")
    from quill.io.scanning import image_pdf

    def refuse(*_args, **_kwargs):
        raise PermissionError("denied")

    monkeypatch.setattr(image_pdf, "export_image_pdf", refuse)
    modals.answers["Dialog"] = [pick(1)]
    modals.answers["FileDialog"] = [choose(tmp_path / "x.pdf")]
    scan.export_pdf()
    assert scan.said[-1] == (
        "PDF not saved: Windows would not let Scan write there. Choose another folder."
    )
    assert not scan.busy


def test_the_card_pair_export_asks_the_same_question_for_its_sides(scan, modals, tmp_path):
    pytest.importorskip("pypdf")
    from pypdf import PdfReader

    back = tmp_path / "back.png"
    Image.new("L", (30, 50), 128).save(back)
    front = scan.current
    back_page = ScanPage(back)
    scan.pages.append(back_page)
    modals.answers["Dialog"] = [pick(1)]
    modals.answers["FileDialog"] = [choose(tmp_path / "card.pdf")]
    scan.export_pdf([front, back_page])
    assert len(PdfReader(tmp_path / "card.pdf").pages) == 2
    assert scan.said[-1] == "Saved 2 pages as an images-only PDF, card.pdf."


# Save all text: the dialog asks before replacing, and the writer then replaces.
def test_save_all_text_replaces_a_file_it_asked_about(scan, modals, tmp_path):
    import wx

    target = tmp_path / "all.txt"
    target.write_text("old", encoding="utf-8")
    # As pressing OK does: the checked pages become the selection.
    modals.answers["MultiChoiceDialog"] = [lambda d, _i: d.TransferDataFromWindow() and wx.ID_OK]
    modals.answers["FileDialog"] = [choose(target)]
    scan.export_document_text()
    assert not modals.shown[-1]["style"] & wx.FD_OVERWRITE_PROMPT
    assert "Markdown (*.md)" in modals.shown[-1]["wildcard"]
    assert "HTML (*.html)" in modals.shown[-1]["wildcard"]
    assert scan.said[-1] == "All text saved."
    assert target.read_text(encoding="utf-8") == "Dear"


def test_export_markdown_keeps_selected_page_numbers_and_corrected_text(scan, modals, tmp_path):
    import wx

    target = tmp_path / "selected.md"
    scan.pages = [
        SimpleNamespace(corrected="Original text was corrected."),
        SimpleNamespace(corrected=""),
        SimpleNamespace(corrected="Not selected."),
        SimpleNamespace(corrected="Last corrected page."),
    ]

    def select_pages(dialog, _info):
        dialog.SetSelections([0, 1, 3])
        dialog.TransferDataFromWindow()
        return wx.ID_OK

    modals.answers["MultiChoiceDialog"] = [select_pages]
    modals.answers["FileDialog"] = [choose(target)]
    scan.export_document_text()

    saved = target.read_text(encoding="utf-8")
    assert "Page 1" in saved and "Page 2" in saved and "Page 4" in saved
    assert "Page 3" not in saved and "Not selected" not in saved
    assert "Original text was corrected\\." in saved
    assert "Last corrected page\\." in saved
    assert "Markdown saved. Review the document structure." == scan.said[-1]


def test_export_does_not_replace_an_existing_file_without_explicit_yes(scan, modals, tmp_path):
    import wx

    target = tmp_path / "existing.html"
    target.write_text("keep this", encoding="utf-8")
    modals.answers["MultiChoiceDialog"] = [
        lambda dialog, _info: dialog.TransferDataFromWindow() and wx.ID_OK
    ]
    modals.answers["FileDialog"] = [choose(target)]
    modals.answers["box"] = wx.NO

    scan.export_document_text()

    assert target.read_text(encoding="utf-8") == "keep this"
    assert not scan.busy
    assert modals.boxes[-1] == ("existing.html already exists. Replace it?", "Replace export")


def test_export_cancellation_does_not_open_a_save_dialog(scan, modals):
    scan.export_document_text()

    assert not any(item["kind"] == "FileDialog" for item in modals.shown)
    assert not scan.busy


def test_export_file_dialog_cancellation_does_not_write(scan, modals, tmp_path):
    import wx

    modals.answers["MultiChoiceDialog"] = [
        lambda dialog, _info: dialog.TransferDataFromWindow() and wx.ID_OK
    ]
    target = tmp_path / "cancelled.html"
    modals.answers["FileDialog"] = [lambda _dialog, _info: wx.ID_CANCEL]

    scan.export_document_text()

    assert not target.exists()
    assert not scan.busy


def test_a_failed_save_is_one_plain_sentence():
    from quill.apps.scan_text_export import save_problem

    assert save_problem(FileExistsError(183, "[WinError 183] exists")) == (
        "That file already exists. Choose a new name."
    )
    assert "WinError" not in save_problem(OSError(5, "[WinError 5] denied"))


# Safe copy to share: an existing name is asked again before anything else.
def test_safe_copy_asks_again_for_an_existing_name(scan, modals, tmp_path):
    taken = tmp_path / "taken.png"
    taken.write_bytes(b"x")
    modals.answers["FileDialog"] = [choose(taken)]  # then cancelled
    scan.share_page()
    files = [s for s in modals.shown if s["kind"] == "FileDialog"]
    assert len(files) == 2
    assert files[1]["message"] == "That file already exists. Choose a new name."
    assert not any(s["kind"] == "TextEntryDialog" for s in modals.shown)


def test_parse_regions_accepts_rectangles_and_refuses_slips():
    from quill.apps.scan_page_actions import parse_regions

    assert parse_regions("") == []
    assert parse_regions("10, 20, 30, 40\n\n0,0,100,100") == [[10, 20, 30, 40], [0, 0, 100, 100]]
    for wrong in ("ten, 20, 30, 40", "10,20,30", "80,0,30,10", "0,0,0,10", "-1,0,5,5"):
        assert parse_regions(wrong) is None, wrong


def test_a_typing_slip_is_asked_again_in_a_sentence(scan, modals, tmp_path):
    import wx

    modals.answers["FileDialog"] = [choose(tmp_path / "copy.png")]
    modals.answers["TextEntryDialog"] = [typed("left side please"), typed("10,10,20,20")]
    modals.answers["Dialog"] = [wx.ID_OK]
    scan.share_page()
    asked = [s for s in modals.shown if s["kind"] == "TextEntryDialog"]
    assert len(asked) == 2
    assert asked[1]["message"].startswith("Enter four numbers separated by commas")
    assert asked[1]["value"] == "left side please"  # kept, to correct
    assert scan.said[-1] == "Safe copy saved."
    assert not any("convert" in said for said in scan.said)


def review_seen(seen, check=False):
    import wx

    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider(wx)  # without one, SetHelpText stores nothing

    def answer(dialog, _info):
        children = dialog.GetChildren()
        boxes = [c for c in children if isinstance(c, wx.TextCtrl)]
        embed = next(c for c in children if isinstance(c, wx.CheckBox))
        seen.update(
            boxes=[b.GetValue() for b in boxes],
            editable=[b.IsEditable() for b in boxes],
            enabled=[b.IsEnabled() for b in boxes],
            help=[b.GetHelpText() for b in (*boxes, embed)],
            embed=embed.IsEnabled(),
            text=" ".join(c.GetLabel() for c in children if isinstance(c, wx.StaticText)),
            focus=wx.Window.FindFocus(),
            first=boxes[0] if boxes else dialog.FindWindowById(wx.ID_OK),
        )
        if check:
            embed.SetValue(True)
        return wx.ID_OK

    return answer


def test_review_safe_copy_shows_the_kept_words_read_only(scan, modals, tmp_path):
    page = scan.current
    page.alt_short, page.alt_extended, page.alt_version = "A teal band", "", "v-old"
    seen = {}
    modals.answers["FileDialog"] = [choose(tmp_path / "copy.png")]
    modals.answers["TextEntryDialog"] = [typed("")]
    modals.answers["Dialog"] = [review_seen(seen, check=True)]
    scan.share_page()
    assert seen["boxes"] == ["A teal band"]  # the empty long description is not a box
    assert seen["editable"] == [False] and seen["enabled"] == [True]  # read-only, reachable
    assert all(seen["help"]) and seen["embed"]
    assert scan.said[-1] == "Safe copy saved with its alternative text."
    # Never written back: the Alternative text window keeps its binding.
    assert (page.alt_short, page.alt_extended, page.alt_version) == ("A teal band", "", "v-old")
    with Image.open(tmp_path / "copy.png") as result:
        assert b"teal band" in result.info.get("xmp", b"")


def test_review_safe_copy_with_no_words_offers_nothing_to_embed(scan, modals, tmp_path):
    seen = {}
    modals.answers["FileDialog"] = [choose(tmp_path / "copy.png")]
    modals.answers["TextEntryDialog"] = [typed("")]
    modals.answers["Dialog"] = [review_seen(seen, check=True)]
    scan.share_page()
    assert seen["boxes"] == [] and seen["embed"] is False
    assert "no alternative text yet" in seen["text"]
    assert scan.said[-1] == "Safe copy saved."
    assert scan.current.alt_version == ""


# -- Review mail fields: Show source in page text (#5103) --------------------- #

BILL = "From: Consumers Energy\nStatement date December 1, 2026\nAmount due $84.12\n"


class SelectingEditor:
    """The page editor behind the review: it records the selection it is given."""

    def __init__(self):
        self.selection = None
        self.focused = False

    def ChangeValue(self, value):  # noqa: N802 - wx's name
        pass

    def SetSelection(self, first, last):  # noqa: N802 - wx's name
        self.selection = (first, last)

    def SetFocus(self):  # noqa: N802 - wx's name
        self.focused = True


def mail_field(dialog, name):
    import wx

    boxes = (c for c in dialog.GetChildren() if isinstance(c, wx.TextCtrl))
    return next(box for box in boxes if box.GetName() == name)


def focus_on(control):
    import wx

    event = wx.FocusEvent(wx.wxEVT_SET_FOCUS, control.GetId())
    event.SetEventObject(control)
    control.GetEventHandler().ProcessEvent(event)


def press(dialog, label):
    import wx

    button = next(
        c for c in dialog.GetChildren() if isinstance(c, wx.Button) and c.GetLabel() == label
    )
    event = wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId())
    event.SetEventObject(button)
    button.GetEventHandler().ProcessEvent(event)


def test_show_source_selects_the_field_you_were_in_and_keeps_the_review_open(
    scan, modals, monkeypatch
):
    import wx

    from quill.apps import scan_page_actions

    scan.current.corrected = BILL
    scan.editor = SelectingEditor()
    monkeypatch.setattr(scan_page_actions, "editor_offset", lambda _e, _t, index: index)
    refocused = []
    monkeypatch.setattr(wx.TextCtrl, "SetFocus", lambda self: refocused.append(self.GetName()))
    seen = {}

    def review(dialog, _info):
        amount = mail_field(dialog, "Amount")
        focus_on(amount)
        mail_field(dialog, "Sender").ChangeValue("Consumers Energy Co.")
        refocused.clear()
        press(dialog, "Show source in page text")
        # Still in the review (this answer is still running), the edit still in its box.
        seen["sender"] = mail_field(dialog, "Sender").GetValue()
        return wx.ID_OK

    modals.answers["Dialog"] = [review]
    scan.review_mail_fields()
    start = BILL.index("$84.12")
    # The Amount field's source, not the sender's, although focus was on the button.
    assert scan.editor.selection == (start, start + len("$84.12"))
    assert refocused == ["Amount"]
    assert scan.editor.focused is False
    assert seen["sender"] == "Consumers Energy Co."
    # The review was accepted afterwards, so the edit made before the button is kept.
    assert scan.current.mail_review["sender"]["value"] == "Consumers Energy Co."
    assert scan.said == [
        "Amount source selected in the page text. It stays selected when you close this review.",
        "Mail fields reviewed and kept with this page.",
    ]


def test_show_source_says_when_the_source_has_left_the_page(scan, modals, monkeypatch):
    import wx

    from quill.apps import scan_page_actions

    scan.current.corrected = BILL
    scan.current.mail_review = None
    scan.editor = SelectingEditor()
    monkeypatch.setattr(scan_page_actions, "editor_offset", lambda _e, _t, index: index)
    monkeypatch.setattr(wx.TextCtrl, "SetFocus", lambda self: None)

    def review(dialog, _info):
        focus_on(mail_field(dialog, "Sender"))
        scan.current.corrected = "Nothing of the bill is left."
        press(dialog, "Show source in page text")
        return wx.ID_CANCEL

    modals.answers["Dialog"] = [review]
    scan.review_mail_fields()
    assert scan.editor.selection is None
    assert scan.said == ["The sender source text is no longer in the edited page."]
    assert scan.current.mail_review is None


@pytest.mark.parametrize("kind", [".txt", ".md", ".html"])
def test_save_all_text_says_which_files_hold_reviewed_tables(
    scan, modals, monkeypatch, tmp_path, kind
):
    from quill.apps import scan_text_export

    def cell(column, text):
        return {"row": 1, "column": column, "bounds": [0, 0, 5, 5], "text": text}

    table = {"rows": 1, "columns": 2, "blocks": [cell(1, "Reviewed"), cell(2, "Price")]}
    asked = []
    monkeypatch.setattr(
        scan_text_export,
        "select_pages",
        lambda _p, message, *_a, **_k: asked.append(message) or [0],
    )
    target = tmp_path / f"table{kind}"
    scan.pages = [SimpleNamespace(corrected="Body", table_review=table)]
    modals.answers["FileDialog"] = [choose(target)]
    scan.export_document_text()
    assert "except in plain text (.txt), the tables you reviewed" in asked[0]
    saved = target.read_text(encoding="utf-8")
    assert "Body" in saved
    assert ("Reviewed" in saved and "Price" in saved) == (kind != ".txt")
    assert "corrected text only" not in saved
