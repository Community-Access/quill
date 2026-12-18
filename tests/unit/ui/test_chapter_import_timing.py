"""Exercise the Import command without opening a system picker."""

from types import SimpleNamespace
from unittest.mock import Mock, patch

import wx

from quill.ui.audio_studio.chapter_workbench import ChapterWorkbenchDialog


def test_chapter_import_keeps_the_book_when_no_usable_markers_remain(tmp_path):
    path = tmp_path / "chapters.txt"
    dialog = SimpleNamespace(_book=SimpleNamespace(total_ms=7000), _apply=Mock(), _error=Mock())
    with patch.object(wx, "FileDialog") as picker:
        selected = picker.return_value.__enter__.return_value
        selected.ShowModal.return_value = wx.ID_OK
        selected.GetPath.return_value = str(path)
        path.write_text("nan\t1\tBroken", encoding="utf-8")
        ChapterWorkbenchDialog._on_import(dialog)
        dialog._apply.assert_not_called()
        dialog._error.assert_called_once()
        assert "No chapter markers" in dialog._error.call_args.args[0]

        path.write_text("0\t1\tStart\ninf\t2\tBroken\n3.5\t6\tNext", encoding="utf-8")
        ChapterWorkbenchDialog._on_import(dialog)
        dialog._error.assert_called_once()
        dialog._apply.assert_called_once()
        applied = dialog._apply.call_args
        assert applied.kwargs["select"] == 0
        assert [(c.title, c.start_ms, c.end_ms) for c in applied.args[0]] == [
            ("Start", 0, 3500),
            ("Next", 3500, 7000),
        ]
