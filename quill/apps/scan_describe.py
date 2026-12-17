"""Describe a page, not only read it (qs.md Part 6, items 1, 2, 6, 7, 18 to 20).

Describe this page opens the family's reviewed-picture dialog (the same one
Alternative text uses), with its Context filled in from the chosen description
type and the page's read text, and keeps the matching length as the page's
description. Nothing is sent until the dialog's own question is answered.

The four types are QuickDescribe's: Accessible (the default), Detailed, Brief
and Diagram. Each is a length of the dialog's four plus wording that steers it;
Description wording lets you change that wording, and the type it is left on
is the type used. The words, the chosen type
and the wording live in ``describe.json`` beside Scan's other settings.

A description can be wrong. Scan says so when it reads one out, and the read
text stays the more reliable source.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import wx

from quill.core.ai.reviewed_picture_alt import is_decorative
from quill.core.atomic_io import atomic_output
from quill.io.scanning.batch_report import report_csv, report_html
from quill.io.scanning.described_picture import (
    DescribedCopyError,
    OriginalProtectedError,
    described_name,
    save_described,
)
from quill.io.scanning.summary import summarize
from quill.ui.dialog_contract import (
    apply_modal_ids,
    bind_close_button,
    show_message_box,
    show_modal_dialog,
)
from quill.ui.dpi import dip_size

_log = logging.getLogger(__name__)

#: Type -> (the dialog length it keeps, the wording that steers it).
TYPES = {
    "Accessible": (
        "Medium",
        "Describe this for someone who is blind or has low vision: what the picture is, "
        "what matters in it, and any text it shows, in reading order.",
    ),
    "Detailed": (
        "Long / extended description",
        "Describe everything visible in detail: layout, colours, people's actions without "
        "guessing who they are, logos, signatures and every piece of text.",
    ),
    "Brief": ("Short", "One or two sentences: what the picture is and its main point."),
    "Diagram": (
        "Long / extended description",
        "This is a chart, diagram, map or form. Describe its structure, labels, values, "
        "and what it shows, as a list where that is clearer.",
    ),
}
DEFAULT_TYPE = "Accessible"
#: How much of the page's read text goes into the Context, to steer the description.
CONTEXT_TEXT = 400
CAUTION = "A description can be wrong; the read text is more reliable."


def description_context(wording, text):
    excerpt = " ".join(text.split())[:CONTEXT_TEXT]
    return f"{wording} The page's read text begins: {excerpt}" if excerpt else wording


def pick_description(drafts, kind):
    """The draft for *kind*'s length, else the first draft written.

    Only the four lengths count (never the purpose kept beside them), and a page
    marked Decorative has no description to keep.
    """
    from quill.core.ai.reviewed_picture_alt import LENGTHS, PURPOSE_KEY, is_decorative

    if is_decorative(drafts.get(PURPOSE_KEY)):
        return ""
    length = TYPES.get(kind, TYPES[DEFAULT_TYPE])[0]
    chosen = str(drafts.get(length, "")).strip()
    if chosen:
        return chosen
    return next(
        (str(drafts.get(k, "")).strip() for k in LENGTHS if str(drafts.get(k, "")).strip()), ""
    )


class DescriptionWordingDialog(wx.Dialog):
    """Change the wording each description type sends; Reset puts one back.

    It opens on the type pages are described as now, and the type shown when
    OK is pressed becomes that type: choosing Brief here, changing its wording
    and pressing OK used to keep Accessible, so Ctrl+D went on describing with
    wording nobody had just written.
    """

    def __init__(self, parent, wording, kind=DEFAULT_TYPE):
        super().__init__(parent, title="Description wording")
        self.wording = dict(wording)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&Type:"), 0, wx.LEFT | wx.TOP, 8)
        self.kind = wx.Choice(self, choices=list(TYPES))
        self.kind.SetHelpText(
            "The description type whose wording you are changing. The type shown when "
            "you press OK is the one pages are described as."
        )
        root.Add(self.kind, 0, wx.EXPAND | wx.ALL, 8)
        root.Add(wx.StaticText(self, label="&Wording:"), 0, wx.LEFT, 8)
        self.text = wx.TextCtrl(self, style=wx.TE_MULTILINE, size=dip_size(self, 460, 120))
        self.text.SetHelpText(
            "What Scan asks for when it describes a page as this type. It goes in the "
            "Context box of the describing window, where you can still change it each time."
        )
        root.Add(self.text, 1, wx.EXPAND | wx.ALL, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        reset = wx.Button(self, label="&Reset This Type")
        reset.SetHelpText("Put back Scan's own wording for this type.")
        ok = wx.Button(self, wx.ID_OK, "OK")
        ok.SetHelpText("Keep the wording for every type, and describe pages as the type shown.")
        cancel = wx.Button(self, wx.ID_CANCEL, "Cancel")
        cancel.SetHelpText("Keep the wording and the type as they were.")
        for button in (reset, ok, cancel):
            row.Add(button, 0, wx.RIGHT, 6)
        root.Add(row, 0, wx.ALL, 8)
        self.kind.Bind(wx.EVT_CHOICE, self.switch)
        reset.Bind(wx.EVT_BUTTON, self.reset)
        ok.Bind(wx.EVT_BUTTON, self.accept)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        bind_close_button(self, cancel, modeless=False)
        self.SetSizerAndFit(root)
        self.shown = kind if kind in TYPES else DEFAULT_TYPE
        self.kind.SetStringSelection(self.shown)
        self.text.SetValue(self.wording[self.shown])
        self.kind.SetFocus()

    def keep(self):
        self.wording[self.shown] = self.text.GetValue().strip() or TYPES[self.shown][1]

    def switch(self, _event=None):
        self.keep()
        self.shown = self.kind.GetStringSelection()
        self.text.SetValue(self.wording[self.shown])

    def reset(self, _event):
        self.text.SetValue(TYPES[self.shown][1])

    def accept(self, event):
        self.keep()
        event.Skip()


class ScanDescribe:
    def describe_commands(self):
        return [
            ("describe", "&Describe this page...\tCtrl+D", self.describe_page),
            ("description_type", "Description t&ype...", self.choose_description_type),
            ("description_wording", "Description &wording...", self.edit_description_wording),
            (
                "copy_described",
                "&Copy picture with description...\tCtrl+Shift+D",
                self.copy_described,
            ),
            ("save_described", "&Save described picture...", self.save_described_picture),
            ("batch_report", "&Batch report...", self.save_batch_report),
        ]

    # -- settings ---------------------------------------------------------------

    def describe_path(self):
        return self.settings_path.with_name("describe.json")

    def describe_settings(self):
        try:
            data = json.loads(self.describe_path().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        data = data if isinstance(data, dict) else {}
        kind = data.get("type") if data.get("type") in TYPES else DEFAULT_TYPE
        saved = data.get("wording") if isinstance(data.get("wording"), dict) else {}
        wording = {
            name: str(saved.get(name) or default) for name, (_length, default) in TYPES.items()
        }
        return kind, wording

    def save_describe_settings(self, kind, wording):
        changed = {name: text for name, text in wording.items() if text != TYPES[name][1]}
        try:
            with atomic_output(self.describe_path()) as temp:
                temp.write_text(
                    json.dumps({"type": kind, "wording": changed}, indent=1), encoding="utf-8"
                )
        except OSError:
            self.say("Could not save the description settings. Check folder permissions.")
            return False
        return True

    def choose_description_type(self):
        kind, wording = self.describe_settings()
        names = list(TYPES)
        with wx.SingleChoiceDialog(
            self,
            "Describe pages as:",
            "Description type",
            [f"{name}: {TYPES[name][1]}" for name in names],
        ) as dialog:
            dialog.SetSelection(names.index(kind))
            if show_modal_dialog(dialog, "Description type") != wx.ID_OK:
                return
            chosen = names[dialog.GetSelection()]
        if self.save_describe_settings(chosen, wording):
            self.say(f"Pages will be described as {chosen}.")

    def edit_description_wording(self):
        kind, wording = self.describe_settings()
        dialog = DescriptionWordingDialog(self, wording, kind)
        try:
            if show_modal_dialog(dialog, "Description wording") != wx.ID_OK:
                return
            wording, chosen = dialog.wording, dialog.shown
        finally:
            dialog.Destroy()
        if self.save_describe_settings(chosen, wording):
            changed = "" if chosen == kind else f" Pages will be described as {chosen}."
            self.say(f"Description wording saved.{changed}")

    # -- describing ---------------------------------------------------------------

    def describe_page(self):
        """Ctrl+D: the reviewed-picture dialog, steered to describe the page.

        With no AI able to see pictures, a dialog says what is needed instead,
        rather than opening a window whose one purpose cannot work (2026-12-08).
        Alternative text (on the Page menu) still opens for writing by hand.
        """
        if self.current is not None and not self.describing_possible():
            return
        note = getattr(self, "first_description_note", lambda: "")()
        if note and self.current is not None:
            self.say(note)
        self.review_alt_text(describe=True)

    def describing_possible(self):
        """True when a description can be asked for; otherwise say why, in a dialog."""
        from quill.apps.scan_alt_text import ScanAltHost
        from quill.core.ai.reviewed_page_inspection import eligible_picture_route
        from quill.io.scanning.alt_text import is_sensitive
        from quill.ui.reviewed_picture_alt import NO_ROUTE, UNAVAILABLE, reviewed_plan_route

        page = self.current
        if is_sensitive(page):
            return True  # the window explains that suggestions stay off for this side
        host = ScanAltHost(self, False)
        try:
            if host._safe_mode or not host._ai_switched_on():
                message, title = UNAVAILABLE, "Describing is off"
            elif eligible_picture_route(
                host._ai_service(), safe_mode=host._safe_mode, ai_enabled=True
            ) or reviewed_plan_route(host):
                # The signed-in ChatGPT plan describes too (Scan 1.2): before this,
                # a plan-only user was told a key was needed and never reached the
                # window that would have used the plan.
                return True
            else:
                message, title = NO_ROUTE, "Describing needs an AI that sees pictures"
        except Exception:  # noqa: BLE001 - when unsure, open the window as before
            return True
        show_message_box(message, title, wx.OK | wx.ICON_INFORMATION, self)
        return False

    def describing_context(self, page):
        kind, wording = self.describe_settings()
        return description_context(wording[kind], page.corrected)

    def keep_description(self, page, number, drafts):
        kind, _wording = self.describe_settings()
        chosen = pick_description(drafts, kind)
        if not chosen or chosen == page.description:
            return False
        if page.description:
            # Describing again keeps the earlier one, so the two can be compared.
            page.notes = (*page.notes, f"Earlier description: {page.description}")
        page.description = chosen
        self.unsaved = True
        self.say(f"Page {number} described. {CAUTION} {chosen}")
        return True

    # -- copying and saving ---------------------------------------------------------

    def page_title(self, page, number):
        summary = summarize(page.corrected)
        words = f"{summary.sender} {summary.kind}".strip() if summary else ""
        return f"Page {number}, {words}" if words else f"Page {number}"

    def copy_described(self):
        """Ctrl+Shift+D: Copy Picture with Description, in the format the reader picks.

        The copy is the page's described PNG (its description and read text are
        inside the file too), so the HTML's alt text, the bitmap, the PNG, the
        words and the file all say the same thing (#2280).
        """
        from quill.io.picture_clipboard import safe_file_name
        from quill.ui.picture_copy import choose_format, copy_picture_with_description

        page = self.current
        if page is None:
            self.say("There is no page yet. Press F5 to scan one.")
            return
        number = self.pages.index(page) + 1
        chosen = choose_format(self)
        if chosen is None:
            return
        staged_folder = Path(self.storage.name) / f"described-{uuid4().hex}"
        title = self.page_title(page, number)
        staged = staged_folder / f"{safe_file_name(title)}.png"

        def task():
            staged_folder.mkdir(parents=True, exist_ok=True)
            save_described(
                page.working_source,
                page.turns,
                staged,
                title=title,
                description=page.description,
                text=page.corrected,
                decorative=is_decorative(page.alt_purpose),
            )
            return staged.read_bytes()

        def done(result):
            if result.exception():
                self.say("Could not prepare the picture to copy.")
                return
            copy_picture_with_description(
                self,
                self.say,
                result.result(),
                page.description,
                purpose=page.alt_purpose,
                name=title,
                file=staged,
                paragraphs=page.corrected.split("\n\n"),
                key=chosen,
            )

        self.worker(task, done)

    def protected_pictures(self):
        found = []
        for page in self.pages:
            found.append(page.image)
            if page.replacement is not None:
                found.append(page.replacement)
        return tuple(found)

    def save_described_picture(self):
        page = self.current
        if page is None:
            self.say("There is no page yet. Press F5 to scan one.")
            return
        number = self.pages.index(page) + 1
        summary = summarize(page.corrected)
        words = f"{summary.sender} {summary.kind}".strip() if summary else ""
        with wx.FileDialog(
            self,
            "Save described picture",
            wildcard="PNG picture (*.png)|*.png|JPEG picture (*.jpg)|*.jpg",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
            defaultFile=described_name(number, words, datetime.now(), ".png"),
            defaultDir=self.suggested_folder(),
        ) as dialog:
            if show_modal_dialog(dialog, "Save described picture") != wx.ID_OK:
                return
            target = Path(dialog.GetPath())
        title = self.page_title(page, number)
        protected = self.protected_pictures()
        decorative = is_decorative(page.alt_purpose)

        def task():
            save_described(
                page.working_source,
                page.turns,
                target,
                title=title,
                description=page.description,
                text=page.corrected,
                protected=protected,
                decorative=decorative,
            )

        def done(result):
            error = result.exception()
            if isinstance(error, (OriginalProtectedError, DescribedCopyError)):
                self.say(error.args[0])  # the sentence, without its error code
            elif error is not None:
                self.say("Could not save the described picture. Check the folder and space.")
            else:
                self.remember_folder(target)
                if decorative:
                    self.say(
                        f"Saved {target.name}. The page is marked Decorative, so no words "
                        "were put inside the file."
                    )
                    return
                held = "description and text" if page.description else "text"
                self.say(f"Saved {target.name}, with its {held} inside the file.")

        self.worker(task, done)

    def save_batch_report(self):
        if not self.pages:
            self.say("There is no page yet. Press F5 to scan one.")
            return
        with wx.FileDialog(
            self,
            "Save batch report",
            wildcard="Web page (*.html)|*.html|Spreadsheet (*.csv)|*.csv",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
            defaultFile=self.suggested_file(" report.html"),
            defaultDir=self.suggested_folder(),
        ) as dialog:
            if show_modal_dialog(dialog, "Save batch report") != wx.ID_OK:
                return
            target = Path(dialog.GetPath())
        pages = list(self.pages)
        csv = target.suffix.lower() == ".csv"
        try:
            content = report_csv(pages) if csv else report_html(pages, datetime.now())
            with atomic_output(target) as temp:
                temp.write_text(content, encoding="utf-8-sig" if csv else "utf-8")
        except OSError:
            self.say("Could not save the report. Check the folder and space.")
            return
        self.remember_folder(target)
        self.say(f"Report of {len(pages)} page{'s' if len(pages) != 1 else ''} saved.")
