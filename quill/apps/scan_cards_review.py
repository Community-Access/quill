"""Keyboard-first local review of experimental card suggestions."""

from dataclasses import replace
from io import BytesIO
from pathlib import Path
from threading import Event

import wx
from PIL import Image

from quill.apps.scan_text_export import save_problem
from quill.io.scanning.card_upright import read_card_as_is
from quill.io.scanning.card_workflow import Draft, card_reader, process_cards, selected_contacts
from quill.io.vcard import export_contacts
from quill.ui.dialog_contract import apply_modal_ids, show_message_box, show_modal_dialog
from quill.ui.dpi import dip_size
from quill.ui.spoken_name import set_spoken_name

TITLE = "Business Cards to Contacts (Experimental)"
FIELDS = (
    ("first_name", "&First name"),
    ("last_name", "&Last name"),
    ("job_title", "&Job title"),
    ("company", "&Company"),
    ("work_phones", "&Work phones"),
    ("mobile_phones", "&Mobile phones"),
    ("faxes", "Fa&x numbers"),
    ("emails", "&Emails"),
    ("website", "Webs&ite"),
    ("address", "A&ddress"),
    ("note", "&Note"),
)
MULTIPLE = {"work_phones", "mobile_phones", "faxes", "emails"}


def plain(label):
    return label.replace("&", "")


def evidence_lines(provenance):
    """Where each suggestion came from, by the names the review's own fields have."""
    return "\n".join(
        f"{plain(label)}: {provenance[key]}" for key, label in FIELDS if key in provenance
    )


