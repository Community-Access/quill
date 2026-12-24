"""Local keyboard review of proposed solid mask bounds for a separate share copy."""

import wx

from quill.apps.scan_context import percent_box
from quill.io.scanning.card_regions import regions
from quill.io.scanning.working_page import working_image
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog


def edit_region(frame, side, evidence):
    rect = evidence.stripe or (0, 50, 100, 50)
    location = "lower half" if rect[1] >= 50 else "upper or middle area"
    kind = (
        f"Possible striped code, {location}; uncertain"
        if evidence.stripe
        else "Manual lower half; no reliable striped region found"
    )
    edges = (
        "Four approximate card edges located."
        if evidence.card
        else "Four corners could not be located. Keep the full frame or retake."
    )
    with wx.Dialog(frame, title="Adjust proposed mask") as dlg:
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(wx.StaticText(dlg, label=f"{side}. {kind}. Region 1 of 1. {edges}"))
        controls = []
        for name, value in zip(
            ("Left percent", "Top percent", "Width percent", "Height percent"), rect, strict=True
        ):
            layout.Add(wx.StaticText(dlg, label=name))
            field = wx.SpinCtrl(dlg, min=0, max=100, initial=value, name=name)
            field.SetName(name)
            field.SetHelpText(
                f"The mask's {name.lower()}, from 0 to 100 percent of the card side. The "
                "mask is what is blacked out in the share copy; it must stay inside the side."
            )
            controls.append(field)
            layout.Add(field)
        layout.Add(dlg.CreateButtonSizer(wx.OK | wx.CANCEL))
        dlg.FindWindowById(wx.ID_OK).SetLabel("Accept for share copy")
        dlg.FindWindowById(wx.ID_CANCEL).SetDefault()
        apply_modal_ids(dlg, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        dlg.SetSizerAndFit(layout)
        controls[0].SetFocus()
        if show_modal_dialog(dlg, "Adjust proposed mask") != wx.ID_OK:
            return None
        x, y, w, h = (control.GetValue() for control in controls)
        if not (w and h and x + w <= 100 and y + h <= 100):
            raise ValueError("Mask extends beyond the side. Adjust its position or size.")
        return (x, y, w, h)


class RegionCommands:
    def suggest_mask(self, crop=False):
        page = self.current
        if not page or not page.pair_id or self.busy:
            return
        turns, source = page.turns, page.working_source
        self.busy = True
        self.say("Checking local side geometry.")

        def analyze():
            with working_image(source, turns) as path:
                return regions(path)

        def ready(result):
            self.finish("Local region check complete.")
            if self.current is not page or page.turns != turns or page.working_source != source:
                return
            try:
                evidence = result.result()
                if crop:
                    box = evidence.card
                    if box is None:
                        self.say("Uncertain corner. Whole side retained. Retake or crop manually.")
                        self.page_list.SetFocus()
                        return
                    # Outward padding also covers the detector’s five-percent quantization.
                    amounts = (box.left, box.top, 100 - box.right, 100 - box.bottom)
                    self.crop_side(" ".join(map(str, (*amounts, 5))))
                    return
                rect = edit_region(self, page.side, evidence)
                if rect is None:
                    self.say("Proposal dismissed. Previous masks retained.")
                else:
                    prior = getattr(self, "share_mask", None)
                    self.remember(lambda: self.restore_mask(prior))
                    self.share_mask = (page.page_id, evidence.version, rect)
                    self.say(
                        f"{page.side}. Mask accepted at {percent_box(rect)}, "
                        "for the safe copy only."
                    )
            except (ValueError, OSError) as error:
                self.say(str(error))
            self.page_list.SetFocus()

        self.worker(analyze, ready)

    def restore_mask(self, prior):
        self.share_mask = prior
        self.say("Previous share mask restored. Original side retained.")
