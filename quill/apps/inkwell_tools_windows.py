"""The small windows behind Quill Inkwell's tools (IW-SPELL, IW-SEL-2, IW-WRITE-4/5, IW-CMD-4).

Each is a ``wx.Dialog`` shown through the frame's ``_show_modal_dialog``, with
help on every control written where the control is made (F1 reads it), and the
keyboard contract from :func:`quill.ui.dialog_contract.apply_modal_ids`: Enter
does the default, Escape cancels.

* :class:`ChoiceDialog` -- one list, one choice (a case, a part of a table, a
  preset, a saved prompt).
* :class:`WordInfoDialog` -- Spell and Define: what Inkwell knows about the
  word, and its synonyms; Enter puts the chosen one in place.
* :class:`SymbolPickerDialog` -- search every emoji and symbol by name.
* :class:`AltCodeDialog` -- type a code, see what it gives, insert it.
* :class:`QuickNoteDialog`, :class:`ProgramNotesDialog`, :class:`HowToDialog`.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.ui.dialog_contract import apply_listbox_activation, apply_modal_ids
from quill.ui.dpi import dip_size

__all__ = [
    "AltCodeDialog",
    "ChoiceDialog",
    "HowToDialog",
    "ProgramNotesDialog",
    "QuickNoteDialog",
    "SymbolPickerDialog",
    "WordInfoDialog",
]

_PAD = 8


def _buttons(dialog: Any, ok_label: str, ok_help: str, cancel_label: str = "Cancel") -> Any:
    row = wx.BoxSizer(wx.HORIZONTAL)
    row.AddStretchSpacer(1)
    ok = wx.Button(dialog, wx.ID_OK, label=ok_label)
    ok.SetHelpText(ok_help)
    cancel = wx.Button(dialog, wx.ID_CANCEL, label=cancel_label)
    cancel.SetHelpText("Closes this window. Nothing changes.")
    row.Add(ok, 0, wx.RIGHT, 6)
    row.Add(cancel, 0)
    ok.SetDefault()
    return row


class ChoiceDialog(wx.Dialog):
    """One list; Enter chooses the row. ``chosen`` is its key, or ``None``."""

    def __init__(
        self,
        parent: Any,
        *,
        title: str,
        label: str,
        help_text: str,
        rows: list[tuple[object, str]],
        ok_label: str = "OK",
    ) -> None:
        super().__init__(parent, title=title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self._rows = rows
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label=label), 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        self.listbox = wx.ListBox(self, choices=[text for _key, text in rows])
        self.listbox.SetHelpText(help_text)
        root.Add(self.listbox, 1, wx.EXPAND | wx.ALL, _PAD)
        root.Add(_buttons(self, ok_label, "Does the highlighted row."), 0, wx.EXPAND | wx.ALL, _PAD)
        self.SetSizer(root)
        self.SetSize(dip_size(self, 480, 360))
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        apply_listbox_activation(self.listbox, lambda _e: self.EndModal(wx.ID_OK))
        if rows:
            self.listbox.SetSelection(0)
        self.listbox.SetFocus()

    @property
    def chosen(self) -> object | None:
        index = self.listbox.GetSelection()
        return self._rows[index][0] if 0 <= index < len(self._rows) else None


class WordInfoDialog(wx.Dialog):
    """Spell and Define: the word's rows, and the synonyms to put in its place."""

    def __init__(self, parent: Any, report: Any, *, define: Callable[[], None] | None) -> None:
        super().__init__(parent, title=f"Word: {report.word}", style=wx.DEFAULT_DIALOG_STYLE)
        self._choices = list(report.choices)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&About the word:"), 0, wx.LEFT | wx.TOP, _PAD)
        self.facts = wx.ListBox(self, choices=[f"{h}: {t}" for h, t in report.rows])
        self.facts.SetHelpText(
            "What Quill Inkwell knows about the word before the cursor: its letters, "
            "the phonetic alphabet, its syllables, whether it is spelled right, and its "
            "meanings from the thesaurus on this computer. Arrow through the rows."
        )
        root.Add(self.facts, 1, wx.EXPAND | wx.ALL, _PAD)
        root.Add(wx.StaticText(self, label="&Synonyms and opposites:"), 0, wx.LEFT, _PAD)
        rows = [text for text, _word in self._choices] or ["None found."]
        self.words = wx.ListBox(self, choices=rows)
        self.words.SetHelpText(
            "Words that could stand in its place, then its opposites. Enter puts the "
            "highlighted word in place of the one you typed; Escape changes nothing."
        )
        root.Add(self.words, 1, wx.EXPAND | wx.ALL, _PAD)
        if define is not None:
            ask = wx.Button(self, label="&Define with AI")
            ask.SetHelpText(
                "Asks the AI in use for a short definition of the word. Only the word "
                "goes, and only when you press this."
            )
            ask.Bind(wx.EVT_BUTTON, lambda _e: define())
            root.Add(ask, 0, wx.LEFT, _PAD)
        root.Add(
            _buttons(self, "Use This Word", "Puts the highlighted word in place of yours."),
            0,
            wx.EXPAND | wx.ALL,
            _PAD,
        )
        self.SetSizer(root)
        self.SetSize(dip_size(self, 520, 460))
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        apply_listbox_activation(self.words, lambda _e: self.EndModal(wx.ID_OK))
        self.facts.SetSelection(0)
        if self._choices:
            self.words.SetSelection(0)
        self.facts.SetFocus()

    @property
    def chosen(self) -> str | None:
        index = self.words.GetSelection()
        return self._choices[index][1] if 0 <= index < len(self._choices) else None


