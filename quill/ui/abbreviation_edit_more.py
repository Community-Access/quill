"""The abbreviation edit window's template tools: Insert Variable, extra triggers,
pattern triggers, programs, and the check on save (IW-TPL-6, IW-TPL-9,
IW-TPL-16, IW-TPL-20, IW-ORG-2, IW-ORG-4).

Shared by Quill Inkwell, QUILL and QUILL Lite, which open the same edit window
(:class:`quill.ui.abbreviation_manager_dialog._AbbreviationEditDialog`); split
out of it under GATE-11.

* **Insert Variable** (Alt+V) opens a menu of every piece of template syntax,
  grouped as :func:`quill.core.expansion.variables.by_group` lists it. A row
  that needs parts asks for them in plain words in one small window, then the
  text goes in at the caret -- a section goes in open and closed, with the
  caret between -- so nobody has to type ``${``.
* **Build with Wizard** (Alt+W) opens the Template Builder
  (:mod:`quill.ui.template_builder_dialog`) on the expansion, its pieces already
  in words, and puts what it builds back in the expansion box.
* **Other triggers** are the entry's aliases ("addr" and "myaddr"), separated
  by commas; **Pattern trigger** reads the abbreviation as a pattern with
  ``${capture:1}`` for its bracketed parts.
* **Programs** opens :mod:`quill.ui.abbreviation_programs_dialog`: only in
  some programs, or never in some (IW-ORG-2).
* **How it arrives** (IW-ORG-3), **anywhere in a word** (IW-TPL-18) and
  **expand the moment its last letter is typed** (IW-TPL-19).
* **On OK** every problem is said in words -- an unclosed section, an unknown
  keyword, a bad calculation or date, a nested entry that is missing or loops,
  an invalid pattern, and every trigger conflict -- and the writer chooses to
  go back and fix it (the default) or save it anyway.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.menu_text import unique_access_keys
from quill.ui.template_builder_dialog import run_template_builder

__all__ = ["DELIVERY_LABELS", "EditDialogMoreMixin", "split_triggers"]

#: An entry's delivery -> its words in the edit window, in the choice's order.
DELIVERY_LABELS: dict[str, str] = {
    "inherit": "Follow its group and the program",
    "type": "Always type it",
    "paste": "Always offer a copy to paste",
}

#: Popup ids start here: a transient menu needs no ids from the frame's pool.
_FIRST_ID = 0x7C00


def split_triggers(text: str) -> tuple[str, ...]:
    """The Other triggers box as aliases: comma separated, blanks and repeats dropped."""
    found: list[str] = []
    for part in text.split(","):
        trigger = part.strip()
        if trigger and trigger.casefold() not in {t.casefold() for t in found}:
            found.append(trigger)
    return tuple(found)


class _PartsDialog:
    """Ask a variable's parts in plain words, one box each."""

    def __init__(self, parent: object, variable: Any) -> None:
        self.dialog = wx.Dialog(parent, title="Insert Variable", style=wx.DEFAULT_DIALOG_STYLE)
        self.dialog.SetHelpText(f"{variable.name}: {variable.description}")
        root = wx.BoxSizer(wx.VERTICAL)
        # The caption is built first so it names the box on wxMSW (GATE-CTLLABEL).
        root.Add(wx.StaticText(self.dialog, label="What this inserts:"), 0, wx.ALL, 8)
        about = wx.TextCtrl(
            self.dialog,
            value=f"{variable.name}. {variable.description}",
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_NO_VSCROLL,
        )
        about.SetName("What this inserts")
        about.SetHelpText("What the variable you chose does when the entry expands.")
        root.Add(about, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        self._boxes: dict[str, Any] = {}
        labels = unique_access_keys([f"&{part.prompt}" for part in variable.parts])
        for part, label in zip(variable.parts, labels, strict=True):
            root.Add(wx.StaticText(self.dialog, label=label), 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
            box = wx.TextCtrl(self.dialog, value=part.default)
            box.SetName(part.prompt.replace("&", ""))
            box.SetHelpText(part.prompt + (" You may leave this empty." if part.optional else ""))
            root.Add(box, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
            self._boxes[part.name] = box
        buttons = self.dialog.CreateButtonSizer(wx.OK | wx.CANCEL)
        if buttons is not None:
            ok = self.dialog.FindWindowById(wx.ID_OK)
            if ok is not None:
                ok.SetLabel("Insert")
                ok.SetDefault()
            root.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        self.dialog.SetSizer(root)
        self.dialog.Fit()
        from quill.ui.dialog_contract import apply_modal_ids

        apply_modal_ids(
            self.dialog, affirmative_id=wx.ID_OK, affirmative_label="Insert", cancel_id=wx.ID_CANCEL
        )
        first = next(iter(self._boxes.values()), None)
        if first is not None:
            first.SetFocus()
            first.SelectAll()

    def show(self) -> int:
        return self.dialog.ShowModal()

    def close(self) -> None:
        self.dialog.Destroy()

    def answers(self) -> dict[str, str]:
        return {name: str(box.GetValue()) for name, box in self._boxes.items()}


class EditDialogMoreMixin:
    """On :class:`~quill.ui.abbreviation_manager_dialog._AbbreviationEditDialog`."""

    dialog: Any
    _abbr_ctrl: Any
    _exp_ctrl: Any
    _case_ctrl: Any
    _library: Any = None
    _snippets: Any = None
    _apps: tuple[str, ...] = ()
    _deny_apps: tuple[str, ...] = ()
    _editing: Any = None

    # -- building ----------------------------------------------------------------

    def _add_variable_button(self, grid: Any) -> None:
        grid.Add((0, 0))
        self._variable_btn = wx.Button(self.dialog, label="Insert &Variable...")
        self._variable_btn.SetHelpText(
            "Alt+V. A menu of everything an expansion can ask for or bring in: text "
            "boxes, lists, dates, sections, calculations, other entries and keys. "
            "Choose one and it is put in the expansion at the caret, asking first for "
            "any name it needs, so you never have to type the dollar sign and brace."
        )
        self._variable_btn.Bind(wx.EVT_BUTTON, lambda _e: self.show_variable_menu())
        self._wizard_btn = wx.Button(self.dialog, label="Build with &Wizard...")
        self._wizard_btn.SetHelpText(
            "Alt+W. Build this expansion step by step, without typing any template "
            "code, and see what it will type."
        )
        self._wizard_btn.Bind(wx.EVT_BUTTON, lambda _e: self.build_with_wizard())
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(self._variable_btn, 0, wx.RIGHT, 4)
        row.Add(self._wizard_btn, 0)
        grid.Add(row, 0)

    def _add_trigger_rows(self, grid: Any) -> None:
        grid.Add(wx.StaticText(self.dialog, label="&Other triggers:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self._aliases_ctrl = wx.TextCtrl(self.dialog)
        self._aliases_ctrl.SetName("Other triggers, separated by commas")
        self._aliases_ctrl.SetHelpText(
            "More words that expand to the same text, separated by commas, for "
            "example myaddr, homeaddr. Leave it empty for just the abbreviation above."
        )
        grid.Add(self._aliases_ctrl, 1, wx.EXPAND)

    def _add_programs_row(self, grid: Any) -> None:
        grid.Add(wx.StaticText(self.dialog, label="Works in:"), 0, wx.ALIGN_CENTER_VERTICAL)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self._apps_ctrl = wx.TextCtrl(self.dialog, style=wx.TE_READONLY)
        self._apps_ctrl.SetName("Works in")
        self._apps_ctrl.SetHelpText(
            "The programs this abbreviation expands in, the programs it never "
            "expands in, or Every program. Quill Inkwell honours this when it types "
            "into other programs; Programs changes it."
        )
        row.Add(self._apps_ctrl, 1, wx.EXPAND | wx.RIGHT, 4)
        self._apps_btn = wx.Button(self.dialog, label="Pro&grams...")
        self._apps_btn.SetHelpText(
            "Choose the programs this abbreviation expands in, from the programs "
            "running now or by name. An empty list means every program."
        )
        self._apps_btn.Bind(wx.EVT_BUTTON, lambda _e: self.choose_programs())
        row.Add(self._apps_btn, 0)
        grid.Add(row, 1, wx.EXPAND)
        self._show_apps()

    def _add_delivery_row(self, grid: Any) -> None:
        grid.Add(wx.StaticText(self.dialog, label="&How it arrives:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self._delivery_ctrl = wx.Choice(self.dialog, choices=list(DELIVERY_LABELS.values()))
        self._delivery_ctrl.SetName("How it arrives")
        self._delivery_ctrl.SetHelpText(
            "How Quill Inkwell puts this abbreviation into another program: follow "
            "its group's choice and then the program's, always type it, or always "
            "offer a copy to paste. This abbreviation's own choice comes first, then "
            "its group's, then the program's."
        )
        self._delivery_ctrl.SetSelection(0)
        grid.Add(self._delivery_ctrl, 1, wx.EXPAND)

    def _add_word_boxes(self, root: Any) -> None:
        self._anywhere_ctrl = wx.CheckBox(self.dialog, label="Expand anywhere &in a word")
        self._anywhere_ctrl.SetHelpText(
            "Off, the abbreviation expands only as a whole word. On, it also expands "
            "at the end of a longer word, so ing could expand inside typing."
        )
        root.Add(self._anywhere_ctrl, 0, wx.LEFT | wx.BOTTOM, 10)
        self._immediate_ctrl = wx.CheckBox(
            self.dialog, label="Expand the &moment its last letter is typed"
        )
        self._immediate_ctrl.SetHelpText(
            "Quill Inkwell expands this abbreviation as soon as its last letter is "
            "typed, with no space or punctuation. Off by default; choose a trigger "
            "that does not begin a real word, such as ;sig."
        )
        root.Add(self._immediate_ctrl, 0, wx.LEFT | wx.BOTTOM, 10)

    def _add_pattern_box(self, root: Any) -> None:
        self._pattern_ctrl = wx.CheckBox(self.dialog, label="The abbreviation is a patte&rn")
        self._pattern_ctrl.SetHelpText(
            "For advanced use: read the abbreviation as a pattern rather than a word, "
            "for example ;(\\d+)tsp, and use Insert Variable, Part of a pattern trigger, "
            "to type what each bracketed part matched. An invalid pattern is said when "
            "you press OK."
        )
        root.Add(self._pattern_ctrl, 0, wx.LEFT | wx.BOTTOM, 10)

    def _load_more(self, abbreviation: Any) -> None:
        self._editing = abbreviation
        if abbreviation is None:
            return
        self._aliases_ctrl.SetValue(", ".join(getattr(abbreviation, "aliases", ()) or ()))
        self._pattern_ctrl.SetValue(bool(getattr(abbreviation, "pattern", False)))
        self._apps = tuple(getattr(abbreviation, "apps", ()) or ())
        self._deny_apps = tuple(getattr(abbreviation, "deny_apps", ()) or ())
        self._show_apps()
        self._anywhere_ctrl.SetValue(bool(getattr(abbreviation, "anywhere", False)))
        self._immediate_ctrl.SetValue(bool(getattr(abbreviation, "immediate", False)))
        modes = list(DELIVERY_LABELS)
        delivery = str(getattr(abbreviation, "delivery", "inherit"))
        self._delivery_ctrl.SetSelection(modes.index(delivery) if delivery in modes else 0)

    def _apply_more(self, abbreviation: Any) -> None:
        abbreviation.aliases = self.aliases
        abbreviation.pattern = bool(self._pattern_ctrl.GetValue())
        abbreviation.apps = tuple(self._apps)
        abbreviation.deny_apps = tuple(self._deny_apps)
        abbreviation.anywhere = bool(self._anywhere_ctrl.GetValue())
        abbreviation.immediate = bool(self._immediate_ctrl.GetValue())
        modes = list(DELIVERY_LABELS)
        index = int(self._delivery_ctrl.GetSelection())
        abbreviation.delivery = modes[index] if 0 <= index < len(modes) else "inherit"

    @property
    def aliases(self) -> tuple[str, ...]:
        main = str(self._abbr_ctrl.GetValue()).strip().casefold()
        return tuple(
            a for a in split_triggers(str(self._aliases_ctrl.GetValue())) if a.casefold() != main
        )

    def _show_apps(self) -> None:
        from quill.ui.abbreviation_programs_dialog import describe_programs

        self._apps_ctrl.SetValue(describe_programs(self._apps, self._deny_apps))

    # -- Programs ----------------------------------------------------------------

    def choose_programs(self) -> None:
        from quill.ui.abbreviation_programs_dialog import choose_program_rule

        chosen = choose_program_rule(self.dialog, self._apps, self._deny_apps)
        if chosen is not None:
            self._apps, self._deny_apps = chosen
            self._show_apps()

    # -- Insert Variable ---------------------------------------------------------

    def variable_menu(self) -> tuple[Any, dict[int, Any]]:
        """The Insert Variable menu, and ``{id: variable}`` for its rows."""
        from quill.core.expansion.variables import by_group

        menu = wx.Menu()
        rows: dict[int, Any] = {}
        groups = by_group()
        titles = unique_access_keys([f"&{group}" for group, _found in groups])
        next_id = _FIRST_ID
        for (_group, variables), title in zip(groups, titles, strict=True):
            sub = wx.Menu()
            labels = unique_access_keys([f"&{v.name}" for v in variables])
            for variable, label in zip(variables, labels, strict=True):
                sub.Append(next_id, label + ("..." if variable.parts else ""), variable.description)
                rows[next_id] = variable
                next_id += 1
            menu.AppendSubMenu(sub, title)
        return menu, rows

    def show_variable_menu(self) -> None:
        menu, rows = self.variable_menu()
        try:
            button = getattr(self, "_variable_btn", None)
            where = button.GetPosition() if button is not None else wx.DefaultPosition
            chosen = self.dialog.GetPopupMenuSelectionFromUser(menu, where)
        finally:
            menu.Destroy()
        variable = rows.get(chosen)
        if variable is not None:
            self.insert_variable(variable)

    def ask_parts(self, variable: Any) -> dict[str, str] | None:
        """The answers to *variable*'s questions, or ``None`` when cancelled."""
        if not variable.parts:
            return {}
        asker = _PartsDialog(self.dialog, variable)
        try:
            return asker.answers() if asker.show() == wx.ID_OK else None
        finally:
            asker.close()

    def insert_variable(self, variable: Any) -> None:
        """Ask *variable*'s parts, then put it in the expansion at the caret."""
        from quill.core.expansion.variables import insert_text

        answers = self.ask_parts(variable)
        if answers is None:
            self._exp_ctrl.SetFocus()
            return
        before, after = insert_text(variable, answers)
        start, end = self._exp_ctrl.GetSelection()
        self._exp_ctrl.Replace(start, end, before + after)
        self._exp_ctrl.SetInsertionPoint(start + len(before))
        self._exp_ctrl.SetFocus()

    # -- Build with Wizard -------------------------------------------------------

    def build_with_wizard(self) -> None:
        """Open the Template Builder on the expansion; its result replaces the expansion."""
        lookup = None
        if self._library is not None:
            from quill.core.expansion.compose import library_lookup

            lookup = library_lookup(self._library, self._snippets) or None
        built = run_template_builder(
            self.dialog, initial_text=str(self._exp_ctrl.GetValue()), lookup=lookup
        )
        if built is not None:
            self._exp_ctrl.SetValue(built)
            self._exp_ctrl.SetInsertionPointEnd()
        self._exp_ctrl.SetFocus()

    # -- the check on save -------------------------------------------------------

    def _draft(self) -> Any:
        """This window's values as an entry, for the checks; the original is untouched."""
        import copy

        from quill.core.abbreviations import Abbreviation

        base = self._editing
        draft = (
            copy.copy(base)
            if base is not None
            else Abbreviation(id="", abbreviation="", expansion="")
        )
        self.apply_to(draft)  # type: ignore[attr-defined]
        return draft

    def save_problems(self) -> list[str]:
        """Everything worth saying before this entry is saved, each a sentence."""
        from quill.core.expansion.conflicts import entry_conflicts
        from quill.core.expansion.template_fill import template_problems
        from quill.core.expansion.triggers import pattern_problem

        draft = self._draft()
        problems: list[str] = []
        if draft.pattern:
            problem = pattern_problem(draft.abbreviation)
            if problem:
                problems.append(problem)
        lookup = None
        if self._library is not None:
            from quill.core.expansion.compose import library_lookup

            lookup = library_lookup(self._library, self._snippets)
        problems.extend(template_problems(draft.expansion, lookup=lookup))
        if self._library is not None:
            problems.extend(entry_conflicts(draft, self._library.abbreviations))
        from quill.core.expansion.libraries.service import subscribed_problems

        problems.extend(subscribed_problems(draft))  # a subscribed library's trigger (IW-ORG-4)
        return [p[:1].upper() + p[1:] for p in problems]

    def keep_despite(self, problems: list[str]) -> bool:
        """Say *problems*; True to save anyway, False (the default) to go back and fix."""
        count = len(problems)
        noun = "thing" if count == 1 else "things"
        message = (
            f"There {'is' if count == 1 else 'are'} {count} {noun} to check before saving:\n\n"
            + "\n".join(p if p.endswith(".") else f"{p}." for p in problems)
            + "\n\nSave it anyway, or go back and fix it?"
        )
        box = wx.MessageDialog(
            self.dialog,
            message,
            "Check This Abbreviation",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
        )
        box.SetYesNoLabels("&Save Anyway", "&Go Back and Fix")
        try:
            return box.ShowModal() == wx.ID_YES
        finally:
            box.Destroy()
