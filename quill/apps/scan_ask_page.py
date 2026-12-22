"""Ask About This Page: one typed question about the selected page picture.

The picture, the consent and the request are the ones alternative text
suggestions use (:mod:`quill.apps.scan_alt_text`): the working page rendered as
a new metadata-free PNG, the shared approval that names the selected provider,
model, endpoint and picture version (``approve_picture_request``), and one
request through the shared reviewed-picture route. Scan adds no transport.

A sensitive card side is refused before a picture is prepared, and again by the
host just before anything could be sent. Safe Mode and AI turned off send
nothing. The answer is read in the dialog, and Copy Answer puts it on the clipboard;
the page, its OCR and its text are never changed.
"""

import os
import sys
import threading

import wx

from quill.apps.scan_alt_text import ScanAltHost
from quill.apps.scan_context import copy_text
from quill.apps.scan_revise import page_is_sensitive
from quill.core.ai.app_requests import SCAN_QUESTION_CHARS, scan_page_question
from quill.core.ai.reviewed_page_inspection import eligible_picture_route
from quill.core.ai.reviewed_picture_alt import answer_question
from quill.core.ai.text_only import with_family_instruction
from quill.io.scanning.alt_text import is_sensitive, page_picture
from quill.stability.safe_mode import should_enable_safe_mode
from quill.ui.dialog_contract import (
    apply_modal_ids,
    bind_close_button,
    set_accessible_name,
    show_modal_dialog,
)
from quill.ui.dpi import dip_size
from quill.ui.reviewed_picture_alt import approve_picture_request, reviewed_plan_route

TITLE = "Ask About This Page"
EXPLAIN_TITLE = "Explain Handwriting, Chart or Diagram"
EXPLAIN_QUESTION = (
    "First transcribe any handwriting, chart labels or diagram labels you can read. "
    "Then explain the content and relationships in plain words. Identify what is "
    "unclear, and do not guess names, numbers or meaning."
)
SENSITIVE = "Questions are off for this sensitive card side. Nothing is sent."
SAFE_MODE = "Page questions are unavailable in Safe Mode. Nothing is sent."
UNAVAILABLE = "Page questions are unavailable in Safe Mode or when AI is off."
NO_ROUTE = "Choose a picture-capable model under My ChatGPT plan or My own key. Nothing was sent."


def sensitive_page(page) -> bool:
    """A paired or marked sensitive side: any page with a side is one."""
    return bool(is_sensitive(page) or page_is_sensitive(page) or getattr(page, "side", ""))


