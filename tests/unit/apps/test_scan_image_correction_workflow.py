from concurrent.futures import Future
from copy import deepcopy
from dataclasses import replace
from json import loads
from zipfile import ZipFile

import pytest
import wx
from PIL import Image

from quill.apps.scan_arrivals import page_information, page_row
from quill.apps.scan_assembly import AssemblyCommands
from quill.io.scanning.attempts import ScanRecognition, ScanRecognitionLine
from quill.io.scanning.checkpoint import Checkpoint, restore
from quill.io.scanning.document import ScanPage, WorkingImageUndo
from quill.io.scanning.geometry import reading_line_location, working_geometry
from quill.io.scanning.image_correction import CorrectionOptions
from quill.io.scanning.inbox import review_state
from quill.io.scanning.session import read_session, write_session
from quill.io.scanning.working_page import page_facts
from tests.wx_session import patch_call_after


@pytest.fixture(autouse=True)
def immediate_call_after(monkeypatch):
    patch_call_after(monkeypatch)


class Window(AssemblyCommands):
    def __init__(self, page, target):
        self.pages = [page]
        self.current = page
        self.target = target
        self.busy = False
        self.closed = False
        self.unsaved = False
        self.move_history = ()
        self.messages = []

    def new_capture_record(self):
        return ScanPage(self.target)

    def say(self, message):
        self.messages.append(message)

    def finish(self, message):
        self.busy = False
        self.messages.append(message)

    def redraw_pages(self, page):
        self.current = page
        self.unsaved = True

    def update(self):
        pass

    def worker(self, task, callback):
        self.task, self.callback = task, callback


def picture(path, size):
    Image.new("RGB", size, "white").save(path)


def reading():
    return ScanRecognition(
        "test",
        "test",
        "original OCR",
        lines=(ScanRecognitionLine("original OCR", 80, (2, 3, 10, 12)),),
    )


def test_progress_is_not_announced_after_correction_finishes(tmp_path, monkeypatch):
    callbacks = []
    patch_call_after(
        monkeypatch,
        lambda function, *args, **kwargs: callbacks.append(lambda: function(*args, **kwargs)),
    )
    source, target = tmp_path / "source.png", tmp_path / "corrected.png"
    picture(source, (20, 20))
    page = ScanPage(source)
    window = Window(page, target)
    window.correct_working_image(page, CorrectionOptions(inversion="off", grayscale=True))
    result = Future()
    result.set_result(window.task())
    assert callbacks
    callbacks[0]()
    assert window.messages[-1] == "Converting the image to grayscale."
    window.ocr_cancel.set()
    before_cancelled_callback = window.messages[:]
    callbacks[-1]()
    assert window.messages == before_cancelled_callback
    window.ocr_cancel.clear()
    window.callback(result)
    messages = window.messages[:]
    for callback in callbacks:
        callback()
    assert window.messages == messages


