"""Check Last Recording: did QUILL Capture record what it was set up to record?

Recording > Check Last Recording (Ctrl+Shift+F5) opens one window about the
last file saved, a recording or a rehearsal. Everything in it is worked out
on this computer:

* the check saved beside the file when it was made (streams, length, decoding,
  sound levels, black stretches; :mod:`quill.core.demo_recording_verify`);
* a few **moments** of the picture, taken from the file with FFmpeg into a
  private folder that is deleted when the window closes, each marked blank or
  read with Windows OCR, the local engine QUILL Scan uses;
* **Words to look for**: what you expect on screen, found or not, and when.

**Ask About This Moment** (Ctrl+F5, also AI > Ask About a Moment) is the one
part that can send anything, and it follows QUILL Scan's Ask About This Page
exactly: the chosen frame as a new metadata-free PNG, one typed question, and
the shared approval (:func:`quill.ui.reviewed_picture_alt.approve_picture_request`)
that names the route (the signed-in ChatGPT plan, or the own-key provider),
model, endpoint and the picture's SHA-256 before anything is sent. The
signed-in ChatGPT plan works here, through the shared plan route
(:mod:`quill.core.ai.plan_pictures`); no API key is needed on it. Safe Mode
and AI turned off send nothing. The recording is never changed, and nothing
from this window is saved.
"""

from __future__ import annotations

import logging
import shutil
import threading
import uuid
from pathlib import Path

import wx

from quill.core.capture_review import (
    Moment,
    find_terms,
    frame_command,
    is_blank,
    load_verification,
    moment_label,
    moment_times,
    report_lines,
    spoken_time,
    terms_from,
)
from quill.core.paths import app_data_dir
from quill.ui.dialog_contract import (
    apply_modal_ids,
    bind_close_button,
    set_accessible_name,
    show_modal_dialog,
)
from quill.ui.dpi import dip_size

_log = logging.getLogger(__name__)

TITLE = "Check Last Recording"
NO_FILE = "There is no saved recording or rehearsal to check yet. Record or rehearse first."
BUSY = "Finish and save the recording before checking it."
NO_PICTURE = "This recording has no picture, so there is no moment to ask about."
UNAVAILABLE = "Questions about a moment are unavailable in Safe Mode or when AI is off."
NO_ROUTE = (
    "Sign in to My ChatGPT plan and choose a picture-capable model, or choose a "
    "picture-capable model under My own key with a billing-enabled API key. Both are "
    "in AI, Choose Your AI. Nothing was sent."
)


def _review_folder() -> Path:
    return app_data_dir() / "capture-review"


def read_moments(video: Path, duration: float, folder: Path, stop: threading.Event) -> list[Moment]:
    """Take and read the moments of *video* into *folder*. Off the UI thread."""
    from quill.core.speech.ffmpeg import find_ffmpeg
    from quill.stability.safe_subprocess import run_subprocess_safely

    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        return [Moment(0.0, Path(), problem="FFmpeg was not found, so no picture was read")]
    folder.mkdir(parents=True, exist_ok=True)
    moments = []
    ocr_failed = False
    for number, seconds in enumerate(moment_times(duration), start=1):
        if stop.is_set():
            break
        picture = folder / f"moment-{number}.png"
        try:
            run_subprocess_safely(
                frame_command(ffmpeg, video, seconds, picture),
                timeout_seconds=60,
                # An empty stdin, piped: a windowed app has no console to inherit.
                input="",
            )
        except Exception:  # noqa: BLE001 - one unreadable moment is reported, not fatal
            pass
        if not picture.is_file():
            moments.append(Moment(seconds, picture, problem="no picture could be taken"))
            continue
        try:
            blank = is_blank(picture)
        except Exception:  # noqa: BLE001 - an unreadable frame is reported, not fatal
            moments.append(Moment(seconds, picture, problem="the picture could not be read"))
            continue
        text = ""
        if not blank and not ocr_failed:
            try:
                from quill.io.ocr import ocr_image

                text = str(ocr_image(picture).text or "").strip()
            except Exception:  # noqa: BLE001 - OCR is a help, never a requirement
                _log.warning("Capture review: Windows OCR is unavailable", exc_info=True)
                ocr_failed = True
        unread = ocr_failed and not blank
        moments.append(Moment(seconds, picture, text=text, blank=blank, unread=unread))
    return moments


