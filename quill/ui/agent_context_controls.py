"""Reusable native explicit-context picker and controls; no send route."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from typing import Any

import wx

from quill.core.ai.context_builder import ContextPreview
from quill.core.ai.project import Project, scrub
from quill.core.ai.project_context import ProjectFileIndex
from quill.core.ai.project_context_draft import PreparedProjectContext, ProjectContextDraft
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import show_modal_dialog
from quill.ui.dpi import dip
from quill.ui.searchable_picker import choose_searchable_option

_LITERAL_HELP = (
    "Type literal text from the file path to filter; Down Arrow reaches matches, "
    "Enter selects a file, Escape cancels. No contents are sent here."
)


def pick_project_file(parent: wx.Window, index: ProjectFileIndex) -> str | None:
    """Pick only an explicitly selected metadata row, without a disk read."""
    candidates = [
        (f"{scrub(row.path)} ({row.size} bytes)", row.path)
        for row in index.rows
        if not any(ord(ch) < 32 or ord(ch) == 127 for ch in row.path)
    ]
    counts = Counter(label for label, _path in candidates)
    labels = {label: path for label, path in candidates if counts[label] == 1}

    def search(query: str) -> list[str]:
        needle = query.replace("\\", "/").casefold()
        return [label for label, path in labels.items() if needle in path.casefold()][:200]

    choice = choose_searchable_option(
        wx,
        parent,
        show_modal_dialog,
        {},
        title="Attach project file",
        prompt="Filter project files (index limited)"
        if index.truncated
        else "Filter project files",
        dialog_label="Project files",
        initial_choices=search(""),
        search_callback=search,
        search_help=_LITERAL_HELP,
    )
    return labels.get(choice) if choice is not None else None


def review_prepared_context(
    draft: ProjectContextDraft,
    project: Project,
    prepared: PreparedProjectContext,
    confirm: Callable[[ContextPreview], bool],
) -> PreparedProjectContext | None:
    """Use existing context-share confirmation on exactly the prepared payload."""
    if not prepared.preview.text.strip() or not draft.is_current(project, prepared):
        return None
    if not confirm(prepared.preview) or not draft.is_current(project, prepared):
        return None
    return prepared


class AgentContextControls(wx.Panel):
    """Native explicit attachment list, with host-owned selection callbacks."""

    def __init__(
        self,
        parent: wx.Window,
        draft: ProjectContextDraft,
        *,
        request_file: Callable[[], None],
        request_recent: Callable[[], None] | None = None,
        request_selection: Callable[[], None] | None = None,
        request_heading: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent, style=wx.TAB_TRAVERSAL)
        self._draft = draft
        self._ids: list[str] = []
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(wx.StaticText(self, label="Attached context"), 0, wx.LEFT | wx.TOP, dip(self, 4))
        self.items = wx.ListBox(self)
        set_accessible_name(self.items, "Attached context")
        self.items.SetHelpText(
            "Explicitly chosen attachments. Pinned items remain for later turns, but "
            "every send still requires context review. Arrow to a row then Pin or Remove."
        )
        # Attachment lists are usually short. Give them two readable rows and
        # their native scrolling rather than taking the conversation's height.
        self.items.SetMinSize(wx.Size(-1, 2 * self.items.GetCharHeight() + dip(self, 8)))
        sizer.Add(self.items, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, dip(self, 4))
        buttons = wx.WrapSizer(wx.HORIZONTAL)
        self.actions = buttons
        for name, help_text, action in (
            ("Add file", "Choose one project file. Nothing is sent.", request_file),
            ("Add recent document", "Choose a verified recent project document.", request_recent),
            ("Add selection", "Attach an explicitly selected passage snapshot.", request_selection),
            ("Add heading", "Attach an explicitly selected heading snapshot.", request_heading),
        ):
            if action is not None:
                button = wx.Button(self, label=name)
                button.SetHelpText(help_text)
                button.Bind(wx.EVT_BUTTON, lambda _event, run=action: run())
                buttons.Add(button, 0, wx.RIGHT, dip(self, 4))
        self.pin_button = wx.Button(self, label="Pin or unpin selected")
        self.pin_button.SetHelpText("Keep or unpin this item; this is never permission to send.")
        self.pin_button.Bind(wx.EVT_BUTTON, self._pin)
        buttons.Add(self.pin_button, 0, wx.RIGHT, dip(self, 4))
        self.remove_button = wx.Button(self, label="Remove selected")
        self.remove_button.SetHelpText(
            "Remove the attachment from this draft, not the original file."
        )
        self.remove_button.Bind(wx.EVT_BUTTON, self._remove)
        buttons.Add(self.remove_button, 0)
        sizer.Add(buttons, 0, wx.EXPAND | wx.ALL, dip(self, 4))
        self.SetSizer(sizer)
        self.items.Bind(wx.EVT_LISTBOX, lambda _event: self._enable())
        self.refresh()

    def _selected(self) -> str:
        index = self.items.GetSelection()
        return self._ids[index] if 0 <= index < len(self._ids) else ""

    def _enable(self) -> None:
        selected = bool(self._selected())
        self.pin_button.Enable(selected)
        self.remove_button.Enable(selected)

    def refresh(self) -> None:
        selected = self._selected()
        rows = self._draft.items
        self._ids = [row.id for row in rows]
        self.items.Set([row.label for row in rows])
        if selected in self._ids:
            self.items.SetSelection(self._ids.index(selected))
        self._enable()

    def _pin(self, event: Any) -> None:
        selected = self._selected()
        row = next((row for row in self._draft.items if row.id == selected), None)
        if row is not None:
            self._draft.pin(row.id, not row.pinned)
            self.refresh()

    def _remove(self, event: Any) -> None:
        selected = self._selected()
        if selected:
            self._draft.remove(selected)
            self.refresh()
