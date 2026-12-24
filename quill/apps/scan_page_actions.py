"""Local commands that operate on one Scan page."""

from dataclasses import replace
from pathlib import Path

import wx

from quill.apps.scan_alt_text import STALE, ScanAltText
from quill.apps.scan_book import editor_offset
from quill.apps.scan_pdf_export import ScanPdfExport
from quill.apps.scan_revise import ScanReviseMixin
from quill.apps.scan_text_export import EXISTS, DocumentTextExport, save_problem
from quill.core.ai.reviewed_picture_alt import DECORATIVE_COPY_NOTE, is_decorative
from quill.core.atomic_io import atomic_copy
from quill.io.scanning.book_split import split_book_spread
from quill.io.scanning.document import ScanBookmark, ScanPage, bookmark_label
from quill.io.scanning.mail_review import extract_mail_review
from quill.io.scanning.working_page import page_facts, working_image
from quill.ui.dialog_contract import apply_modal_ids, show_message_box, show_modal_dialog
from quill.ui.dpi import dip_size
from quill.ui.text_positions import text_index

REDACT_PROMPT = (
    "To black out part of the page, type four numbers separated by commas: left, top, "
    "width and height, each a percent of the page. One rectangle per line. "
    "Leave blank to black out nothing."
)
REDACT_AGAIN = (
    "Enter four numbers separated by commas, one rectangle per line. "
    "Each is a percent of the page, and each rectangle must fit on the page."
)
NO_WORDS = (
    "This page has no alternative text yet, so nothing can be embedded. "
    "Write it with Page, Alternative text for page image."
)


def parse_regions(text):
    """The rectangles typed in *text* as lists of four percents, or None when any line is wrong.

    Checked on the UI thread before any work, so a typing slip is re-asked in a
    sentence instead of reaching the worker as Python's own message.
    """
    regions = []
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = [part.strip().rstrip("%") for part in line.split(",")]
        try:
            values = [float(part) for part in parts]
        except ValueError:
            return None
        if len(values) != 4 or not all(0 <= v <= 100 for v in values):
            return None
        left, top, width, height = values
        if width <= 0 or height <= 0 or left + width > 100 or top + height > 100:
            return None
        regions.append(values)
    return regions


