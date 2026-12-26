"""BR-016/#239: the braille mixin restores the caret and announces on open."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from quill.core.brf_sidecar import BRFSidecar, SidecarPosition, write_sidecar
from quill.ui.main_frame_braille import BrailleCommandsMixin


class _FakeEditor:
    def __init__(self) -> None:
        self.insertion: int | None = None
        self.selection: tuple[int, int] | None = None

    def SetInsertionPoint(self, offset: int) -> None:
        self.insertion = offset

    def SetSelection(self, start: int, end: int) -> None:
        self.selection = (start, end)


class _FakePosition:
    page_count = 87
    page = 12
    line = 14
    cell = 31


class _Host(BrailleCommandsMixin):
    def __init__(self, *, safe_mode: bool, editor: _FakeEditor, resolved: object) -> None:
        self.settings = SimpleNamespace(braille_save_sidecar=True)
        self._safe_mode = safe_mode
        self.editor = editor
        self._resolved = resolved

    def _braille_position(self) -> object:  # override the mixin helper
        return self._resolved


def _brf_doc(text_len: int = 5000) -> SimpleNamespace:
    return SimpleNamespace(
        source_metadata={"source_kind": "brf"}, name="notes.brf", text="x" * text_len
    )


def test_restores_caret_and_announces_position(tmp_path: Path) -> None:
    brf = tmp_path / "notes.brf"
    write_sidecar(brf, BRFSidecar(position=SidecarPosition(last_offset=1234, print_page="7")))
    editor = _FakeEditor()
    host = _Host(safe_mode=False, editor=editor, resolved=(object(), _FakePosition()))

    message = host._brf_open_message(_brf_doc(), brf)

    assert editor.insertion == 1234
    assert editor.selection == (1234, 1234)
    assert message == (
        "BRF file opened. 87 braille pages detected. "
        "Last position: braille page 12, line 14, cell 31, print page 7."
    )


def test_safe_mode_skips_restore(tmp_path: Path) -> None:
    brf = tmp_path / "notes.brf"
    write_sidecar(brf, BRFSidecar(position=SidecarPosition(last_offset=1234, print_page="7")))
    editor = _FakeEditor()
    host = _Host(safe_mode=True, editor=editor, resolved=(object(), _FakePosition()))

    message = host._brf_open_message(_brf_doc(), brf)

    assert editor.insertion is None  # caret not moved in safe mode
    assert message == "BRF file opened. 87 braille pages detected."


def test_no_sidecar_announces_without_position(tmp_path: Path) -> None:
    brf = tmp_path / "fresh.brf"
    editor = _FakeEditor()
    host = _Host(safe_mode=False, editor=editor, resolved=(object(), _FakePosition()))

    message = host._brf_open_message(_brf_doc(), brf)

    assert editor.insertion is None
    assert message == "BRF file opened. 87 braille pages detected."


def test_non_braille_document_uses_generic_message(tmp_path: Path) -> None:
    editor = _FakeEditor()
    host = _Host(safe_mode=False, editor=editor, resolved=None)
    doc = SimpleNamespace(source_metadata={"source_kind": "text"}, name="memo.txt", text="hello")

    message = host._brf_open_message(doc, tmp_path / "memo.txt")

    assert editor.insertion is None
    assert message == "Opened memo.txt"


def test_save_reports_preserved_legacy_bytes_only_after_the_write(tmp_path, monkeypatch):
    from unittest.mock import Mock

    from quill.io import text
    from quill.io.open_read import read_open_document
    from quill.ui import sound_manager
    from quill.ui.main_frame import MainFrame

    path = tmp_path / "notes.brf"
    path.write_bytes(b"ABC\xe9\r\n\x0c")
    doc, _ = read_open_document(path, path.suffix)
    host = _Host(safe_mode=True, editor=_FakeEditor(), resolved=None)
    assert "1 character is not a braille cell" in host._brf_open_message(doc, path)
    frame = Mock(document=doc, settings=SimpleNamespace(), _external_change_watcher=None)
    frame._active_tab.return_value = SimpleNamespace(read_only_remote=False)
    frame._pending_format_redirect.return_value = None
    frame._refuse_knobe_save.return_value = False
    frame._confirm_unseen_disk_change.return_value = True
    frame._save_rich_document_natively.return_value = False
    frame._write_named_document.side_effect = lambda: MainFrame._write_named_document(frame)
    frame._write_document_to_disk.side_effect = lambda doc: MainFrame._write_document_to_disk(
        frame, doc
    )
    monkeypatch.setattr(sound_manager, "post_sound", Mock())
    notices = []
    monkeypatch.setattr(text, "_save_warning_hook", notices.append)
    doc.set_text(doc.text.replace("ABC", "XYZ"))
    MainFrame.save_file(frame)
    assert path.read_bytes() == b"XYZ\xe9\r\n\x0c"
    assert len(notices) == 1 and "non-braille-ASCII" in notices[0]
    frame._report_save_failure.assert_not_called()

    doc.set_text(doc.text + "\u2801")
    MainFrame.save_file(frame)
    assert doc.modified and path.read_bytes() == b"XYZ\xe9\r\n\x0c"
    assert len(notices) == 1
    frame._report_save_failure.assert_called_once()
    error = frame._report_save_failure.call_args.args[1]
    assert isinstance(error, UnicodeEncodeError)
    assert "Save As" in MainFrame._save_failure_sentence(frame, doc.name, error)