class CardReviewDialog(wx.Dialog):
    def __init__(self, parent, readings, prefs, summary):
        super().__init__(parent, title="Business Cards to Contacts (Experimental)")
        self.owner, self.prefs = parent, prefs
        self.drafts = [Draft.from_reading(item) for item in readings]
        self.index = 0
        self.back_selected = False
        self.pending = None
        self.capture_handle = None
        self.alive = True
        self.fields = {}
        root = wx.BoxSizer(wx.VERTICAL)
        summary_label = wx.StaticText(self, label=summary)
        summary_label.Wrap(dip_size(self, 600, 1).width)
        root.Add(summary_label, 0, wx.ALL, 6)
        self.position = wx.StaticText(self, label="")
        root.Add(self.position, 0, wx.ALL, 6)
        self.picture = wx.StaticBitmap(self, bitmap=wx.Bitmap(1, 1))
        root.Add(self.picture, 0, wx.ALL | wx.ALIGN_CENTER, 4)
        grid = wx.FlexGridSizer(cols=2, vgap=3, hgap=8)
        grid.AddGrowableCol(1, 1)
        for key, label in FIELDS:
            grid.Add(wx.StaticText(self, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
            style = wx.TE_MULTILINE if key in MULTIPLE or key in {"address", "note"} else 0
            control = wx.TextCtrl(
                self,
                name=plain(label),
                style=style,
                size=dip_size(self, 350, 44) if style else wx.DefaultSize,
            )
            set_spoken_name(control, plain(label))
            control.SetHelpText(
                f"Review {plain(label)} against Read card text. "
                + (
                    "Put each value on its own line."
                    if key in MULTIPLE
                    else "Leave blank if unsure."
                )
            )
            grid.Add(control, 1, wx.EXPAND)
            self.fields[key] = control
        root.Add(grid, 0, wx.EXPAND | wx.ALL, 8)
        self.approve = wx.CheckBox(self, label="I have &verified these contact details")
        self.approve.SetHelpText(
            "Approve this card for export. Edits clear approval; review again."
        )
        root.Add(self.approve, 0, wx.ALL, 6)
        self.skip = wx.CheckBox(self, label="&Skip this card")
        self.skip.SetHelpText("Exclude this card from export without deleting the image.")
        root.Add(self.skip, 0, wx.ALL, 6)
        for control in self.fields.values():
            control.Bind(wx.EVT_TEXT, lambda e: self.changed(e))
        self.buttons = []
        for labels in (
            (
                ("&Previous card", "Previous card, Page Up.", lambda: self.move(-1)),
                ("Nex&t card", "Next card, Page Down.", lambda: self.move(1)),
                ("&Read card text", "Alt+R reads OCR, provenance and uncertainty.", self.read_text),
            ),
            (
                (
                    "Turn card ri&ght",
                    "Ctrl+Shift+R turns clockwise and rereads locally.",
                    lambda: self.rotate(1),
                ),
                (
                    "Turn card left (&H)",
                    "Ctrl+Shift+L turns counterclockwise and rereads locally.",
                    lambda: self.rotate(-1),
                ),
                (
                    "&Undo last reading",
                    "Restore the preceding reading and corrections.",
                    self.undo_turn,
                ),
            ),
            (
                (
                    "Rescan this card (&Y)",
                    "Acquire a new copy of this business card or choose an image.",
                    self.rescan,
                ),
                (
                    "Add bac&k...",
                    "Explicitly pair another image of the same business card.",
                    self.add_back,
                ),
                (
                    "Select other side (&Z)",
                    "Switch between front and attached back.",
                    self.toggle_side,
                ),
            ),
            (
                (
                    "S&ave contacts...",
                    "Ctrl+S exports only reviewed, unskipped contacts.",
                    self.save,
                ),
                (
                    "Report a pro&blem...",
                    "Open QUILL support form; do not include personal card data.",
                    self.feedback,
                ),
                (
                    "Cl&ose",
                    "Close without writing any additional contact files.",
                    self.close_review,
                ),
            ),
        ):
            row = wx.BoxSizer(wx.HORIZONTAL)
            for label, help_text, action in labels:
                button = wx.Button(self, label=label)
                button.SetHelpText(help_text)
                button.Bind(wx.EVT_BUTTON, lambda e, fn=action: fn())
                row.Add(button, 1, wx.ALL, 3)
                self.buttons.append(button)
            root.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 5)
        self.stop_button = wx.Button(self, label="Cancel card reading")
        self.stop_button.SetHelpText("Cancel rereading and retain previous contact fields.")
        self.stop_button.Bind(wx.EVT_BUTTON, lambda e: self.cancel_read())
        self.stop_button.Hide()
        root.Add(self.stop_button, 0, wx.ALL, 6)
        self.SetSizer(root)
        self.SetMinSize(dip_size(self, 650, 700))
        self.Fit()
        self.Bind(wx.EVT_CHAR_HOOK, self.on_key)
        self.Bind(wx.EVT_CLOSE, self.on_close)
        self.load()
        self.fields["first_name"].SetFocus()

    def changed(self, event):
        self.approve.SetValue(False)
        event.Skip()

    def store(self):
        item = self.drafts[self.index]
        values = {key: control.GetValue() for key, control in self.fields.items()}
        for key in MULTIPLE:
            values[key] = tuple(line.strip() for line in values[key].splitlines() if line.strip())
        item.contact = replace(item.contact, **values)
        item.reviewed = self.approve.GetValue()
        item.skipped = self.skip.GetValue()

    def current_reading(self):
        item = self.drafts[self.index]
        return item.back if self.back_selected and item.back is not None else item.reading

    def load(self):
        item = self.drafts[self.index]
        if item.back is None:
            self.back_selected = False
        reading = self.current_reading()
        for key, control in self.fields.items():
            value = getattr(item.contact, key)
            control.ChangeValue("\n".join(value) if key in MULTIPLE else value)
        self.approve.SetValue(item.reviewed)
        self.skip.SetValue(item.skipped)
        name = " ".join(filter(None, (item.contact.first_name, item.contact.last_name)))
        summary = f"Card {self.index + 1} of {len(self.drafts)}: {name or 'Name not recognized'}"
        if item.contact.company:
            summary += f", {item.contact.company}"
        if reading.orientation_unsure:
            summary += ". Orientation unsure."
        if item.back is not None:
            summary += " Back side." if self.back_selected else " Front side."
        self.position.SetLabel(summary)
        with reading.image.copy() as preview:
            preview.thumbnail((240, 90))
            with preview.convert("RGB") as rgb:
                self.picture.SetBitmap(wx.Bitmap.FromBuffer(rgb.width, rgb.height, rgb.tobytes()))
        self.Layout()
        self.owner._announce(summary)

    def move(self, distance):
        if self.pending:
            return
        self.store()
        self.index = max(0, min(len(self.drafts) - 1, self.index + distance))
        self.back_selected = False
        self.load()
        self.fields["first_name"].SetFocus()

    def read_text(self):
        self.store()
        item = self.drafts[self.index]
        evidence = evidence_lines(item.suggestion.provenance)
        warnings = "\n".join(item.suggestion.warnings)
        sides = [("Front", item.reading)]
        if item.back is not None:
            sides.append(("Back", item.back))
        text = warnings
        for label, reading in sides:
            text += f"\n\n{label}: {reading.message}\n{reading.recognition.text}"
            if reading.recognition.error:
                text += "\nLocal OCR could not read this side. Review or rescan it."
        text += f"\n\nEvidence:\n{evidence}"
        with wx.Dialog(self, title="Read card text") as dialog:
            root = wx.BoxSizer(wx.VERTICAL)
            root.Add(
                wx.StaticText(dialog, label="Recognized card text"),
                0,
                wx.LEFT | wx.RIGHT | wx.TOP,
                8,
            )
            content = wx.TextCtrl(
                dialog,
                value=text,
                name="Recognized card text",
                style=wx.TE_MULTILINE | wx.TE_READONLY,
            )
            content.SetHelpText("Review the local OCR and field sources. Nothing is editable here.")
            root.Add(content, 1, wx.EXPAND | wx.ALL, 8)
            root.Add(dialog.CreateButtonSizer(wx.OK), 0, wx.ALL | wx.EXPAND, 8)
            apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_OK)
            dialog.SetSizer(root)
            dialog.SetSize(dip_size(dialog, 600, 430))
            content.SetFocus()
            show_modal_dialog(dialog, "Read card text")

    def cancel_read(self):
        if self.pending:
            self.pending.set()
            if self.capture_handle is not None:
                self.capture_handle.cancel()

    def set_pending(self, pending):
        self.pending = pending
        self.stop_button.Show(bool(pending))
        if pending:
            self.stop_button.SetFocus()
        for control in (*self.fields.values(), self.approve, self.skip, *self.buttons):
            control.Enable(not pending)
        self.Layout()

    def rotate(self, turn):
        if self.pending:
            return
        self.store()
        if (
            show_message_box(
                "Turning and rereading replaces this card's suggestions. "
                "Undo restores current edits. Continue?",
                TITLE,
                wx.YES_NO | wx.NO_DEFAULT,
                self,
            )
            != wx.YES
        ):
            return
        item = self.drafts[self.index]
        reading = self.current_reading()
        back = self.back_selected
        stop = Event()
        self.set_pending(stop)
        self.owner._announce("Reading turned card. Escape cancels.")

        def task():
            direction = Image.Transpose.ROTATE_270 if turn == 1 else Image.Transpose.ROTATE_90
            with reading.image.transpose(direction) as turned:
                return read_card_as_is(
                    turned, card_reader(self.prefs, stop), self.prefs.engine, cancelled=stop.is_set
                )

        def ready(result):
            if not self.alive or self.pending is not stop:
                return
            self.set_pending(None)
            if stop.is_set():
                self.owner._announce("Card reread cancelled. Previous reading kept.")
            else:
                try:
                    replacement = item.with_reading(result.result(), back=back)
                    self.drafts[self.index] = replacement
                    self.owner._announce("Card turned and read again.")
                except Exception:
                    self.owner._announce("Could not read turned card. Previous reading kept.")
            self.load()
            self.fields["first_name"].SetFocus()

        self.owner.worker(task, ready)

    def toggle_side(self):
        if self.pending:
            return
        self.store()
        if self.drafts[self.index].back is None:
            self.owner._announce("No back side attached.")
            return
        self.back_selected = not self.back_selected
        self.load()

    def add_back(self):
        if self.pending:
            return
        if (
            show_message_box(
                "Only add the back of this same business card. Do not use an ID or payment card. "
                "The combined suggestions must be reviewed again. Continue?",
                TITLE,
                wx.YES_NO | wx.NO_DEFAULT,
                self,
            )
            == wx.YES
        ):
            self.rescan(adding_back=True)

    def rescan(self, *, adding_back=False):
        """Replace just the current review image, never a page or original file."""
        if self.pending:
            return
        self.store()
        item = self.drafts[self.index]
        back = self.back_selected or adding_back
        with wx.SingleChoiceDialog(
            self,
            "Capture only this business card side. Previous edits can be restored with Undo.",
            "Rescan business card",
            ["Acquire from selected flatbed", "Choose a new image file"],
        ) as dialog:
            if show_modal_dialog(dialog, "Rescan business card") != wx.ID_OK:
                return
            flatbed = dialog.GetSelection() == 0
        stop = Event()

        def ready(result):
            if not self.alive or self.pending is not stop:
                return
            self.set_pending(None)
            self.capture_handle = None
            if stop.is_set():
                self.owner._announce("Card rescan cancelled; previous review kept.")
            else:
                try:
                    readings, warning = result.result()
                    if len(readings) != 1 or warning:
                        raise ValueError("Expected exactly one separate card.")
                    replacement = item.with_reading(readings[0], back=back)
                    self.back_selected = back
                    self.drafts[self.index] = replacement
                    self.owner._announce("Card rescanned. Review every field again.")
                except Exception:
                    self.owner._announce("Could not read exactly one card. Previous review kept.")
            self.load()
            self.fields["first_name"].SetFocus()

        def reread(loader):
            def task():
                with loader() as image:
                    return process_cards(image, 1, False, self.prefs, stop)

            self.owner.worker(task, ready)

        if flatbed:
            index = self.owner.scanners.GetSelection()
            if not 0 <= index < len(self.owner.devices):
                self.owner._announce("No flatbed selected. Previous review kept.")
                return
            self.set_pending(stop)
            self.owner._announce("Acquiring one business card. Escape cancels.")
            from quill.io.scanning import start_flatbed

            def acquired(page, issue):
                self.capture_handle = None
                if not self.alive or self.pending is not stop:
                    return
                if page is None or issue or stop.is_set():
                    self.set_pending(None)
                    self.owner._announce("Acquisition did not complete. Previous review kept.")
                    self.fields["first_name"].SetFocus()
                    return
                reread(lambda: Image.open(BytesIO(page.to_png())))

            try:
                profile = getattr(self.owner, "active_scan_profile", None)
                kwargs = (
                    {}
                    if profile is None
                    else {
                        "dpi": profile.dpi,
                        "color": profile.color,
                        "timeout": float(profile.timeout),
                    }
                )
                self.capture_handle = start_flatbed(
                    *self.owner.devices[index][1:],
                    lambda page, issue: wx.CallAfter(acquired, page, issue),
                    **kwargs,
                )
            except Exception:
                self.set_pending(None)
                self.owner._announce("Could not acquire card. Previous review kept.")
                self.fields["first_name"].SetFocus()
        else:
            with wx.FileDialog(
                self,
                "Choose business card image",
                wildcard="Pictures (*.png;*.jpg;*.jpeg;*.bmp)|*.png;*.jpg;*.jpeg;*.bmp",
                style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
            ) as picker:
                if show_modal_dialog(picker, "Choose business card image") != wx.ID_OK:
                    return
                source = Path(picker.GetPath())
            self.set_pending(stop)
            self.owner._announce("Reading a new card image. Escape cancels.")
            reread(lambda: Image.open(source))

    def undo_turn(self):
        if self.pending:
            return
        item = self.drafts[self.index]
        if item.undo is None:
            self.owner._announce("No card turn to undo.")
            return
        item.reading, item.suggestion, item.contact, item.reviewed, item.back = item.undo
        item.undo = None
        self.load()

    def save(self):
        if self.pending:
            return
        self.store()
        try:
            contacts = selected_contacts(self.drafts)
            with wx.SingleChoiceDialog(
                self,
                "Choose export format.",
                TITLE,
                [
                    "One vCard file for all contacts",
                    "One vCard 3.0 file per contact",
                    "One vCard 4.0 file for all contacts",
                ],
            ) as chooser:
                if show_modal_dialog(chooser, TITLE) != wx.ID_OK:
                    return
                mode = chooser.GetSelection()
            if mode == 1:
                with wx.DirDialog(self, "Choose contact export folder") as picker:
                    if show_modal_dialog(picker, "Choose contact export folder") != wx.ID_OK:
                        return
                    dest = Path(picker.GetPath())
            else:
                with wx.FileDialog(
                    self,
                    "Save contacts",
                    defaultFile="contacts.vcf",
                    wildcard="vCard (*.vcf)|*.vcf",
                    style=wx.FD_SAVE,
                ) as picker:
                    if show_modal_dialog(picker, "Save contacts") != wx.ID_OK:
                        return
                    dest = Path(picker.GetPath())
            export_contacts(
                contacts, dest, separate=mode == 1, version="4.0" if mode == 2 else "3.0"
            )
            noun = "contact" if len(contacts) == 1 else "contacts"
            self.owner._announce(
                f"Saved {len(contacts)} {noun}, {len(self.drafts) - len(contacts)} skipped."
            )
        except (ValueError, OSError) as error:
            show_message_box(save_problem(error), TITLE, wx.OK, self)

    def feedback(self):
        if (
            show_message_box(
                "Do not include card images or contact details in your report. Open support?",
                TITLE,
                wx.YES_NO | wx.NO_DEFAULT,
                self,
            )
            == wx.YES
        ):
            from quill.apps.scan_help_commands import installed
            from quill.ui.support_dialog import open_support_message

            open_support_message(
                self,
                source_app="QUILL Scan",
                app_version=installed(),
                prefill_summary="Business Cards to Contacts (Experimental)",
                prefill_body="Describe what happened without card images or contact details.",
                extra={},
            )

    def on_key(self, event):
        key = event.GetKeyCode()
        if self.pending:
            if key == wx.WXK_ESCAPE:
                self.cancel_read()
            else:
                event.Skip()
            return
        if key == wx.WXK_PAGEUP:
            self.move(-1)
        elif key == wx.WXK_PAGEDOWN:
            self.move(1)
        elif event.ControlDown() and event.ShiftDown() and key in (ord("R"), ord("L")):
            self.rotate(1 if key == ord("R") else -1)
        elif event.ControlDown() and key == ord("S"):
            self.save()
        elif key == wx.WXK_ESCAPE:
            self.close_review()
        else:
            event.Skip()

    def close_review(self):
        if self.pending:
            self.cancel_read()
            return
        if (
            show_message_box(
                "Close this review? Unsaved contact edits are discarded.",
                TITLE,
                wx.YES_NO | wx.NO_DEFAULT,
                self,
            )
            == wx.YES
        ):
            self.alive = False
            self.EndModal(wx.ID_CANCEL)

    def on_close(self, event):
        self.close_review()
        if event.CanVeto():
            event.Veto()