class PageQuestionDialog(wx.Dialog):
    """Type a question, approve one request, read the answer. Nothing else changes."""

    def __init__(
        self,
        parent,
        host,
        label,
        picture,
        number,
        *,
        title=TITLE,
        preset="",
    ):
        super().__init__(
            parent,
            title=f"{title}, page {number}",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.host, self.picture, self.picture_label, self.number = host, picture, label, number
        self.closed = threading.Event()
        self.pending = False
        layout = wx.BoxSizer(wx.VERTICAL)
        intro = wx.StaticText(
            self,
            label="Your question and the picture of this page go to the provider you approve "
            "only after you approve the request. The page and its text are not changed.",
        )
        intro.Wrap(dip_size(self, 480, 0).GetWidth())
        layout.Add(intro, 0, wx.ALL, 8)
        layout.Add(wx.StaticText(self, label="&Question about this page"), 0, wx.ALL, 4)
        self.question = wx.TextCtrl(self, style=wx.TE_MULTILINE, size=dip_size(self, 480, 80))
        self.question.ChangeValue(preset)
        self.question.SetMaxLength(SCAN_QUESTION_CHARS)
        set_accessible_name(self.question, "Question about this page")
        self.question.SetHelpText(
            "Type what you want to know about the page picture, for example what a "
            "stamp says or how a form is laid out. Then choose Ask."
        )
        layout.Add(self.question, 0, wx.EXPAND | wx.ALL, 4)
        self.ask = wx.Button(self, label="&Ask...")
        self.ask.SetHelpText(
            "Review one request before it is sent: the provider, model, endpoint, the "
            "picture's fingerprint and your question. My ChatGPT plan uses your plan "
            "allowance; My own key can incur separate charges."
        )
        self.ask.Bind(wx.EVT_BUTTON, self.send)
        layout.Add(self.ask, 0, wx.ALL, 4)
        layout.Add(wx.StaticText(self, label="A&nswer"), 0, wx.ALL, 4)
        self.answer = wx.TextCtrl(
            self, style=wx.TE_MULTILINE | wx.TE_READONLY, size=dip_size(self, 480, 160)
        )
        set_accessible_name(self.answer, "Answer")
        self.answer.SetHelpText(
            "The provider's answer about this page. Copy Answer puts it on the "
            "clipboard. It is not saved with the page."
        )
        layout.Add(self.answer, 1, wx.EXPAND | wx.ALL, 4)
        # The answer lives only in this dialog: a page has no notes of its own to
        # keep it in, so the way to keep it is one press, not Ctrl+A and Ctrl+C.
        self.copy = wx.Button(self, label="&Copy Answer")
        self.copy.SetHelpText("Put the answer on the clipboard, to paste wherever you like.")
        self.copy.Bind(wx.EVT_BUTTON, self.copy_answer)
        layout.Add(self.copy, 0, wx.ALL, 4)
        close = wx.Button(self, wx.ID_CANCEL, "Close")
        close.SetHelpText(
            "Close. The page stays as it was. The answer is not kept, so copy it first "
            "if you want it."
        )
        bind_close_button(self, close, modeless=False)
        layout.Add(close, 0, wx.ALL, 4)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        self.SetSizerAndFit(layout)
        self.question.SetFocus()

    def send(self, _event=None):
        question = self.question.GetValue().strip()
        if not question:
            self.host._announce("Type a question first.")
            self.question.SetFocus()
            return
        prompt = with_family_instruction(scan_page_question(question))
        picture = self.picture
        approval = approve_picture_request(
            self.host,
            self.picture_label,
            picture,
            prompt,
            unavailable=UNAVAILABLE,
            no_route=NO_ROUTE,
        )
        if approval is None:
            return
        # Focus waits on the question, not on the empty answer: when the answer
        # arrives, moving focus to it is a real focus change, and that is what
        # makes the screen reader read it. The question is made read-only rather
        # than disabled, and focus is put there before Ask is disabled, or
        # Windows picks where it goes.
        self.question.SetFocus()
        self.question.SetEditable(False)
        self.ask.Disable()
        self.pending = True
        self.host._announce(f"Asking about page {self.number}.")

        def deliver(text, message):
            if self.closed.is_set() or not self:
                return
            self.pending = False
            self.question.SetEditable(True)
            self.ask.Enable()
            if message:
                self.question.SetFocus()
                self.host._announce(message)
                return
            self.answer.ChangeValue(text)
            self.show_answer()

        def work(**_kwargs):
            if self.closed.is_set():
                return ""
            return answer_question(picture.encoded, approval)

        self.host._task_manager.submit(
            "scan-page-question",
            work,
            on_success=lambda _op, text: deliver(text, ""),
            on_failure=lambda _op, error: deliver("", str(error)),
        )

    def show_answer(self):
        """Move focus to the answer so it is read; say so when focus cannot move.

        Focus already in the answer box (Tab while waiting), or this dialog no
        longer in front, means no focus change and so nothing read: only then
        does Scan speak, and only to say the answer is there.
        """
        already = wx.Window.FindFocus() is self.answer
        self.answer.SetFocus()
        self.answer.SetInsertionPoint(0)
        if already or wx.Window.FindFocus() is not self.answer:
            self.host._announce("Answer ready.")

    def copy_answer(self, _event=None):
        text = self.answer.GetValue().strip()
        if not text:
            self.host._announce("There is no answer yet. Type a question and choose Ask.")
        elif copy_text(text):
            self.host._announce("Answer copied.")
        else:
            self.host._announce("Clipboard unavailable.")

    def stop(self):
        self.closed.set()
        if self.pending:
            self.pending = False
            self.host._announce(
                "Closed before the answer arrived. The request was already sent; "
                "its answer is discarded."
            )


class ScanAskPage:
    def ask_page_states(self):
        # Enabled whatever the page is, so Ctrl+F5 can say why a page cannot be
        # asked about. It dims only while no AI is chosen and signed in
        # (``ScanAiFeaturesMixin.ai_action_states``), as every AI action does,
        # and its key still answers then (``AppAiMixin._app_ai_dimmed_key``).
        return {"ask_page": True}

    def ask_page_unavailable(self):
        """Why the selected page cannot be asked about now, or "" when it can."""
        page = self.current
        if page is None:
            return "Select a page first."
        if sensitive_page(page):
            return SENSITIVE
        if should_enable_safe_mode(sys.argv[1:], os.environ):
            return SAFE_MODE
        # Before a question is typed, not after: is there a key that can read a picture?
        host = ScanAltHost(self, False)
        route = eligible_picture_route(host._ai_service(), safe_mode=False, ai_enabled=True)
        return "" if route is not None or reviewed_plan_route(host) is not None else NO_ROUTE

    def cmd_scan_ask_page(self):
        """Ask About This Page (Ctrl+F5): every route to the command lands here."""
        self.start_page_question(TITLE)

    def cmd_scan_explain_page(self):
        """Explain handwriting, a chart or a diagram from one approved picture."""
        self.start_page_question(EXPLAIN_TITLE, EXPLAIN_QUESTION)

    def start_page_question(self, title=TITLE, preset=""):
        """Prepare the current page once, then open the picture-question review."""
        reason = (
            "Wait for the current operation to finish."
            if self.busy
            else self.ask_page_unavailable()
        )
        if reason:
            self.say(reason)
            return
        page = self.current
        source, turns = page.working_source, page.turns
        number = next(i for i, p in enumerate(self.pages, 1) if p is page)
        self.busy = True
        self.say(f"Preparing page {number} image for your question.")

        def ready(result):
            self.busy = False
            changed = page.working_source != source or page.turns != turns
            if result.exception() or self.current is not page or changed:
                self.say(
                    "Could not prepare the page image."
                    if result.exception()
                    else "Page changed. Choose Ask About This Page again."
                )
                return
            self.update()
            self.question_page(
                page,
                number,
                *result.result(),
                title=title,
                preset=preset,
            )

        self.worker(lambda: page_picture(source, turns), ready)

    def question_page(self, page, number, picture, size, *, title=TITLE, preset=""):
        label = f"page {number} working image, {size[0]} by {size[1]} pixels"
        host = ScanAltHost(self, sensitive_page(page))
        with PageQuestionDialog(
            self,
            host,
            label,
            picture,
            number,
            title=title,
            preset=preset,
        ) as dialog:
            try:
                show_modal_dialog(dialog, title)
            finally:
                dialog.stop()
