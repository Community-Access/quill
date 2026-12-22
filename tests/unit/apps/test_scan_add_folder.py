"""Add a folder in the window: one question, Do not ask again, one sentence (2026-12-09)."""

from concurrent.futures import Future
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image

from quill.apps import scan_folders, scan_inbox
from quill.io.scanning.options import ScanOptions
from tests.wx_session import patch_call_after


def inline(task, callback):
    future = Future()
    try:
        future.set_result(task())
    except Exception as error:  # noqa: BLE001 - delivered like the pool does
        future.set_exception(error)
    callback(future)


class Rows:
    def __init__(self):
        self.rows = []

    def Append(self, row):  # noqa: N802 - wx's name
        self.rows.append(row)


class Window(scan_inbox.ScanInbox):
    def __init__(self, tmp_path, options=None):
        self.pages, self.current, self.said = [], None, []
        self.options = options or ScanOptions(read_after_scan=False)
        self.options_path = tmp_path / "options.json"
        self.storage = SimpleNamespace(name=str(tmp_path / "store"))
        Path(self.storage.name).mkdir()
        self.page_list = Rows()
        self.busy, self.ocr_cancel, self.unsaved = False, None, False
        self.worker = inline

    def select_page(self, index):
        self.current = self.pages[index]

    def finish(self, message):
        self.busy = False
        self.said.append(message)

    say = finish


def picture(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (60, 80), "white").save(path)
    return path


@pytest.fixture
def letters(tmp_path):
    root = tmp_path / "Letters"
    picture(root / "page 2.png")
    picture(root / "page 10.png")
    picture(root / "2024" / "old.png")
    (root / "notes.txt").write_text("x")
    return root


def answer(monkeypatch, include, keep=False):
    asked = []

    def ask(window, name, show=None):
        asked.append(name)
        return include, keep

    monkeypatch.setattr(scan_folders, "ask_subfolders", ask)
    monkeypatch.setattr(scan_folders.FolderChoice.__init__, "__defaults__", (ask,))
    return asked


def test_a_folder_is_added_in_order_after_one_question(tmp_path, letters, monkeypatch):
    asked = answer(monkeypatch, include=False)
    window = Window(tmp_path)
    window.add_pictures([letters], "from the clipboard")
    assert asked == ["Letters"] and len(window.pages) == 3
    assert [p.acquired.file_name.split(",")[0] for p in window.pages] == [
        "notes.txt",
        "page 2.png",
        "page 10.png",
    ]
    assert window.said[-1] == "Added 3 pages from the folder Letters."


def test_yes_adds_the_folders_inside_and_do_not_ask_again_is_kept(tmp_path, letters, monkeypatch):
    asked = answer(monkeypatch, include=True, keep=True)
    window = Window(tmp_path)
    window.add_pictures([letters], "by drop")
    assert len(window.pages) == 4
    assert window.said[-1].endswith(scan_folders.KEPT)
    saved = ScanOptions.load(window.options_path)
    assert not saved.ask_about_subfolders and saved.include_subfolders
    window.add_pictures([letters], "by drop")  # not asked again; the kept answer holds
    assert asked == ["Letters"] and len(window.pages) == 8


def test_cancel_adds_nothing(tmp_path, letters, monkeypatch):
    def cancel(window, name, show=None):
        raise scan_folders.Cancelled

    monkeypatch.setattr(scan_folders.FolderChoice.__init__, "__defaults__", (cancel,))
    window = Window(tmp_path)
    assert window.add_pictures([letters]) is False
    assert window.pages == [] and window.said == ["Nothing added."]


def test_an_empty_folder_and_a_lone_document_say_why(tmp_path):
    empty = tmp_path / "Empty"
    empty.mkdir()
    (empty / "a.docx").write_text("x")
    window = Window(tmp_path)
    window.add_pictures([empty])
    assert (
        window.said[-1]
        == "The folder Empty has no pictures, PDFs or Kurzweil documents Scan can read."
    )
    window.add_pictures([empty / "a.docx"])
    assert window.said[-1] == "Those are not pictures, PDFs or Kurzweil documents Scan can read."


