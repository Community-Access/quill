"""Drive Save Show Notes As with a controlled file chooser."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core import storage
from quill.ui.podcasts.show_notes_dialog import ShowNotesWindow


@pytest.mark.parametrize("busy", [False, True])
def test_markdown_save_protects_an_existing_document(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, busy: bool
) -> None:
    path = tmp_path / "Show notes.md"
    path.write_bytes(b"previous")
    picker = Mock()
    picker.ShowModal.return_value = 1
    picker.GetPath.return_value = str(path.with_suffix(""))
    picker.GetFilterIndex.return_value = 2
    dialog = ShowNotesWindow.__new__(ShowNotesWindow)
    dialog.frame = None
    dialog._wx = SimpleNamespace(
        FileDialog=lambda *args, **kwargs: picker, ID_OK=1, FD_SAVE=2, FD_OVERWRITE_PROMPT=4
    )
    dialog._description_html = '<a href="https://example.org/day">Thursday'
    said = []
    dialog._announce = said.append
    if busy:
        monkeypatch.setattr(storage, "_atomic_replace", Mock(side_effect=PermissionError("busy")))
    result = dialog.save_as()
    picker.Destroy.assert_called_once()
    if busy:
        assert result == ""
        assert path.read_bytes() == b"previous"
        assert len(said) == 1 and "could not be saved" in said[0]
    else:
        assert result == str(path)
        assert path.read_text(encoding="utf-8") == "[Thursday](https://example.org/day)\n"
        assert len(said) == 1 and "Saved" in said[0]
