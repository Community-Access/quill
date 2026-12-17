"""The braille hide-border checkbox still enables Apply (#3835 row 16).

General Preferences binds ``_mark_dirty`` to every checkbox, then binds
``_on_border_toggle`` to the same control and event. wx runs the later binding
first, and without ``event.Skip()`` the earlier one never runs -- so changing
that one checkbox never enabled Apply. Source contract, because the handler is
a closure deep inside the dialog builder.
"""

from __future__ import annotations

import ast
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[3] / "quill" / "ui" / "main_frame_preferences.py"


def test_border_toggle_handler_skips_so_mark_dirty_still_runs() -> None:
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    handlers = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == "_on_border_toggle"
    ]
    assert len(handlers) == 1
    calls = [
        node.func.attr
        for node in ast.walk(handlers[0])
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    ]
    assert "Skip" in calls