class SymbolPickerDialog(wx.Dialog):
    """Search every emoji and symbol by name; favourites and recent ones first."""

    def __init__(self, parent: Any, settings: Any, announce: Callable[[str], None]) -> None:
        from quill.core.inkwell_tools.symbols import rows_for

        super().__init__(parent, title="Symbols and Emoji", style=wx.DEFAULT_DIALOG_STYLE)
        self._settings = settings
        self._announce = announce
        self._rows_for = rows_for
        self.shown: list[Any] = []
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&Search by name:"), 0, wx.LEFT | wx.TOP, _PAD)
        self.query = wx.TextCtrl(self)
        self.query.SetHelpText(
            "Type part of a name, such as check, arrow, euro or e acute. The list below "
            "narrows as you type; Down moves into it. Empty, it shows your favourites "
            "and the symbols you used last."
        )
        root.Add(self.query, 0, wx.EXPAND | wx.ALL, _PAD)
        root.Add(wx.StaticText(self, label="&Matches:"), 0, wx.LEFT, _PAD)
        self.listbox = wx.ListBox(self)
        self.listbox.SetHelpText(
            "Each row is the symbol and its name. Enter inserts it where you were "
            "typing. Some are made of several characters; the row says so, because a "
            "screen reader may read those in pieces."
        )
        root.Add(self.listbox, 1, wx.EXPAND | wx.ALL, _PAD)
        self.favourite = wx.Button(self, label="Add or Remove &Favourite")
        self.favourite.SetHelpText(
            "Adds the highlighted symbol to your favourites, which come first when "
            "the search is empty, or takes it out."
        )
        self.favourite.Bind(wx.EVT_BUTTON, lambda _e: self.toggle_favourite())
        root.Add(self.favourite, 0, wx.LEFT, _PAD)
        root.Add(
            _buttons(self, "Insert", "Inserts the highlighted symbol."), 0, wx.EXPAND | wx.ALL, _PAD
        )
        self.SetSizer(root)
        self.SetSize(dip_size(self, 520, 460))
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        apply_listbox_activation(self.listbox, lambda _e: self.EndModal(wx.ID_OK))
        self.query.Bind(wx.EVT_TEXT, lambda _e: self.refill())
        self.query.Bind(wx.EVT_KEY_DOWN, self._on_key)
        self.refill()
        self.query.SetFocus()

    def refill(self) -> None:
        from quill.core.inkwell_tools.symbols import search_symbols

        text = self.query.GetValue().strip()
        if text:
            self.shown = search_symbols(text)
        else:
            loved = list(self._settings.symbol_favourites)
            recent = [c for c in self._settings.symbol_recent if c not in loved]
            self.shown = self._rows_for([*loved, *recent])
        self.listbox.Set([row.spoken() for row in self.shown] or ["No matches."])
        if self.shown:
            self.listbox.SetSelection(0)

    def _on_key(self, event: Any) -> None:
        if event.GetKeyCode() == wx.WXK_DOWN and self.shown:
            self.listbox.SetFocus()
            return
        event.Skip()

    @property
    def chosen(self) -> str | None:
        index = self.listbox.GetSelection()
        return self.shown[index].char if 0 <= index < len(self.shown) else None

    def toggle_favourite(self) -> None:
        char = self.chosen
        if not char:
            self._announce("No symbol highlighted.")
            return
        now = self._settings.toggle_symbol_favourite(char)
        self._announce("Added to favourites." if now else "Removed from favourites.")


