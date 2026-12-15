"""File, New session (Ctrl+N): start again without closing QUILL Scan.

Asked for by a listener on 2026-12-14: "Is there a way to start a new scanning
session without closing the program?" These call the handler itself on a small
window that has Scan's real session and recovery code, with the file dialog,
the question and the checkpoint thread answered here. Synthetic pages only.
"""

import os
from concurrent.futures import Future
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from PIL import Image

from quill.apps import scan_recovery, scan_sessions
from quill.io.scanning import checkpoint
from quill.io.scanning.document import ScanPage
from quill.io.scanning.session import read_session

wx = pytest.importorskip("wx")


class Inline:
    """Runs checkpoint work at once, on the calling thread."""

    def __init__(self, **_options):
        pass

    def submit(self, task, *args):
        future = Future()
        try:
            future.set_result(task(*args))
        except Exception as error:  # noqa: BLE001 - delivered like the pool does
            future.set_exception(error)
        return future

    def shutdown(self, wait=False):
        pass


class Answers:
    """What the question and the Save dialog answer, and what was asked."""

    def __init__(self, tmp_path):
        self.question = wx.ID_CANCEL
        self.save_to = tmp_path / "saved" / "kept.qscan"
        self.save_dialog = wx.ID_OK
        self.asked = []
        self.extended = []
        self.styles = []
        self.labels = []

    def show(self, dialog, _label):
        if isinstance(dialog, wx.FileDialog):
            self.asked.append("file")
            if self.save_dialog == wx.ID_OK:
                self.save_to.parent.mkdir(exist_ok=True)
                dialog.SetPath(str(self.save_to))
            return self.save_dialog
        self.asked.append(dialog.GetMessage())
        self.extended.append(dialog.GetExtendedMessage())
        self.styles.append(dialog.GetMessageDialogStyle())
        self.labels.append((dialog.GetYesLabel(), dialog.GetNoLabel(), dialog.GetCancelLabel()))
        return self.question


@pytest.fixture
def answers(monkeypatch, tmp_path, wx_call_after):
    made = Answers(tmp_path)
    monkeypatch.setattr(scan_sessions, "show_modal_dialog", made.show)
    monkeypatch.setattr(scan_recovery, "ThreadPoolExecutor", Inline)
    wx_call_after()
    return made


@pytest.fixture
def window(wx_session_app, tmp_path, answers):
    class Window(scan_sessions.ScanSessions, scan_recovery.SessionRecovery, wx.Frame):
        def __init__(self):
            wx.Frame.__init__(self, None, title="QUILL Scan")
            self.settings_path = tmp_path / "settings" / "scanner.json"
            self.storage = TemporaryDirectory(prefix="quill-scan-test-")
            self.pages, self.current, self.move_history = [], None, ()
            self.busy = self.closed = self.unsaved = False
            self.said, self.updates = [], 0
            panel = wx.Panel(self)
            self.flatbed = wx.RadioButton(panel, label="Flatbed scanner", style=wx.RB_GROUP)
            self.source = type("Source", (), {"buttons": {"flatbed": self.flatbed}})()
            self.source.choice = "flatbed"
            self.page_list = wx.ListBox(panel)
            self.editor = wx.TextCtrl(panel, style=wx.TE_MULTILINE)
            self.start_recovery(tmp_path / "recovery")
            self.recovery_timer.Stop()

        def say(self, message):
            self.said.append(message)

        def finish(self, message):
            self.busy = False
            self.say(message)

        def update(self):
            self.updates += 1

        def confirm_discard(self):
            return True

        def save_dialog_defaults(self, _extension):
            return {}

        def remember_folder(self, _target):
            pass

        def select_page(self, index):
            self.current = self.pages[index]
            self.page_list.SetSelection(index)
            self.editor.ChangeValue(self.current.corrected)
            self.editor.SetEditable(True)

        def worker(self, task, callback):
            callback(Inline().submit(task))

        def fill(self, count=2, *, unsaved=True, picture=None):
            """Pages in Scan's own folder; *picture* is the person's own file."""
            for index in range(count):
                image = Path(self.storage.name) / f"capture-{index}.png"
                Image.new("RGB", (4 + index, 3), "white").save(image)
                source = str(picture) if picture and index == 0 else ""
                self.pages.append(ScanPage(image, corrected=f"edit {index}", source_file=source))
            self.page_list.SetItems([f"Page {i}" for i in range(1, count + 1)])
            self.select_page(0)
            self.move_history = (lambda: None,)
            self.find_origin, self.last_blank = ("somewhere",), object()
            self.SetTitle("QUILL Scan - something else")
            self.unsaved = unsaved
            return Path(self.storage.name)

    made = []

    def build():
        frame = Window()
        made.append(frame)
        return frame

    yield build
    for frame in made:
        frame.closed = True
        frame.end_recovery()
        frame.storage.cleanup()
        frame.Destroy()


