"""Help > External Tools and Format Support, with its probe off the UI thread.

The window used to call ``get_external_tool_statuses()`` before it was built,
on the UI thread: four ``<tool> --version`` probes, each allowed five seconds,
so a slow antivirus scan of Pandoc or LibreOffice froze the keyboard before the
window appeared (#3044). The probe itself has since been made safe, cached and
parallel in :mod:`quill.core.external_tools`; this is the other half. The window
opens at once from the static tool definitions -- names, descriptions, install
commands and websites need no probe -- and each tool's installed state, path
and version fill in when the background probe returns. A probe that finishes
after the window has closed is dropped.

Moved out of ``main_frame.py`` with the fix (GATE-11).
"""

from __future__ import annotations

import webbrowser
from typing import Any

from quill.core.external_tools import (
    TOOL_DEFINITIONS,
    ExternalToolDefinition,
    ExternalToolStatus,
    get_external_tool_statuses,
)
from quill.ui.dialog_contract import apply_modal_ids, set_accessible_name
from quill.ui.dpi import dip_size
from quill.ui.spoken_name import set_spoken_name

__all__ = ["ExternalToolsDialogMixin", "tool_details_text"]

TITLE = "External Tools and Format Support"

#: Where each tool first shows up in QUILL, for the details text.
_TOUCH_POINTS: dict[str, tuple[str, ...]] = {
    "pandoc": (
        "Pandoc Conversion Wizard",
        "Document conversion into Markdown, HTML, or plain text tabs",
    ),
    "libreoffice": (
        "Future office conversion fallback",
        "Difficult legacy office imports and format repair",
    ),
    "tidy_html5": (
        "Future HTML validation",
        "Check HTML exports and authoring output before handoff",
    ),
    "pymarkdownlnt": (
        "Future Markdown validation",
        "Lint Markdown structure and style without Node.js or Java",
    ),
}


def tool_details_text(
    definition: ExternalToolDefinition,
    status: ExternalToolStatus | None,
    *,
    failed: bool = False,
) -> str:
    """The details pane for one tool; *status* is ``None`` while it is probed."""
    lines = [definition.description, "", f"Category: {definition.category}"]
    if status is None:
        lines.append(
            "Status: could not be checked"
            if failed
            else f"Status: checking whether {definition.name} is installed..."
        )
    elif status.installed:
        lines.append(f"Status: installed via {status.source}")
        if status.path:
            lines.append(f"Path: {status.path}")
        if status.version:
            lines.append(f"Version: {status.version}")
    if status is None or not status.installed:
        if status is not None:
            lines.append("Status: not installed yet")
        lines.append("Install command:")
        lines.append(definition.install_command)
    lines.extend(["", "What this unlocks in Quill:"])
    lines.extend(f"- {item}" for item in definition.capabilities)
    touch_lines = _TOUCH_POINTS.get(definition.tool_id, ())
    if touch_lines:
        lines.extend(["", "Suggested first touch points:"])
        lines.extend(f"- {item}" for item in touch_lines)
    if definition.category == "validation":
        lines.extend([
            "",
            "Why Quill recommends this:",
            "- It adds validation value without pulling in Node.js or Java.",
        ])
    lines.extend(["", f"Learn more: {definition.website_url}"])
    return "\n".join(lines)


