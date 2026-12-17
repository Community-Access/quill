"""Shared, version-bound local alternative text review for a prepared picture."""

import threading
from pathlib import Path

import wx

from quill.core.ai.reviewed_picture_alt import (
    DECORATIVE_NOTE,
    LENGTHS,
    PURPOSE_KEY,
    PURPOSE_SETTLE_MS,
    PURPOSES,
    AltRequest,
    alt_prompt,
    is_decorative,
    known_purpose,
    suggest_drafts,
)
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, set_accessible_name
from quill.ui.dpi import dip_size

UNAVAILABLE = "Image suggestions are unavailable in Safe Mode or when AI is off."
NO_ROUTE = (
    "Suggestions need an AI that can see pictures: sign in to My ChatGPT plan and "
    "choose a picture-capable model, or add your own AI key, with billing turned on, "
    "under My own key. Both are in AI, Choose Your AI. QUILL's free AI does not "
    "describe pictures. You can still write the text yourself; it works offline."
)


def reviewed_plan_route(host):
    """The signed-in ChatGPT plan route for this host's next picture, or None.

    The default for every host of :func:`approve_picture_request`, so an app
    gains the plan by hosting the shared approval rather than by writing its own
    route (QUILL Capture and Quill Converter did not, until 3.2 and this move).
    A host may still define ``_reviewed_plan_route`` to narrow it further.
    """
    from quill.core.ai.plan_pictures import plan_picture_route

    if host._safe_mode or not host._ai_switched_on():
        return None
    return plan_picture_route(host._ai_service())


def _explain(host, message, title):
    """Say why nothing can be sent, in a dialog the person must close.

    A spoken sentence alone was easy to miss (2026-12-08): pressing Suggest with
    no key seemed to do nothing at all.
    """
    host._show_message_box(message, title, wx.OK | wx.ICON_INFORMATION)


def approve_picture_request(
    host, label, picture, prompt, *, unavailable=UNAVAILABLE, no_route=NO_ROUTE
):
    """Ask once to send these exact picture bytes and this prompt. Nothing is sent here.

    Returns the approval bound to the picture version, the route (the signed-in
    ChatGPT plan, or an own-key provider), endpoint and model that were named in
    the question, or None: Safe Mode, AI off, no picture-capable plan or own-key
    connection, an answer other than Yes, or a connection that changed while the
    question was open.
    """
    from quill.core.ai.own_key import provider_name
    from quill.core.ai.reviewed_page_inspection import eligible_picture_route

    if host._safe_mode or not host._ai_switched_on():
        _explain(host, unavailable, "Suggestions are off")
        return None

    def current_route():
        return eligible_picture_route(
            host._ai_service(),
            safe_mode=host._safe_mode,
            ai_enabled=host._ai_switched_on(),
        )

    plan_route = getattr(host, "_reviewed_plan_route", None)
    if not callable(plan_route):

        def plan_route():
            return reviewed_plan_route(host)

    plan = plan_route()
    if plan is not None:
        question = (
            f"Send the reviewed PNG pixels of {label} to OpenAI on your ChatGPT plan?\n"
            f"Account: {plan.account_label}\nImage SHA-256: {picture.version}\n"
            f"Model: {plan.model}\nEndpoint: {plan.endpoint}\n\n"
            "This counts toward your plan usage. No API key is used.\n\n"
            "Instructions and context included:\n" + prompt
        )
        confirmed = host._show_message_box(
            question, "Approve one image request", wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION
        )
        if confirmed not in (wx.YES, wx.ID_YES) or plan_route() != plan:
            return None
        return AltRequest(
            "chatgpt",
            plan.endpoint,
            plan.model,
            picture.version,
            prompt,
            plan_send=lambda pixels: plan.send(pixels, prompt, plan_route),
        )
    route = current_route()
    if route is None:
        _explain(
            host,
            getattr(host, "_reviewed_picture_no_route", no_route),
            "Choose an AI for pictures",
        )
        return None
    provider, endpoint, model = route.provider, route.host, route.model
    question = (
        f"Send the reviewed PNG pixels of {label} to {provider_name(provider)}?\n"
        f"Image SHA-256: {picture.version}\nModel: {model}\nEndpoint: {endpoint}\n\n"
        "This requires a billing-enabled API key. Usage may incur charges separately "
        "from a chat subscription.\n\nInstructions and context included:\n" + prompt
    )
    # A host that asks its own way (QUILL Scan: with a "don't ask again" box).
    ask_own = getattr(host, "_confirm_ai_send", None)
    if callable(ask_own):
        confirmed = wx.YES if ask_own(question, "Approve one image request") else wx.NO
    else:
        confirmed = host._show_message_box(
            question, "Approve one image request", wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION
        )
    if (
        confirmed not in (wx.YES, wx.ID_YES)
        or host._safe_mode
        or not host._ai_switched_on()
        or current_route() != route
    ):
        return None
    return AltRequest(provider, endpoint, model, picture.version, prompt)


