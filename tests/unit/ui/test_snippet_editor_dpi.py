"""Snippet editor and feature-toggle detail boxes scale with DPI (#4690 row 18)."""

from __future__ import annotations

import ast
from pathlib import Path

from quill.tools.fixed_pixel_audit import scan_source
from quill.ui.main_frame import MainFrame

_SOURCE = Path(MainFrame.__init__.__code__.co_filename)


def test_main_frame_has_no_raw_ninety_pixel_boxes() -> None:
    findings = scan_source(_SOURCE.read_text(encoding="utf-8"), "main_frame.py")
    raw_ninety = [
        f.line
        for f in findings
        if isinstance(f.node, ast.AST)
        and any(isinstance(n, ast.Constant) and n.value == 90 for n in ast.walk(f.node))
    ]
    assert raw_ninety == []
