"""File's session rows: New session, Open session and Save session.

**New session** (Ctrl+N) was asked for by a listener on 2026-12-14: "Is there a
way to start a new scanning session without closing the program?" There was
not. Removing pages one at a time or quitting Scan were the only ways back to
an empty window.

It clears Scan's own session and nothing else: every page, its text, the page
list, the arrangement undo history and Scan's private copies of the page
pictures. A picture you added from your own files was copied in when it was
added, so the file itself is never touched. The scanner, the settings, the AI
sign-in and the window stay as they are.

With unsaved work it asks first, in Word's words: Save, Don't Save or Cancel,
with Cancel the default, so Enter and Escape both leave everything as it was.
Save runs Save session, and clears only once the session file is written; a
Save dialog cancelled, or a save that fails, clears nothing.

Don't Save does not throw the work away at once. The last recovery checkpoint
is set aside (:meth:`SessionRecovery.set_aside_recovery`) and File, Recover
interrupted session brings it back until Scan closes normally, which removes
it, as closing always removes a checkpoint. With recovery checkpoints turned
off nothing is kept, as that setting promises.
"""

from dataclasses import replace
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory

import wx

from quill.apps.scan_session_library import open_session_library
from quill.core import close_prompt
from quill.core.safe_paths import safe_filename
from quill.io.scanning.library_management import ensure_library
from quill.io.scanning.session import read_session, write_session
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog

__all__ = ["ALREADY_NEW", "NEW_SESSION", "QUESTION", "SAVED_NEW", "ScanSessions"]

#: The window's title with no session, as Scan opens.
TITLE = "QUILL Scan"
QUESTION = "Save this session before starting a new one?"
NEW_SESSION = "New session. No pages."
SAVED_NEW = "Session saved. " + NEW_SESSION
ALREADY_NEW = "Already a new session. There are no pages."
#: What Don't Save does, said beneath the question.
KEPT_UNTIL_CLOSE = (
    "Don't Save starts a new session now. Until QUILL Scan closes, File, Recover "
    "interrupted session can still bring these pages back."
)
NOT_KEPT = "Don't Save discards these pages and their text."
#: Save and Don't Save keep a letter each, as Yes and No did; Cancel is Escape.
SAVE_LABEL = "&" + close_prompt.SAVE_LABEL
DISCARD_LABEL = "Do&n't Save"


