"""Compare keeps one effective option set and finds its source tab by position."""

from __future__ import annotations

from types import SimpleNamespace

from quill.core.compare_service import CompareOptions
from quill.ui.main_frame import MainFrame


class _Editor:
    def __init__(self, text: str) -> None:
        self.text = text
        self.pos = 0

    def GetValue(self) -> str:
        return self.text

    def SetInsertionPoint(self, pos: int) -> None:
        self.pos = pos

    def SetSelection(self, _a: int, _b: int) -> None:
        pass


def _frame(tabs: list[tuple[str, str]], active: int) -> MainFrame:
    frame = MainFrame.__new__(MainFrame)
    frame._compare_session = None
    frame._status_message = ""
    frame._set_status = lambda m: setattr(frame, "_status_message", m)
    frame._announce = lambda m: None
    frame._document_tabs = [
        SimpleNamespace(document=SimpleNamespace(name=n), editor=_Editor(t)) for n, t in tabs
    ]
    frame._active_tab_index = active
    frame.document = frame._document_tabs[active].document
    frame.editor = frame._document_tabs[active].editor
    return frame


def test_options_prompt_and_toggle_share_one_configuration() -> None:
    frame = _frame([("a", "x \n"), ("b", "x\n")], 0)
    # Default: session compare ignores trailing spaces, same as the window.
    assert frame._compare_effective_options().ignore_trailing_whitespace
    frame.compare_toggle_ignore_whitespace()  # trailing -> all
    assert frame._compare_effective_options().ignore_all_whitespace
    frame.compare_toggle_ignore_whitespace()  # all -> exact
    opts = frame._compare_effective_options()
    assert not opts.ignore_all_whitespace and not opts.ignore_trailing_whitespace
    # Exact now means trailing spaces count as a difference in a session.
    assert frame._start_compare_session([("a", "x \n"), ("b", "x\n")])


def test_compare_options_prompt_writes_the_shared_options() -> None:
    frame = _frame([("a", "x \n"), ("b", "x\n")], 0)
    answers = iter([False, True])  # trailing: no, line endings: yes
    frame._wx = SimpleNamespace(ICON_QUESTION=0, YES_NO=0, NO_DEFAULT=0, YES=1, NO=2)
    frame._show_message_box = lambda *a, **k: 1 if next(answers) else 2
    frame.open_compare_options()
    assert frame._compare_options == CompareOptions(
        ignore_trailing_whitespace=False, ignore_line_endings=True
    )


def test_same_named_tabs_move_the_caret_in_the_active_tab_block() -> None:
    nl = chr(10)
    sources = [("Untitled", "X" + nl + "alpha" + nl), ("Untitled", "alpha" + nl + "Y" + nl)]
    frame = _frame(sources, 1)
    assert frame._start_compare_session(sources, tab_indexes=[0, 1])
    session = frame._compare_session
    group = next(
        g for g in session.groups if any(b.source_index == 1 and b.start_line for b in g.blocks)
    )
    blocks = {b.source_index: b for b in group.blocks}
    assert blocks[1].start_line == 2
    frame._focus_active_document_on_difference(group)
    # Line 2 of the active tab, not the other tab's gap before line 1.
    assert frame.editor.pos == len("alpha" + nl)
