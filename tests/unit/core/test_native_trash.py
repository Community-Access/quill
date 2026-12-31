"""Recoverable deletion operates on synthetic files only."""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

from quill.core import native_trash


@pytest.fixture
def fake_backend(monkeypatch, tmp_path):
    moved = []

    def move(path):
        target = tmp_path / ("trashed-" + path.name)
        path.rename(target)
        moved.append(target)

    monkeypatch.setattr(native_trash.sys, "platform", "darwin")
    monkeypatch.setattr(native_trash, "_trash_mac", move)
    return moved


def test_native_move_leaves_recoverable_file(tmp_path, fake_backend):
    path = tmp_path / "document.txt"
    path.write_text("synthetic text")
    native_trash.move_to_trash(path)
    assert not path.exists()
    assert fake_backend[0].read_text() == "synthetic text"


def test_missing_or_refused_trash_never_unlinks(tmp_path, monkeypatch, fake_backend):
    path = tmp_path / "document.txt"
    path.write_text("synthetic text")

    def denied(_path):
        raise PermissionError("test refusal")

    monkeypatch.setattr(native_trash, "_trash_mac", denied)
    with pytest.raises(OSError, match="test refusal"):
        native_trash.move_to_trash(path)
    assert path.read_text() == "synthetic text"
    assert fake_backend == []
    with pytest.raises(FileNotFoundError):
        native_trash.move_to_trash(tmp_path / "missing.txt")


def test_no_false_success_if_file_stays_in_place(tmp_path, monkeypatch, fake_backend):
    path = tmp_path / "document.txt"
    path.write_text("synthetic text")
    monkeypatch.setattr(native_trash, "_trash_mac", lambda _path: None)
    with pytest.raises(OSError, match="still in place"):
        native_trash.move_to_trash(path)
    assert path.exists()


def test_directory_and_links_are_refused(tmp_path, fake_backend):
    path = tmp_path / "document.txt"
    path.write_text("synthetic text")
    link = tmp_path / "shortcut"
    try:
        link.symlink_to(path)
    except OSError:
        pytest.skip("symlink creation unavailable")
    with pytest.raises(OSError, match="Links"):
        native_trash.move_to_trash(link)
    with pytest.raises(OSError, match="ordinary local files"):
        native_trash.move_to_trash(tmp_path)
    assert path.exists()
    assert not fake_backend


def test_unsupported_platform_keeps_file(tmp_path, monkeypatch):
    path = tmp_path / "document.txt"
    path.write_text("synthetic text")
    monkeypatch.setattr(native_trash.sys, "platform", "linux")
    with pytest.raises(OSError, match="not supported"):
        native_trash.move_to_trash(path)
    assert path.exists()


@pytest.mark.parametrize("recycle_allowed", [False, True])
def test_windows_sink_refuses_actual_permanent_delete(tmp_path, monkeypatch, recycle_allowed):
    """A returned HRESULT is ignored by pywin32; raised COM error aborts."""
    source = tmp_path / "recording.wav"
    source.write_bytes(b"synthetic recording")
    destination = tmp_path / "recycled.wav"
    flags = 0x80 if recycle_allowed else 0

    class COMException(Exception):
        def __init__(self, *, hresult):
            self.hresult = hresult

    class Policy:
        def _wrap_(self, _):
            pass

    class Operation:
        def SetOperationFlags(self, value):
            assert value & 0x00080000
            assert not value & 0x0010

        def DeleteItem(self, item, sink):
            self.item = item
            self.sink = sink

        def PerformOperations(self):
            self.sink.PreDeleteItem(flags, self.item)
            source.rename(destination)
            self.sink.PostDeleteItem(flags, self.item, 0, object())
            return 0

        def GetAnyOperationsAborted(self):
            return False

    class ShellItem:
        def GetDisplayName(self, _):
            return str(source)

    shell = SimpleNamespace(
        CLSID_FileOperation="fileop",
        IID_IFileOperation="fileop",
        IID_IFileOperationProgressSink="sink",
        IID_IShellItem="item",
        SHCreateItemFromParsingName=lambda *_: ShellItem(),
    )
    shellcon = SimpleNamespace(TSF_DELETE_RECYCLE_IF_POSSIBLE=0x80)
    com = SimpleNamespace(
        CLSCTX_ALL=1,
        CoInitialize=lambda: None,
        CoUninitialize=lambda: None,
        CoCreateInstance=lambda *_: Operation(),
        WrapObject=lambda object_, _: object_,
    )
    modules = {
        "pythoncom": com,
        "win32file": SimpleNamespace(GetDriveType=lambda _: 3),
        "winerror": SimpleNamespace(E_ABORT=0x80004004),
        "win32com": SimpleNamespace(),
        "win32com.server": SimpleNamespace(),
        "win32com.server.exception": SimpleNamespace(COMException=COMException),
        "win32com.server.policy": SimpleNamespace(DesignatedWrapPolicy=Policy),
        "win32com.shell": SimpleNamespace(shell=shell, shellcon=shellcon),
    }
    for name, module in modules.items():
        monkeypatch.setitem(sys.modules, name, module)
    # The shell adapter's drive check is separate from its real pre-delete
    # callback; exercise the latter against an actual synthetic file.
    monkeypatch.setattr(native_trash, "_windows_fixed_drive", lambda _: True)
    monkeypatch.setattr(native_trash.sys, "platform", "win32")
    if recycle_allowed:
        native_trash.move_to_trash(source)
        assert destination.read_bytes() == b"synthetic recording"
    else:
        with pytest.raises(OSError):
            native_trash.move_to_trash(source)
        assert source.exists() and not destination.exists()