class ScanSessions:
    def session(self, saving, then=None):
        """Open (Ctrl+O) or save (Ctrl+Shift+S) a session file.

        False when nothing started: Scan was busy, unsaved work was kept, or
        the file dialog was cancelled. *then* runs instead of the closing
        sentence once a save or open has succeeded, never after a failure.
        """
        if self.busy or (not saving and not self.confirm_discard()):
            return False
        label = "Save scan session" if saving else "Open scan session"
        style = (
            wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT if saving else wx.FD_OPEN | wx.FD_FILE_MUST_EXIST
        )
        named = self.save_dialog_defaults(".qscan") if saving else {}
        with wx.FileDialog(
            self, label, wildcard="QUILL Scan session (*.qscan)|*.qscan", style=style, **named
        ) as dialog:
            if show_modal_dialog(dialog, label) != wx.ID_OK:
                return False
            target = Path(dialog.GetPath())
            if saving:
                self.remember_folder(target)
        self.busy = True
        self.editor.SetEditable(False)
        in_pages = self.page_list.HasFocus()
        self.page_list.Disable()
        self.say(label + " in progress.")
        staged = None
        if saving:
            if self.current is not None:
                self.current.selection = self.editor.GetSelection()
            snapshot = [replace(page) for page in self.pages]
            selected = self.page_list.GetSelection()
            task = partial(write_session, target, snapshot, selected)
        else:
            staged = TemporaryDirectory(prefix="quill-scan-")
            task = partial(read_session, target, Path(staged.name))

        def complete(result):
            self.page_list.Enable()
            if in_pages and not self.page_list.HasFocus():
                # Disabling the focused list moved or dropped the keyboard's focus.
                # Put it back where the command was given, or Alt and every other
                # key land somewhere the user did not go.
                self.page_list.SetFocus()
            self.editor.SetEditable(self.current is not None)
            if result.exception():
                if staged:
                    staged.cleanup()
                self.finish("Session operation failed. Check the file, free space and permissions.")
                return
            if staged:
                old_storage = self.storage
                self.pages, selected = result.result()
                self.storage = staged
                self.move_history = ()
                self.current = None
                self.page_list.SetItems([p.label(i) for i, p in enumerate(self.pages, 1)])
                self.select_page(selected)
                old_storage.cleanup()
            self.unsaved = False
            if then is not None:
                then()
                return
            self.finish("Session saved." if saving else "Session opened.")

        self.worker(task, complete)
        return True

    # -- File > New session (Ctrl+N) ---------------------------------------------

    def session_commands(self):
        return [
            ("new_session", "&New session\tCtrl+N", self.new_session),
            ("session_library", "Search session &library...", self.search_session_library),
            ("save_library", "Save to session &library", self.save_to_library),
        ]

    def search_session_library(self):
        if self.busy:
            self.say("Finish the current operation before searching saved sessions.")
            return
        find_folder = getattr(self, "library_folder", None)
        if find_folder is None:
            open_session_library(self)
            return
        open_session_library(
            self,
            folder=find_folder(),
            on_folder=self.set_library_folder,
        )

    def set_library_folder(self, folder):
        options = replace(self.options, library_folder=str(Path(folder).expanduser()))
        if self.save_scan_options(options):
            return True
        return False

    def save_to_library(self):
        if self.busy or not self.pages:
            if not self.pages:
                self.say("There are no pages to save in the session library.")
            return
        folder = self.library_folder()
        if folder is None:
            with wx.DirDialog(self, "Choose the QUILL Scan session library folder") as dialog:
                if show_modal_dialog(dialog, "Choose session library folder") != wx.ID_OK:
                    return
                folder = Path(dialog.GetPath())
            if not self.set_library_folder(folder):
                return
        try:
            ensure_library(folder)
        except OSError:
            self.say("The session library folder is unavailable. Choose another folder.")
            return
        stem = safe_filename(
            self.suggested_file(".qscan").removesuffix(".qscan"), fallback="Scan session"
        )
        target = folder / f"{stem}.qscan"
        counter = 2
        while target.exists():
            target = folder / f"{stem}-{counter}.qscan"
            counter += 1
        if self.current is not None:
            self.current.selection = self.editor.GetSelection()
        snapshot = [replace(page) for page in self.pages]
        selected = self.page_list.GetSelection()
        self.busy = True
        self.say(f"Saving {target.name} to the session library.")

        def complete(result):
            if result.exception():
                self.finish("Session library save failed. Check the folder and free space.")
                return
            self.unsaved = False
            self.finish(f"Saved {target.name} to the session library.")

        self.worker(partial(write_session, target, snapshot, selected), complete)

    def new_session(self):
        """Start again with no pages, asking first about unsaved work."""
        if self.busy:
            return
        if not self.pages:
            self.say(ALREADY_NEW)
            return
        if not self.unsaved:
            self.start_fresh(keep=False)
            return
        answer = self.ask_save_first()
        if answer == wx.ID_YES:
            self.session(True, then=lambda: self.start_fresh(keep=False, saved=True))
        elif answer == wx.ID_NO:
            self.start_fresh(keep=True)

    def ask_save_first(self):
        """``wx.ID_YES`` to save, ``wx.ID_NO`` not to, anything else to stay."""
        keeps = getattr(self, "recovery", None) is not None and bool(self.recovery_keep)
        dialog = wx.MessageDialog(
            self,
            QUESTION,
            "New session",
            wx.YES_NO | wx.CANCEL | wx.CANCEL_DEFAULT | wx.ICON_QUESTION,
        )
        try:
            dialog.SetExtendedMessage(KEPT_UNTIL_CLOSE if keeps else NOT_KEPT)
            if close_prompt.can_relabel_buttons():
                dialog.SetYesNoCancelLabels(SAVE_LABEL, DISCARD_LABEL, close_prompt.CANCEL_LABEL)
            apply_modal_ids(dialog, affirmative_id=wx.ID_YES, escape_id=wx.ID_CANCEL)
            answer = show_modal_dialog(dialog, "New session")
        finally:
            dialog.Destroy()
        # A message box answers wx.YES or wx.ID_YES depending on the port.
        return {wx.YES: wx.ID_YES, wx.NO: wx.ID_NO}.get(answer, answer)

    def start_fresh(self, keep, saved=False):
        """Clear Scan's own session; *keep* sets this one's checkpoint aside first."""
        old_storage = self.storage
        self.storage = TemporaryDirectory(prefix="quill-scan-")
        # The checkpoint still reads the old pictures, so the old folder goes
        # only once it has been set aside (or at once when there is none).
        self.set_aside_recovery(keep, old_storage)
        self.pages = []
        self.current = None
        self.move_history = ()
        self.find_origin = None
        self.last_blank = None
        self.unsaved = False
        self.page_list.Clear()
        self.editor.ChangeValue("")
        self.editor.SetEditable(False)
        empty = getattr(self.editor, "EmptyUndoBuffer", None)
        if callable(empty):
            empty()
        self.editor._scan_undone = None
        self.SetTitle(TITLE)
        self.update()
        self.focus_first()
        self.finish(SAVED_NEW if saved else NEW_SESSION)

    def focus_first(self):
        """Where a fresh Scan starts: the chosen Get pages from button."""
        source = getattr(self, "source", None)
        buttons = getattr(source, "buttons", None) or {}
        target = buttons.get(getattr(source, "choice", None)) or self.page_list
        target.SetFocus()
