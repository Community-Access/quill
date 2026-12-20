"""Keymap and keyboard-pack export report a failed write and keep the old file."""

from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

import quill.core.storage as storage
from quill.ui.main_frame_keymap_io import KeymapIoMixin


def _fail_replace(*_a: Any, **_k: Any) -> None:
    raise PermissionError(13, "Access is denied")


class _Host(KeymapIoMixin):
    KQP_WILDCARD = "Keyboard packs (*.kqp)|*.kqp"

    def __init__(self, wx: Any, target: Path) -> None:
        self._wx = wx
        self.frame = None
        self.keymap = {"file.save": "Ctrl+S"}
        self.settings = SimpleNamespace(keyboard_pack="default")
        self.status: list[str] = []
        self.boxes: list[tuple[str, str]] = []
        self.target = target

    def _show_modal_dialog(self, dialog: Any, _title: str) -> int:
        return self._wx.ID_OK

    def _set_status(self, text: str) -> None:
        self.status.append(text)

    def _show_message_box(self, message: str, title: str, _style: int) -> None:
        self.boxes.append((title, message))


def _fake_wx(real_wx: Any, target: Path) -> Any:
    class _FileDialog:
        def __init__(self, *_a: Any, **_k: Any) -> None:
            pass

        def __enter__(self) -> _FileDialog:
            return self

        def __exit__(self, *_a: Any) -> None:
            return None

        def GetPath(self) -> str:  # noqa: N802 - wx API name
            return str(target)

    class _Wx:
        FileDialog = _FileDialog

        def __getattr__(self, name: str) -> Any:
            return getattr(real_wx, name)

    return _Wx()


def test_keymap_export_failure_is_reported_and_old_file_kept(
    wx_session_app: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import wx

    target = tmp_path / "keys.json"
    target.write_text('{"old": "Ctrl+Q"}', encoding="utf-8")
    host = _Host(_fake_wx(wx, target), target)
    monkeypatch.setattr(storage.os, "replace", _fail_replace)
    monkeypatch.setattr(storage, "_REPLACE_RETRY_DELAY", 0, raising=False)

    host.export_keymap_file()

    assert target.read_text(encoding="utf-8") == '{"old": "Ctrl+Q"}'
    assert host.boxes and "keys.json" in host.boxes[0][1]
    assert not any(s.startswith("Exported") for s in host.status)


def test_keymap_export_success_still_reports(wx_session_app: Any, tmp_path: Path) -> None:
    import wx

    target = tmp_path / "keys.json"
    host = _Host(_fake_wx(wx, target), target)
    host.export_keymap_file()
    assert target.exists()
    assert host.status[-1] == "Exported keymap to keys.json"
    assert not host.boxes


def test_keyboard_pack_export_failure_is_reported_and_old_file_kept(
    wx_session_app: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import wx

    target = tmp_path / "pack.kqp"
    target.write_text('{"old": true}', encoding="utf-8")
    frame = wx.Frame(None)
    try:
        host = _Host(_fake_wx(wx, target), target)
        host.frame = frame
        monkeypatch.setattr(storage.os, "replace", _fail_replace)
        monkeypatch.setattr(storage, "_REPLACE_RETRY_DELAY", 0, raising=False)

        host.export_keyboard_pack_file()

        assert target.read_text(encoding="utf-8") == '{"old": true}'
        assert host.boxes and "pack.kqp" in host.boxes[0][1]
        assert not any(s.startswith("Exported") for s in host.status)
    finally:
        frame.Destroy()
    assert os.path.exists(target)
