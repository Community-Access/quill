"""Describe this page: types, wording, keeping the description, and a second one (stage 9)."""

from pathlib import Path

from quill.apps import scan_describe
from quill.io.scanning.document import ScanPage

DRAFTS = {
    "Concise": "A bill.",
    "Short": "A Consumers Energy bill.",
    "Medium": "A Consumers Energy bill with a logo and an amount due of $84.12.",
    "Long / extended description": "A full description.",
}


class Window(scan_describe.ScanDescribe):
    def __init__(self, tmp_path):
        self.settings_path = tmp_path / "scanner.json"
        self.said, self.unsaved = [], False

    def say(self, message):
        self.said.append(message)


def test_each_type_keeps_its_own_length():
    assert scan_describe.pick_description(DRAFTS, "Accessible") == DRAFTS["Medium"]
    assert scan_describe.pick_description(DRAFTS, "Brief") == DRAFTS["Short"]
    assert (
        scan_describe.pick_description(DRAFTS, "Diagram") == DRAFTS["Long / extended description"]
    )
    only_short = {"Short": "Just this."}
    assert scan_describe.pick_description(only_short, "Detailed") == "Just this."
    assert scan_describe.pick_description({}, "Accessible") == ""


def test_the_context_carries_the_wording_and_the_start_of_the_text():
    context = scan_describe.description_context("Describe it.", "Dear   reader,\nhello " * 100)
    assert context.startswith("Describe it. The page's read text begins: Dear reader, hello")
    assert len(context) < 450
    assert scan_describe.description_context("Describe it.", "") == "Describe it."


def test_type_and_wording_are_saved_and_only_changes_are_written(tmp_path):
    window = Window(tmp_path)
    kind, wording = window.describe_settings()
    assert kind == "Accessible" and wording["Brief"] == scan_describe.TYPES["Brief"][1]
    wording["Diagram"] = "Read the chart as a table."
    assert window.save_describe_settings("Diagram", wording)
    kind, wording = window.describe_settings()
    assert kind == "Diagram" and wording["Diagram"] == "Read the chart as a table."
    assert '"Brief"' not in window.describe_path().read_text(encoding="utf-8")


def test_a_new_description_is_said_with_its_caution_and_the_old_one_kept(tmp_path):
    window = Window(tmp_path)
    page = ScanPage(Path("p.png"))
    assert window.keep_description(page, 2, DRAFTS)
    assert page.description == DRAFTS["Medium"]
    assert window.said[-1] == f"Page 2 described. {scan_describe.CAUTION} {DRAFTS['Medium']}"
    assert not window.keep_description(page, 2, DRAFTS)  # the same words again
    window.save_describe_settings("Brief", window.describe_settings()[1])
    assert window.keep_description(page, 2, DRAFTS)
    assert page.description == DRAFTS["Short"]
    assert page.notes == (f"Earlier description: {DRAFTS['Medium']}",)


def _copy_window(tmp_path, monkeypatch, chosen):
    from concurrent.futures import Future
    from types import SimpleNamespace

    from PIL import Image

    from quill.ui import picture_copy

    image = tmp_path / "page.png"
    Image.new("RGB", (60, 40), "white").save(image)
    page = ScanPage(image)
    page.recognize("Dear reader\n\nAmount due")
    page.description = "A letter with a logo."
    window = Window(tmp_path)
    window.current, window.pages = page, [page]
    window.storage = SimpleNamespace(name=str(tmp_path / "storage"))

    def worker(task, done):
        result = Future()
        result.set_result(task())
        done(result)

    window.worker = worker
    copied = []
    monkeypatch.setattr(picture_copy, "choose_format", lambda _parent, *_a: chosen)
    monkeypatch.setattr(
        picture_copy,
        "copy_picture_with_description",
        lambda *args, **kwargs: copied.append((args, kwargs)) or True,
    )
    return window, page, copied


def test_copy_picture_with_description_asks_first_then_copies_the_described_png(
    tmp_path, monkeypatch
):
    window, page, copied = _copy_window(tmp_path, monkeypatch, "html")
    window.copy_described()
    (args, kwargs) = copied[0]
    assert args[2].startswith(b"\x89PNG") and args[3] == "A letter with a logo."
    assert kwargs["key"] == "html" and kwargs["file"].is_file()
    assert kwargs["file"].name.startswith("Page 1")  # a staged copy, never the page image
    assert kwargs["file"].parent.parent == tmp_path / "storage"
    assert kwargs["paragraphs"] == ["Dear reader", "Amount due"]
    assert kwargs["purpose"] == page.alt_purpose


def test_copy_picture_with_description_cancelled_prepares_nothing(tmp_path, monkeypatch):
    window, _page, copied = _copy_window(tmp_path, monkeypatch, None)
    window.copy_described()
    assert copied == [] and not (tmp_path / "storage").exists()


def test_copy_picture_with_description_needs_a_page(tmp_path):
    window = Window(tmp_path)
    window.current = None
    window.copy_described()
    assert window.said == ["There is no page yet. Press F5 to scan one."]


def test_description_wording_opens_on_the_type_in_use_and_keeps_the_type_shown(
    tmp_path, wx_session_app, monkeypatch
):
    """It opened on Accessible whatever the type, and OK kept the old type, so a
    person who chose Brief and rewrote its wording went on describing as Accessible."""
    import wx

    window = Window(tmp_path)
    window.save_describe_settings("Diagram", window.describe_settings()[1])
    parent = wx.Frame(None)
    opened = {}

    def modal(dialog, _label):
        opened["type"] = dialog.kind.GetStringSelection()
        opened["wording"] = dialog.text.GetValue()
        dialog.kind.SetStringSelection("Brief")
        dialog.switch()
        dialog.text.SetValue("Say it in one line.")
        dialog.keep()
        return wx.ID_OK

    real = scan_describe.DescriptionWordingDialog
    monkeypatch.setattr(scan_describe, "show_modal_dialog", modal)
    monkeypatch.setattr(
        scan_describe,
        "DescriptionWordingDialog",
        lambda _parent, wording, kind: real(parent, wording, kind),
    )
    try:
        window.edit_description_wording()
    finally:
        parent.Destroy()
    assert opened == {"type": "Diagram", "wording": scan_describe.TYPES["Diagram"][1]}
    kind, wording = window.describe_settings()
    assert kind == "Brief" and wording["Brief"] == "Say it in one line."
    assert window.said[-1] == "Description wording saved. Pages will be described as Brief."
