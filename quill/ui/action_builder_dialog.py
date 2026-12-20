"""Guided Action Builder — users define their own AI Action in plain language.

The friendly, no-syntax front door to QUILL's Skill/Agent continuum (the descendant
of QUILL Whisperer's Agent Builder). A user gives their action a name, optionally
starts from a Transcript Action preset, writes what they want in plain language, and
saves — and it becomes a real, runnable, Promotable Skill in the AI Library, with no
``.sqp`` syntax in sight.

Saving goes through :func:`quill.core.ai.transcript_actions.action_to_skill_source`
and :class:`~quill.core.skill_store.SkillStore`, so the new action immediately gains
Run / Edit / Enable / Export / Promote for free. ``Preview`` is delegated to an
optional host callback so the dialog stays wx-light and testable.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.core.ai.transcript_actions import BUILTIN_TRANSCRIPT_ACTIONS, action_to_skill_source
from quill.core.skill_store import SkillConflictError
from quill.ui.dialog_contract import apply_modal_ids, dialog_alive, show_message_box
from quill.ui.dpi import dip_size
from quill.ui.off_thread import LatestOnly, run_off_thread

_BLANK = "Blank (write my own)"

#: Cap a reference document so a huge file never bloats the prompt; a template or
#: example only needs to fit in a screenful or two of context.
_REFERENCE_CHAR_CAP = 8000


def read_reference_text(path: Any) -> str:
    """Best-effort plain text from a reference file, capped at a sensible size.

    Reads ``.txt``/``.md`` directly; for richer documents (``.docx`` and friends) it
    uses the optional ``markitdown`` converter when available. Returns '' when nothing
    readable comes out, so the caller can warn cleanly instead of saving binary noise.
    """
    from pathlib import Path

    p = Path(path)
    suffix = p.suffix.lower()
    if suffix in (".txt", ".md", ".markdown", "", ".text"):
        try:
            # Read about what is kept, not the whole file (#3507): the slack
            # covers leading blank space the strip below removes.
            with p.open(encoding="utf-8", errors="replace") as handle:
                text = handle.read(_REFERENCE_CHAR_CAP * 2)
        except OSError:
            text = ""
    else:
        text = _read_rich_reference(p)
    return text.strip()[:_REFERENCE_CHAR_CAP]


def _read_rich_reference(path: Any) -> str:
    """A rich document (docx, etc.) as text, or '' when nothing can read it.

    Office, HTML, EPUB and CSV go through ``read_office_text_preferring_own``:
    QUILL's own reader first for Word, Excel, PowerPoint and OpenDocument, and
    MarkItDown only when that fails (2026-10-16), so a .docx reference never
    pays MarkItDown's long import. Anything else still tries MarkItDown.
    """
    from quill.io.office_text import (
        MARKUP_SUFFIXES,
        OFFICE_SUFFIXES,
        read_office_text_preferring_own,
    )

    try:
        if path.suffix.lower() in OFFICE_SUFFIXES | MARKUP_SUFFIXES:
            return read_office_text_preferring_own(path).text
        from markitdown import MarkItDown

        result = MarkItDown().convert(str(path))
        return str(getattr(result, "text_content", "") or "")
    except Exception:  # noqa: BLE001 - no reader could read it; the caller warns
        return ""


class ActionBuilderDialog:
    """Build an AI Action: name + plain-language instructions -> a saved Skill."""

    def __init__(
        self,
        parent: object,
        skill_store: Any,
        *,
        announce_cb: Callable[[str], None] | None = None,
        on_preview: Callable[[str, str], None] | None = None,
    ) -> None:
        self._skills = skill_store
        self._announce = announce_cb or (lambda _m: None)
        self._on_preview = on_preview
        self._saved: Any | None = None
        self._reference_text = ""
        #: The file being read off the UI thread, or "" (#3507). A newer
        #: attach supersedes an older read; closing the dialog drops it.
        self._reference_pending = ""
        self._reference_reads = LatestOnly()

        self.dialog = wx.Dialog(
            parent,
            title="Build an AI Action",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.dialog.SetMinSize(dip_size(self.dialog, 560, 480))
        root = wx.BoxSizer(wx.VERTICAL)

        intro = wx.StaticText(
            self.dialog,
            label=(
                "Describe what you want QUILL to do, in your own words. Start from an "
                "example or a blank page. Your action is saved as a Skill you can run, "
                "adjust, and share."
            ),
        )
        intro.Wrap(520)
        root.Add(intro, 0, wx.ALL, 8)

        # Name
        name_row = wx.BoxSizer(wx.HORIZONTAL)
        name_row.Add(
            wx.StaticText(self.dialog, label="&Name:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4
        )
        self._name = wx.TextCtrl(self.dialog)
        self._name.SetName("Action name")
        name_row.Add(self._name, 1)
        root.Add(name_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        # Start from
        start_row = wx.BoxSizer(wx.HORIZONTAL)
        start_row.Add(
            wx.StaticText(self.dialog, label="S&tart from:"),
            0,
            wx.ALIGN_CENTER_VERTICAL | wx.RIGHT,
            4,
        )
        self._preset = wx.Choice(
            self.dialog, choices=[_BLANK, *[a.name for a in BUILTIN_TRANSCRIPT_ACTIONS]]
        )
        self._preset.SetName("Start from a template")
        self._preset.SetSelection(0)
        start_row.Add(self._preset, 1)
        root.Add(start_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        # Instructions
        root.Add(
            wx.StaticText(self.dialog, label="&Instructions (plain language):"),
            0,
            wx.LEFT | wx.RIGHT,
            8,
        )
        self._instructions = wx.TextCtrl(self.dialog, style=wx.TE_MULTILINE)
        self._instructions.SetName("Action instructions")
        root.Add(self._instructions, 1, wx.EXPAND | wx.ALL, 8)

        # Optional reference (an agenda, a house style, a prior good example) baked
        # into the action so its output matches your template.
        ref_row = wx.BoxSizer(wx.HORIZONTAL)
        self._ref_btn = wx.Button(self.dialog, label="Attach Re&ference...")
        self._ref_label = wx.StaticText(self.dialog, label="No reference attached.")
        self._ref_label.SetName("Attached reference")
        ref_row.Add(self._ref_btn, 0, wx.RIGHT, 8)
        ref_row.Add(self._ref_label, 1, wx.ALIGN_CENTER_VERTICAL)
        root.Add(ref_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        self._status = wx.StaticText(self.dialog, label="")
        self._status.SetName("Action builder status")
        root.Add(self._status, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        # Buttons
        btns = wx.BoxSizer(wx.HORIZONTAL)
        self._preview_btn = wx.Button(self.dialog, label="&Preview")
        save_btn = wx.Button(self.dialog, wx.ID_OK, label="&Save Action")
        cancel_btn = wx.Button(self.dialog, wx.ID_CANCEL, label="Cancel")
        if self._on_preview is not None:
            btns.Add(self._preview_btn, 0, wx.RIGHT, 6)
        else:
            self._preview_btn.Hide()
        btns.AddStretchSpacer()
        btns.Add(save_btn, 0, wx.RIGHT, 6)
        btns.Add(cancel_btn, 0)
        root.Add(btns, 0, wx.EXPAND | wx.ALL, 8)

        self.dialog.SetSizer(root)
        self.dialog.Layout()
        apply_modal_ids(self.dialog, affirmative_id=wx.ID_OK, affirmative_label="Save Action")

        self._preset.Bind(wx.EVT_CHOICE, self._on_preset)
        self._preview_btn.Bind(wx.EVT_BUTTON, self._on_preview_clicked)
        self._ref_btn.Bind(wx.EVT_BUTTON, self._on_attach_reference)
        save_btn.Bind(wx.EVT_BUTTON, self._on_save)
        self._name.SetFocus()

    # -- lifecycle ------------------------------------------------------------

    def show(self) -> int:
        return self.dialog.ShowModal()

    def close(self) -> None:
        self.dialog.Destroy()

    def get_saved(self) -> Any | None:
        """The installed skill created on Save, or None if cancelled."""
        return self._saved

    # -- behavior -------------------------------------------------------------

    def _set_status(self, message: str) -> None:
        self._status.SetLabel(message)
        if message:
            self._announce(message)

    def _on_preset(self, _event: object) -> None:
        idx = self._preset.GetSelection()
        if idx <= 0:
            self._applied_preset = 0
            return
        action = BUILTIN_TRANSCRIPT_ACTIONS[idx - 1]
        current = self._instructions.GetValue().strip()
        known = {a.instruction.strip() for a in BUILTIN_TRANSCRIPT_ACTIONS}
        # Only overwrite what is empty or still an untouched template; arrowing
        # through the Choice must never eat what the person typed (#3506).
        if current and current not in known:
            answer = show_message_box(
                "Replace the instructions you wrote with the "
                f"{action.name} template? This cannot be undone.",
                "Replace instructions",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                self.dialog,
                announce=self._announce,
            )
            if answer != wx.YES:
                self._preset.SetSelection(getattr(self, "_applied_preset", 0))
                self._announce("Instructions kept.")
                return
        self._applied_preset = idx
        self._instructions.SetValue(action.instruction)
        self._announce(f"Instructions replaced with the {action.name} template")
        if not self._name.GetValue().strip():
            self._name.SetValue(f"My {action.name}")

    def _values(self) -> tuple[str, str]:
        return self._name.GetValue().strip(), self._instructions.GetValue().strip()

    def _on_preview_clicked(self, _event: object) -> None:
        if self._on_preview is None:
            return
        name, instruction = self._values()
        if not instruction:
            self._set_status("Write some instructions to preview.")
            return
        self._on_preview(name or "Preview", instruction)

    def _on_attach_reference(self, _event: object) -> None:
        from pathlib import Path

        with wx.FileDialog(
            self.dialog,
            "Attach a reference document",
            wildcard="Text and documents (*.txt;*.md;*.docx)|*.txt;*.md;*.docx|All files (*.*)|*.*",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as fdlg:
            if fdlg.ShowModal() != wx.ID_OK:
                return
            path = Path(fdlg.GetPath())
        self.attach_reference(path)

    def attach_reference(self, path: Any) -> None:
        """Read *path* off the UI thread and attach it when it arrives (#3507).

        Reading a large Word file used to freeze the dialog. Only the newest
        attach applies, and only while the dialog is open; the file is read on
        this computer and nothing is sent anywhere.
        """
        self._reference_pending = path.name
        self._set_status(f"Reading {path.name}...")
        run_off_thread(
            lambda: read_reference_text(path),
            lambda text: self._reference_read(path, text),
            failed=lambda error: self._reference_failed(path, error),
            name="action-builder-reference",
            alive=lambda: dialog_alive(self.dialog),
            current=self._reference_reads.issue(),
        )

    def _reference_read(self, path: Any, text: str) -> None:
        if not dialog_alive(self.dialog):
            return
        self._reference_pending = ""
        if not text.strip():
            self._reference_failed(path, None)
            return
        self._reference_text = text
        self._ref_label.SetLabel(f"Reference attached: {path.name}")
        self._set_status(f"Reference attached: {path.name}")

    def _reference_failed(self, path: Any, error: BaseException | None) -> None:
        if not dialog_alive(self.dialog):
            return
        self._reference_pending = ""
        said = f"Could not read any text from {path.name}."
        if error is not None:
            said = f"Could not read {path.name}: {error}"
        if self._reference_text:
            said += " The earlier reference is still attached."
        self._set_status(said)

    def _on_save(self, _event: object) -> None:
        if self._reference_pending:
            # Saving now would quietly leave out the file just chosen.
            self._set_status(f"Still reading {self._reference_pending}. Save once it is attached.")
            return
        name, instruction = self._values()
        if not name or not instruction:
            self._set_status("Give your action a name and some instructions first.")
            return
        try:
            source = action_to_skill_source(name, instruction, reference_text=self._reference_text)
            self._saved = self._skills.add_source(source)
        except SkillConflictError as conflict:
            # Never replace another action silently (#4699 D108): ask for a new name.
            show_message_box(
                f"An action named '{conflict.existing.name}' already exists. "
                "Give this one a different name.",
                "Build an AI Action",
                wx.OK | wx.ICON_WARNING,
                self.dialog,
                announce=self._announce,
            )
            return
        except Exception as exc:  # noqa: BLE001
            show_message_box(
                f"Could not save the action: {exc}",
                "Build an AI Action",
                wx.OK | wx.ICON_ERROR,
                self.dialog,
                announce=self._announce,
            )
            return
        self._announce(f"Saved action: {name}")
        if self.dialog.IsModal():
            self.dialog.EndModal(wx.ID_OK)
