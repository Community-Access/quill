"""QUILL Scan's Edit menu, Find next and previous, and Repeat last message.

Stand-in windows with real text controls and recorded speech. No scanner, no
OCR engine and no clipboard: Cut, Copy and Paste are checked on a recording
control, so the suite never touches the real clipboard.
"""

from types import SimpleNamespace

import pytest

from quill.apps import scan_book, scan_edit, scan_find, scan_repeat

FACE = "\U0001f600"  # one character outside the BMP: two positions on Windows


class Recorder:
    """A text control that records what was asked of it."""

    def __init__(self, **can):
        self.can = {"undo": True, "redo": True, "cut": True, "copy": True, "paste": True}
        self.can.update(can)
        self.editable, self.selection, self.last = True, (2, 5), 9
        self.calls, self.value = [], "some text"

    def GetValue(self):
        return self.value

    def IsEditable(self):
        return self.editable

    def GetSelection(self):
        return self.selection

    def GetLastPosition(self):
        return self.last

    def CanUndo(self):
        return self.can["undo"]

    def CanRedo(self):
        return self.can["redo"]

    def CanCut(self):
        return self.can["cut"]

    def CanCopy(self):
        return self.can["copy"]

    def CanPaste(self):
        return self.can["paste"]

    def Remove(self, start, end):
        self.calls.append(("Remove", start, end))

    def __getattr__(self, name):
        if name in ("Undo", "Redo", "Cut", "Copy", "Paste", "SelectAll"):
            return lambda: self.calls.append(name)
        raise AttributeError(name)


class Host(scan_edit.EditCommands):
    pass


@pytest.fixture
def focus(monkeypatch):
    """Choose which control the Edit commands see as focused."""
    holder = SimpleNamespace(control=None)
    monkeypatch.setattr(scan_edit, "focused_text", lambda: holder.control)
    return holder


@pytest.fixture
def frame(wx_session_app):
    import wx

    made = wx.Frame(None)
    yield made
    made.Destroy()


def multiline(frame, value):
    import wx

    control = wx.TextCtrl(frame, style=wx.TE_MULTILINE)
    control.ChangeValue(value)
    return control


# -- Edit ------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("key", "call"),
    [
        ("edit_undo", "Undo"),
        ("edit_cut", "Cut"),
        ("edit_copy", "Copy"),
        ("edit_paste", "Paste"),
        ("edit_select_all", "SelectAll"),
        ("edit_delete", ("Remove", 2, 5)),
    ],
)
def test_each_command_acts_on_the_focused_text_control(focus, key, call):
    focus.control = Recorder()
    assert Host().edit_text(key) is True
    assert focus.control.calls == [call]


def test_redo_runs_only_straight_after_undo(focus):
    # A plain Windows edit control answers Redo by undoing again, so Ctrl+Y on
    # fresh typing would take the typing back.
    focus.control = Recorder()
    host = Host()
    assert host.edit_states()["edit_redo"] is False
    assert host.edit_text("edit_redo") is False
    assert host.edit_text("edit_undo") is True
    assert host.edit_states()["edit_redo"] is True
    focus.control.value = "typed since the undo"
    assert host.edit_text("edit_redo") is False
    assert host.edit_text("edit_undo") is True
    assert host.edit_text("edit_redo") is True
    assert host.edit_text("edit_redo") is False
    assert focus.control.calls == ["Undo", "Undo", "Redo"]


def test_every_menu_row_reaches_its_command(focus):
    focus.control = Recorder()
    host = Host()
    rows = [row for row in host.edit_commands() if row is not None]
    assert [row[0] for row in rows] == list(scan_edit.EDIT_KEYS)
    for _key, _label, handler in rows:
        handler()
    assert focus.control.calls == [
        "Undo",
        "Redo",
        "Cut",
        "Copy",
        "Paste",
        ("Remove", 2, 5),
        "SelectAll",
    ]


def test_nothing_happens_when_the_focus_is_not_in_a_text_control(focus):
    host = Host()
    assert host.edit_states() == dict.fromkeys(scan_edit.EDIT_KEYS, False)
    for key in scan_edit.EDIT_KEYS:
        assert host.edit_text(key) is False