def test_correction_snapshot_reopens_then_undo_restores_image_and_ocr(tmp_path):
    source, previous, corrected = (tmp_path / name for name in ("source.png", "old.png", "new.png"))
    picture(source, (80, 60))
    picture(previous, (50, 40))
    old_reading = reading()
    page = ScanPage(
        source,
        original="original OCR",
        corrected="my edits",
        edited=True,
        replacement=previous,
        turns=1,
        history=(0, 3),
        attempted=True,
        reading=old_reading,
        comparison=[old_reading],
        summary="Old summary",
        notes=("Old note",),
    )
    window = Window(page, corrected)
    window.correct_working_image(page, CorrectionOptions(inversion="off", threshold="auto"))
    result = Future()
    result.set_result(window.task())
    window.callback(result)
    assert page.corrected == "my edits"
    assert page.original == "original OCR"
    assert page.reading is None and not page.comparison
    assert not page.summary and not page.notes
    assert page.text_image_stale
    assert "previous" in page_facts(page)
    assert "previous" in page_information(page, 1)
    assert "previous" in page_row(page, 1, ["status"])
    assert "previous" in review_state(page)
    with Image.open(page.working_source) as image:
        assert image.size == (40, 50)

    session = tmp_path / "session.qscan"
    write_session(session, [page], 0)
    with ZipFile(session) as archive:
        assert loads(archive.read("document.json"))["version"] == 2
        assert "undo/0.png" in archive.namelist()
    folder = tmp_path / "opened"
    folder.mkdir()
    reopened = read_session(session, folder)[0][0]
    assert reopened.corrected == "my edits"
    assert not reopened.summary and not reopened.notes
    assert reopened.text_image_stale
    assert reopened.reading is None and not reopened.comparison
    assert reopened.image_undo.reading == old_reading
    assert reopened.image_undo.comparison == (old_reading,)

    resumed = Window(reopened, tmp_path / "unused.png")
    resumed.undo_page_move()
    assert reopened.turns == 1 and reopened.history == (0, 3)
    assert reopened.reading == old_reading and reopened.comparison == [old_reading]
    assert reopened.reading.lines[0].bounds == (2, 3, 10, 12)
    assert reopened.corrected == "my edits"
    assert reopened.summary == "Old summary" and reopened.notes == ("Old note",)
    assert not reopened.text_image_stale
    assert reopened.image_undo is None
    with Image.open(reopened.working_source) as image:
        assert image.size == (50, 40)
    saved_undo = tmp_path / "restored.qscan"
    write_session(saved_undo, [reopened], 0)
    second_folder = tmp_path / "opened-again"
    second_folder.mkdir()
    restored = read_session(saved_undo, second_folder)[0][0]
    assert restored.turns == 1 and restored.reading == old_reading
    assert restored.corrected == "my edits"


def test_undo_keeps_later_edits_and_marks_them_as_not_matching_restored_image(tmp_path):
    source, target = tmp_path / "source.png", tmp_path / "new.png"
    picture(source, (30, 20))
    page = ScanPage(
        source, original="old OCR", corrected="old OCR", attempted=True, reading=reading()
    )
    window = Window(page, target)
    window.correct_working_image(page, CorrectionOptions(inversion="off", grayscale=True))
    result = Future()
    result.set_result(window.task())
    window.callback(result)
    page.corrected = "newer reading or edits"
    window.undo_page_move()
    assert page.corrected == "newer reading or edits"
    assert page.text_image_stale
    assert page.reading == reading()


def test_cancel_after_worker_finishes_does_not_replace_image_or_text(tmp_path):
    source, previous, target = (tmp_path / name for name in ("source.png", "old.png", "new.png"))
    picture(source, (30, 20))
    old_reading = reading()
    page = ScanPage(
        source,
        original="original OCR",
        corrected="my edits",
        edited=True,
        attempted=True,
        reading=old_reading,
    )
    window = Window(page, previous)
    window.correct_working_image(page, CorrectionOptions(inversion="off", grayscale=True))
    initial = Future()
    initial.set_result(window.task())
    window.callback(initial)
    prior_undo, prior_history = page.image_undo, window.move_history
    assert prior_undo is not None
    window.target = target
    window.correct_working_image(page, CorrectionOptions(inversion="off", grayscale=True))
    future = Future()
    future.set_result(window.task())
    assert target.exists()
    window.ocr_cancel.set()
    window.callback(future)
    assert not target.exists()
    assert page.working_source == previous
    assert page.corrected == "my edits" and page.reading is None
    assert page.image_undo is prior_undo and window.move_history == prior_history
    assert prior_undo.reading == old_reading
    assert not window.busy and window.ocr_cancel is None
    assert "stopped" in window.messages[-1]


def test_output_collision_is_reported_without_deleting_existing_file(tmp_path):
    source, target = tmp_path / "source.png", tmp_path / "existing.png"
    picture(source, (30, 20))
    target.write_bytes(b"existing file")
    page = ScanPage(source, corrected="my edits")
    window = Window(page, target)
    window.correct_working_image(page, CorrectionOptions(inversion="off", grayscale=True))
    future = Future()
    try:
        future.set_result(window.task())
    except Exception as error:
        future.set_exception(error)
    window.callback(future)
    assert target.read_bytes() == b"existing file"
    assert page.working_source == source and page.corrected == "my edits"
    assert "failed" in window.messages[-1]


