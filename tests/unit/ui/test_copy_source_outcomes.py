"""Selection and source survive an unavailable or refusing clipboard."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.settings import Settings
from quill.ui import main_frame


@pytest.mark.parametrize("mode", ["text", "html"])
@pytest.mark.parametrize("opened,accepted", [(False, False), (True, False), (True, True)])
def test_copy_selection_with_source_reports_the_actual_write(mode, opened, accepted, monkeypatch):
    monkeypatch.setattr(main_frame, "build_source_reference", lambda *_: "Source: notebook")
    original = "Some **bold** text"
    clipboard = Mock()
    clipboard.Open.return_value = opened
    clipboard.SetData.return_value = accepted

    class Composite(list):
        def Add(self, item, *args):  # noqa: N802
            self.append(item)

    wx = SimpleNamespace(
        TheClipboard=clipboard,
        TextDataObject=str,
        DataObjectComposite=Composite,
        HTMLDataObject=str,
        LogNull=lambda: None,
    )
    host = SimpleNamespace(
        _wx=wx,
        settings=Settings(markdown_clipboard_format=mode),
        document=SimpleNamespace(path=None),
        editor=Mock(),
        _set_status=Mock(),
    )
    host.editor.GetValue.return_value = "# Notes\n\n" + original
    host.editor.GetRange.return_value = original
    host.editor.GetSelection.return_value = (9, 9 + len(original))
    host._copy_to_clipboard = lambda text: main_frame.MainFrame._copy_to_clipboard(host, text)
    main_frame.MainFrame.copy_with_source(host)
    host._set_status.assert_called_once_with(
        "Copied selection with source" if accepted else "Could not copy with source"
    )
    host.editor.SetSelection.assert_not_called()
    assert clipboard.Close.call_count == clipboard.SetData.call_count
    if opened:
        data = clipboard.SetData.call_args.args[0]
        assert (data[0] if mode == "html" else data) == original + "\n\nSource: notebook"
        if mode == "html":
            assert "bold" in data[1] and "notebook" in data[1]
    else:
        clipboard.SetData.assert_not_called()
