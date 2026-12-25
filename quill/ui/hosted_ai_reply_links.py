"""Links and Files: the paths and web links an AI conversation named (#2533).

Opened from **Links and Files...** in the AI Conversation window both editors
share. One list, newest reply first, each row the thing's name, what it is and
where it is ("setup.exe, program, in C:\\Downloads"), and three buttons: Open,
Open Folder and Copy. What each is and what may be done with it is decided in
the wx-free :mod:`quill.core.ai.reply_links`; this window only asks and acts.

**Nothing acts by itself, and nothing is run.**

* Open always asks first, showing the whole path or address, with No as the
  default answer. Enter on a row is Open, so Enter asks too.
* The target is classified again after the answer and before the action
  (:func:`~quill.core.ai.reply_links.recheck`): a file swapped for a program
  between listing and pressing is refused, and the reason is spoken.
* Open on a file means *open it in the editor as a document*. Nothing is ever
  handed to Windows to start. A folder is shown in File Explorer; a web link
  goes to the default browser, ``http`` and ``https`` only.
* Open Folder selects the file in File Explorer. It does not open it.
* The three buttons are always enabled. A refused action says why when it is
  pressed -- a disabled button would be a refusal nobody hears the reason for.

**What is spoken** (GATE-13): a refusal's reason, "Copied.", and nothing else.
Opening moves focus to the editor, File Explorer or the browser, and the
screen reader says where it landed.

Every control has its F1 sentence at construction; Close has no access key.
"""

from __future__ import annotations

import webbrowser
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import wx

from quill.core.ai import reply_links as links
from quill.core.ai.reply_links import ReplyTarget
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import (
    apply_listbox_activation,
    apply_modal_ids,
    bind_close_button,
    show_modal_dialog,
)
from quill.ui.dpi import dip_size

__all__ = ["NO_LINKS", "TITLE", "LinkActions", "ReplyLinksDialog", "show_reply_links"]

TITLE = "Links and Files in This Conversation"
NO_LINKS = "No file paths or web links have been named in this conversation."
_OPEN_TITLE = "Open From an AI Reply"


def _reveal(path: str) -> None:
    from quill.core.file_manager import reveal_in_file_manager

    reveal_in_file_manager(path)


def _show_folder(path: str) -> None:
    """Open a folder in File Explorer. The trailing backslash is the point: a
    path that ends in one can only ever be a folder, so Explorer cannot be
    handed a file to start."""
    import subprocess

    from quill.stability.safe_subprocess import run_subprocess_safely

    try:
        run_subprocess_safely(["explorer", path.rstrip("\\/") + "\\"], timeout_seconds=10)
    except subprocess.TimeoutExpired:
        return  # Explorer is up and has not exited: that is success


def _ask(parent: wx.Window | None, question: str) -> bool:
    """The question before anything opens. No is the default; Escape is Cancel,
    which opens nothing either. Cancel is there because a native Yes/No box
    without it ignores Escape on Windows."""
    dialog = wx.MessageDialog(
        parent, question, _OPEN_TITLE, wx.YES_NO | wx.CANCEL | wx.NO_DEFAULT | wx.ICON_QUESTION
    )
    apply_modal_ids(  # dialog_button_contract: exempt
        dialog, affirmative_id=wx.ID_YES, escape_id=wx.ID_CANCEL
    )
    try:
        return bool(show_modal_dialog(dialog, _OPEN_TITLE) == wx.ID_YES)
    finally:
        dialog.Destroy()


@dataclass(slots=True)
class LinkActions:
    """How things are opened. Every field is replaceable, so a test opens nothing.

    *open_document* opens a file in the editor (``None`` in an app with no
    editor: Open then says so). *recheck* is the fresh classification made
    just before acting.
    """

    product: str = "QUILL"
    open_document: Callable[[Path], None] | None = None
    open_url: Callable[[str], Any] = webbrowser.open
    reveal: Callable[[str], None] = _reveal
    show_folder: Callable[[str], None] = _show_folder
    copy: Callable[[str], bool] | None = None
    ask: Callable[[wx.Window | None, str], bool] = _ask
    recheck: Callable[[ReplyTarget], ReplyTarget] = field(default=links.recheck)


