"""Move existing page records without replacing their images or text."""

from dataclasses import replace
from pathlib import Path
from threading import Event
from uuid import uuid4

import wx

from quill.apps.scan_pair import PairCommands
from quill.io.scanning.alt_text import offer_file_alt_text
from quill.io.scanning.document import ScanPage, WorkingImageUndo
from quill.io.scanning.inbox import import_image
from quill.io.scanning.session import MAX_PAGES, MAX_SESSION
from quill.ui.dialog_contract import apply_modal_ids, show_message_box, show_modal_dialog
from quill.ui.spin_value import spin_value


class AssemblyCommands(PairCommands):
    move_history = ()

    def confirm_discard(self):
        return (
            not self.unsaved
            or show_message_box(
                "Discard unsaved changes? Save a session or export the pages you want to keep.",
                "QUILL Scan",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                self,
            )
            == wx.YES
        )

    def assembly_commands(self):
        return [
            *self.pair_commands(),
            ("move_page", "Move current page to position...", self.move_page),
            (
                "insert_page",
                "Insert image before current page...",
                lambda: self.assembly_import(False),
            ),
            (
                "replace_page",
                "Replace working image from file...",
                lambda: self.assembly_import(True),
            ),
            ("crop_page", "Crop working side by percentages...", self.crop_side),
            ("correct_image", "Correct this page image...", self.correct_image),
            ("rescan_page", "Rescan current working image...", self.rescan_page),
            ("remove_page", "Remove current page...", self.remove_page),
            ("undo_move", "Undo last arrangement", self.undo_page_move),
        ]

    def assembly_states(self):
        return {
            **self.pair_states(),
            "insert_page": not self.busy and len(self.pages) < MAX_PAGES,
            "crop_page": not self.busy and self.current is not None,
            "correct_image": not self.busy and self.current is not None,
            "replace_page": not self.busy and self.current is not None,
            "rescan_page": not self.busy
            and self.current is not None
            and self.scanners.GetSelection() != wx.NOT_FOUND,
            "remove_page": not self.busy and self.current is not None,
            "move_page": not self.busy and len(self.pages) > 1,
            "undo_move": not self.busy
            and bool(self.move_history or (self.current and self.current.image_undo)),
        }

    def move_page(self):
        if self.busy or self.current is None or len(self.pages) < 2:
            return
        page = self.current
        original = next(i for i, p in enumerate(self.pages) if p is page)
        labels = [f"Position {i + 1} of {len(self.pages)}" for i in range(len(self.pages))]
        with wx.SingleChoiceDialog(
            self, "Choose the final position of the current page.", "Move page", labels
        ) as dialog:
            dialog.SetSelection(original)
            if show_modal_dialog(dialog, "Move page") != wx.ID_OK:
                return
            target = dialog.GetSelection()
        if original == target:
            return
        self.remember(lambda: self.relocate(self.pages.index(page), original))
        self.relocate(original, target)

    def undo_page_move(self):
        if self.busy:
            return
        if not self.move_history:
            page = self.current
            if page is not None and page.image_undo is not None:
                self.restore_working_image(page, page.image_undo)
            return
        revert = self.move_history[-1]
        self.move_history = self.move_history[:-1]
        revert()
        self.update()

    def relocate(self, source, target):
        moved = self.pages.pop(source)
        self.pages.insert(target, moved)
        self.page_list.SetItems([p.label(i) for i, p in enumerate(self.pages, 1)])
        self.select_page(next(i for i, p in enumerate(self.pages) if p is self.current))
        self.unsaved = True
        self.say(f"Moved page {source + 1} to position {target + 1}.")

    def remember(self, revert):
        self.move_history = (*self.move_history[-63:], revert)

    def new_capture_record(self):
        return ScanPage(Path(self.storage.name) / f"capture-{uuid4().hex}.png")

    def redraw_pages(self, focus):
        self.page_list.SetItems([p.label(i) for i, p in enumerate(self.pages, 1)])
        if focus is not None:
            self.select_page(self.pages.index(focus))
        else:
            self.current = None
            self.editor.ChangeValue("")
            self.editor.SetEditable(False)
            self.page_list.SetFocus()
        self.unsaved = True
        self.update()

    def picture_file_of(self, page):
        """The person's own picture file behind *page*, if it is still there and
        no other page in the document came from it; otherwise None."""
        if not page.source_file:
            return None
        path = Path(page.source_file)
        shared = any(p is not page and p.source_file == page.source_file for p in self.pages)
        return path if path.is_file() and not shared else None

    def remove_page(self):
        """Remove the current page (Delete in the page list, or the Page menu).

        Scan > Scanning options decides whether to ask, and, when it does not,
        whether the page's own picture file goes to the Recycle Bin with it.
        The page comes back with Ctrl+Z (Edit > Undo, which reaches Page >
        Arrange > Undo last arrangement outside a text box); a file sent to the
        Recycle Bin comes back from there.
        """
        page = self.current
        if page is None or self.busy:
            return
        index = self.pages.index(page)
        picture = self.picture_file_of(page)
        options = self.options
        delete_file = bool(picture) and options.remove_picture_files
        if options.ask_before_removing:
            answer = self.ask_to_remove(index, picture)
            if answer is None:
                return
            delete_file = answer
        self.remove_record(page)

        def undo():
            self.pages.insert(index, page)
            self.redraw_pages(page)
            self.say("Removed page restored.")

        self.remember(undo)
        if not delete_file:
            self.say("Page removed. Press Ctrl+Z to bring it back.")
            return
        from quill.platform.windows.recycle_bin import send_to_recycle_bin

        if send_to_recycle_bin(picture):
            self.say(
                f"Page removed, and {picture.name} sent to the Recycle Bin. "
                "Press Ctrl+Z to bring the page back."
            )
        else:
            self.say(f"Page removed. {picture.name} could not be deleted and is still there.")

    def ask_to_remove(self, index, picture):
        """True: remove the page and its file; False: the page only; None: neither."""
        if picture is None:
            answer = show_message_box(
                f"Remove page {index + 1} from this document?",
                "Remove page",
                wx.YES_NO | wx.NO_DEFAULT,
                self,
            )
            return False if answer == wx.YES else None
        answer = show_message_box(
            f"Remove page {index + 1} from this document?\n\n"
            f"It came from a picture on this computer: {picture.name}, in {picture.parent}. "
            "Also send that picture to the Recycle Bin?\n\n"
            "Yes removes the page and the picture. No removes only the page. "
            "Cancel keeps both.\n\n"
            "To stop being asked, turn off Ask before removing a page, under Scan, "
            "Scanning options.",
            "Remove page",
            wx.YES_NO | wx.CANCEL | wx.CANCEL_DEFAULT,
            self,
        )
        if answer == wx.CANCEL:
            return None
        return answer == wx.YES

    def take_out_inserted(self, page):
        """Undo an insertion, and say so: a page leaving silently is a page lost."""
        if page not in self.pages:
            return
        number = self.pages.index(page) + 1
        self.remove_record(page)
        self.say(f"Inserted page {number} taken out.")

    def remove_record(self, page):
        index = self.pages.index(page)
        self.pages.pop(index)
        focus = self.current
        if focus is page:
            focus = self.pages[min(index, len(self.pages) - 1)] if self.pages else None
        self.redraw_pages(focus)

    def estimate_page_margins(self):
        page = self.current
        if page is None or self.busy:
            return
        source = page.working_source
        turns = page.turns
        self.busy = True
        self.say("Estimating page margins.")

        def estimate():
            from PIL import Image

            from quill.io.scanning.image_correction import estimate_margins
            from quill.io.scanning.working_page import working_image

            with working_image(source, turns) as oriented:
                with Image.open(oriented) as image:
                    estimate = estimate_margins(image)
                    return estimate, estimate.as_percent(image.width, image.height)

        def ready(result):
            self.busy = False
            if result.exception():
                self.finish("Could not estimate page margins.")
                return
            estimate, percents = result.result()
            left, top, right, bottom = percents
            message = (
                f"Estimated margins: left {left} percent, top {top} percent, "
                f"right {right} percent, bottom {bottom} percent."
            )
            answer = show_message_box(
                message + "\n\nApply these margins as a content crop?",
                "Estimate page margins",
                wx.YES_NO | wx.NO_DEFAULT,
                self,
            )
            if answer == wx.YES:
                self.crop_side(f"{left} {top} {right} {bottom} 2")
            else:
                self.finish(message)

        self.worker(estimate, ready)

    def assembly_import(self, replace):
        if self.busy:
            return
        anchor = self.current
        with wx.FileDialog(
            self,
            "Choose local replacement or insert image",
            wildcard="PNG and JPEG|*.png;*.jpg;*.jpeg",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as dlg:
            if show_modal_dialog(dlg, "Choose page image") != wx.ID_OK:
                return
            source = Path(dlg.GetPath())
        record = self.new_capture_record()
        self.busy = True
        self.say("Reading selected image.")

        def read():
            used = sum(p.stat().st_size for p in Path(self.storage.name).rglob("*.png"))
            evidence = import_image(source, record.image, MAX_SESSION - used)
            # A replacement keeps the page's own text; only an inserted page is offered
            # the alternative text its picture file carries.
            return evidence, (not replace) and offer_file_alt_text(record, source)

        def saved(result):
            if result.exception():
                self.finish(f"Image unchanged. {result.exception()}")
                return
            record.import_evidence, offered = result.result()
            if replace:
                self.complete_rescan(anchor, record, "")
            else:
                self.pages.insert(self.pages.index(anchor) if anchor else 0, record)
                self.remember(lambda: self.take_out_inserted(record))
                self.redraw_pages(record)
                own = (
                    " Its picture brought its own alternative text; review it with "
                    "Alternative text."
                    if offered
                    else ""
                )
                self.finish(f"Page inserted. Press Ctrl+Z to take it out again.{own}")

        self.worker(read, saved)

    def crop_side(self, initial="0 0 0 0"):
        from quill.io.scanning.card_crop import crop_side
        from quill.io.scanning.geometry import working_geometry

        page = self.current
        if page is None or self.busy:
            return
        with wx.TextEntryDialog(
            self,
            "Percent to remove from left, top, right and bottom, separated by spaces. "
            "An optional fifth percentage adds padding to every edge. Zero keeps an edge. "
            "Cancel keeps all edges.",
            "Crop working side",
            initial,
        ) as dialog:
            if show_modal_dialog(dialog, "Crop working side") != wx.ID_OK:
                return
            try:
                values = tuple(int(part) for part in dialog.GetValue().split())
                if len(values) == 5:
                    *insets, padding = values
                    if any(not 0 <= n < 100 for n in values):
                        raise ValueError
                    margins = tuple(max(0, n - padding) for n in insets)
                else:
                    margins = values
            except ValueError:
                self.say("Crop unchanged. Enter four whole percentages.")
                return
        if margins == (0, 0, 0, 0):
            self.say("All edges retained.")
            return
        record = self.new_capture_record()
        source, turns = page.working_source, page.turns
        snapshot = replace(page)
        self.busy = True
        self.say("Cropping local working copy.")

        def finished(result):
            if result.exception():
                self.finish(f"Crop unchanged. {result.exception()}")
            elif (
                self.current is not page
                or page.turns != turns
                or page.working_source != source
                or not any(existing is page for existing in self.pages)
            ):
                record.image.unlink(missing_ok=True)
                self.finish("Page changed. The crop was not applied.")
            else:
                record.geometry = result.result()
                self.complete_rescan(page, record, "")
                self.say("Working side cropped. Press Ctrl+Z to restore its edges.")

        def crop():
            geometry = working_geometry(snapshot)
            steps = crop_side(source, turns, record.image, margins)
            if geometry and working_geometry(snapshot) != geometry:
                record.image.unlink(missing_ok=True)
                raise ValueError("Page image changed during cropping.")
            try:
                if geometry:
                    return geometry.append(*steps).with_working_image(record.image)
                return None
            except (OSError, ValueError):
                return None

        self.worker(crop, finished)

    def correct_image(self):
        from quill.io.scanning.image_correction import CorrectionOptions

        page = self.current
        if page is None or self.busy:
            return
        with wx.Dialog(self, title="Correct page image") as dialog:
            layout = wx.BoxSizer(wx.VERTICAL)
            intro = wx.StaticText(
                dialog,
                label=(
                    "Choose optional corrections for this working image. Corrections are applied "
                    "locally, the original picture is retained, and OCR text is kept for undo."
                ),
            )
            intro.Wrap(dialog.FromDIP(460))
            layout.Add(intro, 0, wx.ALL, 8)

            grayscale = wx.CheckBox(dialog, label="Convert to &grayscale")
            grayscale.SetHelpText("Keep brightness only, removing colour.")
            contrast = wx.CheckBox(dialog, label="Stretch &contrast")
            contrast.SetHelpText("Expand the darkest and lightest useful tones across the range.")
            median = wx.CheckBox(dialog, label="Remove &noise with median filter")
            median.SetHelpText("Reduce isolated speckles while preserving broad strokes.")
            deskew = wx.CheckBox(dialog, label="Correct &tilt automatically")
            deskew.SetHelpText("Estimate and straighten a slight whole-page tilt.")
            crop = wx.CheckBox(dialog, label="Crop to cont&ent automatically")
            crop.SetHelpText("Trim large plain border areas. This does not edit the original.")
            for control in (grayscale, contrast, median, deskew, crop):
                layout.Add(control, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
            layout.Add(
                wx.StaticText(dialog, label="Image &inversion:"), 0, wx.LEFT | wx.RIGHT | wx.TOP, 8
            )
            invert = wx.Choice(
                dialog,
                choices=["Do not invert", "Automatic light-on-dark inversion", "Always invert"],
            )
            invert.SetSelection(0)
            invert.SetName("Image inversion")
            invert.SetHelpText(
                "Automatic detects a dark page and makes it light; Always invert forces inversion "
                "for a known reversed image; Do not invert leaves colours unchanged."
            )
            layout.Add(invert, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
            layout.Add(
                wx.StaticText(dialog, label="&Black and white:"), 0, wx.LEFT | wx.RIGHT | wx.TOP, 8
            )
            threshold_mode = wx.Choice(
                dialog,
                choices=[
                    "Off",
                    "Automatic threshold (Otsu)",
                    "Manual threshold",
                    "Automatic local threshold",
                ],
            )
            threshold_mode.SetName("Black and white")
            threshold_mode.SetSelection(0)
            threshold_mode.SetHelpText(
                "Choose a global automatic threshold, manual threshold, or local automatic "
                "threshold for uneven lighting, or leave black and white off."
            )
            layout.Add(threshold_mode, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
            layout.Add(
                wx.StaticText(dialog, label="Manual threshold &level:"),
                0,
                wx.LEFT | wx.RIGHT | wx.TOP,
                8,
            )
            threshold = wx.SpinCtrl(dialog, min=0, max=255, initial=128)
            threshold.SetName("Manual threshold level")
            threshold.SetHelpText(
                "Used only with manual threshold. Pixels at or above this level become white."
            )
            layout.Add(threshold, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
            layout.Add(
                wx.StaticText(dialog, label="Correction &preset:"),
                0,
                wx.LEFT | wx.RIGHT | wx.TOP,
                8,
            )
            preset = wx.Choice(
                dialog,
                choices=[
                    "Custom: leave controls as they are",
                    "Light cleanup: grayscale and contrast",
                    "Uneven lighting: grayscale and local threshold",
                    "Straighten page: automatic tilt correction",
                ],
            )
            preset.SetSelection(0)
            preset.SetHelpText(
                "Choosing a preset replaces the correction selections above. "
                "You can adjust them before applying."
            )
            layout.Add(preset, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

            def choose_preset(_event):
                selected = preset.GetSelection()
                if selected == 0:
                    return
                grayscale.SetValue(selected in (1, 2))
                contrast.SetValue(selected == 1)
                median.SetValue(False)
                deskew.SetValue(selected == 3)
                crop.SetValue(False)
                invert.SetSelection(0)
                threshold_mode.SetSelection(3 if selected == 2 else 0)
                threshold.SetValue(128)

            preset.Bind(wx.EVT_CHOICE, choose_preset)
            layout.Add(
                wx.StaticText(
                    dialog,
                    label="A preset replaces the selections above; adjust them before Apply.",
                ),
                0,
                wx.LEFT | wx.RIGHT | wx.BOTTOM,
                8,
            )
            layout.Add(dialog.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL, 8)
            dialog.SetSizerAndFit(layout)
            dialog.SetHelpText(
                "Choose only the corrections needed for this page. Nothing changes until Apply."
            )
            apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
            if dialog.FindWindow(wx.ID_OK) is not None:
                dialog.FindWindow(wx.ID_OK).SetLabel("Apply")
                dialog.FindWindow(wx.ID_OK).SetDefault()
            grayscale.SetFocus()
            if show_modal_dialog(dialog, "Correct page image") != wx.ID_OK:
                return
            inversion = ("off", "auto", "on")[invert.GetSelection()]
            level = (None, "auto", spin_value(threshold), "local")[threshold_mode.GetSelection()]
            options = CorrectionOptions(
                grayscale=grayscale.IsChecked(),
                inversion=inversion,
                contrast=contrast.IsChecked(),
                median=median.IsChecked(),
                deskew=deskew.IsChecked(),
                content_crop=crop.IsChecked(),
                threshold=level,
            )

        self.correct_working_image(page, options)

    def correct_working_image(self, page, options):
        from quill.io.scanning.geometry import working_geometry
        from quill.io.scanning.image_correction import CorrectionCancelled, apply_correction

        if not (
            options.grayscale
            or options.inversion != "off"
            or options.contrast
            or options.median
            or options.deskew
            or options.content_crop
            or options.threshold is not None
        ):
            self.say("No image corrections selected. The page is unchanged.")
            return

        record = self.new_capture_record()
        source, turns = page.working_source, page.turns
        snapshot = replace(page)
        stop = self.ocr_cancel = Event()
        self.busy = True
        self.say("Correcting local working copy. Escape requests a stop.")

        def discard_output(message):
            try:
                record.image.unlink(missing_ok=True)
            except OSError as error:
                self.finish(f"{message} Could not remove temporary copy {record.image}: {error}")
                return
            self.finish(message)

        def finished(result):
            if self.ocr_cancel is stop:
                self.ocr_cancel = None
            error = result.exception()
            if isinstance(error, CorrectionCancelled):
                self.finish("Image correction stopped. Prior image and text retained.")
            elif error:
                self.finish(f"Image correction failed. Prior image retained. {error}")
            elif stop.is_set():
                discard_output("Image correction stopped. Prior image and text retained.")
            elif (
                self.current is not page
                or page.turns != turns
                or page.working_source != source
                or not any(existing is page for existing in self.pages)
            ):
                discard_output("Page changed. The image correction was not applied.")
            else:
                record.geometry = result.result()
                self.complete_rescan(page, record, "")
                self.say(
                    "Working image corrected. Earlier text is retained but may not match. "
                    "Read this page again, or press Ctrl+Z to restore the prior image."
                )

        def correct():
            def progress(message):
                def announce():
                    if (
                        self.ocr_cancel is stop
                        and self.busy
                        and not self.closed
                        and not stop.is_set()
                    ):
                        self.say(message)

                wx.CallAfter(announce)

            geometry = working_geometry(snapshot)
            steps = apply_correction(
                source, turns, record.image, options, cancel=stop, progress=progress
            )
            if geometry and working_geometry(snapshot) != geometry:
                record.image.unlink(missing_ok=True)
                raise ValueError("Page image changed during correction.")
            try:
                if geometry:
                    return geometry.append(*steps).with_working_image(record.image)
                return None
            except (OSError, ValueError):
                return None

        self.worker(correct, finished)

    def rescan_page(self):
        if (
            show_message_box(
                "Rescan this page? Its original image and text are retained.",
                "Rescan page",
                wx.YES_NO | wx.NO_DEFAULT,
                self,
            )
            == wx.YES
        ):
            self.scan(False, replace_page=self.current)

    def complete_rescan(self, page, record, issue):
        if issue:
            record.image.unlink(missing_ok=True)
            self.finish(f"Replacement cancelled. Prior image retained. {issue}")
            return
        previous_undo = page.image_undo
        old = WorkingImageUndo(
            page.replacement,
            page.turns,
            page.history,
            page.candidate,
            page.import_evidence,
            page.problem,
            page.original,
            page.corrected,
            page.attempted,
            page.reading,
            tuple(page.comparison),
            page.text_image_stale,
            page.summary,
            page.notes,
            page.geometry,
            page.mail_review,
            page.table_review,
            page.table_review_stale,
        )

        def undo():
            self.restore_working_image(page, old, previous_undo)

        self.remember(undo)
        page.image_undo = old
        page.replacement = record.image
        page.geometry = record.geometry
        page.text_image_stale = bool(
            page.text_image_stale
            or page.attempted
            or page.original
            or page.corrected
            or page.reading
            or page.comparison
        )
        page.reading, page.comparison = None, []
        page.summary, page.notes = "", ()
        page.mail_review = None
        page.table_review = None
        page.table_review_stale = False
        page.turns, page.history, page.candidate, page.problem = 0, (), None, ""
        page.import_evidence = record.import_evidence
        self.unsaved = True
        self.finish(
            "Working image replaced. Earlier text and edits are retained but may not match. "
            "To read the new picture, choose Read, Read this page again."
        )

    def restore_working_image(self, page, old, previous_undo=None):
        page.replacement = old.replacement
        page.geometry = old.geometry
        page.turns, page.history, page.candidate = old.turns, old.history, old.candidate
        page.import_evidence, page.problem = old.import_evidence, old.problem
        page.original, page.attempted = old.original, old.attempted
        page.reading, page.comparison = old.reading, list(old.comparison)
        page.text_image_stale = old.text_image_stale or page.corrected != old.corrected
        page.image_undo = previous_undo
        page.summary, page.notes = old.summary, old.notes
        page.mail_review = old.mail_review
        page.table_review = old.table_review
        page.table_review_stale = old.table_review_stale
        if page.corrected != page.original:
            page.edited = True
        self.redraw_pages(page)
        self.say("Previous working image restored. Editor text retained.")
