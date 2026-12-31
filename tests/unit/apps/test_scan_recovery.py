"""Scan session recovery in the window: ask first, restore whole, leave nothing behind.

Synthetic pages, a temporary recovery folder and recorded message boxes only.
"""

import os
from concurrent.futures import Future
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from PIL import Image

from quill.apps import scan_recovery
from quill.io.scanning import checkpoint
from quill.io.scanning.document import ScanPage


def make_pages(folder: Path, count: int = 2) -> list[ScanPage]:
    made = []
    for index in range(count):
        image = folder / f"fictional-{index}.png"
        Image.new("RGB", (4 + index, 3), "white").save(image)
        made.append(ScanPage(image, original=f"ocr {index}", corrected=f"edit {index}"))
    return made


def interrupted(root: Path, pages: list[ScanPage], current: int = 0) -> Path:
    """A checkpoint left the way a killed process leaves one."""
    owner = checkpoint.Checkpoint(root)
    owner.write(pages, current)
    os.close(owner._handle)
    return owner.path


class Inline:
    """Runs the checkpoint write at once, on the calling thread."""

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


@pytest.fixture
def answers(monkeypatch, wx_call_after):
    """Recorded recovery questions; each is answered from the queue, else Cancel."""
    import wx

    asked, queue = [], []

    def box(message, title, style, parent):
        asked.append(message)
        return queue.pop(0) if queue else wx.CANCEL

    monkeypatch.setattr(scan_recovery, "show_message_box", box)
    wx_call_after()
    monkeypatch.setattr(scan_recovery, "ThreadPoolExecutor", Inline)
    return asked, queue


@pytest.fixture
def window(wx_session_app, tmp_path, answers):
    import wx

    class Window(scan_recovery.SessionRecovery, wx.Frame):
        def __init__(self):
            wx.Frame.__init__(self, None)
            self.settings_path = tmp_path / "settings" / "scanner.json"
            self.storage = TemporaryDirectory(prefix="quill-scan-test-")
            self.pages, self.current, self.move_history = [], None, ("stale",)
            self.busy = self.closed = self.unsaved = False
            self.said, self.discard_answer = [], True
            self.page_list = wx.ListBox(self)
            self.editor = wx.TextCtrl(self)

        def say(self, message):
            self.said.append(message)

        def finish(self, message):
            self.busy = False
            self.say(message)

        def confirm_discard(self):
            return self.discard_answer

        def select_page(self, index):
            self.current = self.pages[index]
            self.page_list.SetSelection(index)

        def worker(self, task, callback):
            callback(Inline().submit(task))

        def begin(self):
            self.start_recovery(tmp_path / "recovery")
            self.recovery_timer.Stop()

    made = []

    def build(show=True):
        frame = Window()
        if show:
            frame.Show()
        made.append(frame)
        return frame

    yield build
    for frame in made:
        frame.closed = True
        frame.end_recovery()
        frame.storage.cleanup()
        frame.Destroy()


def test_unsaved_work_is_checkpointed_and_a_normal_close_leaves_nothing(window, tmp_path):
    root = tmp_path / "recovery"
    frame = window()
    frame.begin()
    frame.recovery_tick()
    assert not frame.recovery.path.exists(), "nothing unsaved, nothing copied"
    frame.pages = make_pages(tmp_path)
    frame.current, frame.unsaved = frame.pages[1], True
    frame.recovery_tick()
    assert frame.recovery.path.is_file() and frame.said == []
    written = frame.recovery.path.stat().st_mtime_ns
    frame.recovery_tick()
    assert frame.recovery.path.stat().st_mtime_ns == written, "unchanged work is not rewritten"
    frame.pages[0].corrected = "a later edit"
    frame.recovery_tick()
    (tmp_path / "check").mkdir()
    restored, current = checkpoint.restore(frame.recovery.path, tmp_path / "check")
    assert current == 1 and restored[0].corrected == "a later edit"
    frame.unsaved = False
    frame.recovery_tick()
    assert not frame.recovery.path.exists(), "saved work leaves no copy"
    frame.unsaved = True
    frame.recovery_tick()
    frame.end_recovery()
    assert list(root.iterdir()) == []


def test_a_forced_close_with_unsaved_work_keeps_the_copy_for_next_launch(window, tmp_path):
    root = tmp_path / "recovery"
    frame = window()
    frame.begin()
    frame.pages = make_pages(tmp_path)
    frame.current, frame.unsaved = frame.pages[0], True
    frame.recovery_tick()
    frame.end_recovery(keep=True)
    [orphan] = checkpoint.orphans(root)
    assert orphan.path == frame.recovery.path


def test_launch_asks_and_yes_restores_pages_order_and_edits_as_unsaved(window, tmp_path, answers):
    import wx

    asked, queue = answers
    root = tmp_path / "recovery"
    pages = make_pages(tmp_path, 3)
    left = interrupted(root, [pages[2], pages[0], pages[1]], current=2)
    queue.append(wx.YES)
    frame = window()
    frame.begin()
    [question] = asked
    assert "did not close normally" in question and "No deletes the recovery copy" in question
    assert [page.corrected for page in frame.pages] == ["edit 2", "edit 0", "edit 1"]
    assert frame.current is frame.pages[2] and frame.unsaved and frame.move_history == ()
    assert frame.page_list.GetCount() == 3 and not frame.busy
    assert any("Restored 3 pages as unsaved work" in said for said in frame.said)
    assert all(page.image.is_relative_to(frame.storage.name) for page in frame.pages)
    # The restored copy is dropped only once this window's own checkpoint exists.
    assert not left.exists() and frame.recovery.path.is_file()
    assert frame.recovery_found is None
    assert frame.recovery_states() == {"recover": False}


