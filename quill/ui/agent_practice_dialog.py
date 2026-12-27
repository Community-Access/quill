"""Native sample-only practice in an available look; no real agent or editor side effects."""

from __future__ import annotations

from collections.abc import Callable, Collection

import wx
from wx.lib.scrolledpanel import ScrolledPanel

from quill.core.ai.agent_looks import LookId
from quill.core.ai.agent_practice import PRACTICE_INSTRUCTION
from quill.core.ai.agent_practice_guide import guide_for
from quill.core.ai.agent_practice_session import AgentPracticeSession, PracticeState
from quill.ui.accessible_names import set_accessible_name
from quill.ui.agent_practice_reader import create_practice_reader
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip, dip_size
from quill.ui.read_only_text import add_reading_field, reading_field, size_window_for_reading


class AgentPracticeDialog(wx.Dialog):
    def __init__(
        self,
        parent: wx.Window,
        *,
        look: LookId,
        supported: Collection[str],
        announce: Callable[[str], None],
    ) -> None:
        guide = guide_for(look, supported)
        super().__init__(
            parent,
            title="Practice an Agent Look",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.session = AgentPracticeSession(look)
        self.guide = guide
        self._announce = announce
        self.SetHelpText("Practice with a sample newsletter. No real document or settings change.")
        root = wx.BoxSizer(wx.VERTICAL)
        pad = dip(self, 5)
        self.instruction = reading_field(self, name="Sample instruction", min_lines=2)
        self.instruction.ChangeValue(PRACTICE_INSTRUCTION)
        self.instruction.SetHelpText("This is the fixed, read-only instruction for the sample.")
        add_reading_field(root, self.instruction, border=pad)
        self.pages = wx.Notebook(self)
        set_accessible_name(self.pages, "Sample, conversation and review")
        self.pages.SetHelpText("Use Control Tab to change pages. Review the sample and the result.")
        sample = wx.Panel(self.pages)
        sample_sizer = wx.BoxSizer(wx.VERTICAL)
        self.guidance = reading_field(sample, name="Practice instructions", min_lines=4)
        self.guidance.SetHelpText("Read the next sample step and the selected look’s reading keys.")
        self.document = reading_field(sample, name="Practice newsletter", min_lines=8)
        self.document.SetHelpText(
            "Read the current in-memory sample; accepted and undone edits appear here."
        )
        for control in (self.guidance, self.document):
            add_reading_field(sample_sizer, control, border=pad)
        sample.SetSizer(sample_sizer)
        self.pages.AddPage(sample, "Sample")
        # Workbench has several independent readers and lists. Let the native
        # page scroll to them instead of compressing the transcript at large DPI.
        result = ScrolledPanel(self.pages, style=wx.TAB_TRAVERSAL)
        set_accessible_name(result, "Practice conversation reader")
        result.SetHelpText("Tab to each reader control; its focused area scrolls into view.")
        result.SetMinSize(dip_size(result, 360, 260))
        result_sizer = wx.BoxSizer(wx.VERTICAL)
        self.reader = create_practice_reader(
            result, self.session.model, look, composer=lambda: self.instruction, announce=announce
        )
        result_sizer.Add(self.reader, 1, wx.EXPAND)
        result.SetSizer(result_sizer)
        result.SetupScrolling(
            scroll_x=True,
            rate_x=dip(result, 12),
            rate_y=dip(result, 12),
            scrollToTop=False,
            scrollIntoView=True,
        )
        self.pages.AddPage(result, guide.label + " conversation")
        self._unsubscribe = self.session.model.subscribe(self.reader.on_model_event)
        review_page = wx.Panel(self.pages)
        review_sizer = wx.BoxSizer(wx.VERTICAL)
        self.review_text = reading_field(
            review_page, name="Selected proposed heading change", min_lines=4
        )
        self.review_text.SetHelpText(
            "Read the original and proposed sample heading before deciding."
        )
        review_sizer.Add(
            wx.StaticText(review_page, label="Proposed sample changes"), 0, wx.LEFT | wx.TOP, pad
        )
        self.hunks = wx.ListBox(review_page, style=wx.LB_SINGLE)
        set_accessible_name(self.hunks, "Proposed sample changes")
        self.hunks.SetHelpText("Select a change to read before accepting or rejecting it.")
        review_sizer.Add(self.hunks, 1, wx.ALL | wx.EXPAND, pad)
        add_reading_field(review_sizer, self.review_text, border=pad)
        review_page.SetSizer(review_sizer)
        self.pages.AddPage(review_page, "Review sample changes")
        root.Add(self.pages, 1, wx.ALL | wx.EXPAND, pad)
        self.hunks.Bind(wx.EVT_LISTBOX, lambda _: self._selected())
        self.buttons = {}
        row = wx.WrapSizer(wx.HORIZONTAL)
        for label, action in (
            ("&Run sample request", self._run),
            ("Re&view changes", self._review),
            ("&Accept selected", lambda: self._decide(True)),
            ("Re&ject selected", lambda: self._decide(False)),
            ("&Undo sample change", self.session.undo),
            ("&Pause", self._pause),
        ):
            button = wx.Button(self, label=label)
            button.SetHelpText(label.replace("&", "") + " in the sample only.")
            self.buttons[label] = button
            button.Bind(wx.EVT_BUTTON, lambda _event, run=action: self._act(run))
            row.Add(button, 0, wx.ALL, pad)
        root.Add(row, 0, wx.EXPAND)
        close = wx.Button(self, wx.ID_CANCEL, label="Close practice")
        close.SetHelpText("Discard all sample changes and close.")
        buttons = wx.StdDialogButtonSizer()
        buttons.AddButton(close)
        buttons.Realize()
        root.Add(buttons, 0, wx.ALL | wx.EXPAND, pad)
        self.SetSizerAndFit(root)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Close practice")
        size_window_for_reading(self)
        self._quill_owns_f1 = True
        self.Bind(wx.EVT_CHAR_HOOK, self._help)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._destroyed)
        self._refresh()
        self.guidance.SetFocus()

    def close_sample(self) -> None:
        self._unsubscribe()
        self.session.close()

    def _destroyed(self, event: wx.WindowDestroyEvent) -> None:
        if event.GetEventObject() is self:
            self.close_sample()
        event.Skip()

    def _help(self, event: wx.KeyEvent) -> None:
        if event.GetKeyCode() == wx.WXK_TAB and event.ControlDown() and not event.AltDown():
            step = -1 if event.ShiftDown() else 1
            self.pages.SetSelection((self.pages.GetSelection() + step) % self.pages.GetPageCount())
            self.pages.SetFocus()
            return
        if (
            event.GetKeyCode() == wx.WXK_F2
            and event.AltDown()
            and not event.ControlDown()
            and not event.ShiftDown()
            and self.pages.GetSelection() == 1
        ):
            accessible = getattr(self.reader, "accessible_view", None)
            if callable(accessible):
                accessible()
                return
        if event.GetKeyCode() == wx.WXK_F1 and not event.HasAnyModifiers():
            focus = wx.Window.FindFocus()
            self._announce(
                (focus.GetHelpText() if focus and self.IsDescendant(focus) else "")
                or (self.session.tip + " " + self.guide.read)
            )
        else:
            event.Skip()

    def _run(self) -> bool:
        return self.session.submit(PRACTICE_INSTRUCTION)

    def _review(self) -> bool:
        record_id = self.session.record_id
        return record_id is not None and self.session.review(record_id) is not None

    def _decide(self, accepted: bool) -> bool:
        record_id = self.session.record_id
        return record_id is not None and self.session.decide(
            record_id, self.hunks.GetSelection(), accepted=accepted
        )

    def _pause(self) -> bool:
        return (
            self.session.resume()
            if self.session.state == PracticeState.PAUSED
            else self.session.pause()
        )

    def _act(self, action: Callable[[], bool]) -> None:
        before = self.session.state
        if action():
            self._refresh()
            if action == self._run:
                self.pages.SetSelection(1)
                self.reader.focus_messages()
            elif action == self._review:
                self.pages.SetSelection(2)
                self.hunks.SetFocus()
            elif before == PracticeState.REVIEW and self.session.state in (
                PracticeState.REVIEW,
                PracticeState.COMPLETE,
            ):
                # A decision disabled its button. Return to the explicit sample
                # review, selecting the next undecided hunk if one remains.
                self.pages.SetSelection(2)
                review = self.session.review_snapshot
                if review is not None:
                    pending = next(
                        (i for i, value in enumerate(review.decisions) if value is None), -1
                    )
                    if pending >= 0:
                        self.hunks.SetSelection(pending)
                        self._selected()
                self.hunks.SetFocus()
            self._announce(self.session.tip)

    def _selected(self) -> None:
        review = self.session.review_snapshot
        index = self.hunks.GetSelection()
        text = ""
        if review is not None and 0 <= index < len(review.hunks):
            text = "\n".join(review.hunks[index].detail_lines())
        self.review_text.ChangeValue(text)
        for label in ("&Accept selected", "Re&ject selected"):
            self.buttons[label].Enable(
                self.session.state == PracticeState.REVIEW
                and review is not None
                and 0 <= index < len(review.decisions)
                and review.decisions[index] is None
            )

    def _refresh(self) -> None:
        self.guidance.ChangeValue(
            self.guide.label
            + " practice: fixing headings.\n"
            + self.session.tip
            + "\n"
            + self.guide.read
            + "\n"
            + self.guide.live
            + "\nRun sample request produces a fixed offline suggestion, not an agent request. "
            "Use Review changes to read the original and proposed headings. "
            "Accept or reject each sample change; no real commands or files are involved."
        )
        self.document.ChangeValue(self.session.document)
        review = self.session.review_snapshot
        previous = self.hunks.GetSelection()
        labels = []
        if review is not None:
            for index, hunk in enumerate(review.hunks):
                decision = review.decisions[index]
                state = (
                    "Undecided"
                    if decision is None
                    else (
                        "Applied"
                        if index in review.currently_applied
                        else ("Undone" if decision else "Rejected")
                    )
                )
                labels.append(f"Change {index + 1}. {hunk.describe()}. {state}.")
        self.hunks.Set(labels)
        if labels:
            self.hunks.SetSelection(previous if 0 <= previous < len(labels) else 0)
        state = self.session.state
        self.buttons["&Run sample request"].Enable(state == PracticeState.READY)
        self.buttons["Re&view changes"].Enable(state == PracticeState.RESULT)
        self.buttons["&Undo sample change"].Enable(self.session.can_undo)
        self.buttons["&Pause"].SetLabel("Re&sume" if state == PracticeState.PAUSED else "&Pause")
        self.buttons["&Pause"].Enable(state not in (PracticeState.COMPLETE, PracticeState.CLOSED))
        self._selected()


def open_practice(
    parent: wx.Window, *, look: LookId, supported: Collection[str], announce: Callable[[str], None]
) -> None:
    guide_for(look, supported)
    dialog = AgentPracticeDialog(parent, look=look, supported=supported, announce=announce)
    try:
        show_modal_dialog(dialog, "Sample practice")
    finally:
        dialog.close_sample()
        dialog.Destroy()