def test_the_page_list_and_scanner_choice_are_not_text_controls(frame, monkeypatch):
    import wx

    pages, scanners, editor = wx.ListBox(frame), wx.Choice(frame), wx.TextCtrl(frame)
    for control, expected in ((pages, None), (scanners, None), (editor, editor), (None, None)):
        monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda c=control: c))
        assert scan_edit.focused_text() is expected


def test_a_command_that_cannot_run_now_is_refused_without_touching_the_control(focus):
    focus.control = Recorder(undo=False, redo=False, cut=False, copy=False, paste=False)
    focus.control.selection, focus.control.last = (9, 9), 9
    host = Host()
    states = host.edit_states()
    assert states == {**dict.fromkeys(scan_edit.EDIT_KEYS, False), "edit_select_all": True}
    for key in scan_edit.EDIT_KEYS:
        if key != "edit_select_all":
            assert host.edit_text(key) is False
    assert focus.control.calls == []


def test_states_follow_undo_redo_and_the_selection(focus):
    focus.control = Recorder(redo=False, cut=False, copy=False)
    focus.control.selection = (4, 4)
    states = Host().edit_states()
    assert states["edit_undo"] and not states["edit_redo"]
    assert not states["edit_cut"] and not states["edit_copy"]
    assert states["edit_delete"] and states["edit_paste"] and states["edit_select_all"]
    focus.control.last = 0
    assert not Host().edit_states()["edit_select_all"]


def test_a_read_only_control_can_be_copied_from_but_not_changed(focus):
    focus.control = Recorder()
    focus.control.editable = False
    states = Host().edit_states()
    assert states["edit_copy"] and states["edit_select_all"]
    changing = ("edit_undo", "edit_redo", "edit_cut", "edit_paste", "edit_delete")
    assert not any(states[key] for key in changing)
    assert not any(Host().edit_text(key) for key in changing)
    assert focus.control.calls == []


def test_delete_removes_what_the_delete_key_removes(frame):
    control = multiline(frame, f"ab\n{FACE}d")
    control.SetInsertionPoint(0)
    assert scan_edit.delete_forward(control) and control.GetValue() == f"b\n{FACE}d"
    control.SetInsertionPoint(1)  # the end of the first line: the line break goes
    assert scan_edit.delete_forward(control) and control.GetValue() == f"b{FACE}d"
    control.SetInsertionPoint(1)  # a whole character, never half of one
    assert scan_edit.delete_forward(control) and control.GetValue() == "bd"
    control.SetSelection(0, 2)
    assert scan_edit.delete_forward(control) and control.GetValue() == ""
    assert scan_edit.delete_forward(control) is False


def test_delete_at_the_end_of_the_text_changes_nothing(frame):
    control = multiline(frame, "ab")
    control.SetInsertionPointEnd()
    assert scan_edit.delete_forward(control) is False
    assert control.GetValue() == "ab"


def test_delete_can_be_undone_and_another_page_starts_a_new_undo_history(frame):
    control = multiline(frame, "page one")
    control.SetSelection(0, 5)
    assert scan_edit.delete_forward(control) and control.GetValue() == "one"
    assert scan_edit.text_states(control)["edit_undo"]
    scan_edit.ACTIONS["edit_undo"](control)
    assert control.GetValue() == "page one"
    control.ChangeValue("page two")  # what selecting another page does
    assert not control.CanUndo()


# -- The real menu bar ------------------------------------------------------- #


@pytest.fixture
def window(frame, wx_session_app):
    """The real Scan menu table on a window that owns no scanner and no worker."""
    import wx

    from quill.apps import scan

    class Bare(scan.ScanWindow):
        def __init__(self):
            wx.Frame.__init__(self, None)
            self.frame = self
            self.pages, self.current, self.busy = [], None, False
            self.editor = multiline(self, "one two")
            self.context = SimpleNamespace(
                details=None, clear_default=None, focus_status=None, copy_page_text=None, copy=None
            )
            self.tray = SimpleNamespace(view_commands=lambda: [])
            self.build_menu_bar()

        def clipboard_has_picture(self):
            # Never the real clipboard: a file copied in File Explorer (or left
            # there by another test) would keep Paste available outside a text box.
            return False

    made = Bare()
    yield made
    made.Destroy()


def access_key(label):
    text = label.split("\t")[0]
    return text[text.index("&") + 1].lower() if "&" in text else ""