def test_same_size_source_change_during_correction_discards_output(tmp_path, monkeypatch):
    from quill.io.scanning import image_correction

    source, target = tmp_path / "source.png", tmp_path / "new.png"
    picture(source, (30, 20))
    page = ScanPage(source, corrected="my edits", edited=True)
    window = Window(page, target)
    apply = image_correction.apply_correction

    def change_after_processing(*args, **kwargs):
        steps = apply(*args, **kwargs)
        Image.new("RGB", (30, 20), "black").save(source)
        return steps

    monkeypatch.setattr(image_correction, "apply_correction", change_after_processing)
    window.correct_working_image(page, CorrectionOptions(inversion="off", grayscale=True))
    future = Future()
    try:
        future.set_result(window.task())
    except ValueError as error:
        future.set_exception(error)
    window.callback(future)
    assert not target.exists()
    assert page.replacement is None and page.corrected == "my edits"
    assert "changed during correction" in window.messages[-1]


def test_geometry_and_ocr_coordinates_survive_session_and_undo(tmp_path):
    source = tmp_path / "source.png"
    picture(source, (80, 60))
    page = ScanPage(source, original="hello", corrected="hello", attempted=True, turns=1)
    window = Window(page, tmp_path / "first.png")

    def apply(options):
        window.correct_working_image(page, options)
        future = Future()
        future.set_result(window.task())
        window.callback(future)

    apply(CorrectionOptions(inversion="off", grayscale=True))
    prior_geometry = working_geometry(page)
    assert prior_geometry is not None
    old_reading = ScanRecognition(
        "test",
        "test",
        "hello",
        lines=(ScanRecognitionLine("hello", 80, (10, 5, 20, 15)),),
        geometry=prior_geometry,
    )
    page.reading, page.text_image_stale = old_reading, False
    expected_original = reading_line_location(page, 0, original=True)
    assert expected_original is not None

    window.target = tmp_path / "second.png"
    apply(CorrectionOptions(inversion="off", contrast=True))
    page.reading = replace(old_reading, geometry=working_geometry(page))
    page.text_image_stale = False
    page.turns = 2
    expected_current = reading_line_location(page, 0)
    session = tmp_path / "geometry.qscan"
    write_session(session, [page], 0)
    with ZipFile(session) as archive:
        assert loads(archive.read("document.json"))["version"] == 3
    folder = tmp_path / "reopen"
    folder.mkdir()
    restored = read_session(session, folder)[0][0]
    assert reading_line_location(restored, 0, original=True) == expected_original
    assert reading_line_location(restored, 0) == expected_current

    resumed = Window(restored, tmp_path / "unused.png")
    resumed.undo_page_move()
    assert restored.reading == old_reading
    assert restored.geometry == prior_geometry
    assert reading_line_location(restored, 0, original=True) == expected_original
    assert restored.corrected == "hello"


def test_geometry_and_ocr_coordinates_survive_checkpoint_and_undo(tmp_path):
    source = tmp_path / "source.png"
    picture(source, (80, 60))
    page = ScanPage(source, original="hello", corrected="hello", attempted=True, turns=1)
    geometry = working_geometry(page)
    page.reading = ScanRecognition(
        "test",
        "test",
        "hello",
        lines=(ScanRecognitionLine("hello", 80, (10, 5, 20, 15)),),
        geometry=geometry,
    )
    expected = reading_line_location(page, 0, original=True)
    assert expected is not None
    window = Window(page, tmp_path / "corrected.png")
    window.correct_working_image(page, CorrectionOptions(inversion="off", grayscale=True))
    future = Future()
    future.set_result(window.task())
    window.callback(future)
    owner = Checkpoint(tmp_path / "recovery")
    owner.write([page], 0)
    folder = tmp_path / "recovered"
    folder.mkdir()
    recovered, _ = restore(owner.path, folder)
    owner.close()
    page = recovered[0]
    assert page.reading is None and page.text_image_stale
    Window(page, tmp_path / "unused.png").undo_page_move()
    assert reading_line_location(page, 0, original=True) == expected


