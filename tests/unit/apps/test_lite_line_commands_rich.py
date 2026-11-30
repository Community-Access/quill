"""Line commands never rewrite a rich document as plain text (#3214)."""

from __future__ import annotations

from types import SimpleNamespace

from quill.ui.richedit_editing import RICH
from tests.unit.apps.test_lite_line_commands import _window


def test_line_commands_refuse_in_a_rich_document_rather_than_flatten_it() -> None:
    win = _window("alpha\nbravo\n", cursor=len("alpha\n") + 1)
    win.editor = SimpleNamespace(mode=RICH)
    win.cmd_move_line_up()
    win.cmd_duplicate_line()
    win.cmd_delete_line()
    win.cmd_join_lines()
    assert win.control.GetValue() == "alpha\nbravo\n"
    assert win.modified is False
    assert win.announcements == ["Line commands work in plain text documents"] * 4
