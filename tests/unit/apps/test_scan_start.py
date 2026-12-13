"""Startup choices, recovery and explicit Explorer requests."""

from unittest.mock import Mock

import pytest

from quill.io.scanning.options import ScanOptions

pytest.importorskip("wx")
from quill.apps import scan_start


def test_existing_settings_keep_the_workspace(tmp_path):
    path = tmp_path / "options.json"
    assert ScanOptions.load(path).startup == "welcome"
    for raw in ("{}", '{"startup": "other"}', '{"startup": 7}'):
        path.write_text(raw, encoding="utf-8")
        assert ScanOptions.load(path).startup == "workspace"
    for key in scan_start.STARTUP:
        ScanOptions(startup=key).save(path)
        assert ScanOptions.load(path).startup == key


def test_recovery_and_hidden_launch_do_not_open_a_picker(monkeypatch):
    later = Mock()
    monkeypatch.setattr(scan_start.wx, "CallAfter", later)
    frame = Mock(options=ScanOptions(startup="files"), recovery_found=object())
    frame.tray.start = False
    scan_start.launch(frame, [])
    frame.Show.assert_called_once()
    scan_start.launch(frame, ["--tray"])
    frame.tray.launch.assert_called_once_with(hidden=True)
    later.assert_not_called()


@pytest.mark.parametrize("name", ["missing.png", "folder.pdf", "other.txt"])
def test_explorer_rejects_missing_unsupported_and_directory(tmp_path, name):
    path = tmp_path / name
    if name == "folder.pdf":
        path.mkdir()
    elif name == "other.txt":
        path.touch()
    frame = Mock()
    scan_start.launch(frame, ["--recognize", str(path)])
    frame.say.assert_called_once()
    frame.add_pictures.assert_not_called()


def test_start_tasks_have_unique_mnemonics():
    keys = [label.split("&")[1][0].lower() for _, label, _ in scan_start.TASKS]
    assert len(set(keys + ["e"])) == len(keys) + 1


@pytest.mark.parametrize("task", ["files", "clipboard"])
def test_explicit_recognition_does_not_require_a_scanner(task):
    frame = Mock(closed=False, busy=False, options=ScanOptions(read_after_scan=False))
    frame.run_or_explain.side_effect = lambda key, action: action()
    scan_start.run_task(frame, task)
    handler = frame.import_images if task == "files" else frame.paste_picture
    handler.assert_called_once_with(recognize=True)
    frame.refresh.assert_not_called()