def test_percentage_crop_records_working_geometry_and_undo(tmp_path, monkeypatch):

    from quill.apps import scan_assembly

    source = tmp_path / "source.png"
    picture(source, (100, 80))
    page = ScanPage(source, turns=1, original="text", corrected="edit", edited=True)
    window = Window(page, tmp_path / "cropped.png")

    class CropDialog:
        def __init__(self, *_args, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def GetValue(self):
            return "10 20 0 0"

    monkeypatch.setattr(scan_assembly.wx, "TextEntryDialog", CropDialog)
    monkeypatch.setattr(scan_assembly, "show_modal_dialog", lambda *_args: wx.ID_OK)
    window.crop_side()
    result = Future()
    result.set_result(window.task())
    window.callback(result)
    geometry = working_geometry(page)
    assert geometry is not None
    assert geometry.point((30, 40)) == (32, 10)
    assert page.corrected == "edit"
    window.undo_page_move()
    assert page.turns == 1
    assert page.replacement is None and page.geometry is None
    assert page.corrected == "edit"


def test_correction_does_not_overwrite_a_changed_working_image(tmp_path):
    source, replacement, target = (
        tmp_path / name for name in ("source.png", "other.png", "new.png")
    )
    picture(source, (30, 20))
    picture(replacement, (25, 20))
    page = ScanPage(source)
    window = Window(page, target)
    window.correct_working_image(page, CorrectionOptions(inversion="off", grayscale=True))
    result = Future()
    result.set_result(window.task())
    page.replacement = replacement
    window.callback(result)
    assert page.working_source == replacement
    assert not target.exists()
    assert "not applied" in window.messages[-1]


def test_failure_leaves_page_and_undo_unchanged(tmp_path):
    source = tmp_path / "source.png"
    page = ScanPage(source, corrected="my text", edited=True)
    window = Window(page, tmp_path / "new.png")
    window.correct_working_image(page, CorrectionOptions())
    result = Future()
    result.set_exception(ValueError("Could not read"))
    window.callback(result)
    assert page.working_source == source and page.image_undo is None
    assert page.corrected == "my text" and not page.text_image_stale
    assert "Prior image retained" in window.messages[-1]


def test_dialog_defaults_cancel_and_auto_threshold(wx_app, monkeypatch, tmp_path):

    from quill.apps import scan_image_cleanup as scan_assembly

    class DialogWindow(AssemblyCommands, wx.Frame):
        def __init__(self):
            wx.Frame.__init__(self, None)
            self.current = ScanPage(tmp_path / "source.png")
            self.busy = False
            self.chosen = None

        def correct_working_image(self, page, options):
            self.chosen = (page, options)

    frame = DialogWindow()
    try:

        def cancel(dialog, _title):
            choices = [item for item in dialog.GetChildren() if isinstance(item, wx.Choice)]
            assert [choice.GetSelection() for choice in choices] == [0, 0, 0]
            # The preset comes first, before the controls it fills in (wv.md review).
            assert choices[0].GetName() == "Clean-up preset"
            choices = choices[1:]
            assert choices[0].GetString(0) == "Do not invert"
            assert choices[1].GetString(0) == "Off"
            assert choices[1].GetString(1) == "Automatic threshold (Otsu)"
            assert choices[1].GetString(2) == "Manual threshold"
            assert choices[1].GetString(3) == "Automatic local threshold"
            return wx.ID_CANCEL

        monkeypatch.setattr(scan_assembly, "show_modal_dialog", cancel)
        frame.correct_image()
        assert frame.chosen is None

        def apply_auto(dialog, _title):
            choices = [item for item in dialog.GetChildren() if isinstance(item, wx.Choice)]
            choices[2].SetSelection(1)  # preset, inversion, black and white
            return wx.ID_OK

        monkeypatch.setattr(scan_assembly, "show_modal_dialog", apply_auto)
        frame.correct_image()
        assert frame.chosen[1].threshold == "auto"
        assert frame.chosen[1].inversion == "off"

        def apply_local(dialog, _title):
            choices = [item for item in dialog.GetChildren() if isinstance(item, wx.Choice)]
            choices[2].SetSelection(3)
            return wx.ID_OK

        monkeypatch.setattr(scan_assembly, "show_modal_dialog", apply_local)
        frame.correct_image()
        assert frame.chosen[1].threshold == "local"

        for selected, expected in (
            (1, CorrectionOptions(grayscale=True, inversion="off", contrast=True)),
            (2, CorrectionOptions(grayscale=True, inversion="off", threshold="local")),
            (3, CorrectionOptions(inversion="off", deskew=True)),
        ):

            def apply_preset(dialog, _title, selected=selected):
                choices = [item for item in dialog.GetChildren() if isinstance(item, wx.Choice)]
                controls = [item for item in dialog.GetChildren() if isinstance(item, wx.CheckBox)]
                controls[-1].SetValue(True)
                choices[1].SetSelection(2)  # inversion; the preset is choices[0]
                choices[0].SetSelection(selected)
                event = wx.CommandEvent(wx.EVT_CHOICE.typeId, choices[0].GetId())
                choices[0].GetEventHandler().ProcessEvent(event)
                assert choices[1].GetSelection() == 0 and not controls[-1].GetValue()
                return wx.ID_OK

            monkeypatch.setattr(scan_assembly, "show_modal_dialog", apply_preset)
            frame.correct_image()
            assert frame.chosen[1] == expected
    finally:
        frame.Destroy()


def test_apply_without_corrections_leaves_working_page_and_files_untouched(
    wx_app, monkeypatch, tmp_path
):

    from quill.apps import scan_image_cleanup as scan_assembly

    source, replacement = tmp_path / "source.png", tmp_path / "working.png"
    picture(source, (80, 60))
    picture(replacement, (50, 40))
    original_reading = reading()
    undo = WorkingImageUndo(
        replacement=None,
        turns=2,
        history=(1,),
        candidate="prior candidate",
        import_evidence="evidence",
        problem="",
        original="original OCR",
        corrected="my edits",
        attempted=True,
        reading=original_reading,
        comparison=(original_reading,),
        text_image_stale=False,
        summary="summary",
        notes=("note",),
    )
    page = ScanPage(
        source,
        original="original OCR",
        corrected="my edits",
        edited=True,
        replacement=replacement,
        turns=1,
        history=(0, 3),
        attempted=True,
        reading=original_reading,
        comparison=[original_reading],
        image_undo=undo,
    )
    before = deepcopy(page)
    files = {path.name: path.read_bytes() for path in tmp_path.iterdir() if path.is_file()}

    class DialogWindow(Window, wx.Frame):
        def __init__(self):
            wx.Frame.__init__(self, None)
            Window.__init__(self, page, tmp_path / "must-not-exist.png")
            self.move_history = (lambda: None,)

        def new_capture_record(self):
            raise AssertionError("No working file should be allocated")

    frame = DialogWindow()
    previous_history = frame.move_history
    try:

        def apply_without_options(dialog, _title):
            # A manual value is irrelevant while black-and-white remains Off.
            next(
                c
                for c in dialog.GetChildren()
                if isinstance(c, wx.SpinCtrl) and c.GetName() == "Manual threshold level"
            ).SetValue(200)
            return wx.ID_OK

        monkeypatch.setattr(scan_assembly, "show_modal_dialog", apply_without_options)
        frame.correct_image()
        assert page == before
        assert page.reading is original_reading and page.image_undo is undo
        assert frame.move_history is previous_history
        assert not frame.unsaved and not frame.busy
        assert not hasattr(frame, "task")
        assert frame.messages == ["No image corrections selected. The page is unchanged."]
        assert files == {
            path.name: path.read_bytes() for path in tmp_path.iterdir() if path.is_file()
        }
    finally:
        frame.Destroy()