def test_edit_sits_between_file_and_view_and_every_row_has_a_key_route(window):
    bar = window.GetMenuBar()
    titles = [bar.GetMenuLabelText(i) for i in range(bar.GetMenuCount())]
    assert titles[:4] == ["File", "Edit", "View", "Scan"]
    rows = [item for item in bar.GetMenu(1).GetMenuItems() if not item.IsSeparator()]
    labels = [item.GetItemLabel() for item in rows]
    assert [label.split("\t")[0].replace("&", "") for label in labels] == [
        "Undo",
        "Redo",
        "Cut",
        "Copy",
        "Paste",
        "Delete",
        "Select All",
        "Find in all pages...",
        "Find next",
        "Find previous",
        "Return from document match",
        "Spelling",
    ]
    keys = [access_key(label) for label in labels]
    assert all(keys) and len(keys) == len(set(keys))
    chords = dict(label.split("\t") for label in labels if "\t" in label)
    assert chords == {
        "&Undo": "Ctrl+Z",
        "&Redo": "Ctrl+Y",
        "Cu&t": "Ctrl+X",
        "&Copy": "Ctrl+C",
        "&Paste": "Ctrl+V",
        "&Delete": "Del",
        "Select &All": "Ctrl+A",
        "&Find in all pages...": "Ctrl+F",
        "Find &next": "F3",
        "Find pre&vious": "Shift+F3",
    }


def test_commands_is_a_dict_of_menu_items_and_no_chord_is_claimed_twice(window):
    import wx

    assert all(isinstance(item, wx.MenuItem) for item in window.commands.values())
    for key in (*scan_edit.EDIT_KEYS, "find_pages", "find_next", "find_previous", "repeat"):
        assert key in window.commands
    assert window.commands["copy_text"].GetItemLabel() == "&Copy page text\tCtrl+F8"
    bar = window.GetMenuBar()
    chords = []
    for index in range(bar.GetMenuCount()):
        for item in bar.GetMenu(index).GetMenuItems():
            label = item.GetItemLabel()
            if "\t" in label:
                chords.append(label.split("\t")[1].lower())
                assert wx.AcceleratorEntry().FromString(label), label
    assert len(chords) == len(set(chords)), sorted(chords)


def test_no_menu_this_change_touches_repeats_an_access_key(window):
    bar = window.GetMenuBar()
    titles = [bar.GetMenuLabelText(i) for i in range(bar.GetMenuCount())]
    for title in ("Edit", "View"):
        items = bar.GetMenu(titles.index(title)).GetMenuItems()
        keys = [access_key(item.GetItemLabel()) for item in items if not item.IsSeparator()]
        keys = [key for key in keys if key]
        assert len(keys) == len(set(keys)), (title, keys)


def test_rows_show_their_state_while_a_menu_is_open_and_never_block_a_key(window, focus):
    event = SimpleNamespace(Skip=lambda: None)
    window.edit_menu_opened(event)  # the focus is not in a text control
    assert not any(window.commands[key].IsEnabled() for key in scan_edit.EDIT_KEYS)
    window.edit_menu_closed(event)
    assert all(window.commands[key].IsEnabled() for key in scan_edit.EDIT_KEYS)
    focus.control = Recorder(redo=False)
    window.edit_menu_opened(event)
    assert window.commands["edit_undo"].IsEnabled()
    assert not window.commands["edit_redo"].IsEnabled()


def test_the_menu_row_runs_the_command_on_the_editor(window, focus):
    focus.control = window.editor
    window.editor.SetSelection(0, 3)
    assert window.ProcessCommand(window.commands["edit_delete"].GetId())
    assert window.editor.GetValue() == " two"
    window.ProcessCommand(window.commands["edit_select_all"].GetId())
    assert window.editor.GetSelection() == (0, 4)


def test_delete_outside_a_text_box_leaves_the_text_alone(window, focus):
    # No text box has the focus (in the page list, Delete removes the page
    # instead: tests/unit/apps/test_scan_remove_page.py).
    focus.control = None
    window.editor.SetSelection(0, 3)
    window.ProcessCommand(window.commands["edit_delete"].GetId())
    window.ProcessCommand(window.commands["edit_cut"].GetId())
    assert window.editor.GetValue() == "one two"


# -- Find next and previous ---------------------------------------------------- #


