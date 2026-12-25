"""Links and Files in both editors (#2533): what each lends the shared window.

The window and its rules are shared (quill/ui/hosted_ai_reply_links.py,
quill/core/ai/reply_links.py). Each editor lends two things through the shared
mixin: its own way of opening a document, and the folder a relative path in a
reply is read against.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace


def test_lite_opens_a_reply_document_through_its_own_open(lite_window, tmp_path) -> None:
    win = lite_window("My chapter.")
    tools = win._ai_chat_tools()

    tools.open_file(tmp_path / "notes.md")

    ((path,), _kwargs) = win.app.opened[-1]
    assert Path(path) == tmp_path / "notes.md"


def test_lite_reads_relative_paths_against_the_documents_folder(lite_window, tmp_path) -> None:
    win = lite_window("My chapter.", name="chapter.md")
    assert win._ai_chat_tools().base_folder() == tmp_path
    assert lite_window("Unsaved.")._ai_chat_tools().base_folder() is None


def test_an_open_project_is_the_base_in_both_editors(lite_window, tmp_path) -> None:
    win = lite_window("My chapter.", name="chapter.md")
    win.app.ai_project = SimpleNamespace(root=tmp_path / "project")
    assert win._ai_chat_tools().base_folder() == tmp_path / "project"


def test_quill_lends_the_same_two_things(tmp_path) -> None:
    from quill.ui.main_frame_hosted_ai import HostedAiCommandsMixin

    class _Quill(HostedAiCommandsMixin):
        def __init__(self) -> None:
            self.frame = object()
            self.document = SimpleNamespace(path=tmp_path / "book" / "one.md")
            self.opened: list[tuple[Path, bool]] = []
            self._quill_ai_host = SimpleNamespace(data_dir=tmp_path, ai_agent_name="QUILL")

        def open_file(self, path: Path, record_recent: bool = True) -> None:
            self.opened.append((path, record_recent))

    quill = _Quill()
    tools = quill._ai_chat_tools()
    tools.open_file(tmp_path / "notes.md")

    assert quill.opened == [(tmp_path / "notes.md", False)]
    assert tools.base_folder() == tmp_path / "book"
