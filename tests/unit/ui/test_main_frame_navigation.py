from __future__ import annotations

import re
import types
from pathlib import Path

import pytest

import quill.ui.main_frame as main_frame_module
from quill.core.a11y_regions import RegionTracker
from quill.core.document import Document
from quill.core.epub import EpubBook, EpubChapter, EpubHeading
from quill.core.features import FEATURE_DEFINITIONS, PROFILE_DEFINITIONS, feature_for_command
from quill.core.locations import LocationRing
from quill.core.search import SearchOptions
from quill.core.spellcheck import Misspelling
from quill.ui import main_frame_spell_voice
from quill.ui.main_frame import MainFrame


@pytest.fixture(autouse=True)
def _isolated_quill_data_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))


class _Editor:
    def __init__(self, text: str, insertion_point: int = 0) -> None:
        self._text = text
        self._insertion_point = insertion_point
        self.selection: tuple[int, int] = (insertion_point, insertion_point)
        self.focused = False

    def GetValue(self) -> str:
        return self._text

    def GetInsertionPoint(self) -> int:
        return self._insertion_point

    def SetInsertionPoint(self, value: int) -> None:
        self._insertion_point = value

    def SetSelection(self, start: int, end: int) -> None:
        self.selection = (start, end)

    def ChangeValue(self, value: str) -> None:
        self._text = value

    def Replace(self, start: int, end: int, value: str) -> None:
        self._text = f"{self._text[:start]}{value}{self._text[end:]}"
        self._insertion_point = start + len(value)

    def SetFocus(self) -> None:
        self.focused = True

    def GetSelection(self) -> tuple[int, int]:
        return self.selection


class _StatusBar:
    def __init__(self) -> None:
        self.focused = False
        self.status: dict[int, str] = {}

    def SetFocus(self) -> None:
        self.focused = True

    def SetStatusText(self, value: str, index: int = 0) -> None:
        self.status[index] = value

    def SetFieldsCount(self, count: int) -> None:
        self.fields_count = count

    def SetStatusWidths(self, widths: list[int]) -> None:
        self.widths = widths


class _Frame:
    def __init__(self) -> None:
        self.focused = False
        self.title = ""

    def SetFocus(self) -> None:
        self.focused = True

    def SetTitle(self, title: str) -> None:
        self.title = title


class _Notebook:
    def __init__(self) -> None:
        self.pages: list[object] = []
        self.selection = 0
        self.titles: list[str] = []
        self.visible = True

    def Bind(self, *_args: object, **_kwargs: object) -> None:
        return None

    def Show(self, value: bool = True) -> None:
        self.visible = value

    def Hide(self) -> None:
        self.visible = False

    def AddPage(self, page: object, title: str, select: bool = False) -> None:
        self.pages.append(page)
        self.titles.append(title)
        if select:
            self.selection = len(self.pages) - 1

    def DeletePage(self, index: int) -> None:
        del self.pages[index]
        del self.titles[index]
        if self.selection >= len(self.pages):
            self.selection = max(0, len(self.pages) - 1)

    def GetSelection(self) -> int:
        return self.selection

    def SetSelection(self, index: int) -> None:
        self.selection = index

    def ChangeSelection(self, index: int) -> None:
        self.selection = index

    def GetPageCount(self) -> int:
        return len(self.pages)

    def SetPageText(self, index: int, title: str) -> None:
        self.titles[index] = title

    def GetPageText(self, index: int) -> str:
        return self.titles[index]


class _MenuItem:
    def __init__(self, menu_id: int, label: str) -> None:
        self.menu_id = menu_id
        self.label = label

    def Enable(self, _enabled: bool) -> None:
        return None


class _Menu:
    def __init__(self) -> None:
        self.items: list[_MenuItem] = []

    def GetMenuItemCount(self) -> int:
        return len(self.items)

    def FindItemByPosition(self, position: int) -> _MenuItem | None:
        if position < 0 or position >= len(self.items):
            return None
        return self.items[position]

    def DestroyItem(self, item: _MenuItem) -> None:
        self.items.remove(item)

    def Append(self, menu_id: int, label: str) -> _MenuItem:
        item = _MenuItem(menu_id, label)
        self.items.append(item)
        return item

    def AppendSeparator(self) -> None:
        return None


def _build_frame(text: str, insertion_point: int = 0) -> MainFrame:
    frame = MainFrame.__new__(MainFrame)
    # text= keeps the stub document in sync with the stub editor, as the
    # real app does on every EVT_TEXT -- the statusbar reads document.text
    # for display since #1346 round 2 (zero buffer marshals).
    frame.document = Document(path=Path("note.md"), text=text)
    frame.editor = _Editor(text=text, insertion_point=insertion_point)
    frame.statusbar = _StatusBar()
    frame.frame = _Frame()
    frame.notebook = _Notebook()
    frame._sessions_menu = _Menu()
    frame._session_menu_ids = {}
    frame._location_ring = LocationRing()
    frame._region_tracker = RegionTracker()
    frame._active_region = "Editor"
    frame._region_tracker.enter("Editor")
    frame._status_message = "Ready"
    frame._overwrite_mode = False
    frame._insert_key_down = False
    frame._extend_selection_mode = False
    frame._extend_selection_anchor = None
    frame._compare_session = None
    frame._compare_ignore_trailing_spaces = True
    frame._compare_ignore_line_endings = True
    frame._external_change_watcher = None
    frame._external_change_timer = None
    frame._document_tabs = [type("Tab", (), {"editor": frame.editor, "document": frame.document})()]
    frame._active_tab_index = 0
    frame.notebook.AddPage(object(), frame.document.name, select=True)
    frame.settings = type(
        "Settings",
        (),
        {
            "persistent_undo": False,
            "wrap_find": True,
            "show_tab_control": False,
            "title_bar_path_mode": "name",
            "dirty_title_style": "text",
            "status_bar_order": ["message", "line_column", "mode", "selection", "file_path"],
            "status_bar_hidden": ["selection"],
            # Keep the browse-mode prewarm a no-op in the shared harness: these
            # tests don't exercise it, and it otherwise needs wx/CallLater wiring.
            "browse_mode_preload_cache": False,
        },
    )()
    # Session state normally set in __init__: the F6 region rotation reads tab-
    # control visibility, and the Tab handler reads the literal-tab mode.
    frame._tab_control_visible = bool(frame.settings.show_tab_control)
    frame._tab_inserts_literal = False
    return frame


def test_navigate_next_region_focuses_status_bar() -> None:
    frame = _build_frame("hello")
    frame.navigate_next_region()
    assert frame._active_region == "Status Bar"
    assert frame.statusbar.focused is True