class FakeDialog:
    """Stands in for wx.TextEntryDialog and wx.SingleChoiceDialog."""

    value, selection = "", 0

    def __init__(self, *_args, **_kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        return False

    def GetValue(self):
        return self.value

    def GetSelection(self):
        return self.selection


class Page:
    def __init__(self, corrected):
        self.corrected, self.selection = corrected, (0, 0)


@pytest.fixture
def finder(frame, monkeypatch):
    import wx

    class Window(scan_find.FindRepeat, scan_book.BookCommands):
        def __init__(self):
            self.editor = multiline(frame, "")
            texts = ("A cat sat.\nNo dog here.", "Nothing to see.", f"{FACE} Cat and CAT.")
            self.pages = [Page(text) for text in texts]
            self.current, self.busy, self.said = None, False, []
            self.select_page(0)

        def select_page(self, index):
            if self.current is not None:
                self.current.selection = self.editor.GetSelection()
            self.current = self.pages[index]
            self.editor.ChangeValue(self.current.corrected)
            self.editor.SetSelection(*self.current.selection)

        def say(self, message):
            self.said.append(message)

        def where(self):
            number = next(i for i, page in enumerate(self.pages) if page is self.current)
            return number + 1, self.editor.GetStringSelection()

    answers = SimpleNamespace(result=wx.ID_OK)
    monkeypatch.setattr(scan_book.wx, "TextEntryDialog", FakeDialog)
    monkeypatch.setattr(scan_book.wx, "SingleChoiceDialog", FakeDialog)
    monkeypatch.setattr(scan_book, "show_modal_dialog", lambda *_a: answers.result)
    made = Window()
    made.answers = answers
    return made


def test_positions_convert_both_ways_across_lines_and_wide_characters(frame):
    text = f"a{FACE}b\n\n{FACE}{FACE} end\nlast"
    editor = multiline(frame, text)
    for index in range(len(text) + 1):
        position = scan_book.editor_offset(editor, text, index)
        assert scan_find.text_index(editor, text, position) == index


def test_f3_with_no_previous_search_opens_find_and_cancel_changes_nothing(finder, monkeypatch):
    import wx

    finder.answers.result = wx.ID_CANCEL
    finder.find_next()
    assert finder.find_query == "" and finder.said == [] and finder.where() == (1, "")
    opened = []
    monkeypatch.setattr(finder, "find_in_pages", lambda: opened.append("find"))
    finder.find_previous()
    assert opened == ["find"]


def test_find_remembers_what_was_searched_for(finder, monkeypatch):
    monkeypatch.setattr(FakeDialog, "value", "cat")
    finder.find_in_pages()
    assert finder.find_query == "cat" and finder.where() == (1, "cat")


def test_find_next_walks_every_page_and_wraps_to_the_first_match(finder):
    finder.find_query = "cat"
    visits = []
    for _press in range(4):
        finder.find_next()
        visits.append((*finder.where(), finder.said[-1]))
    assert visits == [
        (1, "cat", "Page 1, match 1 of 3."),
        (3, "Cat", "Page 3, match 2 of 3."),
        (3, "CAT", "Page 3, match 3 of 3."),
        (1, "cat", "Page 1, match 1 of 3. Wrapped to the first match."),
    ]


def test_find_previous_walks_backwards_and_wraps_to_the_last_match(finder):
    finder.find_query = "cat"
    visits = []
    for _press in range(4):
        finder.find_previous()
        visits.append((*finder.where(), finder.said[-1]))
    assert visits == [
        (3, "CAT", "Page 3, match 3 of 3. Wrapped to the last match."),
        (3, "Cat", "Page 3, match 2 of 3."),
        (1, "cat", "Page 1, match 1 of 3."),
        (3, "CAT", "Page 3, match 3 of 3. Wrapped to the last match."),
    ]


def test_find_next_searches_from_the_caret(finder):
    finder.find_query = "no"
    finder.editor.SetInsertionPoint(scan_book.editor_offset(finder.editor, "A cat sat.\nN", 12))
    finder.find_next()
    assert finder.where() == (2, "No") and finder.said == ["Page 2, match 2 of 2."]


def test_a_search_that_finds_nothing_is_always_spoken(finder):
    finder.find_query = "zebra"
    for press in (finder.find_next, finder.find_previous):
        press()
    assert finder.said == ["No matches for zebra.", "No matches for zebra."]
    assert finder.where() == (1, "")


def test_the_only_match_says_there_are_no_others(finder):
    finder.find_query = "dog"
    finder.find_next()
    finder.find_next()
    assert finder.said == ["Page 1, match 1 of 1.", "Page 1, match 1 of 1. No other matches."]
    assert finder.where() == (1, "dog")


def test_a_capped_search_says_it_is_showing_the_first_matches(finder, monkeypatch):
    finder.find_query = "cat"
    found, _capped = scan_book.document_matches(finder.pages, "cat")
    monkeypatch.setattr(scan_find, "document_matches", lambda pages, query: (found, True))
    finder.find_next()
    assert finder.said == [
        "Page 1, match 1 of the first 3. Search limit reached. Narrow the search."
    ]


def test_nothing_is_searched_while_busy_or_without_pages(finder):
    finder.find_query = "cat"
    finder.busy = True
    finder.find_next()
    finder.busy, finder.pages = False, []
    finder.find_previous()
    # Spoken, not silent: a disabled row would swallow F3 and say nothing.
    assert finder.said == [
        "Wait for the current operation to finish.",
        "No pages to search. Scan or open a page first.",
    ]
    assert finder.editor.GetStringSelection() == ""
    assert finder.find_states() == {"find_next": True, "find_previous": True}


def test_return_from_document_match_goes_back_to_where_f3_started(finder):
    finder.find_query = "cat"
    finder.editor.SetSelection(2, 5)
    finder.find_next()
    finder.find_next()
    assert finder.where() == (3, "CAT")
    finder.editor.SetFocus = lambda: None
    finder.return_from_match()
    assert finder.where() == (1, "cat") and finder.find_origin is None


def test_find_rows_are_enabled_only_with_pages_and_no_work_running(finder):
    assert finder.find_states() == {"find_next": True, "find_previous": True}
    keys = [row[0] for row in finder.find_commands()]
    assert keys == ["find_pages", "find_next", "find_previous", "find_back"]
    assert "find_pages" not in [row[0] for row in finder.book_commands()]


# -- Repeat last message ------------------------------------------------------- #


@pytest.fixture
def speaker():
    from quill.apps import scan

    class Window(scan_repeat.RepeatMessage):
        def __init__(self):
            self.state, self.spoken, self.updates = "Ready. Refresh scanners to begin.", [], 0

        def update(self):
            self.updates += 1

        @property
        def feedback(self):
            return SimpleNamespace(announce=self.spoken.append)

        _announce = scan.ScanWindow._announce
        say = scan.ScanWindow.say

    return Window()


def test_repeat_speaks_the_last_message_again_without_recording_itself(speaker):
    speaker.say("Page ready to read.")
    speaker.say("Session saved.")
    speaker.repeat_last_message()
    speaker.repeat_last_message()
    assert speaker.spoken == ["Page ready to read.", "Session saved.", "Session saved."] + [
        "Session saved."
    ]
    assert speaker.last_message == speaker.state == "Session saved."
    assert speaker.updates == 2  # a repeat is not new activity


def test_a_message_spoken_without_say_is_repeated_too(speaker):
    speaker._announce("AI is off in Safe Mode.")
    speaker.repeat_last_message()
    assert speaker.spoken == ["AI is off in Safe Mode."] * 2
    assert speaker.state == "Ready. Refresh scanners to begin." and speaker.updates == 0


def test_repeat_before_anything_was_said_speaks_the_current_state(speaker):
    speaker.repeat_last_message()
    assert speaker.spoken == ["Ready. Refresh scanners to begin."]
    assert speaker.last_message == ""


def test_the_repeat_row_has_its_own_key_and_leaves_the_family_chords_alone(speaker):
    from quill.core.app_keymaps import APP_KEYMAPS
    from quill.core.keymap import DEFAULT_KEYMAP

    [(key, label, handler)] = speaker.repeat_commands()
    chord = label.split("\t")[1]
    assert key == "repeat" and label.startswith("&Repeat last message")
    assert chord != DEFAULT_KEYMAP["app.activity"] == "Shift+F9"
    bound = set(DEFAULT_KEYMAP.values())
    for keymap in APP_KEYMAPS.values():
        bound.update(keymap.values())
    assert chord not in bound
    speaker.say("Scanning.")
    handler()
    assert speaker.spoken == ["Scanning.", "Scanning."]
