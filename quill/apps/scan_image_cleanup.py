"""Image > Clean up image, Crop and the one-step corrections built on them.

Split out of :mod:`quill.apps.scan_assembly` (GATE-11) when the picture tools
moved to their own top-level Image menu (wv.md, 2026-12-22): page order stayed
behind in Page > Arrange, and everything that changes the picture lives here.

Every change makes a new private working copy through
:func:`quill.io.scanning.image_correction.apply_correction`. The original scan
(``ScanPage.image``) is never written to, which is what lets Image > Revert to
original image always get back to it.
"""

from dataclasses import replace
from threading import Event

import wx

from quill.ui.dialog_contract import apply_modal_ids, show_message_box, show_modal_dialog
from quill.ui.spin_value import spin_value

#: The three ways Image > Crop can crop, in the order the chooser lists them.
CROP_WAYS = (
    "Crop to content automatically",
    "Estimate the margins, then decide",
    "Enter percentages to remove from each edge",
)


class ScanImageCleanup:
    def choose_crop(self):
        """Image > Crop: automatic, from estimated margins, or by percentages."""
        from quill.io.scanning.image_correction import CorrectionOptions

        page = self.current
        if page is None or self.busy:
            return
        with wx.SingleChoiceDialog(
            self, "How do you want to crop this page's picture?", "Crop", list(CROP_WAYS)
        ) as dialog:
            dialog.SetHelpText(
                "Crop to content trims plain borders on its own. Estimate the margins says "
                "how much border each edge has and asks before cropping. Percentages lets you "
                "say how much to remove from each edge. The original scan is kept."
            )
            if show_modal_dialog(dialog, "Crop") != wx.ID_OK:
                return
            way = dialog.GetSelection()
        if way == 0:
            self.correct_working_image(
                page,
                CorrectionOptions(inversion="off", content_crop=True),
                "Picture cropped to its content. Alt+Shift+Z restores its edges.",
            )
        elif way == 1:
            self.estimate_page_margins()
        else:
            self.crop_side()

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
                message + "\n\nOpen the crop percentages with these margins filled in?",
                "Estimate page margins",
                wx.YES_NO | wx.NO_DEFAULT,
                self,
            )
            if answer == wx.YES:
                self.crop_side(f"{left} {top} {right} {bottom} 2")
            else:
                self.finish(message)

        self.worker(estimate, ready)

    def correct_image(self):
        """Image > Clean up image: the corrections, chosen together, applied at once."""
        from quill.io.scanning.image_correction import BRIGHTNESS_LIMIT, CorrectionOptions

        page = self.current
        if page is None or self.busy:
            return
        with wx.Dialog(self, title="Clean up image") as dialog:
            layout = wx.BoxSizer(wx.VERTICAL)
            intro = wx.StaticText(
                dialog,
                label=(
                    "Choose the clean-up this page's picture needs. Changes are made to a "
                    "working copy on this computer; the original scan is kept, and the "
                    "page's text is kept for undo."
                ),
            )
            intro.Wrap(dialog.FromDIP(460))
            layout.Add(intro, 0, wx.ALL, 8)

            layout.Add(
                wx.StaticText(dialog, label="Clean-up &preset:"),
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
                    "Dark photo: lighten by 30 percent and stretch contrast",
                ],
            )
            preset.SetName("Clean-up preset")
            preset.SetSelection(0)
            preset.SetHelpText(
                "Choosing a preset replaces the selections below. "
                "You can adjust them before applying."
            )
            layout.Add(preset, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

            def choose_preset(_event):
                selected = preset.GetSelection()
                if selected == 0:
                    return
                grayscale.SetValue(selected in (1, 2))
                contrast.SetValue(selected in (1, 4))
                median.SetValue(False)
                deskew.SetValue(selected == 3)
                crop.SetValue(False)
                brightness.SetValue(30 if selected == 4 else 0)
                invert.SetSelection(0)
                threshold_mode.SetSelection(3 if selected == 2 else 0)
                threshold.SetValue(128)
                manual_only(None)

            preset.Bind(wx.EVT_CHOICE, choose_preset)
            layout.Add(
                wx.StaticText(
                    dialog,
                    label="A preset replaces the selections below; adjust them before Apply.",
                ),
                0,
                wx.LEFT | wx.RIGHT | wx.BOTTOM,
                8,
            )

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
                wx.StaticText(dialog, label="B&rightness, in percent:"),
                0,
                wx.LEFT | wx.RIGHT | wx.TOP,
                8,
            )
            brightness = wx.SpinCtrl(dialog, min=-BRIGHTNESS_LIMIT, max=BRIGHTNESS_LIMIT, initial=0)
            brightness.SetName("Brightness, in percent")
            brightness.SetHelpText(
                "Lighten a dark photo with a positive number, up to 100, or darken a pale "
                "one with a negative number, down to minus 100. Zero leaves it as it is."
            )
            layout.Add(brightness, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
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

            def manual_only(_event):
                # The level means something only with a manual threshold.
                threshold.Enable(threshold_mode.GetSelection() == 2)

            threshold_mode.Bind(wx.EVT_CHOICE, manual_only)
            manual_only(None)
            layout.Add(dialog.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL, 8)
            dialog.SetSizerAndFit(layout)
            dialog.SetHelpText(
                "Choose only the clean-up this page needs. Nothing changes until Apply."
            )
            apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
            if dialog.FindWindow(wx.ID_OK) is not None:
                dialog.FindWindow(wx.ID_OK).SetLabel("Apply")
                dialog.FindWindow(wx.ID_OK).SetDefault()
            preset.SetFocus()
            if show_modal_dialog(dialog, "Clean up image") != wx.ID_OK:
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
                brightness=max(-BRIGHTNESS_LIMIT, min(BRIGHTNESS_LIMIT, spin_value(brightness))),
            )

        self.correct_working_image(page, options)

    def correct_working_image(self, page, options, done=None):
        """Apply *options* to *page*'s working copy on the worker; say *done* after."""
        from quill.io.scanning.geometry import working_geometry
        from quill.io.scanning.image_correction import CorrectionCancelled, apply_correction

        if not options.changes_anything:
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
                self.complete_rescan(
                    page,
                    record,
                    "",
                    done
                    or "Working image corrected. Earlier text is retained but may not match. "
                    "Read this page again, or press Alt+Shift+Z to restore the prior image.",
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