def test_navigating_to_the_status_bar_says_the_region_like_every_other_region(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The status bar used to be the exception, and for a reason that is gone.

    Its cells announced themselves on focus -- label and value, the pair the
    screen reader already reads off the button -- so the generic region line
    was suppressed to stop "Status Bar" being said twice. The cells stopped
    announcing on 2026-09-17 (GATE-13, bad.md H3), so the exception went with
    them: one line, spoken once, naming the only thing the reader cannot know.
    """
    frame = _build_frame("hello")
    frame.navigate_next_region()

    assert frame._active_region == "Status Bar"
    assert frame._status_message == "Focused Status Bar region"


def test_a_cell_focus_says_nothing_at_all(monkeypatch: pytest.MonkeyPatch) -> None:
    """The button carries its own name and value; saying them again is noise.

    Every arrow press along the bar was spoken twice before this. Over-
    announcing is the failure nobody files -- it reads as "this app is chatty"
    rather than as a bug -- which is exactly why GATE-13 exists.
    """
    import quill.ui.main_frame_statusbar as statusbar_module

    spoken: list[str] = []
    monkeypatch.setattr(statusbar_module, "announce", lambda message: spoken.append(message))

    frame = _build_frame("hello")
    frame._statusbar_cells = [
        statusbar_module._StatusBarCell(item="message", button=object()),
        statusbar_module._StatusBarCell(item="line_column", button=object()),
    ]

    class _Event:
        def __init__(self) -> None:
            self.skipped = False

        def Skip(self) -> None:
            self.skipped = True

    event = _Event()
    frame._on_statusbar_cell_focus(event, "line_column")
    assert spoken == []
    assert event.skipped is True
    # It still tracks which cell has focus, which is what the arrow keys need.
    assert frame._active_statusbar_cell_index == 1


def _attach_split_preview(frame: MainFrame) -> object:
    """Give the active tab a visible side-preview pane (split open)."""

    class _PreviewControl:
        def __init__(self) -> None:
            self.focused = False

        def SetFocus(self) -> None:
            self.focused = True

    class _Splitter:
        def IsSplit(self) -> bool:
            return True

    preview = type("Preview", (), {"control": _PreviewControl()})()
    tab = frame._document_tabs[0]
    tab.preview = preview
    tab.splitter = _Splitter()
    return preview.control


def test_navigate_next_region_includes_preview_when_split() -> None:
    frame = _build_frame("# hi")
    preview_control = _attach_split_preview(frame)
    # Editor -> Preview -> Status Bar -> Editor
    frame.navigate_next_region()
    assert frame._active_region == "Preview"
    assert preview_control.focused is True
    frame.navigate_next_region()
    assert frame._active_region == "Status Bar"
    assert frame.statusbar.focused is True
    frame.navigate_next_region()
    assert frame._active_region == "Editor"
    assert frame.editor.focused is True


def test_navigate_previous_region_reaches_preview() -> None:
    frame = _build_frame("# hi")
    preview_control = _attach_split_preview(frame)
    # Shift+F6 from Editor wraps backwards to Status Bar, then Preview.
    frame.navigate_previous_region()
    assert frame._active_region == "Status Bar"
    frame.navigate_previous_region()
    assert frame._active_region == "Preview"
    assert preview_control.focused is True


def test_navigate_region_skips_preview_when_hidden() -> None:
    frame = _build_frame("hello")
    # No split preview attached: rotation stays Editor <-> Status Bar.
    frame.navigate_next_region()
    assert frame._active_region == "Status Bar"
    frame.navigate_next_region()
    assert frame._active_region == "Editor"


def test_document_tabs_region_present_when_tab_control_visible() -> None:
    frame = _build_frame("hello")
    frame._tab_control_visible = True
    labels = frame._current_focus_region_labels()
    assert "Document Tabs" in labels
    # Rotation order: Editor -> Document Tabs -> Status Bar.
    assert labels.index("Document Tabs") == labels.index("Editor") + 1


def test_document_tabs_region_absent_when_tab_control_hidden() -> None:
    frame = _build_frame("hello")
    frame._tab_control_visible = False
    assert "Document Tabs" not in frame._current_focus_region_labels()


def test_misspellings_behind_message_counts_the_other_direction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Patched in quill.core.spellcheck, which is where the sentence now lives:
    # it moved out of main_frame_spellcheck.py on 2026-09-16 so QUILL Lite could
    # say it too (bad.md S9), and a test that patches the module that merely
    # calls it patches nothing.
    from quill.core import spellcheck as mf
    from quill.core.spellcheck import Misspelling

    # The unit env has no real spell backend, so drive the message logic with a
    # single known misspelling at [0, 5) (a stand-in for "teest good").
    miss = Misspelling(word="teest", start=0, end=5)
    monkeypatch.setattr(mf, "list_misspellings", lambda _t, _d, **_k: [miss])
    monkeypatch.setattr(
        mf, "next_misspelling", lambda _t, c, _d, **_k: miss if c <= miss.start else None
    )
    monkeypatch.setattr(
        mf, "previous_misspelling", lambda _t, c, _d, **_k: miss if c > miss.end else None
    )
    frame = _build_frame("teest good")
    # Caret past the only misspelling: nothing ahead, one behind.
    ahead = frame._misspellings_behind_message("teest good", 10, {"good"}, ahead=True)
    assert ahead == "No misspellings ahead; 1 misspelling behind"
    # Caret before it: nothing behind, one ahead.
    behind = frame._misspellings_behind_message("teest good", 0, {"good"}, ahead=False)
    assert behind == "No misspellings behind; 1 misspelling ahead"


def test_misspellings_behind_message_reports_none_when_clean(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.core import spellcheck as mf

    monkeypatch.setattr(mf, "list_misspellings", lambda _t, _d, **_k: [])
    monkeypatch.setattr(mf, "next_misspelling", lambda _t, _c, _d, **_k: None)
    monkeypatch.setattr(mf, "previous_misspelling", lambda _t, _c, _d, **_k: None)
    frame = _build_frame("good good")
    assert (
        frame._misspellings_behind_message("good good", 9, {"good"}, ahead=True)
        == "No misspellings found"
    )


def test_match_bracket_moves_to_match() -> None:
    text = "alpha (one [two] three)"
    frame = _build_frame(text, insertion_point=text.index("["))
    frame.match_bracket()
    assert frame.editor.GetInsertionPoint() == text.index("]")


def test_navigate_next_structure_moves_to_heading() -> None:
    text = "intro\n## Heading\nbody"
    frame = _build_frame(text, insertion_point=0)
    frame.navigate_next_structure()
    assert frame.editor.GetInsertionPoint() == text.index("## Heading")


def test_navigate_next_heading_announces_level_and_ordinal() -> None:
    text = "# Top\nIntro\n## Child\nBody\n### Grandchild\nMore\n"
    frame = _build_frame(text, insertion_point=0)
    statuses: list[str] = []
    # `_announce_navigation_move` routes through `_quill_feedback` rather than
    # `_set_status` directly.  Override `_quill_feedback` to capture the
    # announced message regardless of the user's browse_mode_feedback setting.
    frame._quill_feedback = lambda message, **_kw: statuses.append(message)  # type: ignore[method-assign]
    # The default browse_mode_move_detail is "position", so the announcement
    # includes the line and column.  Pin it explicitly so a future default
    # change does not silently drift the expected message.
    frame.settings.browse_mode_move_detail = "position"

    frame.navigate_next_heading()

    # "Moved to next heading" went, and "H2" became "Heading 2" (bad.md R15).
    # You pressed the next-heading key: that you moved to the next heading is
    # the one thing you already knew, which is what GATE-13 is about -- and it
    # is what every screen reader says navigating headings on a web page. The
    # "2 of 3" stays, because it is the only part that says where you are in
    # the document rather than what is under the caret. QUILL Lite says exactly
    # this sentence now.
    assert statuses == ["Heading 2, 2 of 3: Child at line 3, column 1"]


def test_heading_navigation_speaks_once_not_again_on_key_release() -> None:
    """The caret cue must not repeat a heading the command already named."""
    text = "# Top\nIntro\n## Child\nBody\n"
    frame = _build_frame(text, insertion_point=text.index("Intro"))
    spoken: list[str] = []
    frame._quill_feedback = lambda message, **_kw: spoken.append(message)  # type: ignore[method-assign]
    frame._announce = lambda message, **_kw: spoken.append(message)  # type: ignore[method-assign]
    frame._document_text_for_display = lambda: text  # type: ignore[method-assign]
    frame._current_editor_mode = lambda: "markup"  # type: ignore[method-assign]
    frame._effective_markup_kind = lambda: "markdown"  # type: ignore[method-assign]
    frame.settings.browse_mode_move_detail = "position"
    frame.reset_structure_announcer()
    frame.announce_structure_at_caret()  # latch where the caret starts

    frame.navigate_next_heading()
    frame.announce_structure_at_caret()  # the hook that fires on key release

    assert len(spoken) == 1, spoken


def test_navigate_previous_heading_announces_level_and_ordinal() -> None:
    text = "# Top\nIntro\n## Child\nBody\n### Grandchild\nMore\n"
    frame = _build_frame(text, insertion_point=len(text))
    statuses: list[str] = []
    frame._quill_feedback = lambda message, **_kw: statuses.append(message)  # type: ignore[method-assign]
    frame.settings.browse_mode_move_detail = "position"

    frame.navigate_previous_heading()

    assert statuses == ["Heading 3, 3 of 3: Grandchild at line 5, column 1"]


def test_select_line_announces_scope_and_word_count() -> None:
    text = "one two three\nsecond line\n"
    frame = _build_frame(text, insertion_point=0)
    statuses: list[str] = []
    frame._set_status = statuses.append  # type: ignore[method-assign]

    frame.select_line()

    # No trailing full stop: the sentence comes from
    # quill.core.selection.describe_selection now, which is QUILL Lite's shape
    # as well, and QUILL Lite's announcement vocabulary carries none (bad.md
    # L14). One shape means one punctuation too.
    assert statuses == ["Selected line, 3 words"]


def test_select_paragraph_announces_scope_and_word_count() -> None:
    text = "alpha beta\ngamma\n\nnext paragraph\n"
    frame = _build_frame(text, insertion_point=0)
    statuses: list[str] = []
    frame._set_status = statuses.append  # type: ignore[method-assign]

    frame.select_paragraph()

    assert statuses == ["Selected paragraph, 3 words"]


def test_an_f8_span_says_which_lines_it_reached() -> None:
    """The one selection that carries a line range, and the only one that needs
    it: an F8 span is arbitrary, so its reach cannot be worked out from a scope
    name the way "Selected paragraph" can (bad.md L14, 5.3)."""
    frame = _build_frame("one two three\nsecond line\n", insertion_point=0)
    statuses: list[str] = []
    frame._set_status = statuses.append  # type: ignore[method-assign]
    frame._selection_anchor = 0
    frame.editor.SetInsertionPoint(18)

    frame.complete_selection()

    assert statuses == ["Selected 4 words, lines 1 to 2"]


def test_completing_an_empty_f8_span_says_nothing_was_selected() -> None:
    """It used to announce "Selected 0 characters, line 1 column 1 to line 1
    column 1" -- a number, a place, and the same place again, to say the one
    thing that matters: nothing happened. QUILL Lite's wording is the one a
    listener can act on (bad.md L11)."""
    frame = _build_frame("one two three\n", insertion_point=4)
    statuses: list[str] = []
    frame._set_status = statuses.append  # type: ignore[method-assign]
    frame._selection_anchor = 4

    frame.complete_selection()

    assert statuses == ["Selection cancelled, nothing selected"]


def test_a_structural_select_on_a_blank_line_says_which_thing_is_missing() -> None:
    """ "Selected line, 0 words" reports that something happened when nothing
    did (bad.md L11)."""
    frame = _build_frame("\n\nafter\n", insertion_point=0)
    statuses: list[str] = []
    frame._set_status = statuses.append  # type: ignore[method-assign]

    frame.select_paragraph()

    assert statuses == ["No paragraph at the cursor"]


def test_a_structural_select_is_remembered_for_reselect() -> None:
    """Only F8 ever set _last_selection, so the four commands people actually
    reach for were the four Ctrl+Shift+F8 could not put back (bad.md L5)."""
    frame = _build_frame("one two three\nsecond line\n", insertion_point=0)
    frame._set_status = lambda *_a, **_k: None  # type: ignore[method-assign]

    frame.select_line()

    assert frame._last_selection == (0, 13)


def test_clearing_a_selection_is_remembered_too() -> None:
    """Clearing one is exactly the action people want undone (bad.md L5)."""
    frame = _build_frame("one two three\n", insertion_point=0)
    frame._set_status = lambda *_a, **_k: None  # type: ignore[method-assign]
    frame.editor.SetSelection(0, 7)

    frame.unselect_all()

    assert frame._last_selection == (0, 7)


def test_select_line_announces_singular_word() -> None:
    text = "solo\nmore\n"
    frame = _build_frame(text, insertion_point=0)
    statuses: list[str] = []
    frame._set_status = statuses.append  # type: ignore[method-assign]

    frame.select_line()

    assert statuses == ["Selected line, 1 word"]


def test_expand_selection_grows_and_announces_scope() -> None:
    text = "alpha beta gamma\n\nsecond paragraph\n"
    frame = _build_frame(text, insertion_point=2)
    frame.editor.SetSelection(2, 2)
    statuses: list[str] = []
    frame._set_status = statuses.append  # type: ignore[method-assign]

    frame.expand_selection()

    assert frame.editor.GetSelection() != (2, 2)
    assert statuses and statuses[-1].startswith("Selected ")


def test_shrink_selection_restores_previous_span() -> None:
    text = "alpha beta gamma\n\nsecond paragraph\n"
    frame = _build_frame(text, insertion_point=2)
    frame.editor.SetSelection(2, 2)
    frame.expand_selection()
    expanded = frame.editor.GetSelection()
    frame.expand_selection()
    assert frame.editor.GetSelection() != expanded

    frame.shrink_selection()

    assert frame.editor.GetSelection() == expanded


def test_shrink_selection_with_nothing_smaller_says_so() -> None:
    text = "alpha beta\n"
    frame = _build_frame(text, insertion_point=0)
    statuses: list[str] = []
    frame._set_status = statuses.append  # type: ignore[method-assign]

    frame.shrink_selection()

    assert statuses == ["Nothing smaller to select"]


def test_shrink_never_jumps_to_a_span_you_have_left() -> None:
    """The bug the expansion stack was (bad.md L3), reproduced live 2026-09-17.

    Expand around one paragraph, then select something else entirely. The stack
    still held the first span and Shrink popped it, so the command took you
    somewhere you had not been for several keystrokes -- and the stack could
    hold an empty pair too, so Shrink would collapse the selection and announce
    that it had shrunk something.

    It computes from the text now, which is what QUILL Lite has always done and
    is strictly better rather than merely simpler: a history can only answer
    for selections you reached by *expanding*, and the text can answer for any
    selection at all.
    """
    text = "alpha beta gamma\n\nsecond paragraph here\n"
    frame = _build_frame(text, insertion_point=0)
    frame._set_status = lambda *_a, **_k: None  # type: ignore[method-assign]

    frame.editor.SetSelection(0, 16)
    frame.expand_selection()
    # ...and now somewhere else entirely.
    frame.editor.SetSelection(18, 39)

    frame.shrink_selection()

    start, end = frame.editor.GetSelection()
    assert (start, end) != (0, 16), "Shrink jumped back to the span you left"
    assert 18 <= start < end <= 39, f"shrank outside the current selection: {(start, end)}"


def test_persistent_undo_steps_across_history() -> None:
    frame = _build_frame("one", insertion_point=0)
    frame.settings = type(
        "Settings",
        (),
        {
            "persistent_undo": True,
            "wrap_find": True,
            "show_tab_control": False,
            "title_bar_path_mode": "name",
            "dirty_title_style": "text",
            "status_bar_order": ["message", "line_column", "mode", "selection", "file_path"],
            "status_bar_hidden": ["selection"],
        },
    )()
    frame._persistent_undo_history = ["one", "two", "three"]
    frame._persistent_undo_index = 2
    frame._suspend_persistent_undo = False
    frame._step_persistent_undo(-1)
    assert frame.editor.GetValue() == "two"


def test_statusbar_shows_line_and_column() -> None:
    frame = _build_frame("one\ntwo", insertion_point=5)
    frame._apply_statusbar_layout()
    assert frame.statusbar.fields_count == 6
    assert frame.statusbar.status[1] == "Ln 2, Col 2"
    assert frame.statusbar.status[2] == "Insert"


def test_statusbar_respects_order_and_hidden_items() -> None:
    frame = _build_frame("hello", insertion_point=1)
    frame.settings.status_bar_order = ["line_column", "mode", "file_path", "message", "selection"]
    frame.settings.status_bar_hidden = ["file_path", "selection"]
    frame._apply_statusbar_layout()
    assert frame.statusbar.fields_count == 5
    assert frame.statusbar.status[0] == "Ln 1, Col 2"
    assert frame.statusbar.status[1] == "Insert"


def test_refresh_title_uses_full_path_when_enabled() -> None:
    frame = _build_frame("hello", insertion_point=0)
    frame.document.modified = True
    frame.settings.title_bar_path_mode = "full_path"
    frame.settings.dirty_title_style = "asterisk"

    frame._refresh_title()

    assert frame.frame.title == f"{frame.document.path} * - {main_frame_module._APP_TITLE_VERSION}"


def test_statusbar_hides_file_path_when_title_uses_full_path() -> None:
    frame = _build_frame("hello", insertion_point=0)
    frame.settings.title_bar_path_mode = "full_path"

    items = frame._statusbar_items()

    assert "file_path" not in items


def test_statusbar_hides_cells_for_disabled_features() -> None:
    """A feature-gated status-bar cell must drop out when its feature is off.

    The original behaviour rendered the cell with the text "Unavailable in
    current profile" instead of hiding it, which contradicted the user-facing
    promise that toggling a feature flag removes its affordance from the UI.
    """
    frame = _build_frame("hello", insertion_point=0)
    frame.features = types.SimpleNamespace(
        is_enabled=lambda feature_id: feature_id not in {"core.read_aloud", "core.analysis"}
    )
    frame._status_message = "Ready"

    items = frame._statusbar_items()

    # Cells that map to enabled features stay; cells that map to disabled
    # features disappear entirely so the bar reflects the active profile.
    assert "word_count" not in items
    assert "read_aloud" not in items
    # Cells with no feature mapping (or always-on features) remain.
    assert "message" in items
    assert "line_column" in items


def test_statusbar_message_hides_when_it_duplicates_another_visible_cell() -> None:
    """The generic Message cell has nothing left to say once another visible
    cell is already showing the exact same text -- saying it twice through two
    different cells is confusing noise, not extra information."""
    frame = _build_frame("hello", insertion_point=0)
    line_column_text = frame._statusbar_text_for_item("line_column")
    frame._status_message = line_column_text

    items = frame._statusbar_items()

    assert "message" not in items
    assert "line_column" in items


def test_statusbar_message_stays_when_it_says_something_new() -> None:
    frame = _build_frame("hello", insertion_point=0)
    frame._status_message = "Saved"

    items = frame._statusbar_items()

    assert "message" in items


def test_statusbar_hides_modified_message_when_title_shows_dirty_state() -> None:
    frame = _build_frame("hello", insertion_point=0)
    frame.document.modified = True
    frame.settings.dirty_title_style = "text"
    frame._status_message = "Modified"

    message = frame._statusbar_text_for_item("message")

    assert message == "Ready"


def test_refresh_title_uses_asterisk_text_dirty_style() -> None:
    frame = _build_frame("hello", insertion_point=0)
    frame.document.modified = True
    frame.settings.title_bar_path_mode = "name"
    frame.settings.dirty_title_style = "asterisk_text"

    frame._refresh_title()

    assert frame.frame.title == f"note.md * [modified] - {main_frame_module._APP_TITLE_VERSION}"


def test_window_title_includes_app_version_for_screen_readers() -> None:
    """#615: window title must surface the QUILL version so screen readers
    announcing the focused window (JAWS Insert+T, NVDA+T, Narrator Caps+H)
    speak the version. The Ctrl+JAWSKey+V path lives in the OS layer and
    reads the launcher's VersionInfo, which the portable build does not
    have; the window title is the only in-process channel that reaches
    every screen reader.
    """
    frame = _build_frame("hello", insertion_point=0)
    frame.settings.title_bar_path_mode = "name"
    frame.settings.dirty_title_style = "asterisk"

    frame._refresh_title()

    assert main_frame_module._APP_TITLE_VERSION in frame.frame.title
    assert "QUILL for All" in frame.frame.title
    # The version string must include a SemVer-style "N.N.N" so JAWS does
    # not announce only the brand. Assert the major.minor.patch triple is
    # present without hardcoding the release (build_info drives the actual
    # value, e.g. "0.8.0 Beta 1"), so this does not go stale on version bumps.
    assert re.search(r"\d+\.\d+\.\d+", main_frame_module._APP_TITLE_VERSION)


def test_feature_coverage_maps_new_surfaces_to_known_features() -> None:
    assert set(MainFrame._STATUS_BAR_FEATURES.values()) <= set(FEATURE_DEFINITIONS)

    command_ids = [
        "tools.profiles_and_features_settings",
        "help.switch_feature_profile",
        "help.undo_last_profile_change",
        "help.reset_feature_profile",
        "help.run_profile_onboarding",
        "help.why_dont_i_see_feature",
        "help.feature_profile_health_check",
        "tools.regex_helper",
        "tools.status_bar_settings",
        "tools.open_welcome_guide",
        "tools.open_keyboard_reference",
        "tools.read_aloud_start_pause",
        "tools.read_aloud_stop",
        "tools.announcement_backend",
        "tools.announcement_trace_toggle",
    ]
    assert all(feature_for_command(command_id) in FEATURE_DEFINITIONS for command_id in command_ids)


def test_increase_heading_level_for_markdown_line() -> None:
    frame = _build_frame("# Heading", insertion_point=2)
    frame.increase_heading_level()
    assert frame.editor.GetValue() == "## Heading"


def test_next_document_switches_active_tab() -> None:
    frame = _build_frame("one", insertion_point=0)
    second_editor = _Editor("two", insertion_point=0)
    second_doc = Document(path=Path("two.md"))
    frame._document_tabs.append(
        type("Tab", (), {"editor": second_editor, "document": second_doc})()
    )
    frame.notebook.AddPage(object(), "two.md", select=False)
    frame.notebook.selection = 0
    frame.next_document()
    assert frame.document.path == Path("two.md")
    assert frame.editor.GetValue() == "two"


def test_close_current_document_removes_tab() -> None:
    frame = _build_frame("one", insertion_point=0)
    second_editor = _Editor("two", insertion_point=0)
    second_doc = Document(path=Path("two.md"))
    frame._document_tabs.append(
        type("Tab", (), {"editor": second_editor, "document": second_doc})()
    )
    frame.notebook.AddPage(object(), "two.md", select=False)
    frame.notebook.selection = 1
    frame._prompt_to_save_active_document = lambda _label: True  # type: ignore[assignment]
    frame.close_current_document()
    assert len(frame._document_tabs) == 1
    assert frame.document.path == Path("note.md")


def test_prompt_to_save_active_document_saves_when_requested() -> None:
    frame = _build_frame("one", insertion_point=0)
    frame.document.modified = True
    frame._wx = type("WX", (), {"ID_YES": 1, "ID_CANCEL": 0})()
    actions: list[str] = []

    frame._prompt_unsaved_changes_action = lambda *_a, **_k: 1  # type: ignore[method-assign]

    def _save_file() -> None:
        actions.append("saved")
        frame.document.modified = False

    frame.save_file = _save_file  # type: ignore[method-assign]

    assert frame._prompt_to_save_active_document("closing") is True
    assert actions == ["saved"]


def test_prompt_to_save_active_document_cancels_when_requested() -> None:
    frame = _build_frame("one", insertion_point=0)
    frame.document.modified = True
    frame._wx = type("WX", (), {"ID_YES": 1, "ID_CANCEL": 0})()
    frame._prompt_unsaved_changes_action = lambda *_a, **_k: 0  # type: ignore[method-assign]

    assert frame._prompt_to_save_active_document("closing") is False


def test_prompt_to_save_active_document_discards_when_requested() -> None:
    frame = _build_frame("one", insertion_point=0)
    frame.document.modified = True
    frame._wx = type("WX", (), {"ID_YES": 1, "ID_CANCEL": 0, "ID_NO": 2})()
    frame._prompt_unsaved_changes_action = lambda *_a, **_k: 2  # type: ignore[method-assign]

    assert frame._prompt_to_save_active_document("closing") is True


def test_confirm_discard_changes_accepts_reload_only() -> None:
    frame = _build_frame("one", insertion_point=0)
    frame._wx = type("WX", (), {"ID_YES": 1, "ID_CANCEL": 0})()
    frame._prompt_unsaved_changes_action = lambda *_a, **_k: 1  # type: ignore[method-assign]

    assert frame._confirm_discard_changes() is True


def test_compare_group_builder_classifies_case_only_changes() -> None:
    frame = _build_frame("Alpha")
    groups = frame._build_compare_groups([("left.txt", "Alpha\n"), ("right.txt", "alpha\n")])
    assert len(groups) == 1
    assert groups[0].kind == "case-only"


def test_compare_group_builder_ignores_trailing_space_when_enabled() -> None:
    frame = _build_frame("Alpha")
    frame._compare_ignore_trailing_spaces = True
    groups = frame._build_compare_groups([("left.txt", "Alpha\n"), ("right.txt", "Alpha   \n")])
    assert groups == []


class _KeyEvent:
    def __init__(self, key_code: int) -> None:
        self._key_code = key_code
        self.skipped = False
        self._control = False
        self._shift = False
        self._alt = False

    def GetKeyCode(self) -> int:
        return self._key_code

    def ControlDown(self) -> bool:
        return self._control

    def ShiftDown(self) -> bool:
        return self._shift

    def AltDown(self) -> bool:
        return self._alt

    def Skip(self) -> None:
        self.skipped = True


def test_insert_key_toggles_overwrite_mode_status() -> None:
    frame = _build_frame("hello", insertion_point=5)
    event = _KeyEvent(45)
    frame._wx = type("WX", (), {"WXK_INSERT": 45})()
    frame._on_editor_key_down(event)
    assert frame.statusbar.status[2] == "Overwrite"


def test_ctrl_shift_o_opens_outline_navigator_from_editor() -> None:
    frame = _build_frame("# Title", insertion_point=0)
    called = {"outline": False}

    def fake_open_outline_navigator() -> None:
        called["outline"] = True

    # Ctrl+Shift+O is dispatched through the registry (#4716 R7), so the
    # outline command must be registered with the chord, as the real app does.
    from quill.core.commands import CommandRegistry

    frame.commands = CommandRegistry()
    frame.commands.register(
        "navigate.outline", "Outline", fake_open_outline_navigator, "Ctrl+Shift+O"
    )
    event = _KeyEvent(ord("O"))
    event._control = True
    event._shift = True
    frame._wx = type("WX", (), {"WXK_INSERT": 45, "WXK_F8": 119})()

    frame._on_editor_key_down(event)

    assert called["outline"] is True


def test_enter_continues_markdown_list_item() -> None:
    frame = _build_frame("- item", insertion_point=6)
    frame._wx = type(
        "WX",
        (),
        {
            "WXK_INSERT": 45,
            "WXK_F8": 119,
            "WXK_RETURN": 13,
            "WXK_NUMPAD_ENTER": 370,
            "WXK_TAB": 9,
        },
    )()
    event = _KeyEvent(13)

    frame._on_editor_key_down(event)

    assert frame.editor.GetValue() == "- item\n- "
    assert frame._status_message == "Continued list item"


def test_enter_on_a_list_item_leaves_a_guarded_document_alone() -> None:
    """The Read-Only Guard (2026-10-16): Enter's list continuation is an edit."""
    frame = _build_frame("- item", insertion_point=6)
    frame.document.source_metadata["read_only_guard"] = True
    frame._wx = type(
        "WX",
        (),
        {
            "WXK_INSERT": 45,
            "WXK_F8": 119,
            "WXK_RETURN": 13,
            "WXK_NUMPAD_ENTER": 370,
            "WXK_TAB": 9,
            "WXK_ESCAPE": 27,
            "WXK_SPACE": 32,
        },
    )()
    event = _KeyEvent(13)

    frame._on_editor_key_down(event)

    assert frame.editor.GetValue() == "- item"


def test_enter_on_empty_list_item_exits_list() -> None:
    frame = _build_frame("- ", insertion_point=2)
    frame._wx = type(
        "WX",
        (),
        {
            "WXK_INSERT": 45,
            "WXK_F8": 119,
            "WXK_RETURN": 13,
            "WXK_NUMPAD_ENTER": 370,
            "WXK_TAB": 9,
        },
    )()
    event = _KeyEvent(13)

    frame._on_editor_key_down(event)

    assert frame.editor.GetValue() == ""
    assert frame._status_message == "Exited list"


def test_tab_and_shift_tab_adjust_list_nesting() -> None:
    frame = _build_frame("- one\n- two", insertion_point=8)
    frame._wx = type(
        "WX",
        (),
        {
            "WXK_INSERT": 45,
            "WXK_F8": 119,
            "WXK_RETURN": 13,
            "WXK_NUMPAD_ENTER": 370,
            "WXK_TAB": 9,
        },
    )()
    event = _KeyEvent(9)
    frame._on_editor_key_down(event)
    assert frame.editor.GetValue() == "- one\n    - two"
    assert frame._status_message == "Nested list item"

    shift_event = _KeyEvent(9)
    shift_event._shift = True
    frame._on_editor_key_down(shift_event)
    assert frame.editor.GetValue() == "- one\n- two"
    assert frame._status_message == "Promoted list item"


def test_extract_list_manager_state_tracks_nested_items() -> None:
    frame = _build_frame("- Parent\n    - [x] Child\n1. Ordered", insertion_point=14)

    state = frame._extract_list_manager_state()

    assert state is not None
    assert [item.kind for item in state.items] == ["bullet", "task", "ordered"]
    assert [item.level for item in state.items] == [0, 1, 0]


def test_list_manager_move_uses_sibling_subtree_operation() -> None:
    from pathlib import Path

    source = Path("quill/ui/main_frame_list_manager.py").read_text(encoding="utf-8")
    assert "from quill.core.lists.nesting import move_subtree" in source
    assert "move_subtree(working_items, index, -1)" in source
    assert "move_subtree(working_items, index, 1)" in source


def test_open_outline_navigator_routes_epub_to_epub_navigator() -> None:
    frame = _build_frame("# EPUB: Book", insertion_point=0)
    frame.document.path = Path("book.epub")
    called = {"epub": False}

    def fake_open_epub_navigator() -> None:
        called["epub"] = True

    frame.open_epub_navigator = fake_open_epub_navigator  # type: ignore[method-assign]

    frame.open_outline_navigator()

    assert called["epub"] is True


def test_open_outline_navigator_reports_plain_text_as_unsupported() -> None:
    frame = _build_frame("Plain text", insertion_point=0)
    frame.document.path = Path("notes.txt")
    frame._build_outline_navigator_nodes = lambda: (_ for _ in ()).throw(  # type: ignore[method-assign]
        AssertionError("outline nodes should not be built for plain text")
    )

    frame.open_outline_navigator()

    assert frame._status_message == "Outline is not available for plain text files"


# The live-execution Preferences tests that drove the old wx.SingleChoiceDialog
# "choose then OK then open" flow were removed when that picker was replaced by
# the multi-page Preferences hub (a wx.Listbook/wx.Toolbook book control). The
# hub is wx-heavy and cannot be exercised headlessly, so its wiring is pinned by
# the source-contract test in tests/unit/ui/test_preferences_hub_wiring.py.


def test_build_outline_navigator_nodes_tracks_heading_hierarchy() -> None:
    frame = _build_frame("# Title\nBody\n## Child\nText\n# Next\n", insertion_point=0)

    nodes = frame._build_outline_navigator_nodes()

    assert [node.label for node in nodes] == ["Title", "Next"]
    assert [node.label for node in nodes[0].children] == ["Child"]
    assert "## Child" in nodes[0].children[0].preview
    assert nodes[0].children[0].action_label == "Jump to Heading"


def test_build_epub_navigator_nodes_uses_chapter_titles_and_preview() -> None:
    frame = _build_frame("# EPUB", insertion_point=0)
    book = EpubBook(
        title="Sample Book",
        chapters=(
            EpubChapter(
                title="One",
                href="one.xhtml",
                text="Heading First chapter",
                headings=(EpubHeading(level=1, title="Heading"),),
            ),
            EpubChapter(title="Two", href="two.xhtml", text="Second chapter"),
        ),
    )

    nodes = frame._build_epub_navigator_nodes(book)

    assert [node.label for node in nodes] == ["One", "Two"]
    assert nodes[0].action_label == "Open Chapter"
    assert nodes[0].children[0].label == "Heading"
    assert nodes[0].children[0].action_label == "Jump to Heading"
    assert "First chapter" in nodes[0].preview


def test_refresh_contextual_menu_disables_insert_table_for_plain_documents() -> None:
    frame = _build_frame("Heading-like text\n- item\n", insertion_point=0)
    frame.document.path = Path("note.txt")

    class _TrackedMenuItem:
        def __init__(self) -> None:
            self.enabled: bool | None = None

        def Enable(self, enabled: bool) -> None:
            self.enabled = enabled

    class _MenuBar:
        def __init__(self, table_item: _TrackedMenuItem) -> None:
            self._table_item = table_item

        def FindItemById(self, item_id: int) -> object | None:
            if item_id == frame._id_insert_table:
                return self._table_item
            return None

    table_item = _TrackedMenuItem()
    frame.frame.GetMenuBar = lambda: _MenuBar(table_item)  # type: ignore[attr-defined]
    frame._id_insert_markdown_tag = 1001
    frame._id_heading_1 = 1002
    frame._id_heading_2 = 1003
    frame._id_heading_3 = 1004
    frame._id_heading_4 = 1005
    frame._id_heading_5 = 1006
    frame._id_heading_6 = 1007
    frame._id_insert_bullet_list = 1008
    frame._id_insert_numbered_list = 1009
    frame._id_insert_task_list = 1010
    frame._id_insert_code_block = 1011
    frame._id_insert_footnote = 1012
    frame._id_insert_table = 1013
    frame._id_insert_html_tag = 1014

    frame._refresh_contextual_menu_items()

    assert table_item.enabled is False


def test_find_heading_position_returns_matching_heading_offset() -> None:
    frame = _build_frame("# EPUB", insertion_point=0)
    chapter_text = "# Chapter\n\nIntro text Heading body\n"

    position = frame._find_heading_position(chapter_text, "Heading", 0)

    assert position == chapter_text.index("Heading")


def test_build_misspelling_navigator_nodes_uses_line_and_column() -> None:
    frame = _build_frame("hello\nwrng word\n", insertion_point=0)
    nodes = frame._build_misspelling_navigator_nodes([Misspelling(word="wrng", start=6, end=10)])

    assert nodes[0].label == "wrng (Ln 2, Col 1)"
    assert nodes[0].action_label == "Jump to Occurrence"
    assert "wrng word" in nodes[0].preview


def test_open_misspelling_list_jumps_to_selected_occurrence(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    frame = _build_frame("hello\nwrng word\n", insertion_point=0)
    item = Misspelling(word="wrng", start=6, end=10)
    frame._spell_dictionary = lambda: {"hello", "word"}  # type: ignore[method-assign]
    frame._show_tree_navigator = lambda **_kwargs: item  # type: ignore[method-assign]
    monkeypatch.setattr(
        "quill.ui.main_frame_spellcheck.list_misspellings",
        lambda _text, _dictionary, **_k: [item],
    )

    frame.open_misspelling_list()

    assert frame.editor.GetInsertionPoint() == 6
    assert frame.editor.selection == (6, 10)


def test_list_bookmarks_jumps_to_selected_bookmark() -> None:
    frame = _build_frame("alpha\nbeta\n", insertion_point=0)
    frame._bookmarks = {"Middle": 6}
    frame._show_tree_navigator = lambda **_kwargs: "Middle"  # type: ignore[method-assign]

    frame.list_bookmarks()

    assert frame.editor.GetInsertionPoint() == 6
    assert frame._status_message == 'Jumped to bookmark "Middle"'


def test_go_to_bookmark_jumps_and_wires_modal_ids() -> None:
    # Regression for #85: Go To Bookmark must reliably show a dismissible
    # dialog with a guaranteed selection and move the caret to the bookmark.
    frame = _build_frame("alpha\nbeta\n", insertion_point=0)
    frame._bookmarks = {"Middle": 6}
    captured: dict[str, object] = {}

    class _ChoiceDialog:
        def __init__(
            self, _parent: object, _message: str, _caption: str, choices: list[str]
        ) -> None:
            self.choices = choices
            self.selection = -1
            self.affirmative_id: int | None = None
            self.escape_id: int | None = None
            captured["dialog"] = self

        def __enter__(self) -> _ChoiceDialog:
            return self

        def __exit__(self, *_args: object) -> None:
            return None

        def SetSelection(self, selection: int) -> None:
            self.selection = selection

        def SetAffirmativeId(self, value: int) -> None:
            self.affirmative_id = value

        def SetEscapeId(self, value: int) -> None:
            self.escape_id = value

        def GetStringSelection(self) -> str:
            return self.choices[self.selection]

    frame._wx = type(
        "WX",
        (),
        {"SingleChoiceDialog": _ChoiceDialog, "ID_OK": 1, "ID_CANCEL": 0},
    )()
    frame._show_modal_dialog = lambda _dialog, _label: 1  # type: ignore[method-assign]

    frame.go_to_bookmark()

    dialog = captured["dialog"]
    assert dialog.selection == 0  # a default selection is guaranteed  # type: ignore[attr-defined]
    assert dialog.affirmative_id == 1  # type: ignore[attr-defined]
    assert dialog.escape_id == 0  # type: ignore[attr-defined]
    assert frame.editor.GetInsertionPoint() == 6
    assert frame._status_message == 'Jumped to bookmark "Middle"'


def test_go_to_bookmark_without_bookmarks_announces() -> None:
    frame = _build_frame("alpha\nbeta\n", insertion_point=0)
    frame._bookmarks = {}
    frame._wx = type("WX", (), {"ID_OK": 1, "ID_CANCEL": 0})()

    frame.go_to_bookmark()

    assert frame._status_message == "No bookmarks available. Bookmarks are named jump points."


def test_set_temp_bookmark_then_go_to_it_round_trips() -> None:
    frame = _build_frame("alpha\nbeta\ngamma\n", insertion_point=12)
    frame._temp_bookmark = None
    frame._active_tab = lambda: frame._document_tabs[frame._active_tab_index]  # type: ignore[method-assign]

    frame.set_temp_bookmark()
    assert frame._status_message == "Temporary bookmark set"
    assert frame._temp_bookmark == 12

    frame.editor.SetInsertionPoint(0)
    frame.go_to_temp_bookmark()

    assert frame.editor.GetInsertionPoint() == 12
    assert frame._status_message == "Jumped to temporary bookmark"


def test_go_to_temp_bookmark_when_unset_announces() -> None:
    frame = _build_frame("alpha\n", insertion_point=0)
    frame._temp_bookmark = None

    frame.go_to_temp_bookmark()

    assert frame._status_message == "No temporary bookmark set"


def test_temp_bookmark_commands_are_registered_with_chords_and_a_feature() -> None:
    """#1317: temp bookmarks lost their command ids, chords, and menu items.

    The historical Ctrl+Shift+K / Alt+Shift+K chords were reassigned to Unquote
    Lines and Keep Unique Lines, leaving both commands unreachable. Guard the
    re-registration surface so it cannot silently regress again.
    """
    from quill.core.feature_command_map import COMMAND_FEATURE_MAP
    from quill.core.keymap import DEFAULT_KEYMAP
    from quill.core.keymap_packs import _PACK_LABELS

    # Ctrl+J went to Justify on 2026-09-16 -- Word's key, WordPad's and
    # QUILL Lite's -- and the temporary bookmark took the chord Justify
    # vacated. Go To keeps Ctrl+Shift+J, so the pair stays a pair.
    assert DEFAULT_KEYMAP["navigate.set_temp_bookmark"] == "Ctrl+Alt+J"
    assert DEFAULT_KEYMAP["navigate.go_to_temp_bookmark"] == "Ctrl+Shift+J"
    assert _PACK_LABELS["navigate.set_temp_bookmark"] == "Set Temporary Bookmark"
    assert _PACK_LABELS["navigate.go_to_temp_bookmark"] == "Go to Temporary Bookmark"
    assert COMMAND_FEATURE_MAP["navigate.set_temp_bookmark"] == "core.navigate"
    assert COMMAND_FEATURE_MAP["navigate.go_to_temp_bookmark"] == "core.navigate"


def test_temp_bookmark_chords_do_not_collide_with_another_default() -> None:
    from quill.core.keymap import DEFAULT_KEYMAP

    owners = [cmd for cmd, chord in DEFAULT_KEYMAP.items() if chord == "Ctrl+Alt+J"]
    owners_ctrl_shift_j = [cmd for cmd, chord in DEFAULT_KEYMAP.items() if chord == "Ctrl+Shift+J"]
    assert owners == ["navigate.set_temp_bookmark"]
    assert owners_ctrl_shift_j == ["navigate.go_to_temp_bookmark"]
    # And the chord it gave up is Justify's, alone.
    assert [cmd for cmd, chord in DEFAULT_KEYMAP.items() if chord == "Ctrl+J"] == ["format.justify"]


def test_toggle_fold_folds_then_unfolds_heading_section() -> None:
    frame = _build_frame("# Title\nBody line one\nBody line two\n", insertion_point=0)
    frame._folded_regions = set()

    frame.toggle_fold()
    assert frame._status_message == 'Folded: 3 lines under "Title"'
    assert len(frame._folded_regions) == 1

    frame.toggle_fold()
    assert frame._status_message == 'Unfolded: "Title"'
    assert frame._folded_regions == set()


def test_toggle_fold_with_no_region_announces() -> None:
    frame = _build_frame("plain text, no headings\n", insertion_point=0)
    frame._folded_regions = set()

    frame.toggle_fold()

    assert frame._status_message == "No foldable region at the cursor"


def test_next_fold_jumps_to_next_heading_and_announces_state() -> None:
    text = "# One\nAAA\n# Two\nBBB\n"
    frame = _build_frame(text, insertion_point=0)
    frame._folded_regions = set()

    frame.next_fold()

    assert frame.editor.GetInsertionPoint() == text.index("# Two")
    assert frame._status_message == '"Two", expanded, 2 lines'


def test_previous_fold_jumps_back_and_announces_folded_state() -> None:
    text = "# One\nAAA\n# Two\nBBB\n"
    frame = _build_frame(text, insertion_point=len(text))
    frame._folded_regions = {(0, text.index("# Two"))}

    frame.previous_fold()

    assert frame.editor.GetInsertionPoint() == text.index("# Two")
    assert frame._status_message == '"Two", expanded, 2 lines'

    frame.editor.SetInsertionPoint(text.index("# Two"))
    frame.previous_fold()

    assert frame.editor.GetInsertionPoint() == 0
    assert frame._status_message == '"One", folded, 2 lines'


def test_list_folds_jumps_to_selected_region() -> None:
    text = "# One\nAAA\n# Two\nBBB\n"
    frame = _build_frame(text, insertion_point=0)
    frame._folded_regions = set()
    two_start = text.index("# Two")
    frame._show_tree_navigator = lambda **_kwargs: (two_start, len(text))  # type: ignore[method-assign]

    frame.list_folds()

    assert frame.editor.GetInsertionPoint() == two_start
    assert frame._status_message == '"Two", expanded, 2 lines'


def test_list_folds_with_no_regions_announces() -> None:
    frame = _build_frame("plain text\n", insertion_point=0)
    frame._folded_regions = set()

    frame.list_folds()

    assert frame._status_message == "No foldable regions in this document"


def test_a_fold_follows_its_section_when_text_is_added_above_it() -> None:
    """#3223: the fold is the section's, not two offsets' (shared with QUILL Lite)."""
    text = "# One\nAAA\n# Two\nBBB\n"
    frame = _build_frame(text, insertion_point=text.index("BBB"))
    frame._folded_regions = set()
    frame.toggle_fold()
    assert frame._status_message == 'Folded: 2 lines under "Two"'

    edited = "A new first paragraph.\n\n" + text
    frame.editor = _Editor(text=edited, insertion_point=edited.index("# One"))
    frame.next_fold()

    assert frame._status_message == '"Two", folded, 2 lines'


def test_deleting_a_section_does_not_fold_the_one_that_took_its_place() -> None:
    text = "# Aaa\nxxxx\n# Bbb\nyyyy\n# Ccc\nzzzz\n"
    frame = _build_frame(text, insertion_point=0)
    frame._folded_regions = set()
    frame.toggle_fold()
    assert frame._status_message == 'Folded: 2 lines under "Aaa"'

    edited = text[len("# Aaa\nxxxx\n") :]
    frame.editor = _Editor(text=edited, insertion_point=len(edited))
    frame.previous_fold()
    frame.previous_fold()

    assert frame._status_message == '"Bbb", expanded, 2 lines'
    assert frame._folded_regions == set()


def test_selection_action_specs_adapt_to_scope() -> None:
    frame = _build_frame("alpha beta gamma", insertion_point=0)

    word_labels = [label for label, _action in frame._selection_action_specs("word", None)]
    assert "Upper case" in word_labels
    assert "Sort lines ascending" not in word_labels
    assert "Bold" not in word_labels

    block_labels = [label for label, _action in frame._selection_action_specs("block", "markdown")]
    assert "Sort lines ascending" in block_labels
    assert "Toggle line comment" in block_labels
    assert "Bold" in block_labels


def test_quill_key_selection_actions_runs_chosen_action() -> None:
    frame = _build_frame("alpha beta gamma", insertion_point=0)
    frame.editor.SetSelection(0, 5)  # "alpha"
    frame._active_markup_surface = lambda: None  # type: ignore[method-assign]
    called: list[str] = []
    frame.format_upper_case = lambda: called.append("upper")  # type: ignore[method-assign]

    class _ChoiceDialog:
        def __init__(
            self, _parent: object, _message: str, _caption: str, choices: list[str]
        ) -> None:
            self.choices = choices
            self.selection = -1

        def __enter__(self) -> _ChoiceDialog:
            return self

        def __exit__(self, *_args: object) -> None:
            return None

        def SetSelection(self, selection: int) -> None:
            self.selection = selection

        def SetAffirmativeId(self, _value: int) -> None:
            return None

        def SetEscapeId(self, _value: int) -> None:
            return None

        def GetStringSelection(self) -> str:
            return "Upper case"

    frame._wx = type(
        "WX",
        (),
        {"SingleChoiceDialog": _ChoiceDialog, "ID_OK": 1, "ID_CANCEL": 0},
    )()
    frame._show_modal_dialog = lambda _dialog, _label: 1  # type: ignore[method-assign]

    frame.quill_key_selection_actions()

    assert called == ["upper"]


def test_quill_key_selection_actions_without_selection_announces() -> None:
    frame = _build_frame("alpha beta gamma", insertion_point=3)
    frame.editor.SetSelection(3, 3)
    frame._wx = type("WX", (), {"ID_OK": 1, "ID_CANCEL": 0})()

    frame.quill_key_selection_actions()

    assert frame._status_message == "Select text first to use selection actions"


def test_previous_misspelling_jumps_to_prior_item() -> None:
    frame = _build_frame(
        "wrng\nhello\nlaterbad\n",
        insertion_point=len("wrng\nhello\nlaterbad"),
    )
    frame._spell_dictionary = lambda: {"hello"}  # type: ignore[method-assign]

    frame.previous_misspelling()

    assert frame.editor.GetInsertionPoint() == 11
    assert frame.editor.selection == (11, 19)
    assert frame._status_message == 'Previous misspelling: "laterbad"'


def test_misspelling_context_text_prefers_sentence() -> None:
    frame = _build_frame("This has wrng spelling. Another sentence here.", insertion_point=0)
    item = Misspelling(word="wrng", start=9, end=13)

    context = frame._misspelling_context_text(frame.editor.GetValue(), item)

    assert context == "This has wrng spelling."


def test_spell_word_for_speech_separates_letters_and_symbols() -> None:
    frame = _build_frame("placeholder", insertion_point=0)

    spoken = frame._spell_word_for_speech("can't-do_it")

    assert spoken == "C, A, N, apostrophe, T, dash, D, O, underscore, I, T"


def test_spellcheck_speech_message_includes_single_suggestion_spelling() -> None:
    frame = _build_frame("placeholder", insertion_point=0)

    message = frame._spellcheck_speech_message("wrng", "wrong")

    assert 'Misspelled word: "wrng".' in message
    assert "Spelling: W, R, N, G." in message
    assert 'Only suggestion: "wrong".' in message
    assert "Suggestion spelling: W, R, O, N, G." in message


def test_find_next_does_not_wrap_when_setting_disabled() -> None:
    frame = _build_frame("alpha beta alpha", insertion_point=len("alpha beta alpha"))
    frame._last_find_query = "alpha"
    frame._last_search_options = SearchOptions()
    frame.settings.wrap_find = False

    frame.find_next()

    # Reworded 2026-09-10: the old sentence named neither the end it stopped at
    # nor the fix. Wrapping-off is not "there is no such text" -- the answer is
    # to go to the other end and press again -- and a listener who is told the
    # wrong one of those stops looking for a word that is in the document.
    assert frame._status_message == (
        "No more matches. Reached the end of the document, and wrapping is off."
    )


def test_find_next_wraps_when_setting_enabled() -> None:
    frame = _build_frame("alpha beta alpha", insertion_point=len("alpha beta alpha"))
    frame._last_find_query = "alpha"
    frame._last_search_options = SearchOptions()
    frame.settings.wrap_find = True

    frame.find_next()

    assert frame.editor.selection == (0, 5)
    assert frame._status_message.endswith("(wrapped)")


def test_find_reuses_matches_until_text_document_query_or_options_change(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import quill.core.search as search_module

    frame = _build_frame("alpha beta alpha", insertion_point=0)
    frame._last_find_query = "alpha"
    frame._last_search_options = SearchOptions()
    frame.settings.wrap_find = True
    calls = 0
    real_find_matches = search_module.find_matches

    def counted(text: str, query: str, options: SearchOptions) -> list[tuple[int, int]]:
        nonlocal calls
        calls += 1
        return real_find_matches(text, query, options)

    monkeypatch.setattr(search_module, "find_matches", counted)

    frame.find_next()
    frame.find_previous()
    assert calls == 1

    frame._last_search_options = SearchOptions(case_sensitive=True)
    frame.find_next()
    assert calls == 2

    frame.editor._text = "alpha changed alpha"
    frame.find_next()
    assert calls == 3

    frame.document = Document(path=Path("other.md"), text=frame.editor._text)
    frame.find_next()
    assert calls == 4


def test_sort_lines_descending_uses_undo_preserving_replace_path() -> None:
    frame = _build_frame("a\nc\nb\n", insertion_point=0)
    frame.editor.SetSelection(0, len(frame.editor.GetValue()))
    frame.sort_lines_descending()

    assert frame.editor.GetValue() == "c\nb\na\n"


class _FindEvent:
    """Stand-in for wx FindDialogEvent (GetFindString/GetReplaceString/GetFlags)."""

    def __init__(self, find: str, replace: str = "", flags: int = 1) -> None:
        self._find = find
        self._replace = replace
        self._flags = flags

    def GetFindString(self) -> str:
        return self._find

    def GetReplaceString(self) -> str:
        return self._replace

    def GetFlags(self) -> int:
        return self._flags


_FIND_WX = type(
    "WX",
    (),
    {"FR_DOWN": 1, "FR_WHOLEWORD": 2, "FR_MATCHCASE": 4, "ICON_ERROR": 0, "OK": 0},
)


def test_replace_all_uses_undo_preserving_replace_path() -> None:
    frame = _build_frame("alpha beta alpha", insertion_point=0)
    frame._wx = _FIND_WX()
    frame._show_message_box = lambda *_args, **_kwargs: 1  # type: ignore[method-assign]

    # Native Replace dialog "Replace All" button fires EVT_FIND_REPLACE_ALL.
    frame._on_find_replace_all_event(_FindEvent("alpha", "omega"))

    assert frame.editor.GetValue() == "omega beta omega"


def test_replace_text_replaces_next_match() -> None:
    frame = _build_frame("alpha beta alpha", insertion_point=0)
    frame._wx = _FIND_WX()

    # Native Replace dialog "Replace" button fires EVT_FIND_REPLACE.
    frame._on_find_replace_event(_FindEvent("alpha", "omega"))

    assert frame.editor.GetValue() == "omega beta alpha"
    assert frame._status_message == "Replaced at position 1"


def test_replace_text_wraps_when_enabled() -> None:
    frame = _build_frame("alpha beta alpha", insertion_point=len("alpha beta alpha"))
    frame._wx = _FIND_WX()
    frame.settings.wrap_find = True

    frame._on_find_replace_event(_FindEvent("alpha", "omega"))

    assert frame.editor.GetValue() == "omega beta alpha"
    assert frame._status_message.endswith("(wrapped)")


def test_tab_key_indents_using_configured_mode() -> None:
    frame = _build_frame("alpha", insertion_point=0)
    frame.settings.indent_with_tabs = True
    frame.settings.indent_size = 2
    frame._wx = type("WX", (), {"WXK_INSERT": 45, "WXK_F8": 119, "WXK_TAB": 9})()
    event = _KeyEvent(9)

    frame._on_editor_key_down(event)

    assert frame.editor.GetValue() == "\talpha"


def test_shift_tab_outdents_using_configured_mode() -> None:
    frame = _build_frame("\talpha", insertion_point=1)
    frame.settings.indent_with_tabs = True
    frame.settings.indent_size = 2
    frame._wx = type("WX", (), {"WXK_INSERT": 45, "WXK_F8": 119, "WXK_TAB": 9})()
    event = _KeyEvent(9)
    event._shift = True

    frame._on_editor_key_down(event)

    assert frame.editor.GetValue() == "alpha"


def test_notebook_enter_focuses_active_document() -> None:
    frame = _build_frame("alpha", insertion_point=0)
    frame._activate_tab = lambda _index: None  # type: ignore[method-assign]
    frame._wx = type(
        "WX",
        (),
        {
            "WXK_RETURN": 13,
            "WXK_NUMPAD_ENTER": 13,
            "WXK_SPACE": 32,
            "WXK_TAB": 9,
            "NOT_FOUND": -1,
        },
    )()
    event = _KeyEvent(13)

    frame._on_notebook_key_down(event)

    assert frame.editor.focused is True
    assert frame._status_message.startswith("Focused document ")


def test_profile_choice_label_includes_description() -> None:
    frame = _build_frame("alpha", insertion_point=0)
    profile = PROFILE_DEFINITIONS["essential"]
    label = frame._profile_choice_label(profile)

    assert label.startswith("Essential — ")
    assert str(profile.description) in label


def test_print_document_cancel_reports_cancelled() -> None:
    frame = _build_frame("alpha", insertion_point=0)
    frame._print_data = object()
    frame._build_text_printout = lambda *_args, **_kwargs: type(  # type: ignore[method-assign]
        "_Printout",
        (),
        {"Destroy": lambda self: None},
    )()
    frame._show_message_box = lambda *_args, **_kwargs: None  # type: ignore[method-assign]

    class _Printer:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            return

        def Print(self, *_args: object, **_kwargs: object) -> bool:
            return False

        def GetLastError(self) -> int:
            return 2

    frame._wx = type(
        "WX",
        (),
        {
            "PrintDialogData": staticmethod(lambda data: data),
            "Printer": _Printer,
            "PRINTER_NO_ERROR": 0,
            "PRINTER_CANCELLED": 2,
            "ICON_ERROR": 0,
            "OK": 0,
        },
    )()

    frame.print_document()

    assert frame._status_message == "Printing cancelled"


def test_spellcheck_hint_bell_debounces_same_word(monkeypatch: pytest.MonkeyPatch) -> None:
    # A *finished* word: the alert now asks "what word did you just complete?"
    # rather than "is a word starting exactly at the caret misspelled?", which
    # is a question typing left to right never produces -- and is why this
    # feature had never once fired outside a test.
    frame = _build_frame("alpha wrng ", insertion_point=11)
    bells: list[str] = []
    frame._wx = type("WX", (), {"Bell": staticmethod(lambda: bells.append("bell"))})()
    frame._last_live_misspelling_feedback = None
    frame._last_live_misspelling_feedback_at = 0.0
    frame._spell_dictionary = lambda: {"alpha"}  # type: ignore[method-assign]
    # A clock that is *set*, not consumed. It used to be a three-item iterator,
    # which silently assumed the hint reads the clock exactly once per call --
    # so the moment anything else on the path took a reading (the status
    # message stamping itself for expiry, 2026-09-22) the test died of
    # StopIteration rather than of the behaviour it is about.
    now = [10.0]
    # The hint moved to main_frame_spell_voice when "how a misspelling is
    # voiced" became one subject in one module.
    monkeypatch.setattr(main_frame_spell_voice.time, "monotonic", lambda: now[0])
    # The alert prefers the sound pack's earcon and rings the bell only when the
    # sound system is off. The sound manager is process-global, so a test that
    # ran earlier and left it active with a pack loaded turned every bell here
    # into an earcon and this test failed by order alone. Pin it off.
    from quill.ui import sound_manager

    monkeypatch.setattr(sound_manager, "is_active", lambda: False)

    frame._announce_spellcheck_hint()
    now[0] = 10.1
    frame._announce_spellcheck_hint()
    now[0] = 11.2
    frame._announce_spellcheck_hint()

    assert bells == ["bell", "bell"]


def test_extend_selection_mode_moves_down_with_arrow_key() -> None:
    frame = _build_frame("one\ntwo", insertion_point=0)
    frame.toggle_extend_selection_mode(True)
    event = _KeyEvent(317)
    frame._wx = type(
        "WX",
        (),
        {
            "WXK_INSERT": 45,
            "WXK_F8": 119,
            "WXK_LEFT": 314,
            "WXK_RIGHT": 316,
            "WXK_UP": 315,
            "WXK_DOWN": 317,
            "WXK_HOME": 313,
            "WXK_END": 312,
            "WXK_PAGEUP": 366,
            "WXK_PAGEDOWN": 367,
            "WXK_ESCAPE": 27,
        },
    )()

    frame._on_editor_key_down(event)

    assert frame.editor.GetInsertionPoint() == 4
    assert frame.editor.selection == (4, 4)


def test_find_next_keeps_free_movement_when_mode_enabled() -> None:
    frame = _build_frame("alpha beta gamma alpha", insertion_point=0)
    frame.toggle_extend_selection_mode(True)
    frame.editor.SetInsertionPoint(1)
    frame._last_find_query = "alpha"
    frame._last_search_options = SearchOptions()

    frame.find_next()

    assert frame.editor.GetInsertionPoint() == 22
    assert frame.editor.selection == (22, 22)


def test_find_text_sets_anchor_and_keeps_free_movement_when_mode_is_on() -> None:
    frame = _build_frame("alpha beta alpha", insertion_point=6)
    frame._wx = _FIND_WX()
    frame.toggle_extend_selection_mode(True)
    frame._extend_selection_anchor = None

    # Native Find dialog Find / Find Next fires EVT_FIND / EVT_FIND_NEXT.
    frame._on_find_event(_FindEvent("alpha"))

    assert frame._extend_selection_anchor == 6
    assert frame.editor.selection == (16, 16)
    assert frame._status_message == "Found next at position 12"


def test_extend_selection_commits_on_non_movement_key_action() -> None:
    frame = _build_frame("alpha beta", insertion_point=0)
    frame.toggle_extend_selection_mode(True)
    frame.editor.SetInsertionPoint(5)
    frame.editor.SetSelection(5, 5)
    event = _KeyEvent(ord("X"))
    frame._wx = type(
        "WX",
        (),
        {
            "WXK_INSERT": 45,
            "WXK_F8": 119,
            "WXK_LEFT": 314,
            "WXK_RIGHT": 316,
            "WXK_UP": 315,
            "WXK_DOWN": 317,
            "WXK_HOME": 313,
            "WXK_END": 312,
            "WXK_PAGEUP": 366,
            "WXK_PAGEDOWN": 367,
            "WXK_ESCAPE": 27,
        },
    )()

    frame._on_editor_key_down(event)

    assert event.skipped is True
    assert frame.editor.selection == (0, 5)


def test_prompt_search_uses_web_form_and_maps_values(monkeypatch: pytest.MonkeyPatch) -> None:
    frame = _build_frame("alpha beta", insertion_point=0)
    frame._last_find_query = "alpha"
    frame._wx = object()
    captured: dict[str, object] = {}

    import quill.ui.web_form as web_form_module

    def _fake_show_web_form(parent: object, wx: object, *, title: str, fields: list, **_kw: object):
        captured["title"] = title
        captured["fields"] = fields
        return {
            "query": "needle",
            "mode": "Regular expression",
            "case_sensitive": True,
        }

    monkeypatch.setattr(web_form_module, "show_web_form", _fake_show_web_form)

    result = frame._prompt_search("Find")

    assert result is not None
    query, replacement, options = result
    assert query == "needle"
    assert replacement is None
    assert options.use_regex is True
    assert options.case_sensitive is True
    # The default query is seeded from the last find term.
    query_field = next(f for f in captured["fields"] if f["name"] == "query")
    assert query_field["value"] == "alpha"


def test_prompt_search_returns_none_when_cancelled(monkeypatch: pytest.MonkeyPatch) -> None:
    frame = _build_frame("alpha beta", insertion_point=0)
    frame._last_find_query = ""
    frame._search_history = []
    frame._wx = object()
    import quill.ui.web_form as web_form_module

    monkeypatch.setattr(web_form_module, "show_web_form", lambda *a, **k: None)
    assert frame._prompt_search("Find") is None


def test_prompt_search_replacement_includes_replace_field(monkeypatch: pytest.MonkeyPatch) -> None:
    frame = _build_frame("alpha beta", insertion_point=0)
    frame._last_find_query = ""
    frame._search_history = []
    frame._wx = object()
    import quill.ui.web_form as web_form_module

    def _fake(parent: object, wx: object, *, title: str, fields: list, **_kw: object):
        assert any(f["name"] == "replacement" for f in fields)
        return {"query": "a", "replacement": "b", "mode": "Plain text", "case_sensitive": False}

    monkeypatch.setattr(web_form_module, "show_web_form", _fake)
    result = frame._prompt_search("Replace", replacement=True)
    assert result is not None
    query, replacement, _options = result
    assert query == "a"
    assert replacement == "b"


def test_prompt_file_search_uses_modal_ids() -> None:
    frame = _build_frame("alpha beta", insertion_point=0)
    captured: dict[str, object] = {}

    class _Dialog:
        def __init__(self, _parent: object, title: str, size: tuple[int, int]) -> None:
            self.title = title
            self.size = size
            self.affirmative_id: int | None = None
            self.escape_id: int | None = None
            captured["dialog"] = self

        def CreateButtonSizer(self, _style: int) -> None:
            return None

        def SetAffirmativeId(self, value: int) -> None:
            self.affirmative_id = value

        def SetEscapeId(self, value: int) -> None:
            self.escape_id = value

        def SetSizerAndFit(self, _sizer: object) -> None:
            return None

        def Destroy(self) -> None:
            return None

    class _Panel:
        def __init__(self, _parent: object) -> None:
            return None

        def SetSizer(self, _sizer: object) -> None:
            return None

    class _BoxSizer:
        def __init__(self, _orientation: int) -> None:
            return None

        def Add(self, _item: object, *_args: object, **_kwargs: object) -> None:
            return None

        def AddSpacer(self, _size: int) -> None:
            return None

    class _FlexGridSizer(_BoxSizer):
        def __init__(self, *_args: object) -> None:
            return None

        def AddGrowableCol(self, _col: int, _proportion: int) -> None:
            return None

    class _Helped:
        def SetHelpText(self, _text: str) -> None:
            return None

    class _StaticText:
        def __init__(self, _parent: object, label: str) -> None:
            self.label = label

    class _DirPickerCtrl(_Helped):
        def __init__(self, _parent: object, path: str) -> None:
            self.path = path

        def GetPath(self) -> str:
            return self.path

    class _TextCtrl(_Helped):
        def __init__(self, _parent: object, value: str = "", style: int = 0) -> None:
            self.value = value
            self.style = style

        def GetValue(self) -> str:
            return self.value

        def SetFocus(self) -> None:
            return None

        def Bind(self, _event: object, _handler: object) -> None:
            return None

    class _Choice(_Helped):
        def __init__(self, _parent: object, choices: list[str]) -> None:
            self.choices = choices
            self.selection = 0

        def SetSelection(self, selection: int) -> None:
            self.selection = selection

        def GetSelection(self) -> int:
            return self.selection

        def GetStringSelection(self) -> str:
            return self.choices[self.selection]

    class _CheckBox(_Helped):
        def __init__(self, _parent: object, label: str) -> None:
            self.label = label
            self.value = False

        def GetValue(self) -> bool:
            return self.value

        def SetValue(self, value: bool) -> None:
            self.value = value

    wx = type(
        "WX",
        (),
        {
            "Dialog": _Dialog,
            "Panel": _Panel,
            "BoxSizer": _BoxSizer,
            "FlexGridSizer": _FlexGridSizer,
            "StaticText": _StaticText,
            "DirPickerCtrl": _DirPickerCtrl,
            "TextCtrl": _TextCtrl,
            "Choice": _Choice,
            "CheckBox": _CheckBox,
            "VERTICAL": 1,
            "ALIGN_CENTER_VERTICAL": 2,
            "EXPAND": 4,
            "ALL": 8,
            "LEFT": 16,
            "RIGHT": 32,
            "TOP": 64,
            "BOTTOM": 128,
            "ALIGN_RIGHT": 256,
            "OK": 1,
            "CANCEL": 2,
            "ID_OK": 1,
            "ID_CANCEL": 0,
            "TE_PROCESS_ENTER": 512,
            "EVT_TEXT_ENTER": object(),
        },
    )()
    frame._wx = wx

    def _show_modal(dialog: object, label: str) -> int:
        assert label == "Search in Files"
        assert dialog.affirmative_id == wx.ID_OK  # type: ignore[attr-defined]
        assert dialog.escape_id == wx.ID_CANCEL  # type: ignore[attr-defined]
        return wx.ID_CANCEL

    frame._show_modal_dialog = _show_modal  # type: ignore[method-assign]

    result = frame._prompt_file_search(replace=False)

    assert result is None


def test_show_notifications_dialog_opens_selected_target_explicitly() -> None:
    frame = MainFrame.__new__(MainFrame)

    class _Dialog:
        def __init__(self, _parent: object, title: str, size: tuple[int, int]) -> None:
            self.title = title
            self.size = size
            self.affirmative_id: int | None = None
            self.escape_id: int | None = None
            self.modal_result: int | None = None

        def SetAffirmativeId(self, value: int) -> None:
            self.affirmative_id = value

        def SetEscapeId(self, value: int) -> None:
            self.escape_id = value

        def SetSizer(self, _sizer: object) -> None:
            return

        def Destroy(self) -> None:
            return

        def EndModal(self, result: int) -> None:
            self.modal_result = result

    class _BoxSizer:
        def __init__(self, _orientation: int) -> None:
            return

        def Add(self, *_args: object, **_kwargs: object) -> None:
            return

        def AddStretchSpacer(self, _proportion: int) -> None:
            return

    class _StaticText:
        def __init__(self, _parent: object, label: str) -> None:
            self.label = label

    class _ListBox:
        def __init__(self, _parent: object, choices: list[str]) -> None:
            self.choices = choices
            self.selection = -1
            self.enabled = True
            self.handlers: dict[int, object] = {}

        def SetSelection(self, selection: int) -> None:
            self.selection = selection

        def GetSelection(self) -> int:
            return self.selection

        def Enable(self, enabled: bool) -> None:
            self.enabled = enabled

        def Bind(self, event_type: int, handler: object) -> None:
            self.handlers[event_type] = handler

    class _Button:
        made: list[_Button] = []

        def __init__(self, _parent: object, id: int | None = None, label: str = "") -> None:
            self.id = id
            self.label = label
            self.enabled = True
            self.handlers: dict[int, object] = {}
            type(self).made.append(self)

        def Enable(self, enabled: bool) -> None:
            self.enabled = enabled

        def Bind(self, event_type: int, handler: object) -> None:
            self.handlers[event_type] = handler

        def SetHelpText(self, _text: str) -> None:
            return

    wx = type(
        "WX",
        (),
        {
            "Dialog": _Dialog,
            "BoxSizer": _BoxSizer,
            "StaticText": _StaticText,
            "ListBox": _ListBox,
            "Button": _Button,
            "VERTICAL": 1,
            "HORIZONTAL": 2,
            "ALL": 4,
            "EXPAND": 8,
            "RIGHT": 16,
            "ID_CLEAR": 1001,
            "ID_CLOSE": 1000,
            "ID_OK": 1002,
            "NOT_FOUND": -1,
            "EVT_LISTBOX": 200,
            "EVT_LISTBOX_DCLICK": 202,
            "EVT_KEY_DOWN": 203,
            "EVT_BUTTON": 201,
            "CallAfter": lambda _wx, callback, *args: callback(*args),
        },
    )()
    frame._wx = wx
    frame.frame = object()
    frame._notifications = [
        types.SimpleNamespace(
            timestamp="2026-01-01T00:00:00Z",
            category="info",
            message="Done",
            target="dictation-transcript:0123456789abcdef0123456789abcdef",
        )
    ]
    frame._copy_to_clipboard = lambda _text: True
    frame._set_status = lambda _text: None
    opened: list[str] = []
    frame.open_notification_target = opened.append  # type: ignore[method-assign]

    def _show_modal(dialog: object, label: str) -> int:
        assert label == "Notifications"
        assert dialog.affirmative_id == wx.ID_OK  # type: ignore[attr-defined]
        assert dialog.escape_id == wx.ID_CLOSE  # type: ignore[attr-defined]
        open_button = next(button for button in _Button.made if button.label == "&Open")
        open_button.handlers[wx.EVT_BUTTON](None)  # type: ignore[index,operator]
        assert dialog.modal_result == wx.ID_OK  # type: ignore[attr-defined]
        return wx.ID_OK

    frame._show_modal_dialog = _show_modal  # type: ignore[method-assign]
    _Button.made.clear()

    result = frame._show_notifications_dialog()

    assert result == wx.ID_OK
    assert opened == ["dictation-transcript:0123456789abcdef0123456789abcdef"]


def test_find_previous_sets_anchor_and_keeps_free_movement_when_mode_is_on() -> None:
    frame = _build_frame("alpha beta alpha", insertion_point=len("alpha beta alpha"))
    frame._last_find_query = "alpha"
    frame._last_search_options = SearchOptions()
    frame.toggle_extend_selection_mode(True)
    frame._extend_selection_anchor = None

    frame.find_previous()

    assert frame._extend_selection_anchor == len("alpha beta alpha")
    assert frame.editor.selection == (11, 11)
    assert frame._status_message == "Found previous at position 12"


def test_command_run_commits_pending_extend_selection_for_text_commands() -> None:
    frame = _build_frame("alpha beta", insertion_point=0)
    frame.toggle_extend_selection_mode(True)
    frame.editor.SetInsertionPoint(5)
    frame.editor.SetSelection(5, 5)

    frame._on_command_run("format.bold")

    assert frame.editor.selection == (0, 5)


def test_command_run_does_not_commit_pending_extend_selection_for_search_navigation() -> None:
    frame = _build_frame("alpha beta", insertion_point=0)
    frame.toggle_extend_selection_mode(True)
    frame.editor.SetInsertionPoint(5)
    frame.editor.SetSelection(5, 5)

    frame._on_command_run("edit.find_next")

    assert frame.editor.selection == (5, 5)


def test_format_case_no_selection_targets_current_word() -> None:
    frame = _build_frame("hello world", insertion_point=1)

    frame.format_upper_case()

    assert frame.editor.GetValue() == "HELLO world"
    assert frame._status_message == "Upper case applied to current word"


def test_format_case_no_selection_on_whitespace_noops() -> None:
    frame = _build_frame("hello  world", insertion_point=6)

    frame.format_upper_case()

    assert frame.editor.GetValue() == "hello  world"
    assert frame._status_message == "No current word to transform"


def test_save_all_files_calls_save_file() -> None:
    frame = _build_frame("hello", insertion_point=0)
    frame.document.modified = True
    called = {"save": False}

    def fake_save_file() -> None:
        called["save"] = True

    frame.save_file = fake_save_file  # type: ignore[method-assign]
    frame.save_all_files()
    assert called["save"] is True


def test_restore_backup_loads_selected_snapshot(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    frame = _build_frame("hello", insertion_point=0)
    frame.document.path = tmp_path / "note.md"
    backup = tmp_path / "backup.bak"
    backup.write_text("restored text", encoding="utf-8")

    class _Dialog:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            self.selected = 0

        def __enter__(self) -> _Dialog:
            return self

        def __exit__(self, *_args: object) -> None:
            return None

        def ShowModal(self) -> int:
            return 1

        def GetSelection(self) -> int:
            return self.selected

    monkeypatch.setattr("quill.ui.main_frame.list_backups", lambda _path: [backup])
    frame._wx = type("WX", (), {"ID_OK": 1, "SingleChoiceDialog": _Dialog})()
    frame.restore_backup()
    assert frame.editor.GetValue() == "restored text"


def test_prompt_untrusted_location_uses_single_checkbox_dialog() -> None:
    frame = _build_frame("hello")
    captured: dict[str, object] = {}

    class _RichMessageDialog:
        def __init__(self, _parent: object, message: str, title: str, _style: int) -> None:
            captured["message"] = message
            captured["title"] = title

        def SetOKCancelLabels(self, ok: str, cancel: str) -> bool:
            captured["labels"] = (ok, cancel)
            return True

        def ShowCheckBox(self, label: str) -> None:
            captured["checkbox"] = label

        def IsCheckBoxChecked(self) -> bool:
            return True

        def Destroy(self) -> None:
            return None

    wx = type(
        "WX",
        (),
        {
            "RichMessageDialog": _RichMessageDialog,
            "OK": 1,
            "CANCEL": 2,
            "ICON_WARNING": 4,
            "ID_OK": 1,
            "ID_CANCEL": 0,
        },
    )()
    frame._wx = wx
    frame._show_modal_dialog = lambda _dialog, _label: wx.ID_OK  # type: ignore[method-assign]

    result = frame._prompt_untrusted_location(Path(r"C:\Users\Jeff\Notes"))

    assert result is True
    assert captured["checkbox"] == "Trust this folder for future opens"


def test_prompt_unsaved_changes_action_asks_in_words_where_it_can(monkeypatch) -> None:
    """Word's words where the platform keeps its keyboard, native where it does not.

    #23 was written as a blanket rule -- never override the labels, because on
    macOS Cocoa the override also drops the built-in Y/N/Esc accelerators, and
    clearer words are not worth the keyboard. bad.md F12 narrowed it to the
    platform that actually has the defect: everywhere else, "Yes" and "No" make
    somebody work out which of two irreversible answers "No" is, so the buttons
    say Save, Don't Save and Cancel like every other editor.
    """
    frame = _build_frame("hello")
    captured: dict[str, object] = {}
    dialogs: list[_MessageDialog] = []

    class _MessageDialog:
        def __init__(self, _parent: object, message: str, title: str, style: int) -> None:
            captured["message"] = message
            captured["title"] = title
            captured["style"] = style
            self.set_label_calls: list[tuple[str, str, str]] = []
            dialogs.append(self)

        def SetYesNoCancelLabels(self, yes: str, no: str, cancel: str) -> bool:
            self.set_label_calls.append((yes, no, cancel))
            return True

        def Destroy(self) -> None:
            return None

    wx = type(
        "WX",
        (),
        {
            "MessageDialog": _MessageDialog,
            "YES_NO": 4,
            "CANCEL": 8,
            "ICON_WARNING": 16,
            "ID_YES": 1,
            "ID_NO": 2,
            "ID_CANCEL": 0,
        },
    )()
    frame._wx = wx
    # Native wx.MessageDialog handles keys itself; we only own ShowModal's
    # return value. _show_modal_dialog gets routed through the stub below
    # so we can return a deterministic result without running the real one.
    frame._show_modal_dialog = (
        lambda _dialog, _label, **_kwargs: wx.ID_NO  # type: ignore[method-assign]
    )

    from quill.core import close_prompt

    monkeypatch.setattr(close_prompt.sys, "platform", "win32")
    result = frame._prompt_unsaved_changes_action(
        "Unsaved changes",
        "You have unsaved changes. Save before closing?",
    )

    assert result == wx.ID_NO
    assert dialogs[0].set_label_calls == [("Save", "Don't Save", "Cancel")]
    # Style must still request YES_NO + CANCEL + ICON_WARNING so the
    # platform synthesises the three buttons (and their accelerators).
    assert captured["style"] == wx.YES_NO | wx.CANCEL | wx.ICON_WARNING

    # macOS keeps the native pair: there, the override is what disables Y/N.
    monkeypatch.setattr(close_prompt.sys, "platform", "darwin")
    frame._prompt_unsaved_changes_action(
        "Unsaved changes",
        "You have unsaved changes. Save before closing?",
    )
    assert dialogs[1].set_label_calls == []


def test_prompt_table_shape_reprompts_invalid_values() -> None:
    frame = _build_frame("hello")
    messages: list[str] = []

    class _TextEntryDialog:
        values = iter(["abc", "3", "0", "4"])

        def __init__(self, _parent: object, _message: str, _title: str, value: str) -> None:
            self.value = next(self.values, value)

        def __enter__(self) -> _TextEntryDialog:
            return self

        def __exit__(self, *_args: object) -> None:
            return None

        def ShowModal(self) -> int:
            return 1

        def GetValue(self) -> str:
            return self.value

    class _MessageDialog:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            return None

        def __enter__(self) -> _MessageDialog:
            return self

        def __exit__(self, *_args: object) -> None:
            return None

        def ShowModal(self) -> int:
            return 1

    wx = type(
        "WX",
        (),
        {
            "TextEntryDialog": _TextEntryDialog,
            "MessageDialog": _MessageDialog,
            "VERTICAL": 1,
            "YES_NO": 2,
            "ICON_QUESTION": 4,
            "ICON_ERROR": 8,
            "OK": 16,
            "ID_OK": 1,
            "ID_YES": 2,
        },
    )()
    frame._wx = wx

    def _show_modal(dialog: object, _label: str) -> int:
        if isinstance(dialog, _MessageDialog):
            return wx.ID_YES
        return wx.ID_OK

    def _show_message_box(message: str, caption: str, _style: int) -> int:
        messages.append(f"{caption}: {message}")
        return wx.OK

    frame._show_modal_dialog = _show_modal  # type: ignore[method-assign]
    frame._show_message_box = _show_message_box  # type: ignore[method-assign]

    result = frame._prompt_table_shape()

    assert result == (4, 3, True)
    assert messages == [
        "Insert Table: Rows and columns must be whole numbers.",
        "Insert Table: Rows must be between 1 and 50.",
    ]


def _quick_nav_context() -> dict[str, object]:
    return {
        "headings_by_level": {1: [0], 2: [8]},
        "links": [20],
        "lists": [],
        "list_items": [],
        "tables": [],
        "block_quotes": [],
        "bookmarks": [],
        "code_blocks": [],
    }


def test_open_quick_nav_jumps_to_chosen_item() -> None:
    frame = _build_frame("# Title\n## Section\n[link](url)\n")
    frame._browse_navigation_context = lambda: _quick_nav_context()  # type: ignore[method-assign]
    frame._present_quick_nav = lambda items: items[0]  # type: ignore[method-assign]
    jumps: list[tuple[int, str]] = []
    frame._jump_to = lambda position, message: jumps.append((position, message))  # type: ignore[method-assign]
    frame.open_quick_nav()
    assert jumps
    assert jumps[0][0] == 0


def test_open_quick_nav_cancel_sets_status() -> None:
    frame = _build_frame("# Title\n")
    frame._browse_navigation_context = lambda: _quick_nav_context()  # type: ignore[method-assign]
    frame._present_quick_nav = lambda items: None  # type: ignore[method-assign]
    statuses: list[str] = []
    frame._set_status = lambda message: statuses.append(message)  # type: ignore[method-assign]
    frame.open_quick_nav()
    assert any("cancel" in status.lower() for status in statuses)


def test_open_quick_nav_reports_when_no_elements() -> None:
    frame = _build_frame("plain text without landmarks\n")
    frame._browse_navigation_context = lambda: {  # type: ignore[method-assign]
        "headings_by_level": {},
        "links": [],
        "lists": [],
        "list_items": [],
        "tables": [],
        "block_quotes": [],
        "bookmarks": [],
        "code_blocks": [],
    }
    statuses: list[str] = []
    frame._set_status = lambda message: statuses.append(message)  # type: ignore[method-assign]
    presented: list[object] = []
    frame._present_quick_nav = lambda items: presented.append(items)  # type: ignore[method-assign]
    frame.open_quick_nav()
    assert any("no navigable" in status.lower() for status in statuses)
    assert presented == []


def test_quick_nav_panel_context_adds_misspellings_and_search_hits() -> None:
    # #513: the Quick Nav panel context augments the browse index with the
    # document's misspellings and the active search's hits as nav types.
    from quill.core.quick_nav import build_nav_index

    text = "Here is teh misspelled word and another word.\n"
    frame = _build_frame(text)
    frame._browse_navigation_context = lambda: {"text": text, "links": []}  # type: ignore[method-assign]
    frame._last_find_query = "word"
    context = frame._quick_nav_panel_context()
    assert context.get("misspellings"), "expected the misspelled 'teh' to be flagged"
    assert len(context.get("search_hits", [])) == 2, "expected both 'word' hits"
    kinds = {item.kind for item in build_nav_index(text, context)}
    assert {"Misspelling", "Search hit"} <= kinds


def test_quick_nav_panel_context_no_search_query_has_no_hits() -> None:
    text = "plain text\n"
    frame = _build_frame(text)
    frame._browse_navigation_context = lambda: {"text": text}  # type: ignore[method-assign]
    frame._last_find_query = ""
    context = frame._quick_nav_panel_context()
    assert "search_hits" not in context or context["search_hits"] == []


def test_quick_nav_command_mapped_to_navigation_feature() -> None:
    assert feature_for_command("navigate.quick_nav") == "core.navigate"


def test_page_cell_activates_go_to_page() -> None:
    frame = _build_frame("hello", insertion_point=0)
    called: list[bool] = []
    frame.go_to_page = lambda: called.append(True)  # type: ignore[method-assign]
    frame._activate_statusbar_cell("page")
    assert called == [True]


def test_page_cell_suppressed_when_braille_active() -> None:
    frame = _build_frame("hello", insertion_point=0)
    frame.document = Document(
        text="hello\fworld",
        source_metadata={
            "source_kind": "brf",
            "brf_suffix": "brf",
            "brf_cell_width": 40,
            "brf_line_height": 25,
            "brf_non_ascii_offsets": [],
            "brf_had_bom": False,
            "brf_profile": "ueb_english",
        },
    )
    frame.editor.GetCurrentPos = lambda: 0  # type: ignore[attr-defined]
    frame._get_action_suggestion = lambda: None  # type: ignore[method-assign]
    frame._ai_engine_should_autoshow = lambda: False  # type: ignore[method-assign]

    items = frame._statusbar_items()

    assert "braille" in items
    assert "page" not in items


def _go_to_page_wx(typed_value: str) -> object:
    class _TextEntryDialog:
        def __init__(self, _parent: object, message: str, _title: str, value: str) -> None:
            self.message = message

        def __enter__(self) -> _TextEntryDialog:
            return self

        def __exit__(self, *_args: object) -> None:
            return None

        def GetValue(self) -> str:
            return typed_value

    # _TextEntryDialog is assigned as the class itself (not a lambda/function):
    # a plain function stored in a dynamically-created class's dict is bound
    # as a method when read off an instance (implicit self), which would
    # shift every positional argument by one. A class reference isn't a
    # descriptor, so it stays a plain callable.
    return type(
        "WX",
        (),
        {
            "TextEntryDialog": _TextEntryDialog,
            "ICON_ERROR": 8,
            "OK": 16,
            "ID_OK": 1,
        },
    )()


def test_go_to_page_offers_real_pages_where_the_file_has_them() -> None:
    """Form feeds are real page boundaries, so the rows are real page numbers.

    The Go To Page *prompt* is gone: Page is now a row of the one Go To window
    (bad.md 5.4, P1.6), so what is worth testing is the list of places it
    offers rather than a dialog that no longer exists.
    """
    text = "page onepage twopage three"
    frame = _build_frame(text, insertion_point=0)
    targets = frame._go_to_page_targets(text)
    assert [target.label for target in targets] == ["1", "2", "3"]
    assert targets[1].position == text.index("page two")


def test_an_estimated_page_says_so_in_its_own_row() -> None:
    """The tilde and the word "estimated" travel together, the same promise the
    status bar's Page cell makes: a page number without them is a real one."""
    text = " ".join(["word"] * 900)  # 3 pages at 300 words a page
    frame = _build_frame(text, insertion_point=0)
    labels = [target.label for target in frame._go_to_page_targets(text)]
    assert labels
    assert all(label.startswith("~") and "(estimated)" in label for label in labels)


def test_a_short_document_offers_the_one_page_it_has() -> None:
    """Out of range is now unreachable rather than an error message: you pick
    from the pages that exist."""
    text = " ".join(["word"] * 10)
    frame = _build_frame(text, insertion_point=0)
    assert len(frame._go_to_page_targets(text)) == 1


def test_go_to_page_opens_the_one_go_to_window() -> None:
    """The old command keeps its id, for a rebinding or a palette search, and
    lands in the same place as Ctrl+G."""
    frame = _build_frame("one\ntwo", insertion_point=0)
    opened: list[bool] = []
    frame.go_to = lambda: opened.append(True)  # type: ignore[method-assign]
    frame.go_to_page()
    frame.go_to_line()
    assert opened == [True, True]


def test_focus_is_in_document_surface_before_editor_exists(monkeypatch: pytest.MonkeyPatch) -> None:
    # Regression for #951 (macOS): a global EVT_CHAR_HOOK can fire before the
    # first document tab creates self.editor/self.notebook (or after the last
    # tab closes and they're torn down); _focus_is_in_document_surface used to
    # read self.editor/self.notebook directly, unlike the already-defensive
    # getattr(self, "_documents_panel", None) two lines above it, so an early
    # or late keystroke raised AttributeError instead of just reporting "not
    # in the document surface."
    import wx as real_wx

    class _FocusedWidget:
        def GetParent(self) -> object | None:
            return None

    monkeypatch.setattr(real_wx.Window, "FindFocus", staticmethod(lambda: _FocusedWidget()))

    frame = MainFrame.__new__(MainFrame)
    frame._wx = real_wx

    assert frame._focus_is_in_document_surface() is False


class _CharHookEvent:
    def __init__(self, key_code: int, *, ctrl: bool, alt: bool, shift: bool) -> None:
        self._key_code = key_code
        self._ctrl = ctrl
        self._alt = alt
        self._shift = shift
        self.skipped = False

    def GetKeyCode(self) -> int:
        return self._key_code

    def ControlDown(self) -> bool:
        return self._ctrl

    def AltDown(self) -> bool:
        return self._alt

    def ShiftDown(self) -> bool:
        return self._shift

    def Skip(self) -> None:
        self.skipped = True


def test_alt_shift_digit_sets_quick_bookmark_directly() -> None:
    # Numbered quick bookmarks are a direct chord, not a Quick Nav sub-mode --
    # Alt+Shift+3 must set slot 3 in one keystroke with no modal step.
    frame = _build_frame("alpha\nbeta\ngamma\n", insertion_point=7)
    frame._bookmarks = {}
    frame._active_tab = lambda: frame._document_tabs[frame._active_tab_index]  # type: ignore[method-assign]
    frame._focus_is_in_document_surface = lambda: True  # type: ignore[method-assign]
    frame._handle_quill_key_mode_event = lambda _event: False  # type: ignore[method-assign]

    event = _CharHookEvent(ord("3"), ctrl=False, alt=True, shift=True)
    frame._on_char_hook(event)

    assert frame._bookmarks == {"Quick 3": 7}
    assert frame._status_message == "Quick bookmark 3 set"
    assert event.skipped is False


def test_ctrl_alt_shift_digit_jumps_to_quick_bookmark_directly() -> None:
    frame = _build_frame("alpha\nbeta\ngamma\n", insertion_point=0)
    frame._bookmarks = {"Quick 7": 11}
    frame._focus_is_in_document_surface = lambda: True  # type: ignore[method-assign]
    frame._handle_quill_key_mode_event = lambda _event: False  # type: ignore[method-assign]

    event = _CharHookEvent(ord("7"), ctrl=True, alt=True, shift=True)
    frame._on_char_hook(event)

    assert frame.editor.GetInsertionPoint() == 11
    assert frame._status_message == "Jumped to quick bookmark 7"


def test_bare_digit_key_does_not_trigger_quick_bookmark() -> None:
    # A plain digit keystroke (typing "3" into the document) must not be
    # captured by the quick-bookmark interception.
    frame = _build_frame("alpha\n", insertion_point=0)
    frame._bookmarks = {}
    frame._focus_is_in_document_surface = lambda: True  # type: ignore[method-assign]
    frame._handle_quill_key_mode_event = lambda _event: False  # type: ignore[method-assign]

    event = _CharHookEvent(ord("3"), ctrl=False, alt=False, shift=False)
    frame._on_char_hook(event)

    assert frame._bookmarks == {}
    assert event.skipped is True


def test_extract_and_reveal_portable_update_success(monkeypatch: pytest.MonkeyPatch) -> None:
    # Regression: a downloaded portable .zip previously left the user with
    # only "Open folder"/"Close" and no in-app way to extract it. This
    # verifies the new handler actually extracts and reveals the result.
    from quill.core.updates import GitHubRelease

    frame = MainFrame.__new__(MainFrame)
    frame._status_message = "Ready"
    frame._notifications: list[tuple[str, str]] = []
    frame._announcements: list[str] = []
    frame._set_status = lambda msg: setattr(frame, "_status_message", msg)  # type: ignore[method-assign]
    frame._set_status_quiet = lambda msg: setattr(frame, "_status_message", msg)  # type: ignore[method-assign]
    frame._record_notification = (  # type: ignore[method-assign]
        lambda msg, category="info": frame._notifications.append((msg, category))
    )
    frame._announce = lambda msg, **_kw: frame._announcements.append(msg)  # type: ignore[method-assign]

    revealed: list[Path] = []
    frame._reveal_in_folder = lambda target: revealed.append(target)  # type: ignore[method-assign]

    extract_calls: list[tuple[Path, Path]] = []

    def fake_extract(zip_path, dest_dir):
        extract_calls.append((Path(zip_path), Path(dest_dir)))

    monkeypatch.setattr("quill.core.updates.extract_portable_update", fake_extract)

    release = GitHubRelease(
        version="0.9.0 Beta 3",
        download_url="https://example.invalid/x.zip",
        published_at="",
        notes="",
        prerelease=True,
    )
    target = Path("C:/fake/updates/Quill-Portable-v0.9.0-beta.3.zip")

    frame._extract_and_reveal_portable_update(release, target)

    assert extract_calls == [(target, target.parent / "Quill-Portable-0.9.0 Beta 3")]
    assert revealed == [target.parent / "Quill-Portable-0.9.0 Beta 3"]
    assert any("extracted" in msg.lower() for msg in frame._announcements)
    assert frame._status_message == "Extracted update 0.9.0 Beta 3"


def test_extract_and_reveal_portable_update_failure_is_reported(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.core.updates import GitHubRelease

    frame = MainFrame.__new__(MainFrame)
    frame._status_message = "Ready"
    frame._notifications: list[tuple[str, str]] = []
    frame._set_status = lambda msg: setattr(frame, "_status_message", msg)  # type: ignore[method-assign]
    frame._set_status_quiet = lambda msg: setattr(frame, "_status_message", msg)  # type: ignore[method-assign]
    frame._record_notification = (  # type: ignore[method-assign]
        lambda msg, category="info": frame._notifications.append((msg, category))
    )
    reveal_called = []
    frame._reveal_in_folder = lambda target: reveal_called.append(target)  # type: ignore[method-assign]

    def fake_extract(zip_path, dest_dir):
        raise ValueError("boom")

    monkeypatch.setattr("quill.core.updates.extract_portable_update", fake_extract)

    release = GitHubRelease(
        version="0.9.0 Beta 3",
        download_url="https://example.invalid/x.zip",
        published_at="",
        notes="",
        prerelease=True,
    )
    target = Path("C:/fake/updates/Quill-Portable-v0.9.0-beta.3.zip")

    frame._extract_and_reveal_portable_update(release, target)

    assert reveal_called == []
    assert frame._status_message == "Update extraction failed"
    assert any("failed" in msg.lower() for msg, _cat in frame._notifications)


def test_offer_post_download_actions_offers_extract_for_zip_not_install() -> None:
    # Source-contract check (real wx.Dialog construction needs a live wx.App,
    # which this headless suite doesn't run): a .zip target must be treated
    # as extractable, never as a runnable installer, and vice versa.
    src = (
        Path(main_frame_module.__file__)
        .with_name("main_frame_updates.py")
        .read_text(encoding="utf-8")
    )
    assert 'extractable = target.suffix.lower() == ".zip"' in src
    assert '"Extract now"' in src
    assert "_extract_and_reveal_portable_update(release, target)" in src
    # The old behavior (zip treated as non-runnable, non-extractable, only
    # ever "Open folder"/"Close") must not have silently regressed back.
    assert 'runnable = target.suffix.lower() in {".exe", ".msi"}' in src


def test_toggle_overwrite_mode_moves_the_control_not_just_the_status_cell() -> None:
    """The command used to flip a flag and tell the control nothing.

    ``_overwrite_mode`` is read in exactly one place -- the status bar -- so a
    toggle that skipped the control left the cell claiming "Overwrite" while
    typing still inserted, to somebody who cannot check by looking. The native
    RICHEDIT50W owns overtype and honours VK_INSERT, so the fix is to hand it
    the key. Assert on the messages sent, not only on the flag.
    """
    frame = _build_frame("hello", insertion_point=0)
    guarded: list[bool] = []

    class _RichEdit:
        def toggle_overtype(self) -> bool:
            guarded.append(frame._synthetic_insert_key)
            return True

    frame.editor.quill_richedit = _RichEdit()  # type: ignore[attr-defined]
    frame._synthetic_insert_key = False

    frame.toggle_overwrite_mode()

    # The guard has to be up for the whole send, because the synthesised key
    # comes back through this frame's own EVT_KEY_DOWN and would otherwise
    # flip the flag straight back.
    assert guarded == [True]
    assert frame._synthetic_insert_key is False
    assert frame._overwrite_mode is True
    assert frame.statusbar.status[2] == "Overwrite"


def test_toggle_overwrite_mode_refuses_when_the_control_cannot_be_told() -> None:
    """A surface with no native control cannot overtype, so saying it did would lie."""
    frame = _build_frame("hello", insertion_point=0)

    frame.toggle_overwrite_mode()

    assert frame._overwrite_mode is False
    assert "not available" in frame._status_message


def test_toggle_overwrite_mode_to_the_state_already_held_sends_nothing() -> None:
    """Otherwise an explicit ``enabled=`` would toggle the control out of step."""
    frame = _build_frame("hello", insertion_point=0)
    frame._overwrite_mode = False

    class _RichEdit:
        def toggle_overtype(self) -> bool:
            pytest.fail("the control must not be told")

    frame.editor.quill_richedit = _RichEdit()  # type: ignore[attr-defined]

    frame.toggle_overwrite_mode(enabled=False)

    assert frame._overwrite_mode is False


def test_synthesised_insert_key_does_not_double_toggle_the_flag() -> None:
    frame = _build_frame("hello", insertion_point=0)
    frame._wx = type("WX", (), {"WXK_INSERT": 45})()
    frame._overwrite_mode = True
    frame._synthetic_insert_key = True
    event = _KeyEvent(45)

    frame._on_editor_key_down(event)

    assert frame._overwrite_mode is True
    assert event.skipped is True


def test_describe_indent_depth_answers_on_demand() -> None:
    """QUILL had the phrasing for years and nothing bound to it.

    ``format_ops.describe_indent_depth`` was reachable only through the
    announce-as-you-move toggle and the Tab key -- both of which speak while you
    are moving and go quiet at the moment you stop and wonder what the shape of
    the file is. Leading whitespace is the one part of a line a screen reader
    does not read back, so on demand is the only time the answer is any use.
    """
    frame = _build_frame("no indent\n\t   tabbed\n", insertion_point=len("no indent\n") + 5)

    frame.describe_indent_depth()

    assert frame._status_message == "1 tab, 3 spaces"


def test_describe_indent_depth_says_so_when_there_is_none() -> None:
    """Silence is indistinguishable by ear from a key that is not bound."""
    frame = _build_frame("flush left", insertion_point=3)

    frame.describe_indent_depth()

    assert frame._status_message == "No indentation"


# -- FUX-14: a structural move names what it reached (2026-11-23) --------------


def test_next_structure_names_the_heading_it_reached() -> None:
    """It said "Moved to next structure", which only says the key worked."""
    text = "intro\n## Heading\nbody"
    frame = _build_frame(text, insertion_point=0)
    said: list[str] = []
    frame._quill_feedback = lambda message, **_kw: said.append(message)  # type: ignore[method-assign]
    frame._effective_markup_kind = lambda: "markdown"  # type: ignore[method-assign]
    frame.settings.browse_mode_move_detail = "position"
    frame.navigate_next_structure()
    assert said == ["Heading 2, 1 of 1: Heading at line 2, column 1"]


def test_next_structure_names_a_bracket() -> None:
    text = "alpha (one)"
    frame = _build_frame(text, insertion_point=0)
    said: list[str] = []
    frame._quill_feedback = lambda message, **_kw: said.append(message)  # type: ignore[method-assign]
    frame._effective_markup_kind = lambda: "markdown"  # type: ignore[method-assign]
    frame.settings.browse_mode_move_detail = "line"
    frame.navigate_next_structure()
    assert said == ["Opening parenthesis at line 1"]


def test_a_browse_letter_says_its_place_not_that_it_moved() -> None:
    text = "See [a](x) and [b](y) and [c](z)."
    frame = _build_frame(text, insertion_point=0)
    said: list[str] = []
    frame._quill_feedback = lambda message, **_kw: said.append(message)  # type: ignore[method-assign]
    frame.settings.browse_mode_move_detail = "line"
    frame._browse_jump_to_positions([4, 15, 26], "link", reverse=False)
    frame._browse_jump_to_positions([4, 15, 26], "link", reverse=False)
    assert said == ["Link, 1 of 3 at line 1", "Link, 2 of 3 at line 1"]


def test_a_heading_level_letter_says_the_title() -> None:
    text = "# Top\nIntro\n## Child\nBody\n## Second\n"
    frame = _build_frame(text, insertion_point=0)
    said: list[str] = []
    frame._quill_feedback = lambda message, **_kw: said.append(message)  # type: ignore[method-assign]
    frame._browse_navigation_context = lambda: {"markup_kind": "markdown"}  # type: ignore[method-assign]
    frame.sync_structure_announcer = lambda: None  # type: ignore[method-assign]
    frame.settings.browse_mode_move_detail = "line"
    frame._browse_jump_to_positions(
        [text.index("## Child"), text.index("## Second")],
        "heading level 2",
        reverse=False,
        heading_level=2,
    )
    assert said == ["Heading 2, 2 of 3: Child at line 3"]  # H's count, among all headings


def test_a_bracket_on_a_heading_line_is_named_as_the_bracket() -> None:
    from quill.core.structure_nav import describe_structure_target

    text = "## Install (Windows)\n"
    said, heading = describe_structure_target(text, text.index("("), "markdown")
    assert (said, heading) == ("Opening parenthesis", False)


def test_compare_groups_align_an_inserted_line_as_its_own_hunk() -> None:
    # #4540: a single line inserted before a four-line document used to make
    # one five-line difference, because lines were compared by index.
    frame = _build_frame("Alpha")
    base = "one\ntwo\nthree\nfour\n"
    groups = frame._build_compare_groups([("left.txt", base), ("right.txt", "new\n" + base)])
    assert len(groups) == 1
    assert groups[0].kind == "added"
    left, right = groups[0].blocks
    assert (left.start_line, left.text, left.gap_line) == (None, [], 1)
    assert (right.start_line, right.end_line, right.text) == (1, 1, ["new"])
    spoken = frame._render_compare_group(groups[0], 1)
    assert "left.txt: no corresponding lines, before line 1." in spoken


def test_compare_groups_respect_options_and_map_lines_after_an_insertion() -> None:
    frame = _build_frame("Alpha")
    frame._compare_ignore_trailing_spaces = True
    left = "a\nb  \nc\nd\n"
    right = "a\ninserted\nb\nc\nD\n"
    groups = frame._build_compare_groups([("left.txt", left), ("right.txt", right)])
    assert [(g.kind, [(b.start_line, b.end_line) for b in g.blocks]) for g in groups] == [
        ("added", [(None, None), (2, 2)]),
        ("case-only", [(4, 4), (5, 5)]),
    ]


def test_compare_focus_moves_the_caret_to_a_gap() -> None:
    frame = _build_frame("one\ntwo\nthree\n")
    frame.document.path = Path("left.txt")
    moved: list[int] = []
    frame._move_caret_to_line = moved.append  # type: ignore[method-assign]
    groups = frame._build_compare_groups([
        ("left.txt", "one\nthree\n"),
        ("right.txt", "one\ntwo\nthree\n"),
    ])
    frame._focus_active_document_on_difference(groups[0])
    assert moved == [2]
