"""Scan's page commands say each thing once, ask again in a sentence, and never lose work.

Check this page, Use the second reading, Save as searchable PDF, Save all text and
Safe copy to share, on a stand-in window with an inline worker. Every modal is
answered by a recorder patched where the module imported it.
"""

from concurrent.futures import Future
from types import SimpleNamespace

import pytest
from PIL import Image

from quill.io.scanning.document import ScanPage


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

    from quill.apps import scan_page_actions, scan_text_export

    seen = SimpleNamespace(shown=[], boxes=[], answers={})

    def show(dialog, _title):
        kind = type(dialog).__name__
        info = {"kind": kind}
        if isinstance(dialog, wx.FileDialog):
            info.update(message=dialog.GetMessage(), style=dialog.GetWindowStyle())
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


# Save as searchable PDF: a missing Tesseract is said before anything is asked.
def test_searchable_pdf_without_tesseract_asks_nothing(scan, modals, monkeypatch):
    from quill.io.scanning import recognition

    monkeypatch.setattr(recognition, "engine_available", lambda *_: False)
    scan.export_pdf()
    assert modals.boxes == [] and modals.shown == []
    assert scan.said == [
        "Save as searchable PDF needs Tesseract, and it is not installed. "
        "Choose Read, Get Tesseract, then try again."
    ]


def test_searchable_pdf_says_corrections_are_left_out_and_may_replace(
    scan, modals, monkeypatch, tmp_path
):
    import wx

    from quill.io.scanning import recognition, searchable_pdf

    monkeypatch.setattr(recognition, "engine_available", lambda *_: True)
    target = tmp_path / "old.pdf"
    target.write_bytes(b"old")
    calls = []
    monkeypatch.setattr(
        searchable_pdf, "export_pdf", lambda *args, **kwargs: calls.append((args, kwargs))
    )
    modals.answers["FileDialog"] = [choose(target)]
    scan.export_pdf()
    assert "your corrections are not in it" in modals.boxes[0][0]
    assert modals.shown[0]["style"] & wx.FD_OVERWRITE_PROMPT
    assert calls and calls[0][1] == {"overwrite": True}
    assert scan.said[-1] == "Searchable PDF saved."


# Save all text: the dialog asks before replacing, and the writer then replaces.
def test_save_all_text_replaces_a_file_it_asked_about(scan, modals, tmp_path):
    import wx

    target = tmp_path / "all.txt"
    target.write_text("old", encoding="utf-8")
    # As pressing OK does: the checked pages become the selection.
    modals.answers["MultiChoiceDialog"] = [lambda d, _i: d.TransferDataFromWindow() and wx.ID_OK]
    modals.answers["FileDialog"] = [choose(target)]
    scan.export_document_text()
    assert modals.shown[-1]["style"] & wx.FD_OVERWRITE_PROMPT
    assert scan.said[-1] == "All text saved."
    assert target.read_text(encoding="utf-8") == "Dear"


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
