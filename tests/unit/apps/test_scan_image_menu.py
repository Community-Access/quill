"""QUILL Scan's Image menu commands, each called the way its row calls it (wv.md).

Flip and Straighten make a new working copy through the same path as Clean up
image; Undo image change takes back the newest picture change, rotations
included, and keeps Ctrl+Z's arrangement history in step; Revert to original
image asks first, never touches the original scan, and reads the page again.
"""

from concurrent.futures import Future

import pytest
import wx
from PIL import Image

from quill.apps import scan_image_cleanup, scan_image_menu
from quill.apps.scan_assembly import AssemblyCommands
from quill.apps.scan_image_menu import IMAGE_KEYS, MAX_IMAGE_STEPS, REVERT_QUESTION
from quill.io.scanning.document import ScanPage
from tests.wx_session import patch_call_after


@pytest.fixture(autouse=True)
def immediate_call_after(monkeypatch):
    patch_call_after(monkeypatch)


class Window(AssemblyCommands):
    def __init__(self, page, tmp_path):
        self.pages = [page]
        self.current = page
        self.tmp_path = tmp_path
        self.busy = False
        self.closed = False
        self.unsaved = False
        self.move_history = ()
        self.messages = []
        self.read_again = []
        self.made = 0

    def new_capture_record(self):
        self.made += 1
        return ScanPage(self.tmp_path / f"working-{self.made}.png")

    def say(self, message):
        self.messages.append(message)

    def finish(self, message):
        self.busy = False
        self.messages.append(message)

    def redraw_pages(self, page):
        self.current = page

    def update(self):
        pass

    def worker(self, task, callback):
        result = Future()
        try:
            result.set_result(task())
        except Exception as error:  # noqa: BLE001 - handed to the callback, as the pool does
            result.set_exception(error)
        callback(result)

    def recognize_page(self, record, retry=False, **_kwargs):
        self.read_again.append((record, retry))

    def turn_page(self, action):
        self.current.orient(action)
        self.say(f"Working copy rotated {self.current.turns * 90} degrees clockwise from original.")


def scanned(tmp_path):
    source = tmp_path / "scan.png"
    image = Image.new("RGB", (40, 30), "white")
    image.putpixel((2, 3), (0, 0, 0))
    image.save(source)
    return ScanPage(source, original="Text", corrected="Text")


def test_flip_horizontal_makes_a_mirrored_working_copy_and_keeps_the_scan(tmp_path):
    page = scanned(tmp_path)
    original = page.image.read_bytes()
    window = Window(page, tmp_path)
    window.flip_image("horizontal")
    assert page.replacement is not None
    with Image.open(page.replacement) as flipped:
        assert flipped.getpixel((37, 3)) == (0, 0, 0)
    assert page.image.read_bytes() == original
    assert window.messages[-1].startswith("Picture flipped horizontally.")
    assert window.move_history  # Ctrl+Z still reaches it, as for every picture change


def test_flip_vertical_then_undo_image_change_restores_the_previous_picture(tmp_path):
    page = scanned(tmp_path)
    window = Window(page, tmp_path)
    window.flip_image("vertical")
    assert page.replacement is not None
    window.undo_image_change()
    assert page.replacement is None
    assert window.messages[-1] == "Previous working image restored. Editor text retained."
    # Taken off Ctrl+Z's history too, so the same change is never undone twice.
    assert window.move_history == ()


def test_straighten_asks_for_deskew_only(tmp_path, monkeypatch):
    page = scanned(tmp_path)
    window = Window(page, tmp_path)
    chosen = []
    monkeypatch.setattr(
        Window, "correct_working_image", lambda self, p, options, done=None: chosen.append(options)
    )
    window.straighten()
    assert chosen and chosen[0].deskew and chosen[0].inversion == "off"
    assert not chosen[0].content_crop and not chosen[0].flip


def test_undo_image_change_takes_back_changes_newest_first_including_rotation(tmp_path):
    page = scanned(tmp_path)
    window = Window(page, tmp_path)
    window.rotate_image("right")
    window.flip_image("horizontal")
    assert page.turns == 0 and page.replacement is not None
    window.undo_image_change()  # the flip
    assert page.replacement is None and page.turns == 1
    window.undo_image_change()  # the rotation
    assert page.turns == 0
    window.undo_image_change()
    assert window.messages[-1] == (
        "This page's picture has not changed, so there is nothing to undo."
    )


def test_ctrl_z_after_a_flip_also_clears_it_from_the_image_history(tmp_path):
    page = scanned(tmp_path)
    window = Window(page, tmp_path)
    window.flip_image("horizontal")
    window.undo_page_move()  # Ctrl+Z outside the text box
    assert page.replacement is None
    assert not window.image_change_to_undo(page)


def test_the_history_is_bounded(tmp_path):
    page = scanned(tmp_path)
    window = Window(page, tmp_path)
    for _ in range(MAX_IMAGE_STEPS + 5):
        window.rotate_image("right")
    assert len(window.image_steps[page.page_id]) == MAX_IMAGE_STEPS


