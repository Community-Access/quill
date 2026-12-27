"""Opening from a link, the clipboard or a drop; reopening; and the save check.

QUILL Lite's half of the 2026-10-04 PlanCake design note (PlanCake is Andre's,
of Oire Software). QUILL has the same five things, from the same shared
modules, in ``quill/ui/main_frame_open_sources.py`` -- QUILL Lite may never be
ahead of QUILL, and here it is not even allowed to be different:

* **Open from URL** -- the shared flow in ``quill/ui/open_from_url.py``: it
  asks before downloading, naming the host and the size; downloads on the
  app's task manager with a progress window; and says one sentence when it
  fails. The downloaded text opens as an untitled document named after the
  file, and the temp file is removed as soon as it is read.
* **Open from Clipboard** (Ctrl+Alt+Shift+Enter) -- files copied in File
  Explorer, a path copied as text, or a link.
* **Drag and drop** -- files dropped on the window or the editor open; text
  dropped on the editor is still inserted where it lands.
* **Reopen with Encoding** -- from the File Encoding window: the same bytes,
  read again strictly as the code page chosen.
* **Never overwrite an unseen change** -- Save re-checks the file on disk and
  asks before writing over a change another program made.

Composed onto ``DocumentFrame``, which supplies ``app``, ``control``,
``editor``, ``path``, ``encoding``, ``newline`` and the announcement hooks.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import wx

__all__ = ["DocumentSourcesMixin"]


class DocumentSourcesMixin:
    """Open from URL and the clipboard, drops, Reopen with Encoding, save check."""

    # ------------------------------------------------------------------ #
    # Open from URL
    # ------------------------------------------------------------------ #

    def cmd_open_from_url(self) -> None:
        """Ask for a web address and open the document at it, after asking."""
        from quill.ui.open_from_url import ask_for_url

        address = ask_for_url(self)
        if not address:
            return
        self._open_link(address)

    def _open_link(self, address: str) -> bool:
        from quill.apps.lite_window_open import app_task_manager
        from quill.ui.open_from_url import UrlOpenFlow

        flow = UrlOpenFlow(
            self,
            task_manager=app_task_manager(self.app),
            announce=self._announce,
            on_downloaded=self._open_downloaded,
        )
        self._url_flow = flow
        return flow.start(address)

    def _open_downloaded(self, download: Any) -> None:
        """Read the download off the UI thread, then remove the temp file (#3229).

        The read is the same ``prepare`` File > Open uses, and a PDF it reads
        is held to the same checks before anything reaches a window.
        """
        from quill.apps.lite_window_open import app_task_manager
        from quill.core.lite.filetypes import is_rich_path
        from quill.core.lite.open_prepare import PLAIN, RICH
        from quill.core.lite.open_prepare import prepare as prepare_document
        from quill.io.http_transport import discard_download
        from quill.stability.task_manager import UiLifetimeToken

        filename = str(getattr(download, "filename", "") or "download")
        mode = RICH if is_rich_path(filename) else PLAIN
        local_path = download.local_path

        def work(**_kwargs: object) -> Any:
            try:
                return prepare_document(Path(local_path), mode)
            finally:
                discard_download(local_path)

        self._url_lifetime = UiLifetimeToken()
        app_task_manager(self.app).submit(
            "lite-open-url",
            work,
            on_success=lambda _op, prepared: self._place_download(prepared, filename, mode),
            on_failure=lambda _op, _exc: self._announce(
                f"{filename} downloaded, but could not be read."
            ),
            ui_lifetime=self._url_lifetime,
        )

    def _place_download(self, prepared: Any, filename: str, mode: str) -> None:
        refusal = download_refusal(filename, getattr(prepared, "pdf", None))
        if refusal:
            self._report_failure("Open failed", refusal)
            return
        target = self if self._is_blank() else self.app.new_window(mode)
        target._commit_download(prepared, filename)

    def _commit_download(self, prepared: Any, filename: str) -> None:
        """An untitled document named after the download, unsaved until saved."""
        self._loading = True
        try:
            if prepared.mode == "rich":
                self._commit_rich(prepared)
            else:
                self._commit_plain(prepared)
        except Exception:  # noqa: BLE001 - one sentence, the window stays as it was
            self._announce(f"{filename} downloaded, but could not be shown.")
            return
        finally:
            self._loading = False
            self.doc_text.invalidate()
        self.path = None
        self.download_name = filename
        self._set_modified(True)
        self.control.SetInsertionPoint(0)
        self._update_title()
        self._sync_menu_rows()
        self._touch_status()
        try:
            self.control.SetFocus()
        except RuntimeError:
            pass

    # ------------------------------------------------------------------ #
    # Open from Clipboard and drag and drop
    # ------------------------------------------------------------------ #

    def cmd_document_provenance(self) -> None:
        """File > Document Provenance: a KNOBE file's record (``lite_knobe``)."""
        from quill.apps.lite_knobe import show_provenance

        show_provenance(self)

    # Mastodon: QUILL's commands over this window (``lite_mastodon``).
    def cmd_post_to_mastodon(self) -> None:
        """Tools > Share > Post to Mastodon: the selection, or the document."""
        from quill.apps.lite_mastodon import LiteMastodon

        LiteMastodon(self).post_to_mastodon()

    def cmd_mastodon_accounts(self) -> None:
        """Tools > Share > Mastodon Accounts: add, remove, set the default."""
        from quill.apps.lite_mastodon import LiteMastodon

        LiteMastodon(self).manage_mastodon_accounts()

    def cmd_view_mastodon_profile(self) -> None:
        """Tools > Share > View Mastodon Profile: who you are to each other."""
        from quill.apps.lite_mastodon import LiteMastodon

        LiteMastodon(self).view_mastodon_profile()

    def cmd_mastodon_add_user_to_list(self) -> None:
        """Tools > Share > Add a User to a Mastodon List."""
        from quill.apps.lite_mastodon import LiteMastodon

        LiteMastodon(self).mastodon_add_user_to_list()

    # The blogs: QUILL's commands over this window (``lite_blogs``).
    def cmd_publish_to_writefreely(self) -> None:
        """Tools > Share > Publish to WriteFreely: this document, to a blog or Drafts."""
        from quill.apps.lite_blogs import LiteBlogs

        LiteBlogs(self).publish_to_writefreely()

    def cmd_writefreely_sign_out(self) -> None:
        """Tools > Share > Sign Out of WriteFreely: end the sign-in there and here."""
        from quill.apps.lite_blogs import LiteBlogs

        LiteBlogs(self).writefreely_sign_out()

    def cmd_publish_to_micropub(self) -> None:
        """Tools > Share > Publish to Micro.blog or Micropub: posted, or as a draft."""
        from quill.apps.lite_blogs import LiteBlogs

        LiteBlogs(self).publish_to_micropub()

    def cmd_micropub_sign_out(self) -> None:
        """Tools > Share > Sign Out of Micro.blog or Micropub: forget the token here."""
        from quill.apps.lite_blogs import LiteBlogs

        LiteBlogs(self).micropub_sign_out()

    def cmd_publish_to_ghost(self) -> None:
        """Tools > Share > Publish to Ghost: published, or as a draft."""
        from quill.apps.lite_blogs import LiteBlogs

        LiteBlogs(self).publish_to_ghost()

    def cmd_ghost_sign_out(self) -> None:
        """Tools > Share > Sign Out of Ghost: forget the key here."""
        from quill.apps.lite_blogs import LiteBlogs

        LiteBlogs(self).ghost_sign_out()

    def cmd_open_from_clipboard(self) -> None:
        """Open what the clipboard holds: files, a path, or a link."""
        from quill.core.open_sources import FILES, NOTHING_TO_OPEN, URL, clipboard_sentence
        from quill.ui.open_sources_ui import read_clipboard

        found = read_clipboard()
        if found.kind == FILES:
            self._open_paths(found.paths)
            sentence = clipboard_sentence(len(found.paths), found.skipped)
            if sentence:
                self._announce(sentence)
        elif found.kind == URL:
            self._open_link(found.url)
        else:
            self._announce(NOTHING_TO_OPEN)

    def _open_paths(self, paths: Sequence[Path]) -> None:
        for index, path in enumerate(paths):
            # As Open does: only the first file may claim this window, and only
            # if it is empty.
            reuse = self if index == 0 and self._is_blank() else None
            self.app.open_path(path, reuse=reuse)

    def _open_dropped_files(self, names: Sequence[str]) -> None:
        from quill.core.open_sources import dropped_sentence

        paths = [Path(name) for name in names]
        files = [path for path in paths if path.is_file()]
        self._open_paths(files)
        self._announce(dropped_sentence(len(files), len(paths) - len(files)))

    def _install_file_drop(self) -> None:
        from quill.ui.open_sources_ui import install_file_drop

        install_file_drop(self, self.control, self._open_dropped_files)

    # ------------------------------------------------------------------ #
    # Reopen with Encoding
    # ------------------------------------------------------------------ #

    def _can_reopen_with_encoding(self) -> bool:
        from quill.apps.lite_window_pdf import is_read_only_source

        # A PDF's bytes are not text in any code page; its text came from a reader.
        if is_read_only_source(self.path):
            return False
        return self.path is not None and Path(self.path).is_file()

    def reopen_with_encoding(self, codec: str) -> None:
        """Read the open file again from disk as *codec*, strictly."""
        from quill.core.text_decoding import decode_as, reopen_mismatch_sentence, reopened_sentence
        from quill.ui.dialog_contract import show_message_box

        if not codec or self.path is None:
            return
        if self.modified:
            answer = show_message_box(
                "Reopening discards your unsaved changes to this document. Reopen anyway?",
                "Reopen with Encoding",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                self,
            )
            if answer != wx.YES:
                self._announce("Reopen cancelled")
                return
        try:
            decoded = decode_as(Path(self.path).read_bytes(), codec)
        except UnicodeDecodeError:
            self._announce(reopen_mismatch_sentence(codec))
            return
        except (OSError, LookupError):
            self._announce(f"Could not read {Path(self.path).name} again.")
            return
        # The newline rule is the reader's own, so a reopen and an open agree.
        raw_text = decoded.text
        newline = "\r\n" if "\r\n" in raw_text else ("\r" if "\r" in raw_text else "\n")
        text = decoded.text.replace("\r\n", "\n").replace("\r", "\n")
        from quill.ui.document_task_target import replace_lite_document

        replace_lite_document(self)
        caret = self.control.GetInsertionPoint()
        self._loading = True
        try:
            self.control.ChangeValue(text)
        finally:
            self._loading = False
            self.doc_text.invalidate()
        self.encoding, self.newline = decoded.encoding, newline
        self.control.SetInsertionPoint(max(0, min(caret, self.control.GetLastPosition())))
        self._set_modified(False)
        self._remember_disk_baseline()
        self._update_title()
        self._touch_status()
        self._announce(reopened_sentence(decoded.encoding))

    # ------------------------------------------------------------------ #
    # Never overwrite an unseen change
    # ------------------------------------------------------------------ #

    def _remember_disk_baseline(self) -> None:
        """Note the file on disk as this window last saw it (open, save, reopen)."""
        from quill.core.external_change import FileSnapshot

        self._disk_baseline = FileSnapshot.of(self.path) if self.path is not None else None

    def _confirm_unseen_disk_change(self, destination: Path) -> bool:
        """True when Save may write *destination*; asks if it changed on disk."""
        from quill.core.external_change import changed_since
        from quill.core.lite import APP_NAME
        from quill.ui.save_conflict_dialog import OVERWRITE, RELOAD, SAVE_AS, ask_save_conflict

        if self.path is None or Path(destination) != Path(self.path):
            return True
        if changed_since(getattr(self, "_disk_baseline", None), destination) is None:
            return True
        answer = ask_save_conflict(self, Path(destination).name, app_name=APP_NAME)
        if answer == OVERWRITE:
            return True
        if answer == RELOAD:
            path = Path(self.path)
            if self.load(path):
                self._announce(f"Reloaded {path.name} from disk.")
        elif answer == SAVE_AS:
            self.cmd_save_as()
        else:
            self._announce("Save cancelled")
        return False

    # ------------------------------------------------------------------ #
    # A project task changed files on disk (code.md 5.4)
    # ------------------------------------------------------------------ #

    def _reload_agent_changed(self, paths: Sequence[Path]) -> None:
        """Reload every open plain-text window a turn changed, cursor kept, in one line.

        Called by the shared project task (quill/ui/project_task_commands.py).
        A window with unsaved edits, or in rich text, is left alone and named:
        overwriting someone's typing is worse than a stale view.

        The document keeps its own encoding, byte order mark and line endings
        (#3233). This read the file as UTF-8 and nothing else: a UTF-8 file
        with a mark came back with the mark as its first *character*, and the
        next save wrote two; a Windows-1252 or UTF-16 file was never reloaded
        at all; and a lone carriage return was left in the text. The bytes are
        now read the way Open reads them, and what the document is saved as
        stays what the person opened it as.
        """
        from quill.core.ai import project_task_words as words
        from quill.core.text_decoding import decode_keeping
        from quill.ui.richedit_editing import RICH

        wanted = {Path(p).resolve() for p in paths}
        updated: list[str] = []
        kept: list[str] = []
        for frame in list(getattr(self.app, "frames", [])):
            path = getattr(frame, "path", None)
            if path is None or Path(path).resolve() not in wanted:
                continue
            name = Path(path).name
            if frame.modified or getattr(frame.editor, "mode", None) == RICH:
                kept.append(name)
                continue
            try:
                raw = Path(path).read_bytes()
            except OSError:
                kept.append(name)
                continue
            decoded = decode_keeping(raw, str(getattr(frame, "encoding", "") or "utf-8"))
            text = decoded.text.replace("\r\n", "\n").replace("\r", "\n")
            caret = frame.control.GetInsertionPoint()
            frame._loading = True
            try:
                frame.control.ChangeValue(text)
            finally:
                frame._loading = False
                frame.doc_text.invalidate()
            # In the control's own units: its last position, not ``len(text)``.
            frame.control.SetInsertionPoint(max(0, min(caret, frame.control.GetLastPosition())))
            frame._set_modified(False)
            frame._remember_disk_baseline()
            updated.append(name)
        said = words.files_reloaded(updated, kept)
        if said:
            self._announce(said)


def download_refusal(filename: str, found: Any) -> str:
    """Why a downloaded PDF cannot open as it is, or ``""`` when it can.

    The checks File > Open makes (lite_window_pdf.pdf_ready_to_commit), with
    the advice changed for a file that is not on disk: a password or an OCR
    read needs File > Open on a saved copy.
    """
    if found is None:
        return ""
    if getattr(found, "needs_password", False):
        return (
            f"Could not open {filename}: it is protected by a password. Save it, then "
            "open it with File > Open to unlock it."
        )
    if getattr(found, "refused", False):
        reason = str(getattr(found, "text", "") or "").strip().strip("()").strip()
        return f"Could not open {filename}." + (f"\n\n{reason}" if reason else "")
    if getattr(found, "looks_scanned", False) and not getattr(found, "has_text", False):
        return (
            f"Nothing opened. {filename} is a scanned PDF with no text. Save it, then open "
            "it with File > Open to read it with OCR."
        )
    return ""