def assert_cleared(frame, old_folder):
    assert frame.pages == [] and frame.current is None
    assert frame.page_list.GetCount() == 0
    assert frame.editor.GetValue() == "" and not frame.editor.IsEditable()
    assert frame.move_history == (), "the arrangement undo history starts again"
    assert frame.find_origin is None and frame.last_blank is None
    assert frame.GetTitle() == "QUILL Scan"
    assert not frame.unsaved and not frame.busy
    assert not old_folder.exists(), "Scan's own copies of the old pages are gone"
    assert Path(frame.storage.name).is_dir(), "and a fresh folder holds the new ones"


def test_cancel_keeps_everything(window, answers):
    frame = window()
    folder = frame.fill()
    frame.new_session()
    assert answers.asked == [scan_sessions.QUESTION]
    style = answers.styles[0]
    assert style & wx.CANCEL and style & wx.CANCEL_DEFAULT, "Enter and Escape change nothing"
    assert answers.labels == [("&Save", "Do&n't Save", "Cancel")]
    assert len(frame.pages) == 2 and frame.unsaved and folder.is_dir()
    assert frame.move_history and frame.editor.GetValue() == "edit 0"
    assert frame.said == [], "the dialog closing is all there is to hear"


def test_dont_save_clears_and_says_so_once(window, answers):
    answers.question = wx.ID_NO
    frame = window()
    folder = frame.fill()
    frame.new_session()
    assert_cleared(frame, folder)
    assert frame.said == [scan_sessions.NEW_SESSION]
    assert frame.FindFocus() in (frame.flatbed, None)  # None when the test runner is behind


def test_dont_save_keeps_a_copy_until_scan_closes(window, answers, tmp_path):
    answers.question = wx.ID_NO
    frame = window()
    frame.fill()
    frame.recovery_tick()
    old = frame.recovery.path
    frame.new_session()
    assert "Recover interrupted session" in answers.extended[0]
    assert old.is_file() and frame.recovery_set_aside == (old,)
    assert frame.recovery.path != old, "the new session has a checkpoint of its own"
    assert frame.recovery_found is not None and frame.recovery_found.path == old
    (tmp_path / "check").mkdir()
    restored, _current = checkpoint.restore(old, tmp_path / "check")
    assert [page.corrected for page in restored] == ["edit 0", "edit 1"]
    frame.end_recovery()
    assert not old.exists(), "a normal close removes it, as closing always has"


def test_the_recover_question_says_where_a_set_aside_copy_came_from(window, answers, monkeypatch):
    answers.question = wx.ID_NO
    frame = window()
    frame.fill()
    frame.new_session()  # never checkpointed yet: the copy is written now
    asked = []
    monkeypatch.setattr(
        scan_recovery, "show_message_box", lambda m, *_a: asked.append(m) or wx.CANCEL
    )
    frame.recover_session()
    assert asked[0].startswith("You started a new session without saving the pages from")
    assert frame.said[-1] == scan_recovery.LATER


def test_with_checkpoints_off_dont_save_keeps_nothing(window, answers, tmp_path):
    answers.question = wx.ID_NO
    frame = window()
    frame.recovery_keep = False
    folder = frame.fill()
    frame.new_session()
    assert "discards these pages" in answers.extended[0]
    assert_cleared(frame, folder)
    assert frame.recovery_set_aside == () and checkpoint.orphans(tmp_path / "recovery") == []


