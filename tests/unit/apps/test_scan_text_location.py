from concurrent.futures import Future
from dataclasses import replace

from PIL import Image

from quill.apps import scan_proofread
from quill.apps.scan_proofread import ScanProofread, line_at_selection, original_line_description
from quill.io.scanning.attempts import ScanRecognition, ScanRecognitionLine
from quill.io.scanning.document import ScanPage
from quill.io.scanning.geometry import working_geometry


def recognized_page(tmp_path):
    source = tmp_path / "page.png"
    Image.new("RGB", (200, 100), "white").save(source)
    page = ScanPage(source, corrected="First line\nSecond line")
    page.reading = ScanRecognition(
        "test",
        "test",
        page.corrected,
        lines=(
            ScanRecognitionLine("First line", bounds=(20, 10, 100, 30)),
            ScanRecognitionLine("Second line", bounds=(40, 50, 180, 70)),
        ),
        geometry=working_geometry(page),
    )
    return page


def test_original_location_and_selection_must_be_unambiguous(tmp_path):
    page = recognized_page(tmp_path)
    assert original_line_description(page, 2, 5).startswith(
        "Original stored picture: 10 to 50 percent from the left, 10 to 30 percent from the top."
    )
    assert original_line_description(page, 2, 15) is None
    page.corrected = "Changed line\nSecond line"
    assert original_line_description(page, 2, 5) is None
    repeated = replace(
        page.reading,
        text="Same\nSame",
        lines=(ScanRecognitionLine("Same"), ScanRecognitionLine("Same")),
    )
    assert line_at_selection(repeated, repeated.text, 1, 1) is None


def test_image_change_invalidates_location_even_when_dimensions_match(tmp_path):
    page = recognized_page(tmp_path)
    Image.new("RGB", (200, 100), "black").save(page.image)
    assert original_line_description(page, 1, 1) is None


def test_location_result_does_not_move_selection_and_rejects_late_changes(tmp_path, monkeypatch):
    page = recognized_page(tmp_path)

    class Editor:
        selection = (2, 2)

        def GetValue(self):
            return page.corrected

        def GetSelection(self):
            return self.selection

    class Window(ScanProofread):
        def __init__(self):
            self.current = page
            self.pages = [page]
            self.editor = Editor()
            self.busy = False
            self.messages = []

        def say(self, message):
            self.messages.append(message)

        def worker(self, task, callback):
            self.task, self.callback = task, callback

    monkeypatch.setattr(scan_proofread, "text_index", lambda _editor, _text, position: position)
    window = Window()
    window.locate_text_on_picture()
    result = Future()
    result.set_result(window.task())
    window.callback(result)
    assert window.editor.selection == (2, 2)
    assert window.messages[-1].startswith("Original stored picture:")
    assert not window.busy

    window.locate_text_on_picture()
    result = Future()
    result.set_result(window.task())
    window.editor.selection = (3, 3)
    window.callback(result)
    assert "changed" in window.messages[-1]
    assert not window.busy


def test_location_does_not_use_editor_text_that_has_not_reached_the_page(tmp_path):
    page = recognized_page(tmp_path)

    class Editor:
        def GetValue(self):
            return "A different editor value"

    class Window(ScanProofread):
        current = page
        busy = False
        editor = Editor()

        def say(self, message):
            self.message = message

    window = Window()
    window.locate_text_on_picture()
    assert "changing" in window.message
    assert not window.busy
