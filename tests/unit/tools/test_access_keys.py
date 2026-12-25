"""GATE-14: within one window, every access key is claimed exactly once.

EdSharp's ``checkAccessKeysUnique``, imported 2026-08-27. Two controls in a
window sharing an Alt letter means the letter reaches one of them
unreliably -- Windows cycles focus between duplicates instead of pressing --
and nothing announces the loss; the first sweep found 128 such collisions
that had each shipped silently. The scanner and its scoping rules live in
``quill.tools.check_access_keys``.
"""

from __future__ import annotations

from quill.tools import check_access_keys


def test_the_live_tree_has_no_access_key_collisions() -> None:
    collisions = check_access_keys.scan()
    assert collisions == [], "\n".join(str(c) for c in collisions)


def test_no_window_built_from_mixins_claims_a_letter_twice() -> None:
    collisions = check_access_keys.scan_families()
    assert collisions == [], "\n".join(str(c) for c in collisions)


_FRAME = """
import wx
from grants import GrantsMixin
from narration import NarrationMixin

class TaskWindow(GrantsMixin, NarrationMixin, wx.Frame):
    def _build(self, panel):
        self.answer_button = wx.Button(panel, label="A&nswer Question")
"""
_GRANTS = """
import wx

class GrantsMixin:
    def _add_grants(self, panel):
        self.grants_button = wx.Button(panel, label="Allowed for This Tas&k...")

    def _ask(self):
        dialog = wx.Dialog(self, title="Rule")
        wx.Button(dialog, label="&Keep")  # another window: not this one's letter
"""
_NARRATION = """
import wx

class NarrationMixin:
    def _add_narration(self, panel):
        self.status_button = wx.Button(panel, label="Tur&n Status")
        self.label = wx.StaticText(panel, label="Spo&ken progress")

    def _fill_menu(self, menu):
        menu.Append(wx.ID_ANY, "&Next")  # a menu's letter works in the menu only
"""


def test_a_window_and_its_mixins_in_other_modules_are_one_window() -> None:
    """The two pairs that shipped on 2026-12-25, each half from a different lane.

    Every module here is clean on its own, which is all the gate could see:
    the frame, and two mixins in two other files that add controls to it.
    """
    from quill.tools.access_key_families import family_collisions

    sources = {"frame.py": _FRAME, "grants.py": _GRANTS, "narration.py": _NARRATION}
    assert all(check_access_keys.check_source(text, rel) == [] for rel, text in sources.items())

    found = family_collisions(sources)

    assert sorted((c.letter, c.window) for c in found) == [("K", "TaskWindow"), ("N", "TaskWindow")]
    pairs = {frozenset((c.label, c.other_label)) for c in found}
    assert pairs == {
        frozenset(("Allowed for This Tas&k...", "Spo&ken progress")),
        frozenset(("A&nswer Question", "Tur&n Status")),
    }
    # A subclass window answers for its parent's controls, and is not a second report.
    sources["sub.py"] = "from frame import TaskWindow\n\nclass Sub(TaskWindow):\n    pass\n"
    assert len(family_collisions(sources)) == 2


def test_a_main_frame_is_not_joined_to_the_dialogs_its_mixins_build() -> None:
    from quill.tools.access_key_families import family_collisions

    sources = {
        "main.py": "import wx\nfrom m import M\n\nclass MainFrame(M, wx.Frame):\n"
        "    def a(self, p):\n        wx.Button(p, label='&Save')\n",
        "m.py": "import wx\n\nclass M:\n    def b(self, p):\n        wx.Button(p, label='&Send')\n",
    }
    assert family_collisions(sources) == []


def test_mnemonic_extraction() -> None:
    assert check_access_keys.mnemonic_of("&Save") == "S"
    assert check_access_keys.mnemonic_of("Ca&ncel") == "N"
    assert check_access_keys.mnemonic_of("Fish && Chips") == ""
    assert check_access_keys.mnemonic_of("Fish && Chi&ps") == "P"
    assert check_access_keys.mnemonic_of("No key here") == ""
    assert check_access_keys.mnemonic_of("Trailing&") == ""