def test_a_mix_of_pictures_and_a_document_says_what_was_skipped(tmp_path):
    one = picture(tmp_path / "one.png")
    window = Window(tmp_path)
    window.add_pictures([one, tmp_path / "letter.docx"], "by drop")
    assert (
        window.said[-1] == "Added 1 page by drop. "
        "1 file was not a picture, PDF or Kurzweil document and was skipped."
    )


def test_import_completion_reports_success_and_expansion_failure(tmp_path, monkeypatch):
    one = picture(tmp_path / "one.png")
    window = Window(tmp_path)
    outcomes = []
    assert window.add_pictures([one], completed=outcomes.append)
    assert outcomes == [True]

    def fail(*_args):
        raise ValueError("Cannot expand document")

    monkeypatch.setattr(scan_inbox, "expand", fail)
    assert window.add_pictures([one], completed=outcomes.append)
    assert outcomes == [True, False]
    assert window.said[-1] == "Cannot expand document"


def test_plain_text_file_is_imported_without_ocr(tmp_path):
    source = tmp_path / "notes.md"
    source.write_text("First paragraph.\n\nSecond paragraph.", encoding="utf-8")
    window = Window(tmp_path)

    assert window.add_pictures([source], read=False)
    assert len(window.pages) == 1
    assert window.pages[0].corrected == "First paragraph.\n\nSecond paragraph."
    assert window.pages[0].attempted
    assert "text file" in " ".join(window.pages[0].notes)


def test_quill_scan_session_import_preserves_pages_and_metadata(tmp_path):
    from quill.io.scanning.document import ScanPage
    from quill.io.scanning.session import write_session

    package = tmp_path / "source.qscan"
    image = picture(tmp_path / "source-page.png")
    page = ScanPage(image, original="original", corrected="corrected")
    page.metadata = {"category": "Letters"}
    write_session(package, [page], 0)

    window = Window(tmp_path)
    assert window.add_pictures([package], read=False)
    assert len(window.pages) == 1
    imported = window.pages[0]
    assert imported.corrected == "corrected"
    assert imported.original == "original"
    assert imported.metadata == {"category": "Letters"}
    assert imported.page_id != page.page_id
    assert any("QUILL Scan session" in note for note in imported.notes)


def test_multipage_tiff_is_split_without_touching_source(tmp_path):
    source = tmp_path / "two-pages.tiff"
    first = Image.new("L", (20, 30), 255)
    second = Image.new("L", (20, 30), 0)
    first.save(source, save_all=True, append_images=[second])
    before = source.read_bytes()
    window = Window(tmp_path)

    assert window.add_pictures([source], read=False)
    assert len(window.pages) == 2
    assert source.read_bytes() == before
    assert [page.acquired.file_name for page in window.pages] == [
        "two-pages.tiff, image 1",
        "two-pages.tiff, image 2",
    ]


def test_16_bit_picture_is_scaled_to_8_bit_for_storage(tmp_path):
    source = tmp_path / "deep.png"
    image = Image.new("I;16", (2, 2))
    image.putpixel((0, 0), 32768)
    image.save(source)
    window = Window(tmp_path)

    assert window.add_pictures([source], read=False)
    with Image.open(window.pages[0].image) as stored:
        assert stored.mode in ("L", "1")


def test_import_completion_reports_document_limit(tmp_path, monkeypatch):
    one = picture(tmp_path / "one.png")
    window = Window(tmp_path)
    monkeypatch.setattr(scan_inbox, "MAX_PAGES", 0)
    outcomes = []
    assert window.add_pictures([one], completed=outcomes.append)
    assert outcomes == [False]
    assert not window.pages
    assert "limit" in window.said[-1]