class RecordingReviewDialog(wx.Dialog):
    """The check, the moments, the words looked for, and one question at a time."""

    def __init__(self, host, video: Path, *, ask_first: bool = False):
        super().__init__(
            host._dialog_parent(),
            title=f"{TITLE}: {video.name}",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.host, self.video = host, video
        self.closed = threading.Event()
        self.pending = False
        self.ask_first = ask_first
        self.verification = load_verification(video)
        self.moments: list[Moment] = []
        self.found: dict[str, list[float]] = {}
        self.folder = _review_folder() / uuid.uuid4().hex
        width = dip_size(self, 520, 0).GetWidth()
        layout = wx.BoxSizer(wx.VERTICAL)
        intro = wx.StaticText(
            self,
            label="Capture checks the saved file and reads a few moments of its picture on "
            "this computer. Nothing is sent unless you ask about a moment and approve it.",
        )
        intro.Wrap(width)
        layout.Add(intro, 0, wx.ALL, 8)

        layout.Add(wx.StaticText(self, label="&Result"), 0, wx.LEFT | wx.TOP, 4)
        self.result = wx.TextCtrl(
            self, style=wx.TE_MULTILINE | wx.TE_READONLY, size=dip_size(self, 520, 150)
        )
        set_accessible_name(self.result, "Result")
        self.result.SetHelpText(
            "What the check found: the file's streams, length and sound, how many moments "
            "of the picture were blank, and which of your words were found and when."
        )
        layout.Add(self.result, 1, wx.EXPAND | wx.ALL, 4)

        layout.Add(
            wx.StaticText(self, label="Words to look &for, separated by commas"),
            0,
            wx.LEFT | wx.TOP,
            4,
        )
        self.terms = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER)
        set_accessible_name(self.terms, "Words to look for, separated by commas")
        self.terms.SetHelpText(
            "Type words you expect to see on screen, such as a window's name or a button, "
            "separated by commas. Then choose Look. Capture says at which moments each one "
            "was read. A word never found suggests the picture is not what you meant."
        )
        self.terms.Bind(wx.EVT_TEXT_ENTER, self.look)
        layout.Add(self.terms, 0, wx.EXPAND | wx.ALL, 4)
        self.look_btn = wx.Button(self, label="&Look")
        self.look_btn.SetHelpText("Look for the words you typed in the moments already read.")
        self.look_btn.Bind(wx.EVT_BUTTON, self.look)
        layout.Add(self.look_btn, 0, wx.ALL, 4)

        layout.Add(wx.StaticText(self, label="&Moments"), 0, wx.LEFT | wx.TOP, 4)
        self.list = wx.ListBox(self, size=dip_size(self, 520, 110))
        set_accessible_name(self.list, "Moments")
        self.list.SetHelpText(
            "Evenly spaced moments of the recording: the time, then whether the picture "
            "was blank or how many words were read. Choose one to ask about it."
        )
        layout.Add(self.list, 0, wx.EXPAND | wx.ALL, 4)

        layout.Add(
            wx.StaticText(self, label="&Question about the selected moment"),
            0,
            wx.LEFT | wx.TOP,
            4,
        )
        self.question = wx.TextCtrl(self, style=wx.TE_MULTILINE, size=dip_size(self, 520, 60))
        from quill.core.ai.app_requests import CAPTURE_QUESTION_CHARS

        self.question.SetMaxLength(CAPTURE_QUESTION_CHARS)
        set_accessible_name(self.question, "Question about the selected moment")
        self.question.SetHelpText(
            "Type what you want to know about the selected moment, for example whether "
            "the editor is visible or what the dialog says. Then choose Ask About This Moment."
        )
        layout.Add(self.question, 0, wx.EXPAND | wx.ALL, 4)
        self.ask = wx.Button(self, label="&Ask About This Moment...")
        self.ask.SetHelpText(
            "Review one request before it is sent: the provider, model, endpoint, the "
            "picture's fingerprint and your question. Use your ChatGPT plan or your own AI key."
        )
        self.ask.Bind(wx.EVT_BUTTON, self.send)
        layout.Add(self.ask, 0, wx.ALL, 4)

        layout.Add(wx.StaticText(self, label="A&nswer"), 0, wx.LEFT | wx.TOP, 4)
        self.answer = wx.TextCtrl(
            self, style=wx.TE_MULTILINE | wx.TE_READONLY, size=dip_size(self, 520, 110)
        )
        set_accessible_name(self.answer, "Answer")
        self.answer.SetHelpText(
            "The provider's answer about the moment. It can be wrong; the moment itself "
            "is the better witness. It is not saved."
        )
        layout.Add(self.answer, 1, wx.EXPAND | wx.ALL, 4)

        self.copy = wx.Button(self, label="&Copy Report")
        self.copy.SetHelpText("Put the result, and any answer, on the clipboard.")
        self.copy.Bind(wx.EVT_BUTTON, self.copy_report)
        layout.Add(self.copy, 0, wx.ALL, 4)
        close = wx.Button(self, wx.ID_CANCEL, "Close")
        close.SetHelpText(
            "Close. The recording stays as it was; the moments read for this check are "
            "deleted and the answer is not kept."
        )
        bind_close_button(self, close, modeless=False)
        layout.Add(close, 0, wx.ALL, 4)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        self.SetSizerAndFit(layout)
        self.show_report()
        # Ask About a Moment lands on the question; the check itself on Result.
        # Focus is placed once, here, never later when the reading finishes.
        (self.question if ask_first else self.result).SetFocus()
        self.read()

    # -- reading ----------------------------------------------------------------- #

    def read(self):
        """Take and read the moments, off the UI thread, when the file has a picture."""
        verification = self.verification or {}
        has_picture = any(
            str(check.get("name", "")).startswith("One video stream") and check.get("passed")
            for check in verification.get("checks", []) or []
            if isinstance(check, dict)
        )
        duration = float(verification.get("duration_seconds", 0) or 0)
        if not has_picture or duration <= 0:
            self.ask.Disable()
            if self.ask_first:
                self.result.SetFocus()
                wx.CallAfter(self.host._announce, NO_PICTURE)
            return
        # After the window is shown, so its title and focus do not cut this off.
        wx.CallAfter(self.host._announce, "Reading moments of the picture.")
        stop, folder, video = self.closed, self.folder, self.video

        def work(**_kwargs):
            return read_moments(video, duration, folder, stop)

        def done(_op, result):
            wx.CallAfter(self.moments_read, result if isinstance(result, list) else [])

        self.host._task_manager.submit(
            "capture-review-moments", work, on_success=done, on_failure=lambda _o, _e: done(_o, [])
        )

    def moments_read(self, moments):
        if self.closed.is_set() or not self:
            return
        self.moments = moments
        self.list.Set([moment_label(m) for m in moments])
        if moments:
            self.list.SetSelection(0)
        self.look()
        good = [m for m in moments if not m.problem]
        if not good:
            reason = next((m.problem for m in moments if m.problem), "")
            self.host._announce(
                f"No moment of the picture could be read: {reason}."
                if reason
                else "No moment of the picture could be read."
            )
            return
        count = len(good)
        unread = (
            " Windows text recognition is not available, so no words were read."
            if any(m.unread for m in moments)
            else ""
        )
        self.host._announce(
            f"{count} moment{'s' if count != 1 else ''} read.{unread} The result is updated."
        )

    def show_report(self):
        lines = report_lines(self.verification, self.moments, self.found)
        # Keep the reader's place: ChangeValue would put the caret back at the start.
        place = self.result.GetInsertionPoint()
        self.result.ChangeValue("\n".join(lines))
        self.result.SetInsertionPoint(min(place, self.result.GetLastPosition()))

    def look(self, _event=None):
        terms = terms_from(self.terms.GetValue())
        self.found = find_terms(terms, self.moments) if self.moments else {}
        self.show_report()
        if _event is not None:
            missing = [t for t, times in self.found.items() if not times]
            if not terms:
                self.host._announce("Type a word or two to look for first.")
            elif not self.moments:
                self.host._announce("No moments have been read yet.")
            elif missing:
                self.host._announce(f"Not found: {', '.join(missing)}.")
            else:
                self.host._announce("Every word was found.")

    def facts(self):
        """What Ask may be told: results only, never the picture or the screen's text."""
        verification = self.verification or {}
        return {
            "state": str(verification.get("state", "") or ""),
            "checks": [c for c in verification.get("checks", []) or [] if isinstance(c, dict)],
            "moments": len(self.moments),
            "blank_moments": sum(1 for m in self.moments if m.blank),
            "found": {t: [spoken_time(s) for s in times] for t, times in self.found.items()},
        }

    # -- asking ------------------------------------------------------------------ #

    def selected_moment(self) -> Moment | None:
        index = self.list.GetSelection()
        if index == wx.NOT_FOUND or not (0 <= index < len(self.moments)):
            return None
        moment = self.moments[index]
        return None if moment.problem or not moment.picture.is_file() else moment

    def send(self, _event=None):
        from quill.core.ai.app_requests import capture_moment_question
        from quill.core.ai.reviewed_picture_alt import answer_question
        from quill.core.ai.text_only import with_family_instruction
        from quill.io.scanning.alt_text import page_picture
        from quill.ui.reviewed_picture_alt import approve_picture_request

        if self.pending or self.closed.is_set():
            return
        moment = self.selected_moment()
        if moment is None:
            self.host._announce("Choose a moment with a picture first.")
            self.list.SetFocus()
            return
        question = self.question.GetValue().strip()
        if not question:
            self.host._announce("Type a question first.")
            self.question.SetFocus()
            return
        at = spoken_time(moment.seconds)
        try:
            picture, size = page_picture(moment.picture, 0)
        except Exception:  # noqa: BLE001 - say it rather than fail
            self.host._announce("Could not prepare the picture of this moment. Nothing was sent.")
            return
        prompt = with_family_instruction(capture_moment_question(question, at))
        label = f"the moment at {at}, {size[0]} by {size[1]} pixels"
        approval = approve_picture_request(
            self.host, label, picture, prompt, unavailable=UNAVAILABLE, no_route=NO_ROUTE
        )
        if approval is None or self.closed.is_set():
            return
        if self.selected_moment() is not moment:
            self.host._announce("The selected moment changed. Review it again. Nothing was sent.")
            return
        self.list.Disable()
        self.question.SetFocus()
        self.question.SetEditable(False)
        self.ask.Disable()
        self.pending = True
        self.host._announce(f"Asking about the moment at {at}.")

        def deliver(text, message):
            if self.closed.is_set() or not self:
                return
            self.pending = False
            self.question.SetEditable(True)
            self.ask.Enable()
            self.list.Enable()
            if message:
                self.question.SetFocus()
                self.host._announce(message)
                return
            self.answer.ChangeValue(text)
            already = wx.Window.FindFocus() is self.answer
            self.answer.SetFocus()
            self.answer.SetInsertionPoint(0)
            if already or wx.Window.FindFocus() is not self.answer:
                self.host._announce("Answer ready.")

        def work(**_kwargs):
            if self.closed.is_set():
                return ""
            if self.host._safe_mode or not self.host._ai_switched_on():
                raise ValueError(UNAVAILABLE + " Nothing was sent.")
            return answer_question(picture.encoded, approval)

        self.host._task_manager.submit(
            "capture-moment-question",
            work,
            on_success=lambda _op, text: wx.CallAfter(deliver, text, ""),
            on_failure=lambda _op, error: wx.CallAfter(deliver, "", str(error)),
        )

    def copy_report(self, _event=None):
        from quill.ui.say_commands import set_clipboard_text

        text = self.result.GetValue().strip()
        answer = self.answer.GetValue().strip()
        if answer:
            text += "\n\nAnswer about the selected moment (from AI, may be wrong):\n" + answer
        self.host._announce(
            "Report copied." if set_clipboard_text(text) else "Clipboard unavailable."
        )

    def stop(self):
        self.closed.set()
        if self.pending:
            self.pending = False
            self.host._announce("Closed before the answer arrived. Any response will be discarded.")
        folder = self.folder
        root = _review_folder()
        try:
            if folder.parent == root and folder.is_dir() and not folder.is_symlink():
                shutil.rmtree(folder, ignore_errors=True)
        except OSError:
            pass


class CaptureReview:
    """Recording > Check Last Recording, and AI > Ask About a Moment."""

    def _review_last(self, *, ask_first: bool = False) -> None:
        if self._session is not None or self._busy:
            self._announce(BUSY)
            return
        video = self._path
        if video is None or not Path(video).is_file():
            self._announce(NO_FILE)
            return
        dialog = RecordingReviewDialog(self, Path(video), ask_first=ask_first)
        self._capture_review = dialog
        try:
            show_modal_dialog(dialog, TITLE)
        finally:
            self._capture_review_facts = dialog.facts()
            dialog.stop()
            self._capture_review = None
            dialog.Destroy()
