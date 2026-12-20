"""Exercise the public edit and navigation commands with inert controls."""

from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

from quill.core.document import Document
from quill.ui import off_thread, word_view
from quill.ui.highlight_commands import HighlightCommandsMixin


def test_word_view_changes_render_latest_buffer_without_opening_disk(monkeypatch, tmp_path):
    jobs = []

    def submit(work, done, **kw):
        def complete():
            if kw["current"]():
                done(work())

        jobs.append(complete)

    monkeypatch.setattr(off_thread, "run_off_thread", submit)
    convert = Mock(return_value=NS(text="<p>Disk</p>"))
    monkeypatch.setattr(word_view, "convert_document_with_pandoc", convert, raising=False)
    surface = word_view.WordDocumentSurface.__new__(word_view.WordDocumentSurface)
    surface._document = Document(text="Disk", path=tmp_path / "example.docx")
    surface.text_ctrl = Mock()
    surface.preview = Mock()
    surface.panel = Mock()
    surface._notebook = Mock()
    surface._notebook.GetSelection.return_value = 0
    for heading in ("Old", "New"):
        text = "# " + heading + "\n" + "body\n" * 50000
        surface.text_ctrl.GetValue.return_value = text
        surface.ChangeValue(text)
    convert.assert_not_called()
    assert len(jobs) == 2
    jobs[-1]()
    jobs[0]()
    assert surface.preview.ChangeValue.call_args.args[0].startswith("# New")
    surface._notebook.GetSelection.return_value = 1
    surface.text_ctrl.GetValue.return_value = "Hidden"
    surface.ChangeValue("Hidden")
    assert len(jobs) == 2
    surface._notebook.GetSelection.return_value = 0
    surface._refresh_preview_if_stale()
    assert surface.preview.ChangeValue.call_args.args[0].strip() == "Hidden"


@pytest.mark.parametrize("source", ["rich", "word"])
def test_highlight_shortcuts_reuse_one_revision_only(source):
    host = HighlightCommandsMixin()
    host.control = Mock()
    host.control.GetValue.return_value = "same"
    host.control.GetLastPosition.return_value = 4
    host.control.GetInsertionPoint.return_value = 0
    host.doc_text = Document(text="same")
    host._host_say = Mock()
    host._host_kind = lambda: "plain"
    host._host_path = lambda: None
    host._word_file_passages = Mock(return_value=[])
    wrapper = Mock()
    wrapper.get_rtf.return_value = b""
    host._host_rich_wrapper = lambda: wrapper if source == "rich" else None
    read = wrapper.get_rtf if source == "rich" else host._word_file_passages
    host.cmd_next_highlight()
    host.cmd_previous_highlight()
    assert read.call_count == 1
    host.doc_text.mark_content_changed()
    host.cmd_next_highlight()
    assert read.call_count == 2
    host.doc_text = Document(text="same")
    host.doc_text.mark_content_changed()
    host.cmd_next_highlight()
    assert read.call_count == 3