def test_import_completion_reports_partial_failure_and_cancel(tmp_path, monkeypatch):
    one = picture(tmp_path / "one.png")
    two = picture(tmp_path / "two.png")
    window = Window(tmp_path)
    original_import = scan_inbox.import_image
    outcomes, legacy_callbacks = [], []

    def fail_second(source, destination, available):
        if Path(source) == two:
            raise ValueError("Cannot read page")
        return original_import(source, destination, available)

    monkeypatch.setattr(scan_inbox, "import_image", fail_second)
    window.add_pictures([one, two], completed=outcomes.append)
    assert outcomes == [False] and len(window.pages) == 1
    assert "Cannot read page" in window.said[-1]

    def cancel_after_page(source, destination, available):
        result = original_import(source, destination, available)
        window.ocr_cancel.set()
        return result

    monkeypatch.setattr(scan_inbox, "import_image", cancel_after_page)
    window.add_pictures(
        [one, two], then=lambda: legacy_callbacks.append(True), completed=outcomes.append
    )
    assert outcomes == [False, False] and len(window.pages) == 2
    assert legacy_callbacks == [True]


def test_separate_folder_command_saves_and_presents_results(wx_app, tmp_path, monkeypatch):
    import wx

    source, output = tmp_path / "source", tmp_path / "output"
    source.mkdir()
    output.mkdir()
    picture(source / "one.png")
    picture(source / "nested" / "two.png")
    store = tmp_path / "work"
    store.mkdir()
    paths = iter((source, output))
    dialogs = []

    class DirDialog:
        def __init__(self, *_args, **_kwargs):
            self.path = next(paths)

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            pass

        def GetPath(self):  # noqa: N802 - wx's name
            return str(self.path)

    def show(dialog, title):
        if isinstance(dialog, DirDialog):
            return wx.ID_OK
        dialogs.append((
            title,
            [child.GetValue() for child in dialog.GetChildren() if isinstance(child, wx.TextCtrl)],
        ))
        return wx.ID_CANCEL

    class Frame(scan_inbox.ScanInbox, wx.Frame):
        def __init__(self):
            wx.Frame.__init__(self, None)
            self.busy = False
            self.closed = False
            self.ocr_cancel = None
            self.storage = SimpleNamespace(name=str(store))
            self.messages = []
            self.worker = inline

        def say(self, message):
            self.messages.append(message)

        def finish(self, message):
            self.busy = False
            self.messages.append(message)

    monkeypatch.setattr(wx, "DirDialog", DirDialog)
    monkeypatch.setattr(wx, "MessageBox", lambda *_args: wx.NO)
    patch_call_after(monkeypatch)
    monkeypatch.setattr(scan_inbox, "show_modal_dialog", show)
    frame = Frame()
    try:
        frame.folder_documents()
        assert (output / "one.qscan").is_file()
        assert not (output / "two.qscan").exists()
        assert frame.messages[-1] == "1 saved, 0 failed, 0 skipped."
        assert dialogs[0][0] == "Separate document import results"
        assert "one.qscan" in dialogs[0][1][0]
        assert frame.ocr_cancel is None and not frame.busy
    finally:
        frame.Destroy()


def test_the_question_is_yes_no_cancel_defaulting_to_no_with_the_box_unticked(monkeypatch):
    import wx

    made = {}

    class Box:
        def __init__(self, parent, message, title, style):
            made.update(message=message, title=title, style=style)

        def ShowCheckBox(self, label, checked):  # noqa: N802 - wx's name
            made["box"] = (label, checked)

        def IsCheckBoxChecked(self):  # noqa: N802 - wx's name
            return True

        def Destroy(self):  # noqa: N802 - wx's name
            made["destroyed"] = True

    monkeypatch.setattr(wx, "RichMessageDialog", Box)
    include, keep = scan_folders.ask_subfolders(None, "Letters", show=lambda box, title: wx.ID_NO)
    assert (include, keep) == (False, True)
    assert made["style"] & wx.NO_DEFAULT and made["style"] & wx.CANCEL
    assert made["box"] == ("&Do not ask again", False) and made["destroyed"]
    assert made["message"].startswith("Letters has folders inside it with files Scan can read too.")
    with pytest.raises(scan_folders.Cancelled):
        scan_folders.ask_subfolders(None, "Letters", show=lambda box, title: wx.ID_CANCEL)