def test_a_translated_label_is_read_like_a_plain_one() -> None:
    """``label=_("&Save")`` counts, and so does ``label=str(_("&Save"))``.

    Only the bare literal used to. The gap was not academic: a module that
    translates its labels was invisible to this gate control by control, so
    whole windows reported clean while carrying duplicates -- the Chapter
    Workbench had five. The unwrap is shape-based, not name-based, so it
    covers ``_``, ``str(_(...))`` and ``lazy_gettext`` without a list.
    """
    import ast

    def label(source: str) -> str | None:
        return check_access_keys._label_of(ast.parse(source, mode="eval").body)

    assert label('wx.Button(self, label="&Save")') == "&Save"
    assert label('wx.Button(self, label=_("&Save"))') == "&Save"
    assert label('wx.Button(self, label=str(_("&Save")))') == "&Save"
    assert label('wx.StaticText(self, wx.ID_ANY, _("Chapter t&itle:"))') == "Chapter t&itle:"
    assert label("wx.Button(self, label=self._computed())") is None


def test_identical_repeated_labels_do_not_collide() -> None:
    """The same label constructed twice is one control rebuilt, not a clash."""
    sites = [(10, "&Refresh", "R"), (20, "&Refresh", "R")]
    assert check_access_keys._collisions_in_scope("f.py", "D", sites) == []


def test_distinct_labels_on_one_letter_collide() -> None:
    sites = [(10, "&Save", "S"), (20, "&Secret:", "S")]
    collisions = check_access_keys._collisions_in_scope("f.py", "D", sites)
    assert len(collisions) == 1
    assert collisions[0].letter == "S"


def test_pronunciation_enabled_and_edit_have_distinct_mnemonics() -> None:
    source = (
        check_access_keys._REPO_ROOT / "quill/ui/pronunciation_dictionary_dialog.py"
    ).read_text(encoding="utf-8")
    assert 'label="Enabled for e&xport"' in source
    assert '("&Edit...", self._on_edit_entry)' in source


def test_screenshot_inspector_export_and_edit_have_distinct_mnemonics() -> None:
    source = (check_access_keys._REPO_ROOT / "quill/ui/studio_capture_chat.py").read_text(
        encoding="utf-8"
    )
    assert '("&Export description"' in source
    assert '("E&dit a copy..."' in source


def test_screenshot_inspector_mnemonics_are_unique_across_the_window() -> None:
    # The buttons are built from a label tuple, which the GATE-14 scan could not
    # see until 2026-12-23; this hand check predates that and stays as a second
    # reading of the one window. Edit a copy
    # once moved from E to Y and landed on Prompt style and Revise this copy
    # (#4712 row 20).
    import re

    source = (check_access_keys._REPO_ROOT / "quill/ui/studio_capture_chat.py").read_text(
        encoding="utf-8"
    )
    letters = [
        m.group(1).upper()
        for m in re.finditer(r'"[^"&]*&([A-Za-z])[^"]*"', source)
        if "&Close" not in m.group(0)
    ]
    duplicates = sorted({letter for letter in letters if letters.count(letter) > 1})
    assert duplicates == []


# -- Label tables and helpers (2026-12-23) -----------------------------------
#
# Scan's watch folder dialog built three buttons from a tuple table, all three
# claimed Alt+R, and the gate said every window was clean: a label reaching
# ``wx.Button`` through a loop variable, or through a helper's parameter, was
# not a ``label="..."`` literal, so it was not read at all. These fixtures pin
# every shape the scan now follows, and the shapes that must stay quiet.


def _letters(source: str) -> list[tuple[str, str]]:
    return [(c.letter, c.label) for c in check_access_keys.check_source(source)]


def test_a_tuple_table_with_unpacking_is_read() -> None:
    """The ScanWatchDialog regression, verbatim in shape."""
    source = """
class ScanWatchDialog(wx.Dialog):
    def __init__(self, parent):
        for label, handler, help_text in (
            ("&Retry failed staging", self._retry, "Retry."),
            ("&Refresh", self._refresh, "Refresh."),
            ("&Resume watching", self._resume, "Resume."),
        ):
            button = wx.Button(self, label=label)
"""
    assert _letters(source) == [("R", "&Refresh"), ("R", "&Resume watching")]


def test_a_list_of_plain_strings_is_read() -> None:
    source = """
class D(wx.Dialog):
    def __init__(self, parent):
        for text in ["&Save", "&Send"]:
            wx.Button(self, label=text)
"""
    assert _letters(source) == [("S", "&Send")]


def test_a_table_collides_with_a_literal_elsewhere_in_the_window() -> None:
    source = """
class D(wx.Dialog):
    def __init__(self, parent):
        wx.StaticText(self, label="&Name:")
        self._build()

    def _build(self):
        for label, handler in (("&New", None), ("&Delete", None)):
            wx.Button(self, wx.ID_ANY, _(label))
"""
    assert _letters(source) == [("N", "&New")]