def test_save_writes_the_session_then_clears(window, answers):
    answers.question = wx.ID_YES
    frame = window()
    folder = frame.fill()
    frame.recovery_tick()
    old = frame.recovery.path
    frame.new_session()
    assert answers.asked == [scan_sessions.QUESTION, "file"]
    (answers.save_to.parent / "open").mkdir()
    pages, _selected = read_session(answers.save_to, answers.save_to.parent / "open")
    assert [page.corrected for page in pages] == ["edit 0", "edit 1"]
    assert_cleared(frame, folder)
    assert frame.said[-1] == scan_sessions.SAVED_NEW
    assert not old.exists() and frame.recovery_set_aside == (), "saved work leaves no copy"


def test_a_cancelled_save_clears_nothing(window, answers):
    answers.question, answers.save_dialog = wx.ID_YES, wx.ID_CANCEL
    frame = window()
    folder = frame.fill()
    frame.new_session()
    assert len(frame.pages) == 2 and frame.unsaved and folder.is_dir()
    assert frame.move_history and frame.said == []


def test_a_failed_save_clears_nothing(window, answers, monkeypatch):
    answers.question = wx.ID_YES
    frame = window()
    folder = frame.fill()

    def full(*_args):
        raise OSError("disk full")

    monkeypatch.setattr(scan_sessions, "write_session", full)
    frame.new_session()
    assert len(frame.pages) == 2 and frame.unsaved and folder.is_dir()
    assert frame.said[-1].startswith("Session operation failed")


def test_no_pages_says_so_and_does_nothing_else(window, answers):
    frame = window()
    storage = frame.storage
    frame.new_session()
    assert frame.said == [scan_sessions.ALREADY_NEW] and answers.asked == []
    assert frame.storage is storage


def test_saved_pages_clear_without_asking(window, answers):
    frame = window()
    folder = frame.fill(unsaved=False)
    frame.new_session()
    assert answers.asked == []
    assert_cleared(frame, folder)
    assert frame.said == [scan_sessions.NEW_SESSION]


def test_a_picture_added_from_your_own_files_is_never_touched(window, answers, tmp_path):
    answers.question = wx.ID_NO
    picture = tmp_path / "My pictures" / "letter.jpg"
    picture.parent.mkdir()
    picture.write_bytes(b"fictional picture")
    before = picture.stat()
    frame = window()
    frame.fill(picture=picture)
    frame.new_session()
    assert picture.read_bytes() == b"fictional picture"
    assert picture.stat().st_mtime_ns == before.st_mtime_ns
    assert os.listdir(picture.parent) == ["letter.jpg"]


def test_busy_scan_starts_nothing(window, answers):
    frame = window()
    frame.fill()
    frame.busy = True
    frame.new_session()
    assert answers.asked == [] and len(frame.pages) == 2


def test_new_session_is_first_on_file_on_ctrl_n():
    import inspect

    from quill.apps import scan, scan_menu_table
    from quill.apps import scan_why_not as why_not

    assert issubclass(scan.ScanWindow, scan_sessions.ScanSessions)
    source = inspect.getsource(scan_menu_table.ScanMenus.menu_table)
    file_rows = source[source.index('"&File"') : source.index('"&Edit"')]
    assert file_rows.index('"new_session"') < file_rows.index('"open"')
    assert '"&New session\\tCtrl+N"' in file_rows
    assert why_not.NEEDS["new_session"] == ()
    assert '"new_session": not self.busy' in inspect.getsource(scan.ScanWindow.update)


def test_turning_checkpoints_off_removes_a_set_aside_copy(window, answers, monkeypatch):
    answers.question = wx.ID_NO
    frame = window()
    frame.fill()
    frame.new_session()
    [old] = frame.recovery_set_aside
    monkeypatch.setattr(scan_recovery, "show_message_box", lambda *_a: wx.YES)
    frame.recovery_setting()
    assert not frame.recovery_keep and not old.exists() and frame.recovery_found is None