class ExternalToolsDialogMixin:
    """The window; MainFrame supplies the frame, the task manager and status."""

    _wx: Any
    frame: Any
    _task_manager: Any

    def show_external_tools_dialog(self) -> None:
        wx = self._wx
        definitions = list(TOOL_DEFINITIONS)
        statuses: dict[str, ExternalToolStatus] = {}
        probe = {"open": True, "failed": False, "wizard": False}
        dialog = wx.Dialog(self.frame, title=TITLE, size=dip_size(self.frame, 860, 620))
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(
            wx.StaticText(
                dialog,
                label=(
                    "Quill can grow with optional external tools. Each tool below explains what "
                    "it unlocks, how Quill uses it, and how to install it safely if you want it."
                ),
            ),
            0,
            wx.ALL | wx.EXPAND,
            8,
        )
        chooser = wx.ListBox(dialog, choices=[definition.name for definition in definitions])
        set_accessible_name(chooser, "External tools")
        chooser.SetSelection(0 if definitions else wx.NOT_FOUND)
        details = wx.TextCtrl(dialog, style=wx.TE_MULTILINE | wx.TE_READONLY)
        set_accessible_name(details, "Tool details")
        set_spoken_name(details, "Tool details")
        copy_button = wx.Button(dialog, label="Copy Install Command")
        website_button = wx.Button(dialog, label="Open Website")
        wizard_button = wx.Button(dialog, label="Open Wizard")
        close_button = wx.Button(dialog, id=wx.ID_OK, label="Close")

        def selected() -> ExternalToolDefinition | None:
            selection = chooser.GetSelection()
            if selection == wx.NOT_FOUND or selection >= len(definitions):
                return None
            return definitions[selection]

        def refresh_details() -> None:
            definition = selected()
            if definition is None:
                details.ChangeValue("No external tools are registered.")
                copy_button.Enable(False)
                website_button.Enable(False)
                wizard_button.Enable(False)
                return
            details.ChangeValue(
                tool_details_text(
                    definition, statuses.get(definition.tool_id), failed=probe["failed"]
                )
            )
            copy_button.Enable(True)
            website_button.Enable(True)
            wizard_button.Enable(definition.tool_id == "pandoc")

        def copy_install_command() -> None:
            definition = selected()
            if definition is None:
                return
            # The definition carries the command: no second probe of the tool.
            if not self._copy_to_clipboard(definition.install_command):  # type: ignore[attr-defined]
                self._set_status("Clipboard is unavailable")  # type: ignore[attr-defined]
                return
            self._set_status(f"Copied install command for {definition.name}")  # type: ignore[attr-defined]

        def open_website() -> None:
            definition = selected()
            if definition is None:
                return
            webbrowser.open(definition.website_url)
            self._set_status(f"Opened website for {definition.name}")  # type: ignore[attr-defined]

        def open_wizard() -> None:
            definition = selected()
            if definition is None or definition.tool_id != "pandoc":
                return
            # Close this window first and open the wizard once it is gone: a
            # modal started from inside this button handler would nest inside
            # a dialog that is already closing.
            probe["wizard"] = True
            dialog.EndModal(wx.ID_OK)

        def probed(_operation_id: str, result: list[ExternalToolStatus]) -> None:
            if not probe["open"]:
                return  # the window closed first: nothing to update
            statuses.update({status.tool_id: status for status in result})
            refresh_details()

        def probe_failed(_operation_id: str, _error: BaseException) -> None:
            if not probe["open"]:
                return
            probe["failed"] = True
            refresh_details()

        chooser.Bind(wx.EVT_LISTBOX, lambda _e: refresh_details())
        copy_button.Bind(wx.EVT_BUTTON, lambda _e: copy_install_command())
        website_button.Bind(wx.EVT_BUTTON, lambda _e: open_website())
        wizard_button.Bind(wx.EVT_BUTTON, lambda _e: open_wizard())
        close_button.Bind(wx.EVT_BUTTON, lambda _e: dialog.EndModal(wx.ID_OK))

        root.Add(chooser, 0, wx.ALL | wx.EXPAND, 8)
        root.Add(details, 1, wx.ALL | wx.EXPAND, 8)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        buttons.Add(copy_button, 0, wx.RIGHT, 6)
        buttons.Add(website_button, 0, wx.RIGHT, 6)
        buttons.Add(wizard_button, 0, wx.RIGHT, 6)
        buttons.AddStretchSpacer(1)
        buttons.Add(close_button, 0)
        root.Add(buttons, 0, wx.ALL | wx.EXPAND, 8)
        dialog.SetSizer(root)
        refresh_details()
        apply_modal_ids(dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_OK)
        self._task_manager.submit(
            "external-tools-probe",
            lambda **_kw: get_external_tool_statuses(),
            on_success=probed,
            on_failure=probe_failed,
        )
        try:
            self._show_modal_dialog(dialog, TITLE)  # type: ignore[attr-defined]
        finally:
            probe["open"] = False
            dialog.Destroy()
        if probe.get("wizard"):
            try:
                self.open_pandoc_wizard()  # type: ignore[attr-defined]
            finally:
                # Whether the wizard finished or was cancelled, put the cursor
                # back in the document rather than leaving focus unplaced.
                editor = getattr(self, "editor", None)
                if editor is not None:
                    editor.SetFocus()
