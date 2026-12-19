"""Watch Queue Monitor: Clear Finished has its own Alt letter; Close stays standard.

#4699 D131: "&Clear Finished" sat beside the stock "&Close" that
CreateButtonSizer(wx.CLOSE) adds, so Alt+C cycled between them instead of
pressing either -- and GATE-14's checker could not see the stock label.
"""

from __future__ import annotations

import ast
import inspect
import re

from quill.ui import main_frame_watch_folder as module

_MNEMONIC = re.compile(r"(?<!&)&([A-Za-z0-9])")


def _monitor_source() -> str:
    source = inspect.getsource(module)
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "show_watch_folder_status":
            return ast.get_source_segment(source, node) or ""
    raise AssertionError("show_watch_folder_status not found")


def test_close_is_an_explicit_id_close_button_without_an_access_key() -> None:
    body = _monitor_source()
    assert "CreateButtonSizer(wx.CLOSE)" not in body
    assert re.search(r'wx\.Button\(\s*dialog,\s*wx\.ID_CLOSE,\s*"Close"\s*\)', body)
    # Escape and the Close button still end the monitor the standard way.
    assert "escape_id=wx.ID_CLOSE" in body
    assert "id=wx.ID_CLOSE" in body


def test_every_monitor_button_has_its_own_letter() -> None:
    body = _monitor_source()
    labels = re.findall(r'label="([^"]*)"', body)
    letters = [m.group(1).lower() for text in labels if (m := _MNEMONIC.search(text))]
    assert "C&lear Finished" in labels
    assert len(letters) == len(set(letters)), labels
    assert "c" not in letters  # left to nobody: Close carries no access key
