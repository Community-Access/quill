"""The two windows of Export as KNOBE and Save as KNOBE Adaptation (#4155).

* :func:`ask_knobe_form` -- the metadata form. Ordinary labelled fields in a
  plain column, so Tab reaches each in reading order and a screen reader names
  each by its label. Nothing about rights is chosen for the author: the license
  starts empty and the privacy label on "Not chosen".
* :func:`review_knobe` -- the review step: one read-only box holding the
  destination and every value that will be written, and Save, Change Details
  and Cancel. Nothing is written before Save.

Both return their answer and leave every action to the caller
(``quill.ui.knobe_export``), so focus lands back in the document.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.knobe.export import (
    ADAPTATION_LABELS,
    PRIVACY_LABELS,
    PRIVACY_WARNING,
    KnobeForm,
)
from quill.ui.dialog_contract import (
    apply_modal_ids,
    bind_close_button,
    set_accessible_name,
    show_modal_dialog,
)
from quill.ui.dpi import dip, dip_size
from quill.ui.knobe_export import REVIEW_EDIT, REVIEW_SAVE, AdaptationContext
from quill.ui.read_only_text import reading_field

__all__ = ["LICENSE_SUGGESTIONS", "ask_knobe_form", "review_knobe"]

#: Offered in the License box, which still starts empty and takes any text.
LICENSE_SUGGESTIONS: tuple[str, ...] = (
    "CC BY 4.0",
    "CC BY-SA 4.0",
    "CC BY-NC 4.0",
    "CC0 1.0",
    "All rights reserved",
)

_NOT_CHOSEN = "Not chosen"


def ask_knobe_form(
    parent: Any,
    form: KnobeForm,
    context: AdaptationContext | None,
    *,
    title: str,
    show: Callable[[Any, str], int] | None = None,
) -> KnobeForm | None:
    """Show the form filled with *form*; return what was typed, or ``None``."""
    import wx

    dialog = wx.Dialog(parent, title=title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
    dialog.SetHelpText(
        "What the KNOBE file will say about this document: its title, who made it, its "
        "license and privacy label, and any limits on its use. Fields marked required "
        "must be filled in. Review shows everything before anything is saved."
    )
    import wx.lib.scrolledpanel as scrolled

    gap = dip(dialog, 6)
    # The fields scroll, so at 200 percent on a small screen none is cut off;
    # the pane scrolls the focused field into view as Tab reaches it.
    pane = scrolled.ScrolledPanel(dialog)
    root = wx.BoxSizer(wx.VERTICAL)
    first: list[Any] = []

    def label(text: str) -> None:
        root.Add(wx.StaticText(pane, label=text), 0, wx.LEFT | wx.RIGHT | wx.TOP, gap)

    def text_field(caption: str, name: str, value: str, help_text: str, *, lines: int = 1) -> Any:
        label(caption)
        style = wx.TE_MULTILINE if lines > 1 else 0
        field = wx.TextCtrl(pane, value=value, style=style)
        # The whole visible label, formatting hint included ("one a line"), so a
        # screen reader says what a sighted reader sees; *name* is the short form.
        set_accessible_name(field, caption.replace("&", "").rstrip(":") or name)
        field.SetHelpText(
            help_text + (" Enter starts a new line; Tab moves on." if lines > 1 else "")
        )
        if lines > 1:
            field.SetMinSize(dip_size(pane, -1, 18 * lines + 8))
        root.Add(field, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, gap)
        if not first:
            first.append(field)
        return field

    source_box = None
    acknowledge = None
    adaptation_type = adaptation_contributor = adaptation_note = review_date = None
    if context is not None:
        label("Source &record:")
        source_box = reading_field(pane, name="Source record")
        source_box.ChangeValue(context.terms)
        source_box.SetHelpText(
            "The source's own license, privacy label and use conditions, and what was "
            "checked about it. Read-only. Your adaptation states its own terms below."
        )
        source_box.SetMinSize(dip_size(pane, -1, 96))
        root.Add(source_box, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, gap)
        first.append(source_box)
        if context.caution:
            acknowledge = wx.CheckBox(pane, label="I have re&ad what this says about the source")
            acknowledge.SetValue(form.acknowledged)
            acknowledge.SetHelpText(
                context.caution + " Check this to link the adaptation to the source anyway."
            )
            root.Add(acknowledge, 0, wx.LEFT | wx.RIGHT | wx.TOP, gap)
        label("Kind of a&daptation (required):")
        adaptation_type = wx.Choice(
            pane, choices=[_NOT_CHOSEN, *(shown for _key, shown in ADAPTATION_LABELS)]
        )
        set_accessible_name(adaptation_type, "Kind of adaptation (required)")
        keys = [key for key, _shown in ADAPTATION_LABELS]
        adaptation_type.SetSelection(
            keys.index(form.adaptation_type) + 1 if form.adaptation_type in keys else 0
        )
        adaptation_type.SetHelpText(
            "What sort of adaptation this is, such as a simplification or a narration "
            "script. It is recorded in the file's accessibility adaptation entry."
        )
        root.Add(adaptation_type, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, gap)
        adaptation_contributor = text_field(
            "&Who made the adaptation (required):",
            "Who made the adaptation (required)",
            form.adaptation_contributor,
            "Your name, or the name of whoever adapted the source.",
        )
        adaptation_note = text_field(
            "What c&hanged or was left out (required):",
            "What changed or was left out (required)",
            form.adaptation_note,
            "A short description of what is different from the source, including "
            "anything that was left out. A reader of the adaptation sees it.",
            lines=3,
        )
        review_date = text_field(
            "Re&view date (optional, such as 2026-12-25):",
            "Review date (optional)",
            form.review_date,
            "When the adaptation was checked against its source, written year-month-day. "
            "Leave it empty if it has not been reviewed.",
        )

    title_box = text_field(
        "&Title (required):",
        "Title (required)",
        form.title,
        "The document's title, as a reader of the file will see it.",
    )
    summary = text_field(
        "S&ummary (required):",
        "Summary (required)",
        form.summary,
        "One or two sentences on what the document is about.",
        lines=2,
    )
    contributors = text_field(
        "&Contributors, one a line (required):",
        "Contributors (required)",
        form.contributors,
        "Who made this document, one person or role on each line. Add a colon and what "
        "they did if you like, such as: Ana Ruiz: wrote the lesson.",
        lines=3,
    )
    ai_tools = text_field(
        "AI t&ools that helped, one a line (optional):",
        "AI tools that helped (optional)",
        form.ai_contributions,
        "Any AI tool that helped make the document, as you declare it: the tool, a colon, "
        "and what it did. QUILL records only what you write here.",
        lines=2,
    )
    label("&License (required):")
    license_box = wx.ComboBox(pane, value=form.license, choices=list(LICENSE_SUGGESTIONS))
    set_accessible_name(license_box, "License (required)")
    license_box.SetHelpText(
        "The terms others may use this document under. Type any license or choose one "
        "from the list; nothing is chosen for you."
    )
    root.Add(license_box, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, gap)
    license_url = text_field(
        "License lin&k (optional):",
        "License link (optional)",
        form.license_url,
        "A web address where the license can be read, starting with https://.",
    )
    label("&Privacy label (required):")
    privacy = wx.Choice(pane, choices=[_NOT_CHOSEN, *(shown for _key, shown in PRIVACY_LABELS)])
    set_accessible_name(privacy, "Privacy label (required)")
    privacy_keys = [key for key, _shown in PRIVACY_LABELS]
    privacy.SetSelection(
        privacy_keys.index(form.privacy_level) + 1 if form.privacy_level in privacy_keys else 0
    )
    privacy.SetHelpText(PRIVACY_WARNING)
    root.Add(privacy, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, gap)
    use_conditions = text_field(
        "Use co&nditions (optional):",
        "Use conditions (optional)",
        form.use_conditions,
        "What you ask of people who use this document, such as quote only with credit. "
        "It is a request, not an enforced rule.",
        lines=2,
    )
    consent = text_field(
        "Con&sent notes (optional):",
        "Consent notes (optional)",
        form.consent_notes,
        "Any consent the people in this document gave, and its limits.",
        lines=2,
    )
    fidelity = text_field(
        "&Fidelity limits (optional):",
        "Fidelity limits (optional)",
        form.fidelity_limits,
        "What a reader should not assume this document does, such as: a summary, not the "
        "full text.",
        lines=2,
    )
    links = text_field(
        "Sourc&e links, one web address a line (optional):",
        "Source links (optional)",
        form.source_links,
        "Web addresses of the sources this document draws on, one on each line. They are "
        "listed for a reader to open; nothing is fetched.",
        lines=2,
    )

    buttons = wx.StdDialogButtonSizer()
    ok = wx.Button(dialog, wx.ID_OK, "Review")
    ok.SetHelpText("Check the form and show everything that will be written. Nothing is saved yet.")
    ok.SetDefault()
    cancel = wx.Button(dialog, wx.ID_CANCEL, "Cancel")
    cancel.SetHelpText("Close the form. Nothing is saved and your document is unchanged.")
    buttons.AddButton(ok)
    buttons.AddButton(cancel)
    buttons.Realize()
    root.AddSpacer(gap)
    pane.SetSizer(root)
    pane.SetupScrolling(scroll_x=False)
    outer = wx.BoxSizer(wx.VERTICAL)
    outer.Add(pane, 1, wx.EXPAND)
    outer.Add(buttons, 0, wx.EXPAND | wx.ALL, gap)
    dialog.SetSizer(outer)
    dialog.SetSize(dip_size(dialog, 640, 600))
    apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
    bind_close_button(dialog, cancel, modeless=False)
    (first[0] if first else title_box).SetFocus()
    try:
        result = (show or show_modal_dialog)(dialog, title)
        if result != wx.ID_OK:
            return None
        privacy_index = privacy.GetSelection()
        kind_index = adaptation_type.GetSelection() if adaptation_type is not None else 0
        return KnobeForm(
            title=title_box.GetValue(),
            summary=summary.GetValue(),
            contributors=contributors.GetValue(),
            ai_contributions=ai_tools.GetValue(),
            license=license_box.GetValue(),
            license_url=license_url.GetValue(),
            privacy_level=privacy_keys[privacy_index - 1] if privacy_index > 0 else "",
            use_conditions=use_conditions.GetValue(),
            consent_notes=consent.GetValue(),
            fidelity_limits=fidelity.GetValue(),
            source_links=links.GetValue(),
            adaptation_type=ADAPTATION_LABELS[kind_index - 1][0] if kind_index > 0 else "",
            adaptation_contributor=(
                adaptation_contributor.GetValue() if adaptation_contributor else ""
            ),
            adaptation_note=adaptation_note.GetValue() if adaptation_note else "",
            review_date=review_date.GetValue() if review_date else "",
            acknowledged=bool(acknowledge.GetValue()) if acknowledge is not None else False,
        )
    finally:
        dialog.Destroy()


def review_knobe(
    parent: Any,
    text: str,
    *,
    title: str,
    show: Callable[[Any, str], int] | None = None,
) -> str:
    """Show what will be written; :data:`REVIEW_SAVE`, :data:`REVIEW_EDIT` or ``""``."""
    import wx

    heading = f"Review: {title}"
    dialog = wx.Dialog(parent, title=heading, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
    dialog.SetHelpText(
        "Everything the KNOBE file will hold, and where it will be saved. Read it with the "
        "arrow keys. Save writes the file; Change Details goes back to the form."
    )
    gap = dip(dialog, 10)
    root = wx.BoxSizer(wx.VERTICAL)
    root.Add(
        wx.StaticText(dialog, label="&What will be written:"), 0, wx.LEFT | wx.RIGHT | wx.TOP, gap
    )
    record = reading_field(dialog, name="What will be written")
    record.ChangeValue(text)
    record.SetHelpText(
        "The destination first, then what a reader will see, then the sealed record "
        "exactly as stored. Read-only."
    )
    root.Add(record, 1, wx.EXPAND | wx.ALL, gap)
    chosen = {"answer": ""}

    def finish(answer: str) -> None:
        chosen["answer"] = answer
        dialog.EndModal(wx.ID_OK)

    row = wx.BoxSizer(wx.HORIZONTAL)
    save = wx.Button(dialog, label="&Save")
    save.SetHelpText("Write the file, check it on disk, and close. Your document is unchanged.")
    save.Bind(wx.EVT_BUTTON, lambda _e: finish(REVIEW_SAVE))
    row.Add(save, 0, wx.RIGHT, gap)
    change = wx.Button(dialog, label="Change &Details")
    change.SetHelpText("Go back to the form with everything you typed, to change it.")
    change.Bind(wx.EVT_BUTTON, lambda _e: finish(REVIEW_EDIT))
    row.Add(change, 0, wx.RIGHT, gap)
    row.AddStretchSpacer()
    cancel = wx.Button(dialog, wx.ID_CANCEL, "Cancel")
    cancel.SetHelpText("Close without saving anything. Escape does the same.")
    row.Add(cancel, 0)
    root.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, gap)

    dialog.SetSizerAndFit(root)
    dialog.SetSize(dip_size(dialog, 760, 560))
    apply_modal_ids(dialog, cancel_id=wx.ID_CANCEL, escape_id=wx.ID_CANCEL)
    bind_close_button(dialog, cancel, modeless=False)
    record.SetFocus()
    record.SetInsertionPoint(0)
    try:
        (show or show_modal_dialog)(dialog, heading)
    finally:
        dialog.Destroy()
    return chosen["answer"]