class AltCodeDialog(wx.Dialog):
    """Type an Alt code and press Enter; or pick one from the list."""

    def __init__(
        self,
        parent: Any,
        settings: Any,
        announce: Callable[[str], None],
        ask_text: Callable[[str, str], str | None],
    ) -> None:
        from quill.core.inkwell_tools.alt_codes import code_rows

        super().__init__(parent, title="Insert by Alt Code", style=wx.DEFAULT_DIALOG_STYLE)
        self._settings = settings
        self._announce = announce
        self._ask_text = ask_text
        self.rows = code_rows(settings.alt_codes, settings.alt_favourites)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&Code:"), 0, wx.LEFT | wx.TOP, _PAD)
        self.code = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER)
        self.code.SetHelpText(
            "Type an Alt code, such as 0233 for e acute, and press Enter to insert it. "
            "A leading zero is the Windows code page, no zero the old DOS one, and a "
            "number above 255 is the character's Unicode number."
        )
        root.Add(self.code, 0, wx.EXPAND | wx.ALL, _PAD)
        self.result = wx.StaticText(self, label="")
        root.Add(self.result, 0, wx.LEFT | wx.RIGHT, _PAD)
        root.Add(wx.StaticText(self, label="Code &list:"), 0, wx.LEFT | wx.TOP, _PAD)
        self.listbox = wx.ListBox(self, choices=[row.spoken() for row in self.rows])
        self.listbox.SetHelpText(
            "Your favourites first, then your own codes, then the usual ones. Enter "
            "inserts the highlighted character."
        )
        root.Add(self.listbox, 1, wx.EXPAND | wx.ALL, _PAD)
        line = wx.BoxSizer(wx.HORIZONTAL)
        favourite = wx.Button(self, label="Add to &Favourites")
        favourite.SetHelpText("Keeps the code in the box, or the highlighted one, first.")
        mine = wx.Button(self, label="Save as My &Own Code...")
        mine.SetHelpText("Saves a code of your own for any character, such as 999 for an arrow.")
        favourite.Bind(wx.EVT_BUTTON, lambda _e: self.add_favourite())
        mine.Bind(wx.EVT_BUTTON, lambda _e: self.save_own())
        line.Add(favourite, 0, wx.RIGHT, 6)
        line.Add(mine, 0)
        root.Add(line, 0, wx.LEFT, _PAD)
        root.Add(_buttons(self, "Insert", "Inserts the character."), 0, wx.EXPAND | wx.ALL, _PAD)
        self.SetSizer(root)
        self.SetSize(dip_size(self, 520, 480))
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        apply_listbox_activation(self.listbox, lambda _e: self._choose_row())
        self.code.Bind(wx.EVT_TEXT, lambda _e: self._show_result())
        self.code.Bind(wx.EVT_TEXT_ENTER, lambda _e: self.EndModal(wx.ID_OK))
        self._from_list = False
        if self.rows:
            self.listbox.SetSelection(0)
        self.code.SetFocus()

    def _typed(self) -> str | None:
        from quill.core.inkwell_tools.alt_codes import character_for

        return character_for(self.code.GetValue(), self._settings.alt_codes)

    def _show_result(self) -> None:
        from quill.core.inkwell_tools.alt_codes import spoken_name

        char = self._typed()
        self.result.SetLabel(f"{char} {spoken_name(char)}" if char else "")
        self._from_list = False

    def _choose_row(self) -> None:
        self._from_list = True
        self.EndModal(wx.ID_OK)

    @property
    def chosen(self) -> str | None:
        if self.code.GetValue().strip() and not self._from_list:
            return self._typed()
        index = self.listbox.GetSelection()
        return self.rows[index].char if 0 <= index < len(self.rows) else None

    def _code_now(self) -> str:
        typed = self.code.GetValue().strip()
        if typed:
            return typed
        index = self.listbox.GetSelection()
        return self.rows[index].code if 0 <= index < len(self.rows) else ""

    def add_favourite(self) -> None:
        from quill.core.inkwell_tools.alt_codes import character_for

        code = self._code_now()
        if not code or character_for(code, self._settings.alt_codes) is None:
            self._announce("Type a code that gives a character first.")
            return
        if code in self._settings.alt_favourites:
            self._announce(f"{code} is already a favourite.")
            return
        self._settings.alt_favourites = [code, *self._settings.alt_favourites]
        self._announce(f"{code} is a favourite now, first in the list next time.")

    def save_own(self) -> None:
        from quill.core.inkwell_tools.alt_codes import alt_code_problem

        code = self._ask_text("Your code, digits only, such as 999:", "Save as My Own Code")
        if not code:
            return
        char = self._ask_text(f"What {code} should type:", "Save as My Own Code") or ""
        problem = alt_code_problem(code, char)
        if problem:
            self._announce(problem)
            return
        self._settings.alt_codes = {**self._settings.alt_codes, code.strip(): char}
        self._announce(f"Saved: {code.strip()} types {char}.")