def test_no_deletes_only_after_a_second_confirmation(window, tmp_path, answers):
    import wx

    asked, queue = answers
    left = interrupted(tmp_path / "recovery", make_pages(tmp_path))
    queue.extend([wx.NO, wx.NO])
    frame = window()
    frame.begin()
    assert len(asked) == 2 and "cannot be undone" in asked[1]
    assert left.exists() and frame.said == [scan_recovery.LATER]
    assert frame.recovery_states() == {"recover": True}
    queue.extend([wx.NO, wx.YES])
    frame.recover_session()
    assert not left.exists() and frame.said[-1] == "Recovery copy deleted."
    assert frame.pages == [] and frame.recovery_states() == {"recover": False}


def test_cancel_or_a_hidden_start_keeps_the_copy_and_the_command(window, tmp_path, answers):
    asked, _queue = answers
    left = interrupted(tmp_path / "recovery", make_pages(tmp_path))
    hidden = window(show=False)
    hidden.begin()
    assert asked == [] and hidden.recovery_states() == {"recover": True}
    hidden.recover_session()
    assert len(asked) == 1 and left.exists() and hidden.said == [scan_recovery.LATER]
    hidden.busy = True
    assert hidden.recovery_states() == {"recover": False}


def test_a_damaged_copy_changes_nothing_and_offers_to_delete_it(window, tmp_path, answers):
    import wx

    asked, queue = answers
    left = interrupted(tmp_path / "recovery", make_pages(tmp_path))
    left.write_bytes(b"not a session " * 40)
    queue.extend([wx.YES, wx.YES])
    frame = window()
    frame.begin()
    assert "Delete the damaged recovery copy?" in asked[1]
    assert frame.pages == [] and not frame.unsaved and not frame.busy
    assert any("damaged and was not restored" in said for said in frame.said)
    assert not left.exists()


def test_restoring_over_unsaved_work_needs_the_usual_discard_answer(window, tmp_path, answers):
    import wx

    _asked, queue = answers
    left = interrupted(tmp_path / "recovery", make_pages(tmp_path))
    frame = window(show=False)
    frame.begin()
    frame.pages = make_pages(tmp_path / "recovery", 1)
    frame.current, frame.unsaved, frame.discard_answer = frame.pages[0], True, False
    queue.append(wx.YES)
    frame.recover_session()
    assert len(frame.pages) == 1 and left.exists() and frame.said[-1] == scan_recovery.LATER


def test_a_failed_checkpoint_is_said_once_and_work_stays_open(window, tmp_path, monkeypatch):
    frame = window()
    frame.begin()
    frame.pages = make_pages(tmp_path)
    frame.current, frame.unsaved = frame.pages[0], True

    def full(*_args):
        raise checkpoint.CheckpointError("The recovery checkpoint could not be saved.")

    real = frame.recovery.write
    monkeypatch.setattr(frame.recovery, "write", full)
    frame.recovery_tick()
    frame.recovery_tick()
    assert frame.said == [scan_recovery.NOT_SAVED] and len(frame.pages) == 2
    monkeypatch.setattr(frame.recovery, "write", real)
    monkeypatch.setattr(checkpoint, "MAX_CHECKPOINT", 10)
    frame.recovery_warned = False
    frame.recovery_tick()
    assert frame.said[-1] == scan_recovery.TOO_LARGE


def test_turning_checkpoints_off_deletes_the_copy_and_is_remembered(window, tmp_path, answers):
    import wx

    asked, queue = answers
    frame = window()
    frame.begin()
    frame.pages = make_pages(tmp_path)
    frame.current, frame.unsaved = frame.pages[0], True
    frame.recovery_tick()
    assert frame.recovery.path.is_file()
    frame.recovery_setting()
    assert "Turn recovery checkpoints off?" in asked[-1]
    assert frame.recovery_keep and frame.said[-1] == "Recovery checkpoints still on."
    queue.append(wx.YES)
    frame.recovery_setting()
    assert not frame.recovery_keep and not frame.recovery.path.exists()
    assert frame.said[-1] == "Recovery checkpoints off. No private copy is kept."
    frame.pages[0].corrected = "sensitive edit"
    frame.recovery_tick()
    assert not frame.recovery.path.exists()
    again = window()
    again.begin()
    assert not again.recovery_keep
    queue.append(wx.YES)
    again.recovery_setting()
    assert "Turn recovery checkpoints on?" in asked[-1] and again.recovery_keep


def test_scan_window_wires_recovery_into_launch_close_and_the_file_menu():
    import inspect

    from quill.apps import scan
    from quill.apps.scan_menu_table import ScanMenus

    assert issubclass(scan.ScanWindow, scan_recovery.SessionRecovery)
    source = (
        inspect.getsource(scan.ScanWindow)
        + inspect.getsource(ScanMenus)
        + inspect.getsource(scan.ScanWindow.feature_rows)
    )
    for wiring in (
        "*self.recovery_commands()",
        "**self.recovery_states()",
        "self.start_recovery()",
        "self.end_recovery(keep=self.unsaved and not event.CanVeto())",
    ):
        assert wiring in source
