"""Import Abbreviations: bring a library from another expander, and take it back.

The windows over :mod:`quill.core.expansion.importers` (IW-IMP), shared by
Quill Inkwell, QUILL and QUILL Lite through Manage Abbreviations' Import
button, so no product has an importer the others lack:

1. **Import Abbreviations** -- where from: any file (the format is worked
   out from it), a Quill Inkwell or QUILL backup, each program the registry
   lists, and Microsoft Word, which is asked for its AutoCorrect list. A
   program whose export format is not documented is listed as "needs a sample
   file" and says why instead of pretending it does not exist.
2. **Import Preview** -- the plan's one-sentence summary first ("142 entries,
   3 conflicts, 5 skipped because they run code"), every skip, conflict and
   remark below it, the group the entries go into, and what to do with a
   trigger you already have (keep yours, the default; replace it; keep both).
3. **Undo Last Import** -- the most recent import taken back in one step,
   after warning about any imported entry edited by hand since.

Nothing is changed until Import is pressed on the preview; Cancel anywhere
leaves the library exactly as it was. Asking Word runs off the UI thread.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import wx

from quill.ui.dialog_contract import apply_modal_ids, show_message_box
from quill.ui.dpi import dip_size
from quill.ui.list_enter_hook import bind_enter_on_list

__all__ = [
    "ImportPreviewDialog",
    "ImportSourceDialog",
    "SourceRow",
    "run_import",
    "source_rows",
    "undo_last_import",
]

DETECT = "detect"
BACKUP = "backup"
WORD = "word_autocorrect"

#: The conflict choices, in the order the preview lists them.
POLICY_LABELS: tuple[tuple[str, str], ...] = (
    ("keep_existing", "Keep mine and skip the imported one"),
    ("replace", "Replace mine with the imported one"),
    ("keep_both", "Keep both"),
)


@dataclass(frozen=True, slots=True)
class SourceRow:
    key: str
    label: str
    about: str
    extensions: tuple[str, ...] = ()
    #: False for a program that needs a sample file: listed, explained, not chosen.
    available: bool = True


def source_rows() -> list[SourceRow]:
    """Every place an import can come from, in the order the window lists them."""
    from quill.core.expansion.importers import menu_entries

    rows = [
        SourceRow(
            DETECT,
            "Any supported file",
            "Choose a file from any program in this list; which program it came from "
            "is worked out from the file.",
        ),
        SourceRow(
            BACKUP,
            "A Quill Inkwell or QUILL backup (.json)",
            "A file made with Export in Manage Abbreviations, on this computer or another.",
            (".json",),
        ),
    ]
    for info in menu_entries():
        if info.status == "needs_sample":
            rows.append(SourceRow(info.key, info.menu_label(), info.sample_note, available=False))
        elif info.status == "adapter":
            rows.append(
                SourceRow(
                    info.key,
                    info.menu_label(),
                    "Asks Microsoft Word for its AutoCorrect list, so Word must be "
                    "installed. Formatted entries are left out and named.",
                )
            )
        else:
            rows.append(
                SourceRow(info.key, info.menu_label(), info.file_description, info.extensions)
            )
    return rows


def _wildcard(row: SourceRow) -> str:
    from quill.core.expansion.importers import menu_entries

    if row.extensions:
        patterns = ";".join(f"*{ext}" for ext in row.extensions)
        return f"{row.label} ({patterns})|{patterns}|All files (*.*)|*.*"
    every = sorted({ext for info in menu_entries() for ext in info.extensions})
    patterns = ";".join(f"*{ext}" for ext in every)
    return f"Supported files ({patterns})|{patterns}|All files (*.*)|*.*"


class ImportSourceDialog:
    """Where the import comes from."""

    def __init__(self, parent: object) -> None:
        self.rows = source_rows()
        self.dialog = wx.Dialog(parent, title="Import Abbreviations", style=wx.DEFAULT_DIALOG_STYLE)
        self.dialog.SetMinSize(dip_size(self.dialog, 460, 360))
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self.dialog, label="Import &from:"), 0, wx.ALL, 8)
        self.list = wx.ListBox(self.dialog, choices=[row.label for row in self.rows])
        self.list.SetName("Import from")
        self.list.SetHelpText(
            "Where the abbreviations come from. Arrow to a program and its description "
            "is below; Enter goes on to choose the file, or to ask Word. A program "
            "marked needs a sample file cannot be imported yet, and the description says why."
        )
        root.Add(self.list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        root.Add(wx.StaticText(self.dialog, label="&About this choice:"), 0, wx.ALL, 8)
        self.about = wx.TextCtrl(
            self.dialog, style=wx.TE_MULTILINE | wx.TE_READONLY, size=dip_size(self.dialog, -1, 60)
        )
        self.about.SetName("About this choice")
        self.about.SetHelpText("What the highlighted choice imports, or why it cannot yet.")
        root.Add(self.about, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        buttons = self.dialog.CreateButtonSizer(wx.OK | wx.CANCEL)
        if buttons is not None:
            ok = self.dialog.FindWindowById(wx.ID_OK)
            if ok is not None:
                ok.SetLabel("Next")
                ok.SetDefault()
            root.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        self.dialog.SetSizer(root)
        self.dialog.Layout()
        apply_modal_ids(
            self.dialog, affirmative_id=wx.ID_OK, affirmative_label="Next", cancel_id=wx.ID_CANCEL
        )
        self.list.Bind(wx.EVT_LISTBOX, lambda _e: self.sync())
        self.list.Bind(wx.EVT_LISTBOX_DCLICK, self._on_ok)
        self._enter_hook = bind_enter_on_list(self.dialog, self.list, lambda: self._on_ok(None))
        self.dialog.Bind(wx.EVT_BUTTON, self._on_ok, id=wx.ID_OK)
        self.list.SetSelection(0)
        self.sync()
        self.list.SetFocus()

    def show(self) -> int:
        return self.dialog.ShowModal()

    def close(self) -> None:
        self.dialog.Destroy()

    @property
    def chosen(self) -> SourceRow | None:
        index = self.list.GetSelection()
        return self.rows[index] if 0 <= index < len(self.rows) else None

    def sync(self) -> None:
        row = self.chosen
        self.about.SetValue(row.about if row is not None else "")

    def refusal(self) -> str:
        """Why Next cannot go on from the highlighted row, or ""."""
        row = self.chosen
        if row is None:
            return "Choose where to import from."
        if not row.available:
            return f"{row.label}: {row.about}"
        return ""

    def _on_ok(self, event: Any) -> None:
        problem = self.refusal()
        if problem:
            show_message_box(
                problem, "Import Abbreviations", wx.OK | wx.ICON_INFORMATION, self.dialog
            )
            self.list.SetFocus()
            return
        if isinstance(event, wx.CommandEvent) and event.GetId() == wx.ID_OK:
            event.Skip()
        else:
            self.dialog.EndModal(wx.ID_OK)


class ImportPreviewDialog:
    """What the import will do, before it does it."""

    def __init__(self, parent: object, plan: Any, groups: list[str] | None = None) -> None:
        self.plan = plan
        self.dialog = wx.Dialog(
            parent, title="Import Preview", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 520, 440))
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self.dialog, label="&Summary:"), 0, wx.ALL, 8)
        self.summary = wx.TextCtrl(
            self.dialog,
            value=f"{plan.summary()}, from {plan.report.source_name}.",
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_NO_VSCROLL,
        )
        self.summary.SetName("Summary")
        self.summary.SetHelpText(
            "How many entries will come in, how many triggers you already have, and how "
            "many were left out and why. Nothing has changed yet."
        )
        root.Add(self.summary, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        root.Add(wx.StaticText(self.dialog, label="&Details:"), 0, wx.ALL, 8)
        lines = plan.details() or ["Nothing was left out, and no trigger is one you already have."]
        self.details = wx.ListBox(self.dialog, choices=lines)
        self.details.SetName("Details")
        self.details.SetHelpText(
            "Every entry left out with its reason and where it is in the file, every "
            "trigger you already have, and anything that will behave a little differently, "
            "one per line."
        )
        root.Add(self.details, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        grid = wx.FlexGridSizer(cols=2, hgap=8, vgap=6)
        grid.AddGrowableCol(1)
        grid.Add(
            wx.StaticText(self.dialog, label="Put them in the &group:"), 0, wx.ALIGN_CENTER_VERTICAL
        )
        choices = sorted({*(groups or []), plan.suggested_group}, key=str.casefold)
        self.group = wx.ComboBox(self.dialog, value=plan.suggested_group, choices=choices)
        self.group.SetName("Put them in the group")
        self.group.SetHelpText(
            "The group the imported abbreviations go into, so they can be found, switched "
            "off together or given their programs together. Type a new name or pick one."
        )
        grid.Add(self.group, 1, wx.EXPAND)
        grid.Add(
            wx.StaticText(self.dialog, label="When I &already have a trigger:"),
            0,
            wx.ALIGN_CENTER_VERTICAL,
        )
        self.policy = wx.Choice(self.dialog, choices=[label for _key, label in POLICY_LABELS])
        self.policy.SetName("When I already have a trigger")
        self.policy.SetHelpText(
            "What to do when an imported trigger is one you already use. Keeping yours is "
            "the default, so an import never quietly changes something you wrote. "
            "Undo Last Import takes back a replacement too."
        )
        self.policy.SetSelection(0)
        self.policy.Enable(bool(plan.conflicts))
        grid.Add(self.policy, 1, wx.EXPAND)
        root.Add(grid, 0, wx.EXPAND | wx.ALL, 8)
        buttons = self.dialog.CreateButtonSizer(wx.OK | wx.CANCEL)
        if buttons is not None:
            ok = self.dialog.FindWindowById(wx.ID_OK)
            if ok is not None:
                ok.SetLabel("Import")
                ok.SetDefault()
                ok.Enable(plan.entry_count > 0)
            root.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        self.dialog.SetSizer(root)
        self.dialog.Layout()
        apply_modal_ids(
            self.dialog, affirmative_id=wx.ID_OK, affirmative_label="Import", cancel_id=wx.ID_CANCEL
        )
        self.summary.SetFocus()

    def show(self) -> int:
        return self.dialog.ShowModal()

    def close(self) -> None:
        self.dialog.Destroy()

    @property
    def group_name(self) -> str:
        return str(self.group.GetValue()).strip() or self.plan.suggested_group

    @property
    def policy_key(self) -> str:
        index = self.policy.GetSelection()
        return POLICY_LABELS[index][0] if 0 <= index < len(POLICY_LABELS) else POLICY_LABELS[0][0]


# -- the flow ------------------------------------------------------------------ #


def _say(host: Any, parent: Any, sentence: str, title: str, *, failed: bool = False) -> None:
    """Say and keep *sentence* through *host*; without one, show it in a box."""
    if host is not None and callable(getattr(host, "_announce", None)):
        from quill.ui.outcome_report import report_outcome

        report_outcome(host, title, sentence, failed=failed)
        return
    icon = wx.ICON_ERROR if failed else wx.ICON_INFORMATION
    show_message_box(sentence, title, wx.OK | icon, parent)


def _choose_file(parent: Any, row: SourceRow) -> Path | None:
    dlg = wx.FileDialog(
        parent,
        f"Import from {row.label}",
        wildcard=_wildcard(row),
        style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
    )
    try:
        return Path(dlg.GetPath()) if dlg.ShowModal() == wx.ID_OK else None
    finally:
        dlg.Destroy()


def _store(library: Any, save: Callable[[], bool] | None) -> bool:
    if save is not None:
        return bool(save())
    from quill.core.abbreviations_store import save_abbreviation_library_or_reload

    return save_abbreviation_library_or_reload(library)


def preview_and_apply(
    parent: Any,
    library: Any,
    report: Any,
    *,
    host: Any = None,
    save: Callable[[], bool] | None = None,
    on_changed: Callable[[], None] | None = None,
) -> bool:
    """Show the preview for *report*; on Import, apply it and keep it for undo."""
    from quill.core.expansion.importers import ConflictPolicy, apply_plan, plan_import
    from quill.core.expansion.importers.last_import import save_last_import

    plan = plan_import(report, library.abbreviations)
    groups = sorted({a.category for a in library.abbreviations if a.category})
    preview = ImportPreviewDialog(parent, plan, groups)
    try:
        if preview.show() != wx.ID_OK:
            return False
        group, policy = preview.group_name, ConflictPolicy(preview.policy_key)
    finally:
        preview.close()
    before = list(library.abbreviations)
    result = apply_plan(library.abbreviations, plan, group=group, policy=policy)
    library.abbreviations = result.entries
    if not _store(library, save):
        library.abbreviations = before
        _say(
            host,
            parent,
            "The import could not be saved, so nothing changed.",
            "Import Failed",
            failed=True,
        )
        return False
    try:
        save_last_import(result.record, plan)
    except OSError:
        pass  # the import stands; only its undo is lost
    if on_changed is not None:
        on_changed()
    added, replaced = len(result.record.added_ids), len(result.record.replaced)
    noun = "abbreviation" if added == 1 else "abbreviations"
    sentence = f"Imported {added} {noun} into {group}"
    sentence += f", and replaced {replaced} of yours." if replaced else "."
    if result.record.change_count:
        sentence += " Undo Last Import takes them back."
    _say(host, parent, sentence, "Import abbreviations")
    return True


def _ask_word(
    parent: Any,
    library: Any,
    *,
    host: Any,
    save: Callable[[], bool] | None,
    on_changed: Callable[[], None] | None,
) -> None:
    from quill.core.expansion.importers import import_autocorrect
    from quill.ui.off_thread import run_off_thread

    def work() -> Any:
        from quill.platform.windows.word_autocorrect import WordAutoCorrect

        return import_autocorrect(WordAutoCorrect())

    def failed(error: BaseException) -> None:
        _say(host, parent, str(getattr(error, "args", [error])[0]), "Import Failed", failed=True)

    announce = getattr(host, "_announce", None) if host is not None else None
    run_off_thread(
        work,
        lambda report: preview_and_apply(
            parent, library, report, host=host, save=save, on_changed=on_changed
        ),
        failed=failed,
        name="import-word-autocorrect",
        announce=announce if callable(announce) else None,
        busy="Asking Microsoft Word for its AutoCorrect list.",
    )


def run_import(
    parent: Any,
    library: Any,
    host: Any = None,
    *,
    save: Callable[[], bool] | None = None,
    on_changed: Callable[[], None] | None = None,
) -> None:
    """Import Abbreviations...: choose a source, preview, apply."""
    from quill.core.expansion.importers import ImportRefusedError, import_file

    chooser = ImportSourceDialog(parent)
    try:
        row = chooser.chosen if chooser.show() == wx.ID_OK else None
    finally:
        chooser.close()
    if row is None:
        return
    if row.key == BACKUP:
        from quill.ui.abbreviation_transfer import import_abbreviations

        if import_abbreviations(parent, library, host) and on_changed is not None:
            on_changed()
        return
    if row.key == WORD:
        _ask_word(parent, library, host=host, save=save, on_changed=on_changed)
        return
    path = _choose_file(parent, row)
    if path is None:
        return
    try:
        report = import_file(path, key=None if row.key == DETECT else row.key)
    except ImportRefusedError as error:
        _say(
            host,
            parent,
            str(error.args[0]) if error.args else str(error),
            "Import Failed",
            failed=True,
        )
        return
    preview_and_apply(parent, library, report, host=host, save=save, on_changed=on_changed)


def undo_last_import(
    parent: Any,
    library: Any,
    host: Any = None,
    *,
    save: Callable[[], bool] | None = None,
    on_changed: Callable[[], None] | None = None,
) -> bool:
    """Undo Last Import: take the most recent import back, after any warning."""
    from quill.core.expansion.importers.last_import import (
        edited_since,
        forget_last_import,
        load_last_import,
        undo_kept,
    )

    kept = load_last_import()
    if kept is None:
        _say(host, parent, "There is no import to undo.", "Undo Last Import")
        return False
    edited = edited_since(library.abbreviations, kept)
    question = f"Take back the last import: {kept.summary()}?"
    if edited:
        names = ", ".join(edited[:5]) + (" and more" if len(edited) > 5 else "")
        question += (
            f" You have changed {len(edited)} of them since ({names}); those changes go too."
        )
    box = wx.MessageDialog(
        parent, question, "Undo Last Import", wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION
    )
    try:
        if box.ShowModal() != wx.ID_YES:
            return False
    finally:
        box.Destroy()
    before = list(library.abbreviations)
    library.abbreviations, count = undo_kept(library.abbreviations, kept)
    if not _store(library, save):
        library.abbreviations = before
        _say(
            host,
            parent,
            "The undo could not be saved, so nothing changed.",
            "Undo Last Import",
            failed=True,
        )
        return False
    forget_last_import()
    if on_changed is not None:
        on_changed()
    noun = "abbreviation" if count == 1 else "abbreviations"
    _say(host, parent, f"Took back the last import: {count} {noun}.", "Undo Last Import")
    return True