def test_revert_asks_first_and_no_keeps_everything(tmp_path, monkeypatch):
    page = scanned(tmp_path)
    window = Window(page, tmp_path)
    window.flip_image("horizontal")
    working = page.replacement
    asked = []

    def answer(message, caption, style, parent):
        asked.append((message, caption, style & wx.NO_DEFAULT))
        return wx.NO

    monkeypatch.setattr(scan_image_menu, "show_message_box", answer)
    window.revert_to_original()
    assert asked == [(REVERT_QUESTION, "Revert to original image", wx.NO_DEFAULT)]
    assert page.replacement == working and window.read_again == []


def test_revert_yes_restores_the_scan_reads_again_and_is_undoable(tmp_path, monkeypatch):
    page = scanned(tmp_path)
    original = page.image.read_bytes()
    window = Window(page, tmp_path)
    window.rotate_image("left")
    window.flip_image("vertical")
    working = page.replacement
    monkeypatch.setattr(scan_image_menu, "show_message_box", lambda *_args: wx.YES)
    window.revert_to_original()
    assert page.replacement is None and page.turns == 0 and page.history == ()
    assert page.image.read_bytes() == original
    assert window.read_again == [(page, True)]
    assert page.corrected == "Text"  # the text stays; the new reading waits beside edits
    window.undo_image_change()
    assert page.replacement == working


def test_revert_on_an_unchanged_page_says_so_without_asking(tmp_path, monkeypatch):
    page = scanned(tmp_path)
    window = Window(page, tmp_path)
    monkeypatch.setattr(
        scan_image_menu,
        "show_message_box",
        lambda *_args: pytest.fail("nothing to revert, nothing to ask"),
    )
    window.revert_to_original()
    assert window.messages == ["This page already shows the image as scanned."]


def test_crop_chooser_routes_each_way(tmp_path, monkeypatch):
    page = scanned(tmp_path)
    window = Window(page, tmp_path)
    calls = []
    monkeypatch.setattr(
        Window,
        "correct_working_image",
        lambda self, p, options, done=None: calls.append(("auto", options.content_crop)),
    )
    monkeypatch.setattr(Window, "estimate_page_margins", lambda self: calls.append("estimate"))
    monkeypatch.setattr(Window, "crop_side", lambda self, *a: calls.append("percent"))

    class Chooser:
        selection = 0

        def __init__(self, *_args):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            return False

        def SetHelpText(self, text):  # noqa: N802 - wx's name
            self.help = text

        def GetSelection(self):  # noqa: N802 - wx's name
            return Chooser.selection

    monkeypatch.setattr(scan_image_cleanup.wx, "SingleChoiceDialog", Chooser)
    monkeypatch.setattr(scan_image_cleanup, "show_modal_dialog", lambda *_a: wx.ID_OK)
    for Chooser.selection in (0, 1, 2):
        window.choose_crop()
    assert calls == [("auto", True), "estimate", "percent"]
    monkeypatch.setattr(scan_image_cleanup, "show_modal_dialog", lambda *_a: wx.ID_CANCEL)
    window.choose_crop()
    assert len(calls) == 3


def test_every_image_row_reaches_its_handler(tmp_path, monkeypatch):
    page = scanned(tmp_path)
    window = Window(page, tmp_path)
    reached = []
    for name in (
        "choose_crop",
        "straighten",
        "correct_image",
        "split_book_spread",
        "undo_image_change",
        "revert_to_original",
    ):
        monkeypatch.setattr(Window, name, lambda self, n=name: reached.append(n), raising=False)
    monkeypatch.setattr(Window, "rotate_image", lambda self, a: reached.append(a))
    monkeypatch.setattr(Window, "flip_image", lambda self, a: reached.append(a))
    monkeypatch.setattr(Window, "assembly_import", lambda self, r: reached.append(("import", r)))
    rows = [row for row in window.image_menu_rows() if row is not None]
    assert [key for key, _label, _action in rows] == list(IMAGE_KEYS)
    for _key, label, action in rows:
        assert "\t" in label, f"{label!r} has no key of its own (wv.md Q2)"
        action()
    assert reached == [
        "choose_crop",
        "straighten",
        "left",
        "right",
        "half",
        "horizontal",
        "vertical",
        "correct_image",
        "split_book_spread",
        ("import", True),
        "undo_image_change",
        "revert_to_original",
    ]


def test_image_states_follow_the_page(tmp_path):
    page = scanned(tmp_path)
    window = Window(page, tmp_path)
    states = window.image_states()
    assert states["flip_horizontal"] and not states["undo_image"] and not states["revert_image"]
    window.rotate_image("right")
    states = window.image_states()
    assert states["undo_image"] and states["revert_image"]
    window.busy = True
    assert not any(window.image_states().values())