class PictureAltDialog(wx.Dialog):
    def __init__(self, parent, host, label, picture, drafts):
        super().__init__(
            parent,
            title=f"Alternative text — {label}",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.host = host
        self.picture = picture
        self.picture_label = label
        self.drafts = drafts
        self.proposals = {}
        self.closed = threading.Event()
        self.suggest_allowed = True  # a host may forbid sending (Scan: a sensitive card)
        self._proposed_for = ""  # the purpose the AI drafts were written for
        self._settle = None
        layout = wx.BoxSizer(wx.VERTICAL)

        def add(control):
            layout.Add(control, 0, wx.EXPAND | wx.ALL, 4)

        layout.Add(wx.StaticText(self, label="&Purpose of the picture"), 0, wx.ALL, 4)
        self.purpose = wx.Choice(self, choices=list(PURPOSES))
        set_accessible_name(self.purpose, "Purpose of the picture")
        self.purpose.SetHelpText(
            "Why the picture is there. Informative: it shows something. Decorative: it adds "
            "nothing, so its alternative text is empty and it is never sent to AI; your "
            "words are kept in case you change your mind. Functional: a link or button, "
            "described by what it does. Image of text: its words, exactly. Complex: a chart, "
            "diagram or map, with a long description."
        )
        add(self.purpose)
        # The purpose chosen last time for this picture, kept beside its words.
        self.purpose.SetStringSelection(known_purpose(drafts.get(PURPOSE_KEY)))
        self._settled = self.purpose.GetStringSelection()
        self.note = wx.StaticText(self, label=DECORATIVE_NOTE)
        self.note.Wrap(self.FromDIP(620))  # sized in, then hidden: no squeeze when shown
        add(self.note)
        layout.Add(
            wx.StaticText(self, label="Nearby &context or intended use (optional)"), 0, wx.ALL, 4
        )
        # Several lines: this is the prompt, and a sentence of context is common.
        self.context = wx.TextCtrl(self, style=wx.TE_MULTILINE, size=dip_size(self, 640, 60))
        set_accessible_name(self.context, "Nearby context or intended use")
        self.context.SetHelpText(
            "Optional nearby words help tailor suggestions to the intended use."
        )
        add(self.context)
        layout.Add(wx.StaticText(self, label="Description &length"), 0, wx.ALL, 4)
        self.length = wx.Choice(self, choices=list(LENGTHS))
        set_accessible_name(self.length, "Description length")
        self.length.SetHelpText(
            "Concise is a phrase; Short, one sentence; Medium, two or three sentences; "
            "Long, a full description for a complex picture. Each length keeps its own "
            "words. Short is the default."
        )
        add(self.length)
        self.length.SetSelection(1)
        # The order of the job, which is also the Tab order (2026-12-08, Jeff):
        # what you want described, then ask, then read the draft, then keep your
        # reviewed words, then save. Suggest used to come after both text boxes,
        # so the AI draft was reached before there could be one.
        self.purpose.Bind(wx.EVT_CHOICE, self._on_purpose)
        self.context.Bind(wx.EVT_TEXT, self._clear_proposals)
        self.suggest = wx.Button(self, label="&Suggest alt text...")
        self.suggest.Bind(wx.EVT_BUTTON, self._suggest)
        layout.Add(self.suggest, 0, wx.ALL, 4)
        # One box (QUILL Scan final testing, 2026-12-09): a suggestion lands here
        # to be read and changed, instead of in a second, read-only "AI draft"
        # box that was empty without a key and had to be copied across by hand.
        layout.Add(wx.StaticText(self, label="Alternative &text"), 0, wx.ALL, 4)
        self.text = wx.TextCtrl(self, style=wx.TE_MULTILINE, size=dip_size(self, 640, 160))
        set_accessible_name(self.text, "Alternative text")
        layout.Add(self.text, 1, wx.EXPAND | wx.ALL, 4)  # grows with the window
        self.text.ChangeValue(drafts.get("Short", ""))
        self.length.Bind(wx.EVT_CHOICE, self._change_length)
        self.text.Bind(wx.EVT_TEXT, self._remember)
        save = wx.Button(self, label="Save alternative text &as...")
        save.SetHelpText("Save the alternative text for the chosen length to a new text file.")
        save.Bind(wx.EVT_BUTTON, self._save)
        layout.Add(save, 0, wx.ALL, 4)
        copy = wx.Button(self, label="Copy picture &with description...")
        copy.SetHelpText(
            "Copy this picture so its alternative text arrives as its alt text in Word, Outlook "
            "or a web editor. Choose the format: HTML with alt text, a bitmap, PNG, the text "
            "alone, a file, or all of them. A decorative picture copies with empty alt text. "
            "Nothing is sent."
        )
        copy.Bind(wx.EVT_BUTTON, self._copy)
        layout.Add(copy, 0, wx.ALL, 4)
        close = wx.Button(self, wx.ID_CANCEL, "Close")
        close.SetHelpText("Close review. Local text stays with this picture for the session.")
        bind_close_button(self, close, modeless=False)
        layout.Add(close, 0, wx.ALL, 4)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        self.SetSizerAndFit(layout)  # with the note in, so showing it squeezes nothing
        self._apply_purpose()
        self.text.SetHelpText(
            "The picture's alternative text, for the length chosen above. Write it, or press "
            "Suggest alt text and read and change what arrives here. It stays with this "
            "picture. A decorative picture keeps empty alternative text."
        )
        self.suggest.SetHelpText(
            "Asks once to send this picture, then puts a suggestion for each length in the "
            "Alternative text box, asking first before replacing words of your own. "
            "The approval names the AI connection that receives the picture."
        )
        self.purpose.SetFocus()  # the top of the job, and of the Tab order

    def decorative(self):
        return is_decorative(self.purpose.GetStringSelection())

    def allow_suggest(self, allowed):
        """Forbid (or allow) sending this picture at all; the purpose never re-enables it."""
        self.suggest_allowed = bool(allowed)
        self._apply_purpose()

    def _apply_purpose(self):
        """Decorative sets the words aside: read only, still readable, never used.

        Read only rather than disabled: a disabled box leaves the Tab order, so a
        screen reader user could not reach the words kept for them, and Length
        stays usable to read each kept length. Only Suggest, which sends, is off.
        """
        decorative = self.decorative()
        self.drafts[PURPOSE_KEY] = self.purpose.GetStringSelection()
        for control in (self.context, self.text):
            control.SetEditable(not decorative)
        self.suggest.Enable(self.suggest_allowed and not decorative)
        self.note.Show(decorative)
        self.Layout()

    def _on_purpose(self, _event):
        """At once: what can be edited. After a rest: drafts, length and speech."""
        self._apply_purpose()
        if self._settle is not None:
            self._settle.Stop()
        self._settle = wx.CallLater(PURPOSE_SETTLE_MS, self.purpose_settled)

    def purpose_settled(self):
        """The purpose has rested: drop drafts written for another, and say so once."""
        self._settle = None
        if not self:
            return
        purpose = self.purpose.GetStringSelection()
        if purpose == self._settled:
            return
        self._settled = purpose
        if self.proposals and self._proposed_for != purpose:
            self.proposals = {}
        if self.decorative():
            self.host._announce(DECORATIVE_NOTE)
        elif purpose == "Complex":
            self.length.SetStringSelection("Long / extended description")
            self._change_length(None)

    def _change_length(self, _event):
        self.text.ChangeValue(self.drafts.get(self.length.GetStringSelection(), ""))

    def _clear_proposals(self, event):
        self.proposals.clear()
        event.Skip()

    def _remember(self, _event):
        self.drafts[self.length.GetStringSelection()] = self.text.GetValue()

    def _save(self, _event):
        dialog = wx.FileDialog(
            self,
            "Save alternative text as a new file",
            wildcard="Text files|*.txt",
            style=wx.FD_SAVE,
        )
        try:
            if self.host._show_modal_dialog(dialog, "Save alternative text") != wx.ID_OK:
                return
            with Path(dialog.GetPath()).open("x", encoding="utf-8") as output:
                output.write(self.text.GetValue())
            self.host._announce("Alternative text saved.")
        except OSError as error:
            self.host._announce(f"Could not save reviewed text: {error}")
        finally:
            dialog.Destroy()

    def _copy(self, _event):
        """Copy Picture with Description: the shown words as alt text, in one chosen format."""
        from quill.ui.picture_copy import copy_picture_with_description

        copy_picture_with_description(
            self,
            self.host._announce,
            self.picture.encoded,
            self.text.GetValue(),
            purpose=self.purpose.GetStringSelection(),
            name=self.picture_label,
            show=self.host._show_modal_dialog,
        )

    def _suggest(self, _event):
        if self.decorative() or not self.suggest_allowed:  # never sent
            return
        prompt = alt_prompt(self.purpose.GetStringSelection(), self.context.GetValue())
        picture = self.picture
        approval = approve_picture_request(self.host, self.picture_label, picture, prompt)
        if approval is None:
            return
        self._proposed_for = self.purpose.GetStringSelection()
        self.text.SetFocus()  # Suggest is about to be disabled: never leave focus on it
        for control in (self.purpose, self.context, self.suggest):
            control.Disable()

        def deliver(proposals, message):
            if self.closed.is_set() or not self:
                return
            self.purpose.Enable()
            self.context.Enable()
            self._apply_purpose()
            if message:
                self.host._announce(message)
                if self.suggest.IsEnabled():
                    self.suggest.SetFocus()  # where to try again
                return
            self.proposals = proposals
            self._take_suggestions(proposals)

        def work(**_kwargs):
            if self.closed.is_set():
                return None
            return suggest_drafts(picture.encoded, approval)

        self.host._task_manager.submit(
            "reviewed-picture-alt",
            work,
            on_success=lambda _op, proposals: deliver(proposals, ""),
            on_failure=lambda _op, error: deliver(None, str(error)),
        )

    def _take_suggestions(self, proposals):
        """Suggestions into the one box: asked first only over the person's own words."""
        from quill.core.ai.reviewed_picture_alt import (
            REPLACE_QUESTION,
            merge_suggestions,
            needs_replace_question,
        )

        shown = self.length.GetStringSelection()
        replace = True
        if needs_replace_question(self.text.GetValue(), proposals.get(shown, "")):
            answer = self.host._show_message_box(
                REPLACE_QUESTION,
                "Use the suggestion?",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            )
            replace = answer in (wx.YES, wx.ID_YES)
        said = merge_suggestions(self.drafts, proposals, shown, replace_shown=replace)
        self.text.ChangeValue(self.drafts.get(shown, ""))
        self.text.SetInsertionPoint(0)
        self.text.SetFocus()
        self.host._announce(said)

    def stop(self):
        self.closed.set()
