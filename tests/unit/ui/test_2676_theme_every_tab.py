"""#2676 (#4700): the theme follows every editor tab, not only the active one.

``_apply_theme`` coloured ``self.editor`` and nothing else, so a tab that was
in the background when the theme changed, and every tab opened afterwards,
kept the other theme's colours inside the new chrome. Three things are held
here: every open tab is coloured, a new tab starts in the theme, and colouring
moves no focus and changes nothing about a document.
"""

from __future__ import annotations

import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest

from quill.core.document import Document
from quill.ui.main_frame import MainFrame

DARK_TEXT, DARK_PAGE, DARK_CHROME = (230, 230, 230), (30, 30, 30), (45, 45, 45)
SYSTEM = {1: "system text", 2: "system page", 3: "system chrome"}


class _Window:
    def __init__(self) -> None:
        self.fg: object = None
        self.bg: object = None
        self.calls: list[str] = []
        self.modified = False

    def SetForegroundColour(self, colour: object) -> bool:  # noqa: N802
        self.fg = colour
        self.calls.append("fg")
        self.modified = True  # what a real rich control does with a colour
        return True

    def IsModified(self) -> bool:  # noqa: N802
        return self.modified

    def DiscardEdits(self) -> None:  # noqa: N802
        self.modified = False

    def SetBackgroundColour(self, colour: object) -> bool:  # noqa: N802
        self.bg = colour
        self.calls.append("bg")
        return True

    def Refresh(self) -> None:  # noqa: N802
        self.calls.append("refresh")

    def __getattr__(self, name: str) -> object:
        # SetFocus, SetValue, ChangeValue, SetSelection, MarkDirty...: a theme
        # has no business calling any of them.
        raise AssertionError(f"theming must not call {name}")


class _GridSurface:
    """The CSV grid and the structured Word view: an editor that is no window."""


class _Wx:
    SYS_COLOUR_WINDOWTEXT, SYS_COLOUR_WINDOW, SYS_COLOUR_3DFACE = 1, 2, 3
    Colour = staticmethod(lambda r, g, b: (r, g, b))
    SystemSettings = SimpleNamespace(GetColour=SYSTEM.__getitem__)
    CallAfter = staticmethod(lambda *_args: None)


def _frame(monkeypatch: pytest.MonkeyPatch, editors: list[object], active: int) -> MainFrame:
    monkeypatch.setattr(MainFrame, "apply_editor_font", lambda self: None)
    monkeypatch.setattr(MainFrame, "apply_status_bar_visibility", lambda self: None)
    frame = MainFrame.__new__(MainFrame)
    frame._wx = _Wx()
    frame.frame = Mock()
    frame.statusbar = Mock()
    frame.settings = SimpleNamespace(theme="system")
    frame._document_tabs = [
        SimpleNamespace(editor=editor, editor_mode="markup", document=Document(text=f"doc {i}"))
        for i, editor in enumerate(editors)
    ]
    frame._active_tab_index = active
    frame.editor = editors[active]
    frame.document = frame._document_tabs[active].document
    return frame


def test_dark_theme_reaches_every_open_tab_and_touches_nothing_else(monkeypatch) -> None:
    editors = [_Window(), _Window(), _Window()]
    frame = _frame(monkeypatch, editors, active=1)
    documents = [tab.document for tab in frame._document_tabs]
    before = [(doc.text, doc.modified) for doc in documents]

    frame._apply_theme("dark")

    for editor in editors:  # the inactive ones are what #2676 is about
        assert (editor.fg, editor.bg) == (DARK_TEXT, DARK_PAGE)
        assert editor.calls == ["fg", "bg", "refresh"]
        assert editor.modified is False, "a colour is not an edit"
    assert frame._active_tab_index == 1 and frame.editor is editors[1]
    assert [(doc.text, doc.modified) for doc in documents] == before
    frame.frame.SetFocus.assert_not_called()
    frame.frame.SetBackgroundColour.assert_called_once_with(DARK_CHROME)


def test_a_tab_with_unsaved_typing_keeps_its_modified_flag(monkeypatch) -> None:
    editors = [_Window(), _Window()]
    editors[0].modified = True
    frame = _frame(monkeypatch, editors, active=1)
    frame._apply_theme("dark")
    assert [editor.modified for editor in editors] == [True, False]