class QuickNoteDialog(wx.Dialog):
    """A small note window, titled with the date and time; Save keeps it."""

    def __init__(self, parent: Any, when: str) -> None:
        super().__init__(
            parent, title=f"Quick Note, {when}", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&Note:"), 0, wx.LEFT | wx.TOP, _PAD)
        self.text = wx.TextCtrl(self, style=wx.TE_MULTILINE)
        self.text.SetHelpText(
            "Type your note. Save keeps it as a text file in Quill Notes in your "
            "Documents folder, named by today's date and time, where QUILL opens it."
        )
        root.Add(self.text, 1, wx.EXPAND | wx.ALL, _PAD)
        root.Add(
            _buttons(self, "Save", "Saves the note to Quill Notes."), 0, wx.EXPAND | wx.ALL, _PAD
        )
        self.SetSizer(root)
        self.SetSize(dip_size(self, 520, 380))
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        self.text.SetFocus()


class ProgramNotesDialog(wx.Dialog):
    """Your note for each program: pick the program, write the note, Save."""

    def __init__(self, parent: Any, notes: dict[str, str], programs: list[str], first: str) -> None:
        super().__init__(parent, title="Notes for Programs", style=wx.DEFAULT_DIALOG_STYLE)
        self.notes = dict(notes)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&Program:"), 0, wx.LEFT | wx.TOP, _PAD)
        names = sorted({*self.notes, *programs, *([first] if first else [])})
        self.program = wx.ComboBox(self, value=first, choices=names)
        self.program.SetHelpText(
            "The program the note is for, by its file name, such as outlook.exe. Pick "
            "one running now or type a name. Programs with a note are listed too."
        )
        root.Add(self.program, 0, wx.EXPAND | wx.ALL, _PAD)
        root.Add(wx.StaticText(self, label="&Note:"), 0, wx.LEFT, _PAD)
        self.text = wx.TextCtrl(self, value=self.notes.get(first, ""), style=wx.TE_MULTILINE)
        self.text.SetHelpText(
            "What Quill Inkwell shows when you press the Inkwell key and F in that "
            "program. Leave it empty to take the note away."
        )
        root.Add(self.text, 1, wx.EXPAND | wx.ALL, _PAD)
        keep = wx.Button(self, label="&Keep This Note")
        keep.SetHelpText("Keeps the note for the program in the box; OK saves them all.")
        keep.Bind(wx.EVT_BUTTON, lambda _e: self.keep())
        root.Add(keep, 0, wx.LEFT, _PAD)
        root.Add(_buttons(self, "OK", "Saves the notes and closes."), 0, wx.EXPAND | wx.ALL, _PAD)
        self.SetSizer(root)
        self.SetSize(dip_size(self, 520, 420))
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        self.program.Bind(wx.EVT_COMBOBOX, lambda _e: self._show())
        self.Bind(wx.EVT_BUTTON, self._on_ok, id=wx.ID_OK)
        self.program.SetFocus()

    def _name(self) -> str:
        from quill.apps.inkwell_preference_pages import normalised_program

        return normalised_program(str(self.program.GetValue()))

    def _show(self) -> None:
        self.text.SetValue(self.notes.get(self._name(), ""))

    def keep(self) -> None:
        name = self._name()
        if not name:
            return
        text = self.text.GetValue().strip()
        if text:
            self.notes[name] = text
        else:
            self.notes.pop(name, None)

    def _on_ok(self, event: Any) -> None:
        self.keep()
        event.Skip()


class HowToDialog(wx.Dialog):
    """Ask Inkwell how to: a question, and the user guide's answer."""

    def __init__(
        self,
        parent: Any,
        find: Callable[[str], str],
        ask_ai: Callable[[str], None] | None,
    ) -> None:
        super().__init__(parent, title="Ask Inkwell How To", style=wx.DEFAULT_DIALOG_STYLE)
        self._find = find
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&Question:"), 0, wx.LEFT | wx.TOP, _PAD)
        self.question = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER)
        self.question.SetHelpText(
            "Ask in your own words, such as how do I turn off a group. Enter finds the "
            "answer in Quill Inkwell's user guide, on this computer."
        )
        root.Add(self.question, 0, wx.EXPAND | wx.ALL, _PAD)
        root.Add(wx.StaticText(self, label="A&nswer:"), 0, wx.LEFT, _PAD)
        self.answer = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self.answer.SetHelpText(
            "The user guide's answer, under the name of its section. Read it with the "
            "arrow keys; it names the command and its key where the guide does."
        )
        root.Add(self.answer, 1, wx.EXPAND | wx.ALL, _PAD)
        line = wx.BoxSizer(wx.HORIZONTAL)
        go = wx.Button(self, label="&Find the Answer")
        go.SetHelpText("Looks the question up in the user guide.")
        go.Bind(wx.EVT_BUTTON, lambda _e: self.look_up())
        line.Add(go, 0, wx.RIGHT, 6)
        if ask_ai is not None:
            ai = wx.Button(self, label="Ask the &AI from the Guide")
            ai.SetHelpText(
                "Sends your question and the guide's best sections to the AI in use, "
                "which answers from those sections only."
            )
            ai.Bind(wx.EVT_BUTTON, lambda _e: ask_ai(self.question.GetValue()))
            line.Add(ai, 0)
        root.Add(line, 0, wx.LEFT, _PAD)
        close = wx.Button(self, wx.ID_CANCEL, label="Close")
        close.SetHelpText("Closes this window.")
        root.Add(close, 0, wx.ALIGN_RIGHT | wx.ALL, _PAD)
        self.SetSizer(root)
        self.SetSize(dip_size(self, 560, 460))
        apply_modal_ids(self, escape_id=wx.ID_CANCEL)
        self.question.Bind(wx.EVT_TEXT_ENTER, lambda _e: self.look_up())
        self.question.SetFocus()

    def look_up(self) -> None:
        self.answer.SetValue(self._find(self.question.GetValue()))