class ScanPageActions(ScanAltText, ScanReviseMixin, DocumentTextExport, ScanPdfExport):
    """Page commands; alternative text, Revise this copy and Export as PDF live in mixins."""

    def turn_page(self, action):
        page = self.current
        page.orient(action)
        if page.table_review is not None:
            page.table_review_stale = True
        self.unsaved = True
        self.say(f"Working copy rotated {page.turns * 90} degrees clockwise from original.")

    def edit_page_metadata(self):
        page = self.current
        if page is None or self.busy:
            return
        existing_bookmark = (
            page.bookmarks[0]
            if page.bookmarks and isinstance(page.bookmarks[0], ScanBookmark)
            else None
        )
        with wx.Dialog(self, title="Page metadata and bookmark") as dialog:
            layout = wx.BoxSizer(wx.VERTICAL)
            fields = {}
            for name, label, value in (
                ("title", "Title", page.metadata.get("title", "")),
                ("author", "Author", page.metadata.get("author", "")),
                (
                    "description",
                    "Description",
                    page.metadata.get("description", ""),
                ),
                ("language", "Language code", page.metadata.get("language", "")),
                ("category", "Category", page.metadata.get("category", "")),
                ("tags", "Tags, separated by commas", ", ".join(page.tags)),
                (
                    "bookmark",
                    "Bookmark name",
                    bookmark_label(page.bookmarks[0]) if page.bookmarks else "",
                ),
                ("note", "Note", page.metadata.get("note", "")),
            ):
                layout.Add(wx.StaticText(dialog, label=label), 0, wx.LEFT | wx.RIGHT, 8)
                control = wx.TextCtrl(dialog, value=value, name=label)
                control.SetHelpText(f"Edit this page's {label.lower()} metadata.")
                fields[name] = control
                layout.Add(control, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
            favorite = wx.CheckBox(dialog, label="Mark as favorite")
            favorite.SetHelpText(
                "Include this page in favorite library sessions for faster identification."
            )
            favorite.SetValue(page.metadata.get("favorite") == "true")
            layout.Add(favorite, 0, wx.ALL, 8)
            layout.Add(dialog.CreateButtonSizer(wx.OK | wx.CANCEL), 0, wx.EXPAND | wx.ALL, 8)
            dialog.FindWindowById(wx.ID_OK).SetLabel("Save metadata")
            dialog.FindWindowById(wx.ID_CANCEL).SetDefault()
            apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
            dialog.SetSizerAndFit(layout)
            fields["title"].SetFocus()
            if show_modal_dialog(dialog, "Page metadata and bookmark") != wx.ID_OK:
                return
            title = fields["title"].GetValue().strip()[:80]
            author = fields["author"].GetValue().strip()[:200]
            description = fields["description"].GetValue().strip()[:2000]
            language = fields["language"].GetValue().strip()[:80]
            category = fields["category"].GetValue().strip()[:80]
            tags = tuple(
                dict.fromkeys(
                    tag.strip()[:80] for tag in fields["tags"].GetValue().split(",") if tag.strip()
                )
            )[:32]
            bookmark = fields["bookmark"].GetValue().strip()[:200]
            note = fields["note"].GetValue().strip()[:2000]
            is_favorite = favorite.GetValue()
        page.metadata = {
            key: value
            for key, value in (
                ("title", title),
                ("author", author),
                ("description", description),
                ("language", language),
                ("category", category),
                ("note", note),
                ("favorite", "true" if is_favorite else ""),
            )
            if value
        }
        page.tags = tags
        if bookmark:
            first, last = self.editor.GetSelection()
            start = text_index(self.editor, page.corrected, first)
            end = text_index(self.editor, page.corrected, last)
            context = page.corrected[
                max(0, start - 20) : min(len(page.corrected), max(end, start) + 60)
            ]
            if existing_bookmark is not None and existing_bookmark.name == bookmark:
                kept = replace(existing_bookmark, note=note)
            else:
                kept = ScanBookmark(bookmark, start, end if end > start else None, context, note)
            page.bookmarks = (kept, *page.bookmarks[1:])
        else:
            page.bookmarks = page.bookmarks[1:]
        self.unsaved = True
        self.finish("Page metadata and bookmark saved.")

    def review_mail_fields(self):
        page = self.current
        if page is None or self.busy:
            return
        if page.mail_review:
            from quill.io.scanning.mail_review import MailReview

            review = MailReview.from_json(page.mail_review)
        else:
            review = None
        review = review or extract_mail_review(page.corrected)
        names = (
            "kind",
            "sender",
            "signed",
            "recipient",
            "dated",
            "due",
            "amount",
            "minimum",
            "category",
        )
        values = {name: getattr(review, name).value for name in names}
        labels = {
            "kind": "Kind",
            "sender": "Sender",
            "signed": "Signed by",
            "recipient": "Recipient",
            "dated": "Date",
            "due": "Due date",
            "amount": "Amount",
            "minimum": "Minimum payment",
            "category": "Category",
        }
        with wx.Dialog(self, title="Review mail fields") as dialog:
            layout = wx.BoxSizer(wx.VERTICAL)
            layout.Add(
                wx.StaticText(
                    dialog,
                    label=(
                        "These are local suggestions from the corrected OCR text. "
                        "Review or change every value; no field is accepted automatically."
                    ),
                ),
                0,
                wx.ALL,
                8,
            )
            controls = {}
            # The field the person was last in: the button takes focus when it is
            # pressed, so FindFocus would always name the button, never the field.
            last_field = {"name": names[0]}

            def field_focused(event, field):
                last_field["name"] = field
                source_status.ChangeValue(
                    getattr(review, field).source or "No source text was found for this suggestion."
                )
                event.Skip()

            for name in names:
                layout.Add(wx.StaticText(dialog, label=labels[name]), 0, wx.LEFT | wx.RIGHT, 8)
                control = wx.TextCtrl(dialog, value=values[name], name=labels[name])
                control.SetHelpText(
                    "Local suggestion. "
                    + (
                        f"Source: {getattr(review, name).source or 'none'}; "
                        f"confidence: {getattr(review, name).confidence} percent."
                        if getattr(review, name).source
                        else "No source text was found."
                    )
                )
                controls[name] = control
                layout.Add(control, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
                control.Bind(
                    wx.EVT_SET_FOCUS,
                    lambda event, field=name: field_focused(event, field),
                )
            # The label is built just before its box so a screen reader names it;
            # the fields above reach the box through their focus handlers.
            layout.Add(wx.StaticText(dialog, label="Source text"), 0, wx.ALL, 8)
            source_status = wx.TextCtrl(
                dialog,
                style=wx.TE_READONLY | wx.TE_MULTILINE,
                name="Selected field source",
            )
            source_status.SetHelpText(
                "The words in the page text that the field you were last in was suggested "
                "from. Show source in page text selects them in the page behind this window."
            )
            layout.Add(source_status, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
            locate_source = wx.Button(dialog, label="Show source in page text")
            locate_source.SetHelpText(
                "Select the OCR source of the field you were last in, in the page text "
                "behind this review. The review stays open with your changes, and focus "
                "returns to that field."
            )
            layout.Add(locate_source, 0, wx.ALL, 8)

            def show_source(_event):
                field = last_field["name"]
                self.select_mail_source(page, getattr(review, field).source, labels[field])
                controls[field].SetFocus()

            locate_source.Bind(wx.EVT_BUTTON, show_source)
            layout.Add(dialog.CreateButtonSizer(wx.OK | wx.CANCEL), 0, wx.EXPAND | wx.ALL, 8)
            dialog.FindWindowById(wx.ID_OK).SetLabel("Accept reviewed fields")
            dialog.FindWindowById(wx.ID_CANCEL).SetDefault()
            apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
            dialog.SetSizerAndFit(layout)
            controls["kind"].SetFocus()
            answer = show_modal_dialog(dialog, "Review mail fields")
            if answer != wx.ID_OK:
                return
            saved = review.as_json()
            for name, control in controls.items():
                saved[name]["value"] = control.GetValue().strip()[:500]
                saved[name]["confidence"] = (
                    max(
                        getattr(review, name).confidence,
                        100 if control.GetValue().strip() else 0,
                    )
                    if control.GetValue().strip() == getattr(review, name).value
                    else 100
                )
                saved[name]["source"] = (
                    getattr(review, name).source
                    if control.GetValue().strip() == getattr(review, name).value
                    else "Person-reviewed"
                )
        page.mail_review = saved
        self.unsaved = True
        self.finish("Mail fields reviewed and kept with this page.")

    def select_mail_source(self, page, source, label):
        """Select *source* in the page text, behind the open review, and say so.

        Only the outcome is said: the screen reader already names the field that
        focus returns to.
        """
        if not source:
            self.say(f"No source text was found for the {label.lower()} suggestion.")
            return
        found = page.corrected.find(source)
        if found < 0:
            self.say(f"The {label.lower()} source text is no longer in the edited page.")
            return
        first = editor_offset(self.editor, page.corrected, found)
        last = editor_offset(self.editor, page.corrected, found + len(source))
        self.editor.SetSelection(first, last)
        self.say(
            f"{label} source selected in the page text. It stays selected when you "
            "close this review."
        )

    def split_book_spread(self):
        page = self.current
        if page is None or self.busy:
            return
        with wx.SingleChoiceDialog(
            self,
            "Choose the order of the two split pages.",
            "Split book spread",
            ["Left page first", "Right page first"],
        ) as dialog:
            if show_modal_dialog(dialog, "Split book spread") != wx.ID_OK:
                return
            left_to_right = dialog.GetSelection() == 0
        index = self.pages.index(page)
        source = page.working_source
        turns = page.turns

        def split():
            from uuid import uuid4

            output = Path(self.storage.name) / f"book-split-{uuid4().hex}"
            first, second = split_book_spread(
                source,
                output,
                left_to_right=left_to_right,
            )
            first_page = ScanPage(first, acquired=page.acquired)
            second_page = ScanPage(second, acquired=page.acquired)
            first_page.turns = turns
            second_page.turns = turns
            return first_page, second_page

        self.busy = True
        self.say("Splitting the book spread.")

        def split_ready(result):
            self.busy = False
            if result.exception():
                self.finish(f"Could not split the spread: {result.exception()}")
                return
            if self.current is not page or page not in self.pages:
                self.finish("The spread changed before it could be split.")
                return
            first, second = result.result()
            prior = list(self.pages)
            self.pages[index : index + 1] = [first, second]
            self.redraw_pages(first)
            self.unsaved = True

            def undo():
                self.pages[:] = prior
                self.redraw_pages(page)
                self.say("Book spread split undone.")

            self.remember(undo)
            self.finish("Spread split into two pages. Undo restores the spread.")

        self.worker(split, split_ready)

    def check_page(self):
        page = self.current
        snapshot = replace(page)
        self.busy = True
        self.say("Checking page locally.")

        def checked(result):
            message = "Image unavailable or unreadable." if result.exception() else result.result()
            if self.current is not page:
                self.finish("Check finished for the previous page.")
                return
            # The box reads the result; speaking it too would say it twice (GATE-13).
            self.handle = None
            self.busy = False
            self.state = message
            self.last_message = message  # Shift+F12 repeats it, as for every result
            self.update()
            show_message_box(message, "Check this page", wx.OK, self)

        self.worker(lambda: page_facts(snapshot), checked)

    def review_retry(self):
        page = self.current
        if page.candidate is None:
            return
        answer = show_message_box(
            page.candidate + "\n\nReplace this page’s editor text with the retry result?",
            "Review retry text",
            wx.YES_NO | wx.NO_DEFAULT,
            self,
        )
        if answer != wx.YES:
            self.say("Kept your text.")
        elif self.current is page:
            page.corrected = page.candidate
            page.edited = self.unsaved = True
            page.text_image_stale = False
            self.editor.ChangeValue(page.corrected)
            self.say("Editor text replaced. Original OCR retained.")

    def export_working(self):
        page = self.current
        with wx.FileDialog(
            self,
            "Save working image copy",
            wildcard="PNG image (*.png)|*.png",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as dialog:
            if show_modal_dialog(dialog, "Save working image copy") != wx.ID_OK:
                return
            target = Path(dialog.GetPath())
        self.busy = True
        self.say("Saving working copy.")

        def export():
            with working_image(page.working_source, page.turns) as source:
                atomic_copy(source, target)

        self.worker(
            export,
            lambda result: self.finish(
                "Could not save working image."
                if result.exception()
                else "Working image copy saved."
            ),
        )

    def share_page(self):
        from quill.io.picture_clean_copy import prepare_share_picture
        from quill.io.scanning.alt_text import needs_review, page_picture

        page = self.current
        turns = page.turns
        message = "Save safe copy to a new file"
        while True:
            with wx.FileDialog(
                self,
                message,
                wildcard="PNG (*.png)|*.png|JPEG (*.jpg)|*.jpg",
                style=wx.FD_SAVE,
            ) as dialog:
                if show_modal_dialog(dialog, "Save safe copy to a new file") != wx.ID_OK:
                    return
                target = Path(dialog.GetPath())
                format_name = ("PNG", "JPEG")[dialog.GetFilterIndex()]
            # A safe copy is only ever a new file: asked again here, not refused at the end.
            if not target.exists():
                break
            message = EXISTS
        accepted = getattr(self, "share_mask", None)
        if accepted and accepted[0] != page.page_id:
            accepted = None
        prompt, region_text = REDACT_PROMPT, ",".join(map(str, accepted[2])) if accepted else ""
        while True:
            with wx.TextEntryDialog(
                self,
                prompt,
                "Redact safe copy",
                value=region_text,
                style=wx.OK | wx.CANCEL | wx.TE_MULTILINE,
            ) as dialog:
                if show_modal_dialog(dialog, "Redact safe copy") != wx.ID_OK:
                    return
                region_text = dialog.GetValue()
            regions = parse_regions(region_text)
            if regions is not None:
                break
            prompt = REDACT_AGAIN
        self.busy = True
        self.say("Preparing local share copy.")

        def prepare():
            with working_image(page.working_source, turns) as source:
                if accepted:
                    from quill.io.scanning.card_regions import regions as inspect_regions

                    if inspect_regions(source).version != accepted[1]:
                        raise ValueError("Working side changed. Review the mask again.")
                copy = prepare_share_picture(source, format_name, regions)
            # The page's words are bound to its own picture, not to this redacted copy.
            stale = needs_review(page, page_picture(page.working_source, turns)[0].version)
            return copy, stale

        def reviewed(result):
            error = result.exception()
            if error or self.current is not page or page.turns != turns:
                self.finish(
                    (str(error) if isinstance(error, ValueError) else "Could not read the page.")
                    if error
                    else "Page changed. Choose the page again."
                )
                return
            import io

            picture, stale = result.result()
            # Read here, never written: the page's alternative text belongs to
            # the Alternative text window, which binds it to the page's picture.
            decorative = is_decorative(page.alt_purpose)
            short, extended = ("", "") if decorative else (page.alt_short, page.alt_extended)
            words = bool(short.strip() or extended.strip())
            with wx.Dialog(self, title="Review safe copy") as dialog:
                layout = wx.BoxSizer(wx.VERTICAL)
                preview = wx.Image(io.BytesIO(picture.encoded))
                w, h = preview.GetSize()
                scale = min(1, 400 / w, 220 / h)
                layout.Add(
                    wx.StaticBitmap(
                        dialog,
                        bitmap=wx.Bitmap(
                            preview.Scale(max(1, int(w * scale)), max(1, int(h * scale)))
                        ),
                    ),
                    0,
                    wx.ALL,
                    8,
                )
                blacked = "; ".join(
                    " ".join(line.split()) for line in region_text.splitlines() if line.strip()
                )
                info = f"{format_name}, {w} by {h} pixels. " + (
                    f"Blacked out, in percent: {blacked}." if blacked else "Nothing blacked out."
                )
                if decorative:
                    info += " " + DECORATIVE_COPY_NOTE
                elif not words:
                    info += " " + NO_WORDS
                elif stale:
                    info += " " + STALE
                layout.Add(wx.StaticText(dialog, label=info), 0, wx.ALL, 8)
                dialog.SetHelpText(
                    "Check the copy before it is saved: its size, what is blacked out, and "
                    "the page's alternative text, which you can embed in the copy. To change "
                    "the words, cancel and choose Page, Alternative text for page image."
                )
                first = None
                for label, value, explained in (
                    (
                        "&Alternative text:",
                        short,
                        "The page's alternative text. Read only here; it is what gets embedded.",
                    ),
                    (
                        "&Long description:",
                        extended,
                        "The page's long description. Read only here; it is embedded too.",
                    ),
                ):
                    if not value.strip():
                        continue
                    layout.Add(wx.StaticText(dialog, label=label), 0, wx.LEFT | wx.RIGHT, 8)
                    box = wx.TextCtrl(
                        dialog,
                        value=value,
                        style=wx.TE_MULTILINE | wx.TE_READONLY,
                        size=dip_size(dialog, 420, 60),
                        name=label.replace("&", "").rstrip(":"),
                    )
                    box.SetHelpText(explained)
                    layout.Add(box, 0, wx.EXPAND | wx.ALL, 8)
                    first = first or box
                embed = wx.CheckBox(dialog, label="&Embed this text in the copy")
                embed.SetHelpText(
                    "Put the alternative text inside the picture file, where other apps "
                    "and screen readers can find it. Off when the page has no text to embed."
                )
                embed.Enable(words and not decorative)
                layout.Add(embed, 0, wx.ALL, 8)
                layout.Add(dialog.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL, 8)
                apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
                dialog.SetSizerAndFit(layout)
                (first or dialog.FindWindowById(wx.ID_OK)).SetFocus()
                if show_modal_dialog(dialog, "Review safe copy") != wx.ID_OK:
                    self.finish("Share copy cancelled.")
                    return
                embedded = embed.IsEnabled() and embed.IsChecked()
            approval = (picture.version, short, extended) if embedded else None

            def saved(outcome):
                if outcome.exception():
                    self.finish(f"Safe copy not saved. {save_problem(outcome.exception())}")
                    return
                self.finish(
                    "Safe copy saved with its alternative text." if approval else "Safe copy saved."
                )

            self.worker(lambda: picture.save(target, approval, app="QUILL Scan"), saved)

        self.worker(prepare, reviewed)
