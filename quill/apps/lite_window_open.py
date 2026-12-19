"""Opening a large or networked file without freezing the window (F-05).

The prepare half (:mod:`quill.core.lite.open_prepare`) runs on the app's task
manager; the commit half (``DocumentFileMixin._commit_load``) runs here, on the
UI thread, only if the result is still wanted. Four rules:

* **Busy is said, once, and shown.** "Opening big.txt" is announced and put on
  the status bar's message cell; the title says the same. Nothing announces
  progress per chunk -- there are no chunks, and a listener needs one sentence.
* **The document cannot be typed into while it is empty-and-loading.** It is
  read-only until the commit, because a commit would replace whatever was
  typed. That is the one thing that would lose work here.
* **A stale result is dropped.** Each open bumps a generation; closing the
  window invalidates a ``UiLifetimeToken``. A result for an older generation,
  or for a window being destroyed, is never committed -- closing the opening
  window *is* Cancel, and needs no button of its own.
* **Failure leaves the window as it was and asks what next.** Retry
  re-runs the read (Choose Another File when the file is gone); Close closes
  the empty window. The failure is a box, not a
  status message, for the same reason ``_report_failure`` is: it cost the user
  the thing they asked for.

A PDF comes this way every time (2026-10-15), and twice more when it has to:
once with the password the commit asked for, and once to read its pages with
OCR on this computer when the commit found it scanned. Both are the same
background open, so the same four rules hold -- the window says one thing, is
read-only until the text arrives, and closing it is Cancel. The OCR read says
"Recognizing page 3 of 12" on the status bar's message cell as it goes, and
nothing aloud until it is done.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.lite.open_prepare import PLAIN, PreparedDocument
from quill.core.lite.open_prepare import prepare as prepare_document
from quill.core.pdf_open import PdfOpen, ocr_started_sentence

__all__ = ["DocumentBackgroundOpenMixin", "app_task_manager"]


def app_task_manager(app: Any) -> Any:
    """The app's one task manager, created the first time something needs it.

    Lazily, because most sessions never open a file large enough to need it,
    and a thread pool that is never used still has to be shut down.
    """
    manager = getattr(app, "task_manager", None)
    if manager is None:
        from quill.stability.task_manager import TaskManager

        manager = TaskManager(max_workers=2)
        app.task_manager = manager
    return manager


class DocumentBackgroundOpenMixin:
    """``begin_background_load`` and its two endings. On ``DocumentFrame``."""

    def begin_background_load(
        self, path: Path, *, password: str | None = None, ocr_of: PdfOpen | None = None
    ) -> None:
        """Start reading *path* off the UI thread; commit it when it arrives.

        *password* unlocks a PDF for this one read. *ocr_of* is a scanned PDF's
        first read: its pages are read with on-device OCR instead.
        """
        from quill.apps.lite_window_word import open_mode_for
        from quill.stability.task_manager import UiLifetimeToken

        path = Path(path)
        mode = open_mode_for(self, path)  # a .docx is rich when it can be (2026-10-17)
        try:
            self._check_mode_available(mode)
        except Exception as exc:  # noqa: BLE001 - reported exactly as the sync path does
            from quill.apps.lite_window_failures import report_open_failure

            report_open_failure(self, path, exc)
            return
        self._open_generation = getattr(self, "_open_generation", 0) + 1
        generation = self._open_generation
        previous = getattr(self, "_open_lifetime", None)
        if previous is not None:
            previous.invalidate()
        self._open_lifetime = UiLifetimeToken()
        self.opening_path = path
        self._set_editable(False)
        message = (
            f"Opening {path.name}" if ocr_of is None else ocr_started_sentence(ocr_of.page_count)
        )
        # The number still leads, as in every Lite title; _update_title will
        # not skip its next write, because the cached title is cleared here.
        self._last_title = None
        self.SetTitle(f"{self.number}: {message}... - {self._app_display_name()}")
        self._set_status_message(message)
        self._announce(message)
        # Listed in Activity while it runs, and as its outcome after (qc.md F-10).
        from quill.core import activity

        # A new open supersedes one still running: its entry ends here, so
        # Activity lists one open per attempt, never two at once (#3237).
        self._close_open_entry()
        # Retry repeats this attempt as it was: the PDF's password and the OCR
        # read travel with it, held only on this window until the open ends.
        self._open_retry = (path, password, ocr_of)
        self._open_progress = activity.LOG.begin(
            activity.Progress(
                operation_id=f"lite-open-{generation}", phase="opening", message=message
            )
        )

        lifetime = self._open_lifetime

        def work(progress_callback: Any = None, **_kwargs: object) -> PreparedDocument:
            if ocr_of is None:
                return prepare_document(path, mode, password=password)
            from quill.core.pdf_open import ocr_pdf_for_open

            found = ocr_pdf_for_open(
                path,
                ocr_of,
                on_progress=lambda _fraction, said: (
                    progress_callback(said) if progress_callback is not None else None
                ),
                # Closing the window is Cancel: stop between pages, not after.
                cancel_requested=lambda: not lifetime.is_alive,
            )
            return PreparedDocument(mode=PLAIN, text=found.text, pdf=found)

        app_task_manager(self.app).submit(
            "lite-open",
            work,
            on_success=lambda _op, prepared: self._finish_background_load(
                generation, path, prepared
            ),
            on_failure=lambda _op, exc: self._fail_background_load(generation, path, exc),
            on_progress=lambda _op, said: self._open_progress_said(generation, str(said)),
            ui_lifetime=self._open_lifetime,
        )

    def _open_progress_said(self, generation: int, message: str) -> None:
        """A page-by-page note from OCR: the message cell, never speech."""
        if self._still_wanted(generation):
            self._set_status_message(message)

    def cancel_background_load(self) -> None:
        """Forget an open in progress. Called as the window closes; idempotent."""
        self._open_generation = getattr(self, "_open_generation", 0) + 1
        # An Import / Convert too, and a Word save's result (lite_window_word).
        for name in ("_open_lifetime", "_import_lifetime", "_word_save_lifetime", "_url_lifetime"):
            token = getattr(self, name, None)
            if token is not None:
                token.invalidate()
        self.opening_path = None
        self._open_retry = None  # a held PDF password goes with the open

    def _still_wanted(self, generation: int) -> bool:
        if generation != getattr(self, "_open_generation", 0):
            return False
        if getattr(self.app, "shutting_down", False):
            return False
        try:
            return bool(self) and not self.IsBeingDeleted()
        except RuntimeError:
            return False

    def _finish_background_load(
        self, generation: int, path: Path, prepared: PreparedDocument
    ) -> None:
        if not self._still_wanted(generation):
            return
        self.opening_path = None
        self._set_editable(True)
        self._set_status_message("")
        self._open_retry = None
        self._close_open_entry()
        # The outcome is kept only once the commit has decided it: a protected,
        # scanned, cancelled or refused file is not "Opened" (#3235).
        committed = self._commit_load(path, prepared)
        self._keep_open_outcome(path, failed=None, opened=committed)
        if committed:
            self.app.refresh_all_menus()
            try:
                self.control.SetFocus()
            except RuntimeError:
                pass
        else:
            self._update_title()

    def _fail_background_load(self, generation: int, path: Path, exc: BaseException) -> None:
        if not self._still_wanted(generation):
            return
        from quill.apps.lite_window_failures import report_open_failure

        self.opening_path = None
        self._set_editable(True)
        self._set_status_message("")
        self._end_open_progress(path, failed=exc)
        self._update_title()
        # FUX-16: plain words, Retry (or Choose Another File when the file is
        # gone), and the error's text behind Copy Details.
        _path, password, ocr_of = getattr(self, "_open_retry", None) or (path, None, None)
        self._open_retry = None
        report_open_failure(
            self,
            path,
            exc,
            retry=lambda: self.begin_background_load(path, password=password, ocr_of=ocr_of),
        )
        if self.path is None and not self.modified and self.opening_path is None:
            # The window was made for this file and still holds nothing: an
            # empty window left behind is a stop a listener has to clear.
            self.Close()

    def _end_open_progress(self, path: Path, *, failed: BaseException | None) -> None:
        """Take the open off Activity's in-progress list and keep its outcome."""
        self._close_open_entry()
        self._keep_open_outcome(path, failed=failed)

    def _close_open_entry(self) -> None:
        """End the running open's Activity entry, if there is one."""
        from quill.core import activity

        progress = getattr(self, "_open_progress", None)
        if progress is not None:
            activity.LOG.end(progress.operation_id)
            self._open_progress = None

    def _keep_open_outcome(
        self, path: Path, *, failed: BaseException | None, opened: bool = True
    ) -> None:
        from quill.ui.outcome_report import keep_outcome

        if failed is None and opened:
            keep_outcome("Open", f"Opened {path.name}.", object_name=path.name, path=path)
        elif failed is None:
            keep_outcome("Open", f"Did not open {path.name}.", object_name=path.name, path=path)
        else:
            keep_outcome(
                "Open",
                f"Could not open {path.name}.",
                object_name=path.name,
                failed=True,
                reason=str(failed),
            )

    # -- small adapters, so the commit and the frame stay in step -------- #

    def _set_editable(self, on: bool) -> None:
        try:
            self.control.SetEditable(on)
        except (AttributeError, RuntimeError):
            pass

    def _cue_error(self) -> None:
        from quill.core.sound_events import SoundEvent

        try:
            self._cue(SoundEvent.ERROR)
        except Exception:  # noqa: BLE001 - a missing tone is not a failure
            pass

    def _app_display_name(self) -> str:
        from quill.core.lite import APP_NAME

        return APP_NAME