def test_turning_dark_off_reaches_every_tab_too(monkeypatch) -> None:
    editors = [_Window(), _Window()]
    frame = _frame(monkeypatch, editors, active=0)
    frame._apply_theme("dark")
    frame._apply_theme("system")
    assert [(e.fg, e.bg) for e in editors] == [(SYSTEM[1], SYSTEM[2])] * 2


def test_a_tab_that_is_not_a_text_control_is_skipped_even_in_front(monkeypatch) -> None:
    grid, text = _GridSurface(), _Window()
    frame = _frame(monkeypatch, [grid, text], active=0)
    frame._apply_theme("dark")  # used to raise AttributeError with the grid in front
    assert (text.fg, text.bg) == (DARK_TEXT, DARK_PAGE)


def test_a_tab_whose_control_has_gone_does_not_stop_the_others(monkeypatch) -> None:
    gone, text = _Window(), _Window()
    gone.SetForegroundColour = Mock(side_effect=RuntimeError("wrapped C/C++ object deleted"))
    frame = _frame(monkeypatch, [gone, text], active=1)
    frame._apply_theme("dark")
    assert (text.fg, text.bg) == (DARK_TEXT, DARK_PAGE)


@pytest.mark.skipif(sys.platform == "darwin", reason="the Windows and Linux editor surface")
@pytest.mark.parametrize(
    ("theme", "text", "page"), [("dark", DARK_TEXT, DARK_PAGE), ("system", SYSTEM[1], SYSTEM[2])]
)
def test_a_new_tab_starts_in_the_theme_before_its_text_goes_in(
    monkeypatch, theme, text, page
) -> None:
    owner = MainFrame.__new__(MainFrame)
    wx = owner._wx = MagicMock()
    wx.Colour.side_effect = lambda r, g, b: (r, g, b)
    wx.SystemSettings.GetColour.side_effect = {
        wx.SYS_COLOUR_WINDOWTEXT: SYSTEM[1],
        wx.SYS_COLOUR_WINDOW: SYSTEM[2],
        wx.SYS_COLOUR_3DFACE: SYSTEM[3],
    }.__getitem__
    owner.notebook, owner.settings = Mock(), SimpleNamespace(theme=theme)
    owner._document_tabs = []
    for name in (
        "_apply_silent_accessible",
        "_bind_editor_events",
        "_prepare_tab_sources",
        "_restore_document_memory",
        "_load_inline_notes_for",
        "_refresh_sessions_menu",
    ):
        setattr(owner, name, Mock())
    editor = Mock()
    splitter = wx.SplitterWindow.return_value = Mock()
    splitter.GetDPIScaleFactor.return_value = 1.0
    splitter.GetClientSize.return_value = SimpleNamespace(x=1600)
    splitter.GetSashSize.return_value = 4
    monkeypatch.setattr(
        "quill.ui.richedit_rtf_surface.create_richedit_rtf", Mock(return_value=editor)
    )

    owner._create_document_tab(Document(text="hello"), select=False)

    editor.SetForegroundColour.assert_called_once_with(text)
    editor.SetBackgroundColour.assert_called_once_with(page)
    names = [call[0] for call in editor.method_calls]
    assert names.index("SetForegroundColour") < names.index("ChangeValue")
    editor.SetFocus.assert_not_called()  # select=False: a background tab takes no focus


def test_colouring_a_real_editor_changes_no_text_caret_or_modified_state(wx_session_app) -> None:
    """The live half: a real rich text control, themed while it holds a document."""
    import wx

    from quill.ui.main_frame_rich_theme import RichThemeMixin

    class _Host(RichThemeMixin):
        _wx = wx

    frame = wx.Frame(None)
    try:
        editor = wx.TextCtrl(frame, style=wx.TE_MULTILINE | wx.TE_RICH2)
        editor.ChangeValue("first line\nsecond line")
        editor.SetSelection(3, 8)
        editor.DiscardEdits()
        changes: list[object] = []
        editor.Bind(wx.EVT_TEXT, changes.append)
        focus_before = wx.Window.FindFocus()

        host = _Host()
        text, page, _chrome = host._theme_colours("dark")
        host._theme_editor(editor, text, page, rich=False)

        assert editor.GetBackgroundColour() == wx.Colour(30, 30, 30)
        assert editor.GetForegroundColour() == wx.Colour(230, 230, 230)
        assert editor.GetValue() == "first line\nsecond line"
        assert editor.GetSelection() == (3, 8)
        assert editor.IsModified() is False
        assert changes == [], "a colour is not an edit"
        assert wx.Window.FindFocus() is focus_before
    finally:
        frame.Destroy()
