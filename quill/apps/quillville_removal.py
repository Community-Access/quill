"""Tools > Emergency Removal: what the tool does, then Run the Tool, Read the Guide or Close.

The QUILL Emergency Removal Tool removes every QUILL product, QuillVille
included, when the normal Uninstall does not work or leaves things behind
(``docs/emergency-removal.md``). The window explains it first, in a read-only
box to read with the arrow keys (a plain EDIT filled after it is made, as
:class:`~quill.apps.quillville_tools.TextReportDialog` is, so braille shows
it), then offers three buttons:

* **Run the Tool** checks the signed copy QuillVille ships
  (:mod:`quill.core.quillville.removal_tool`), refuses one that is not the
  family's with one sentence, starts it in a PowerShell window of its own and
  closes QuillVille -- the tool may remove QuillVille itself, and the text
  says so before the button is pressed;
* **Read the Guide** opens the tool's guide on the family's site and leaves
  the window open;
* **Close** changes nothing. It carries no access key (GATE-14).
"""

from __future__ import annotations

import logging
from typing import Any

import wx

from quill.ui.dialog_contract import apply_modal_ids, bind_close_button
from quill.ui.dpi import dip, dip_size

__all__ = ["EMERGENCY_REMOVAL_TEXT", "EmergencyRemovalDialog", "QuillVilleRemovalMixin"]

logger = logging.getLogger(__name__)

_TITLE = "Emergency Removal"

#: What the tool does and when to use it, in the words of its guide.
EMERGENCY_REMOVAL_TEXT = (
    "The QUILL Emergency Removal Tool finds every QUILL product on this computer and "
    "removes the ones you choose. It finds current and old versions, installed or "
    "portable, and what an uninstall left behind.\n\n"
    "Use it when the normal route does not work: when an app you removed still starts "
    'with Windows and says "The QuillVille Runtime is missing", when its files or '
    "shortcuts are still there after Uninstall, when Notepad opens QUILL or QUILL Lite "
    "instead of Notepad, or when you want every QUILL product gone at once before you "
    "reinstall from scratch. If an app uninstalls normally from QuillVille or from "
    "Windows Settings, you do not need it.\n\n"
    "It asks one question at a time, in a PowerShell window of its own: which products "
    "to remove, and whether to keep, back up or remove your settings. It changes "
    "nothing until you have heard a full summary and answered yes. It never touches "
    "your own documents.\n\n"
    "Run the Tool starts the tool and then closes QuillVille, because the tool can "
    "remove QuillVille too. "
    "If PowerShell asks whether to run software from Jeffrey Bishop, who signs every "
    "QUILL app, type R and press Enter. Read the Guide opens the tool's full guide in your browser."
)


class EmergencyRemovalDialog(wx.Dialog):
    """The explanation, then Run the Tool, Read the Guide and Close."""

    def __init__(self, parent: Any, *, open_guide: Any) -> None:
        super().__init__(
            parent,
            title=_TITLE,
            size=dip_size(parent, 640, 480),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self._open_guide = open_guide
        gap = dip(self, 10)
        root = wx.BoxSizer(wx.VERTICAL)
        # The box's spoken name is the text built just before it (GATE-CTLLABEL).
        root.Add(
            wx.StaticText(self, label="What the Emergency Removal Tool does:"),
            0,
            wx.LEFT | wx.RIGHT | wx.TOP,
            gap,
        )
        self.box = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP)
        self.box.SetName("What the Emergency Removal Tool does")
        self.box.SetHelpText(
            "What the Emergency Removal Tool does and when to use it, to read with the "
            "arrow keys. Nothing is changed until you choose Run the Tool."
        )
        self.box.ChangeValue(EMERGENCY_REMOVAL_TEXT)
        self.box.SetInsertionPoint(0)
        root.Add(self.box, 1, wx.EXPAND | wx.ALL, gap)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.AddStretchSpacer()
        self.run_button = wx.Button(self, wx.ID_OK, "&Run the Tool")
        self.run_button.SetHelpText(
            "Close QuillVille and start the Emergency Removal Tool in a PowerShell window "
            "of its own. The tool asks before it changes anything."
        )
        row.Add(self.run_button, 0, wx.RIGHT, dip(self, 6))
        self.guide_button = wx.Button(self, wx.ID_ANY, "Read the &Guide")
        self.guide_button.SetHelpText(
            "Open the Emergency Removal Tool's guide on the QUILL website in your browser. "
            "This window stays open."
        )
        self.guide_button.Bind(wx.EVT_BUTTON, lambda _e: self._open_guide())
        row.Add(self.guide_button, 0, wx.RIGHT, dip(self, 6))
        close_button = wx.Button(self, wx.ID_CANCEL, "Close")
        close_button.SetHelpText("Close this window and change nothing. Escape does the same.")
        bind_close_button(self, close_button, modeless=False)
        row.Add(close_button, 0)
        root.Add(row, 0, wx.EXPAND | wx.ALL, gap)
        self.SetSizer(root)
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="&Run the Tool",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Close",
        )
        # Enter in the box must not run the tool: Close is the default.
        close_button.SetDefault()
        self.box.SetFocus()


class QuillVilleRemovalMixin:
    """Tools > Emergency Removal. Mixed into ``QuillVilleFrame``."""

    def open_removal_guide(self) -> None:
        """Read the Guide: the tool's guide on the family's site."""
        from quill.core.quillville.removal_tool import GUIDE_URL

        if not self._services.open_url(GUIDE_URL):  # type: ignore[attr-defined]
            self._announce(f"Could not open the browser. The guide is at {GUIDE_URL}")  # type: ignore[attr-defined]

    def cmd_emergency_removal(self) -> None:
        """Tools > Emergency Removal: explain, then run the signed tool and close."""
        dialog = EmergencyRemovalDialog(
            self._dialog_parent(),  # type: ignore[attr-defined]
            open_guide=self.open_removal_guide,
        )
        try:
            answer = self._show_modal_dialog(dialog, _TITLE)  # type: ignore[attr-defined]
        finally:
            dialog.Destroy()
        if answer == wx.ID_OK:
            self.run_removal_tool()

    def run_removal_tool(self) -> bool:
        """Check the shipped copy, start it, and close QuillVille; False when it did not start."""
        from quill.core.quillville import removal_tool

        path = removal_tool.find_tool()
        if path is None:
            self._show_message_box(  # type: ignore[attr-defined]
                "The Emergency Removal Tool is not in this copy of QuillVille. Read the Guide "
                "says where to download it.",
                _TITLE,
                wx.OK | wx.ICON_INFORMATION,
            )
            return False
        env = self._services.action_env  # type: ignore[attr-defined]
        problem = removal_tool.tool_problem(
            path,
            publisher=env.publisher_for("quillville"),
            dev_build=bool(self._services.dev_build()),  # type: ignore[attr-defined]
            verify=env.verify_signature,
        )
        if problem:
            logger.warning("Emergency Removal refused %s: %s", path, problem)
            self._show_message_box(  # type: ignore[attr-defined]
                removal_tool.REFUSED_SENTENCE, _TITLE, wx.OK | wx.ICON_WARNING
            )
            return False
        try:
            removal_tool.start_tool(path)
        except (OSError, ValueError) as error:
            self._show_message_box(  # type: ignore[attr-defined]
                f"The Emergency Removal Tool could not be started: {error}. Nothing on your "
                "computer was changed.",
                _TITLE,
                wx.OK | wx.ICON_WARNING,
            )
            return False
        # The tool may remove QuillVille itself: get out of its way.
        wx.CallAfter(self._exit_application)  # type: ignore[attr-defined]
        return True