def test_nested_unpacking_enumerate_and_translated_table_entries() -> None:
    source = """
class D(wx.Dialog):
    def __init__(self, parent):
        for index, (label, (help_text, handler)) in enumerate(
            ((_("&Open"), ("Open it.", None)), ("&Overwrite", ("Overwrite it.", None)))
        ):
            wx.Button(self, label=label)
"""
    assert _letters(source) == [("O", "&Overwrite")]


def test_a_table_assigned_to_a_module_or_class_constant_is_read() -> None:
    source = """
_ACTIONS = (("&Play", "play"), ("&Pause", "pause"))


class D(wx.Dialog):
    _MORE = ["&Stop", "&Skip"]

    def __init__(self, parent):
        for label, _name in _ACTIONS:
            wx.Button(self, label=label)
        for label in self._MORE:
            wx.ToggleButton(self, label=label)
"""
    assert _letters(source) == [("P", "&Pause"), ("S", "&Skip")]


def test_a_comprehension_over_a_table_is_read() -> None:
    source = """
class D(wx.Dialog):
    def __init__(self, parent):
        self.boxes = [wx.CheckBox(self, label=text) for text in ("&Bold", "&Blink")]
"""
    assert _letters(source) == [("B", "&Blink")]


def test_a_helper_that_passes_its_label_to_a_control_is_read() -> None:
    source = """
class D(wx.Dialog):
    def __init__(self, parent):
        self._button("&Export", self._on_export)
        self._button(label="&Edit", handler=self._on_edit)

    def _button(self, label, handler):
        button = wx.Button(self, label=label)
        button.Bind(wx.EVT_BUTTON, handler)
        return button
"""
    assert _letters(source) == [("E", "&Edit")]


def test_a_helper_fed_from_a_table_and_a_helper_calling_a_helper() -> None:
    source = """
def _labelled(parent, sizer, text):
    sizer.Add(wx.StaticText(parent, label=text))


class D(wx.Dialog):
    def __init__(self, parent):
        for text, ctrl in (("&Host:", None), ("&Port:", None)):
            self._row(text, ctrl)
        self._row("&Password:", None)

    def _row(self, caption, ctrl):
        _labelled(self, self.sizer, caption)
"""
    assert _letters(source) == [("P", "&Password:")]


def test_same_named_helpers_in_two_classes_keep_their_own_signatures() -> None:
    """Beacon has six ``_row`` methods; one takes ``(parent, sizer, label)``.

    Keyed by name alone, the last definition wins and every other class's
    labels are read from the wrong argument -- missing real collisions.
    """
    source = """
class A(wx.Dialog):
    def __init__(self, parent):
        self._row(self.sizer, "&Token:", None)
        self._row(self.sizer, "&Text:", None)

    def _row(self, sizer, label, value):
        sizer.Add(wx.StaticText(self, label=label))


class B(wx.Dialog):
    def __init__(self, parent):
        self._row(self, self.sizer, "&Unlock", None)
        self._row(self, self.sizer, "Server &URL:", None)

    def _row(self, parent, sizer, label, value):
        sizer.Add(wx.StaticText(parent, label=label))
"""
    assert _letters(source) == [("T", "&Text:"), ("U", "Server &URL:")]


def test_negative_cases_stay_quiet() -> None:
    """Distinct letters, a loop variable that never reaches a label, a helper
    that does not pass its parameter on, and two methods of a non-window
    class (two windows) reusing one letter: none of these is a collision."""
    source = """
class D(wx.Dialog):
    def __init__(self, parent):
        for label, help_text in (("&Retry", "&Read this"), ("Re&fresh", "&Run")):
            button = wx.Button(self, label=label)
            button.SetHelpText(help_text)
        for name in ("&Alpha", "&Again"):
            self.announce(name)
        self._note("&Keep", "&Kill")

    def _note(self, first, second):
        self.log(first, second)


class Builders:
    def build_one(self, parent):
        for label in ("&Save",):
            wx.Button(parent, label=label)

    def build_two(self, parent):
        for label in ("&Send",):
            wx.Button(parent, label=label)
"""
    assert check_access_keys.check_source(source) == []


def test_a_table_rebound_twice_is_not_guessed_at() -> None:
    """A constant assigned more than once could be either table; skip it."""
    source = """
_ROWS = ("&Save",)
_ROWS = ("&Send",)


class D(wx.Dialog):
    def __init__(self, parent):
        wx.Button(self, label="&Stop")
        for label in _ROWS:
            wx.Button(self, label=label)
"""
    assert check_access_keys.check_source(source) == []
