"""Recover an interrupted QUILL Scan session from a private local checkpoint (#4061).

While work is unsaved, the window keeps one checkpoint in the signed-in
person's own profile and replaces it, off the UI thread, when the pages or
their text change. Saving, discarding or closing normally removes it, except
that File, New session's Don't Save sets it aside until Scan closes, so pages
let go of a moment too soon can still come back (scan_sessions). If one is
still there at the next launch, the person is asked, in words, whether to
restore it, delete it or decide later. Nothing is restored or deleted without
that answer, and a person who does not want copies kept can turn them off.
"""

import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import wx

from quill.core.atomic_io import atomic_output
from quill.io.scanning import checkpoint, scan_paths
from quill.ui.dialog_contract import show_message_box

INTERVAL_MS = 20_000
TITLE = "QUILL Scan recovery"
LATER = "Recovery copy kept. Use File, Recover interrupted session."
TOO_LARGE = "This session is too large for a recovery checkpoint. Save a session to keep your work."
NOT_SAVED = (
    "The recovery checkpoint could not be saved. Your work is still open. "
    "Save a session to keep it."
)


def discard_folder(storage):
    """Remove one of Scan's private picture folders; a locked file is left to Windows."""
    try:
        storage.cleanup()
    except OSError:
        pass


class SessionRecovery:
    recovery = None  # the checkpoint this window owns, when the folder is usable
    recovery_keep = True  # the person's choice; off means nothing is ever copied
    recovery_found = None  # the newest interrupted session waiting for an answer
    recovery_restored = None  # a restored copy, kept until our own checkpoint exists
    recovery_mark = None  # what the last successful checkpoint contained
    recovery_writing = False
    recovery_warned = False
    recovery_root = None
    recovery_timer = None
    recovery_set_aside = ()  # copies New session's Don't Save kept, until Scan closes
    recovery_handovers = 0  # set-asides still being written

    def recovery_commands(self):
        return [
            ("recover", "&Recover interrupted session...", self.recover_session),
            ("recovery_keep", "Recovery chec&kpoints...", self.recovery_setting),
        ]

    def recovery_states(self):
        return {"recover": self.recovery_found is not None and not self.busy}

    def start_recovery(self, root=None):
        """Take ownership of a checkpoint, apply retention and look for an interrupted one."""
        self.recovery_path = scan_paths.machine_file(self.settings_path, "recovery.json")
        try:
            values = json.loads(self.recovery_path.read_text(encoding="utf-8"))
            self.recovery_keep = not (isinstance(values, dict) and values.get("keep") is False)
        except (OSError, ValueError):
            pass
        self.recovery_root = root or checkpoint.checkpoint_root()
        try:
            self.recovery = checkpoint.Checkpoint(self.recovery_root)
            checkpoint.clean(self.recovery_root)
        except (OSError, checkpoint.CheckpointError):
            self.recovery = None
        self.next_interrupted()
        self.recovery_pool = ThreadPoolExecutor(
            max_workers=1, thread_name_prefix="quill-scan-recovery"
        )
        self.recovery_timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.recovery_tick, self.recovery_timer)
        self.recovery_timer.Start(INTERVAL_MS)
        if self.recovery_found is not None:
            wx.CallAfter(self.offer_recovery)

    def next_interrupted(self):
        found = checkpoint.orphans(self.recovery_root) if self.recovery_root else []
        found = [orphan for orphan in found if orphan.path != self.recovery_restored]
        self.recovery_found = found[0] if found else None

    def offer_recovery(self):
        # Started hidden in the tray: no dialog appears over nothing. The File
        # command stays available and says the same thing when it is chosen.
        if not self.closed and self.IsShown():
            self.recover_session()

    def recover_session(self):
        orphan = self.recovery_found
        if orphan is None or self.busy:
            return
        when = datetime.fromtimestamp(orphan.modified).strftime("%Y-%m-%d at %H:%M")
        opening = (
            f"You started a new session without saving the pages from {when}. A copy is "
            "kept on this computer until QUILL Scan closes."
            if orphan.path in self.recovery_set_aside
            else f"QUILL Scan did not close normally. A recovery copy of unsaved pages from "
            f"{when} is on this computer."
        )
        answer = show_message_box(
            f"{opening}\n\nYes restores the pages, their order and your edits as "
            "unsaved work. No deletes the recovery copy. Cancel keeps it for later; use File, "
            "Recover interrupted session.",
            TITLE,
            # Enter keeps the copy: neither restoring nor deleting is the reflex answer.
            wx.YES_NO | wx.CANCEL | wx.CANCEL_DEFAULT | wx.ICON_QUESTION,
            self,
        )
        if answer == wx.YES:
            self.restore_recovery(orphan)
        elif answer == wx.NO:
            self.delete_recovery(orphan, "Delete the recovery copy? This cannot be undone.")
        else:
            self.say(LATER)

    def delete_recovery(self, orphan, question):
        style = wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING
        if show_message_box(question, TITLE, style, self) != wx.YES:
            self.say(LATER)
            return
        checkpoint.discard(orphan.path)
        self.next_interrupted()
        self.say("Recovery copy deleted.")

    def restore_recovery(self, orphan):
        if not self.confirm_discard():
            self.say(LATER)
            return
        self.busy = True
        self.say("Restoring the interrupted session.")
        staged = TemporaryDirectory(prefix="quill-scan-")

        def restored(result):
            if result.exception():
                staged.cleanup()
                self.finish("The recovery copy is damaged and was not restored. Nothing changed.")
                self.delete_recovery(orphan, "Delete the damaged recovery copy?")
                return
            old_storage = self.storage
            self.pages, selected = result.result()
            self.storage = staged
            self.move_history = ()
            self.current = None
            self.page_list.SetItems([p.label(i) for i, p in enumerate(self.pages, 1)])
            self.select_page(selected)
            old_storage.cleanup()
            self.unsaved = True
            # The restored copy stays on disk until this window's own checkpoint
            # of the same work exists, so a second interruption loses nothing.
            self.recovery_restored, self.recovery_mark = orphan.path, None
            self.next_interrupted()
            self.finish(
                f"Restored {len(self.pages)} pages as unsaved work. Save a session to keep them."
            )
            self.recovery_tick()

        self.worker(lambda: checkpoint.restore(orphan.path, Path(staged.name)), restored)

    def set_aside_recovery(self, keep, storage):
        """File, New session: hand this session's checkpoint over, then drop *storage*.

        *keep* (Don't Save) writes the pages as they are now and leaves the
        copy for File, Recover interrupted session until Scan closes normally;
        otherwise (saved, or nothing unsaved) the copy is removed as a save
        removes it. A fresh checkpoint takes over for the new session. The
        old picture folder goes last, on the checkpoint's own thread, because
        a checkpoint write still in progress is reading from it.
        """
        old = self.recovery
        pool = getattr(self, "recovery_pool", None)
        if old is None or pool is None:
            discard_folder(storage)
            return
        keep = keep and self.recovery_keep and bool(self.pages)
        snapshot = [replace(page) for page in self.pages] if keep else []
        index = next((i for i, page in enumerate(self.pages) if page is self.current), 0)
        if keep and self.current is not None:
            snapshot[index].selection = self.editor.GetSelection()
        restored, self.recovery_restored, self.recovery_mark = self.recovery_restored, None, None
        try:
            self.recovery = checkpoint.Checkpoint(self.recovery_root)
        except (OSError, checkpoint.CheckpointError):
            self.recovery = None

        def hand_over():
            kept = False
            try:
                if keep:
                    try:
                        old.write(snapshot, index)
                    except checkpoint.CheckpointError:
                        pass  # the last copy written, if any, is what is kept
                    kept = old.path.is_file()
                old.close(keep=kept)
                if restored is not None and (kept or not keep):
                    checkpoint.discard(restored)
            finally:
                discard_folder(storage)
            return kept

        if keep:  # listed now, so a close before the write ends still removes it
            self.recovery_set_aside = (*self.recovery_set_aside, old.path)
        self.recovery_handovers += 1
        future = pool.submit(hand_over)
        future.add_done_callback(lambda done: wx.CallAfter(self.set_aside_done, old, keep, done))

    def set_aside_done(self, old, keep, done):
        self.recovery_handovers -= 1
        if self.closed:
            return
        kept = done.exception() is None and done.result()
        if keep and not kept:
            self.recovery_set_aside = tuple(p for p in self.recovery_set_aside if p != old.path)
        self.next_interrupted()
        self.update()
        if keep and not kept:
            self.say("The pages you did not save could not be kept for recovery.")

    def drop_restored(self):
        if self.recovery_restored is not None:
            checkpoint.discard(self.recovery_restored)
            self.recovery_restored = None
            self.next_interrupted()

    def recovery_tick(self, _event=None):
        owner = self.recovery
        if owner is None or self.closed or self.recovery_writing:
            return
        if not (self.recovery_keep and self.unsaved and self.pages):
            # Saved, discarded, empty or switched off: nothing may be left behind.
            if self.recovery_mark is not None:
                owner.discard()
                self.recovery_mark = None
            if not self.unsaved or not self.recovery_keep:
                self.drop_restored()
            return
        snapshot = [replace(page) for page in self.pages]
        index = next((i for i, page in enumerate(self.pages) if page is self.current), 0)
        mark = hash((index, *map(repr, snapshot)))
        if mark == self.recovery_mark:
            return
        if self.current is not None:
            snapshot[index].selection = self.editor.GetSelection()
        self.recovery_writing = True
        future = self.recovery_pool.submit(owner.write, snapshot, index)
        future.add_done_callback(lambda done: wx.CallAfter(self.recovery_written, mark, done))

    def recovery_written(self, mark, done):
        self.recovery_writing = False
        if self.closed:
            return
        error = done.exception()
        if error is None:
            self.recovery_mark, self.recovery_warned = mark, False
            self.drop_restored()
        elif not self.recovery_warned:
            # A failure is always said, once; the retry every interval is silent.
            self.recovery_warned = True
            large = isinstance(error, checkpoint.CheckpointTooLargeError)
            self.say(TOO_LARGE if large else NOT_SAVED)

    def recovery_setting(self):
        on = self.recovery_keep
        message = (
            "Recovery checkpoints are on. While work is unsaved, QUILL Scan keeps a private "
            "copy of the pages and your edits in your Windows profile, and removes it when "
            "you save, discard or close normally. A new session started without saving "
            "keeps it until QUILL Scan closes. Turn them off before working with "
            "documents you do not want copied there.\n\nTurn recovery checkpoints off?"
            if on
            else "Recovery checkpoints are off. Nothing is kept if QUILL Scan stops "
            "unexpectedly.\n\nTurn recovery checkpoints on?"
        )
        style = wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION
        if show_message_box(message, TITLE, style, self) != wx.YES:
            self.say(f"Recovery checkpoints still {'on' if on else 'off'}.")
            return
        try:
            with atomic_output(self.recovery_path) as temp:
                temp.write_text(json.dumps({"keep": not on}), encoding="utf-8")
        except OSError:
            self.say("Could not save the recovery setting. Check settings folder permissions.")
            return
        self.recovery_keep = not on
        if on:  # off: the copies New session set aside go too
            for path in self.recovery_set_aside:
                checkpoint.discard(path)
            self.recovery_set_aside = ()
            self.next_interrupted()
        self.recovery_tick()
        self.say(
            "Recovery checkpoints off. No private copy is kept."
            if on
            else "Recovery checkpoints on."
        )

    def end_recovery(self, keep=False):
        """Stop on close. *keep* leaves the checkpoint for a close nobody could refuse."""
        if self.recovery_timer is not None:
            self.recovery_timer.Stop()
            # A copy New session is still setting aside is finished first, so a
            # normal close can remove it rather than leave it for the next launch.
            self.recovery_pool.shutdown(wait=bool(self.recovery_handovers) and not keep)
        if self.recovery is not None:
            self.recovery.close(keep=keep)
        if not keep:
            for path in self.recovery_set_aside:
                checkpoint.discard(path)
