"""Native preference editor; Save stores a preference, never runs a command."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any, Literal

import wx

from quill.core.ai.project_run_choices import ProjectRunChoice
from quill.core.ai.project_run_settings import ProjectRunSettings, ProjectRunSettingsStore
from quill.core.error_codes import CodedError
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, show_modal_dialog
from quill.ui.dpi import dip_size
from quill.ui.searchable_picker import choose_searchable_option


def pick_detected_command(
    parent: wx.Window, choices: Sequence[ProjectRunChoice], kind: Literal["test", "build"]
) -> str | None:
    rows = {
        f"{item.command} ({item.source})": item.command for item in choices if item.kind == kind
    }
    if not rows:
        return None
    chosen = choose_searchable_option(
        wx,
        parent,
        show_modal_dialog,
        {},
        title=f"Detected {kind} commands",
        prompt="Filter detected commands",
        dialog_label="Suggested commands",
        initial_choices=list(rows),
        search_callback=lambda query: [row for row in rows if query.casefold() in row.casefold()],
        search_help="Type literal text, Down Arrow to results, Enter selects. Nothing runs.",
    )
    return rows.get(chosen) if chosen is not None else None


class ProjectRunSettingsDialog(wx.Dialog):
    def __init__(
        self,
        parent: wx.Window,
        store: ProjectRunSettingsStore,
        choices: Sequence[ProjectRunChoice],
        *,
        announce: Callable[[str], None],
    ) -> None:
        super().__init__(parent, title="Project test and build commands")
        self._store = store
        self._original = store.load()
        self._choices = choices
        self._announce = announce
        sizer = wx.BoxSizer(wx.VERTICAL)
        self.fields: dict[str, wx.TextCtrl] = {}
        for kind, label, initial in (
            ("test", "&Test command", self._original.test),
            ("build", "&Build command", self._original.build),
        ):
            sizer.Add(wx.StaticText(self, label=label), 0, wx.LEFT | wx.TOP, 8)
            control = wx.TextCtrl(self, value=initial)
            set_accessible_name(control, label.replace("&", ""))
            control.SetHelpText(
                "One command line. Saves a preference only; later Run needs approval."
            )
            sizer.Add(control, 0, wx.EXPAND | wx.ALL, 8)
            self.fields[kind] = control
            suggest = wx.Button(self, label=f"Choose detected {kind} command")
            suggest.SetHelpText(
                "Choose a manifest suggestion to review in the field. Nothing runs."
            )
            suggest.Enable(any(row.kind == kind for row in choices))
            suggest.Bind(wx.EVT_BUTTON, lambda _event, k=kind: self._choose(k))
            sizer.Add(suggest, 0, wx.ALL, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        save = wx.Button(self, wx.ID_OK, "Save")
        save.SetHelpText("Save these preferences in QUILL app data, without running commands.")
        save.Bind(wx.EVT_BUTTON, self._save)
        cancel = wx.Button(self, wx.ID_CANCEL, "Cancel")
        cancel.SetHelpText("Close without saving changes.")
        bind_close_button(self, cancel, modeless=False)
        row.Add(save, 0, wx.ALL, 8)
        row.Add(cancel, 0, wx.ALL, 8)
        sizer.Add(row)
        self.SetSizer(sizer)
        self.SetInitialSize(dip_size(self, 580, 330))
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="Save",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Cancel",
        )
        self.fields["test"].SetFocus()

    def _choose(self, kind: Literal["test", "build"]) -> None:
        command = pick_detected_command(self, self._choices, kind)
        if command is not None:
            self.fields[kind].ChangeValue(command)
            self.fields[kind].SetFocus()

    def _save(self, event: Any) -> None:
        try:
            self._store.save(
                ProjectRunSettings(self.fields["test"].GetValue(), self.fields["build"].GetValue()),
                expected=self._original,
            )
        except (CodedError, ValueError, OSError, RuntimeError) as exc:
            self._announce(str(exc))
            return
        self.EndModal(wx.ID_OK)


def edit_project_run_settings(
    parent: wx.Window,
    store: ProjectRunSettingsStore,
    choices: Sequence[ProjectRunChoice],
    *,
    announce: Callable[[str], None],
) -> bool:
    try:
        dialog = ProjectRunSettingsDialog(parent, store, choices, announce=announce)
    except (CodedError, ValueError, OSError) as exc:
        announce(str(exc))
        return False
    try:
        return show_modal_dialog(dialog, "Project test and build commands") == wx.ID_OK
    finally:
        dialog.Destroy()