class ReplyLinksDialog(wx.Dialog):
    """The list, and the three things that can be done with a row."""

    def __init__(
        self,
        parent: wx.Window | None,
        targets: Sequence[ReplyTarget],
        actions: LinkActions,
        announce: Callable[[str], None],
    ) -> None:
        super().__init__(parent, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self._targets = list(targets)
        self._actions = actions
        self._announce = announce
        #: A document to open in the editor once this window has closed.
        self.document_to_open: ReplyTarget | None = None

        sizer = wx.BoxSizer(wx.VERTICAL)
        label = wx.StaticText(self, label="&Links and files")
        self.list = wx.ListBox(self, style=wx.LB_SINGLE)
        set_accessible_name(self.list, "Links and files")
        self.list.SetHelpText(
            "Every file path and web link the AI's replies named, newest reply first: "
            "its name, what kind of thing it is, and the folder it is in. Press Enter "
            "to open the chosen one; you are asked first, and programs, scripts and "
            "shortcuts are never opened."
        )
        self.list.Set([links.describe(target) for target in self._targets])
        sizer.Add(label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        sizer.Add(self.list, 1, wx.EXPAND | wx.ALL, 8)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self._open = wx.Button(self, label="&Open")
        self._open.SetHelpText(
            f"Asks, then opens the chosen document in {actions.product} to read, the "
            "chosen folder in File Explorer, or the chosen web link in your browser. "
            "Nothing is ever run. A program, script or shortcut is not opened, and "
            "you hear why. The item is checked again at the moment you press this."
        )
        self._folder = wx.Button(self, label="Open &Folder")
        self._folder.SetHelpText(
            "Shows the chosen file in File Explorer, selected in its folder. It does "
            "not open the file, so it is safe for a program or a script."
        )
        self._copy = wx.Button(self, label="&Copy")
        self._copy.SetHelpText("Copies the chosen path or web address to the clipboard.")
        close = wx.Button(self, wx.ID_CANCEL, label="Close")
        close.SetHelpText("Closes this list and goes back to the conversation.")
        for button in (self._open, self._folder, self._copy):
            buttons.Add(button, 0, wx.RIGHT, 8)
        buttons.AddStretchSpacer(1)
        buttons.Add(close, 0)
        sizer.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        self.SetSizer(sizer)

        self._open.Bind(wx.EVT_BUTTON, lambda _e: self.open_current())
        self._folder.Bind(wx.EVT_BUTTON, lambda _e: self.reveal_current())
        self._copy.Bind(wx.EVT_BUTTON, lambda _e: self.copy_current())
        apply_listbox_activation(self.list, lambda _e: self.open_current())
        bind_close_button(self, close, modeless=False)
        apply_modal_ids(self, escape_id=wx.ID_CANCEL)

        if self._targets:
            self.list.SetSelection(0)
        self.SetInitialSize(dip_size(self, 680, 420))
        self.list.SetFocus()

    def _current(self) -> ReplyTarget | None:
        index = self.list.GetSelection()
        return self._targets[index] if 0 <= index < len(self._targets) else None

    def _checked(self, target: ReplyTarget, action: str) -> ReplyTarget | None:
        """*target* as it is now, or ``None`` (reason spoken) when *action* is
        not allowed for what it has turned out to be."""
        try:
            now = self._actions.recheck(target)
        except Exception:  # noqa: BLE001 - a check that fails is a refusal, never a pass
            self._announce(f"{target.name} could not be checked, so nothing was opened.")
            return None
        index = self.list.GetSelection()
        if now is not target and 0 <= index < len(self._targets):
            # The row says what it is now, so the list never contradicts the refusal.
            self._targets[index] = now
            if self.list.GetString(index) != links.describe(now):
                self.list.SetString(index, links.describe(now))
        if action not in links.actions_for(now):
            self._announce(links.refusal(now, action))
            return None
        return now

    # -- Open ------------------------------------------------------------------ #

    def open_current(self) -> None:
        target = self._current()
        if target is None:
            return
        if links.OPEN not in links.actions_for(target):
            self._announce(links.refusal(target, links.OPEN))
            return
        if not self._actions.ask(self, links.open_question(target, self._actions.product)):
            return  # No says nothing: nothing happened, and focus is back where it was
        now = self._checked(target, links.OPEN)  # after the answer, before the act
        if now is None:
            return
        try:
            self._act_on(now)
        except Exception:  # noqa: BLE001 - what failed is said; the window stays
            self._announce(f"{now.name} could not be opened.")

    def _act_on(self, target: ReplyTarget) -> None:
        if target.url:
            if not self._actions.open_url(target.url):
                self._announce("Your web browser could not be started. Copy copies the address.")
            return
        if target.kind == links.FOLDER:
            self._actions.show_folder(target.path)
            return
        if target.kind != links.DOCUMENT:
            self._announce(links.refusal(target, links.OPEN))
            return
        if self._actions.open_document is None:
            self._announce(
                f"{self._actions.product} has no editor to open {target.name} in. "
                "Open Folder shows where it is."
            )
            return
        # Opened by whoever showed this list, once it has closed: a document
        # opening under a modal window would take focus somewhere unreachable.
        self.document_to_open = target
        self.EndModal(wx.ID_OK)

    # -- Open Folder ------------------------------------------------------------ #

    def reveal_current(self) -> None:
        target = self._current()
        if target is None:
            return
        if links.REVEAL not in links.actions_for(target):
            self._announce(links.refusal(target, links.REVEAL))
            return
        now = self._checked(target, links.REVEAL)
        if now is None:
            return
        try:
            self._actions.reveal(now.path)
        except Exception:  # noqa: BLE001 - File Explorer not starting is said
            self._announce("File Explorer could not be started. Copy copies the path.")

    # -- Copy ------------------------------------------------------------------- #

    def copy_current(self) -> None:
        from quill.ui.outcome_announce import CLIPBOARD_FAILED, write_clipboard_text

        target = self._current()
        if target is None:
            return
        copy = self._actions.copy or (lambda text: write_clipboard_text(wx, text))
        self._announce("Copied." if copy(target.copy_text) else CLIPBOARD_FAILED)


def show_reply_links(
    parent: wx.Window | None,
    replies: Sequence[str],
    actions: LinkActions,
    announce: Callable[[str], None],
    *,
    base: Path | None = None,
) -> None:
    """Links and Files: list what *replies* named; act on what is chosen.

    With nothing to list, one sentence and no window. *base* is the folder
    relative paths are read against.
    """
    targets = links.find_in_messages(replies, base=base)
    if not targets:
        announce(NO_LINKS)
        return
    dialog = ReplyLinksDialog(parent, targets, actions, announce)
    try:
        show_modal_dialog(dialog, TITLE)
        document = dialog.document_to_open
    finally:
        dialog.Destroy()
    if document is None or actions.open_document is None:
        return
    # Once more, now that the list has closed: the check and the act stay adjacent.
    try:
        now = actions.recheck(document)
        if now.kind != links.DOCUMENT:
            announce(links.refusal(now, links.OPEN))
            return
        actions.open_document(Path(now.path))
    except Exception:  # noqa: BLE001 - the list has closed: only this says it failed
        announce(f"{document.name} could not be opened.")
