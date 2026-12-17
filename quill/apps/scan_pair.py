"""Assign explicit sides to local pages and keep their front/back export order."""

from uuid import uuid4

import wx

from quill.apps.scan_card_check import CardCheckCommands
from quill.apps.scan_regions import RegionCommands
from quill.ui.dialog_contract import apply_modal_ids, show_message_box, show_modal_dialog


class PairCommands(RegionCommands, CardCheckCommands):
    def pair_commands(self):
        return [
            ("side_bounds", "Suggest padded side crop...", lambda: self.suggest_mask(crop=True)),
            ("mask", "Suggest mask region...", self.suggest_mask),
            ("outline", "Review local border diagram...", self.review_outline),
            ("card_ai", "Check redacted copy with AI...", self.check_redacted_card),
            ("front", "Start sensitive pair with current page as front...", self.start_pair),
            ("back", "Choose back for current front...", self.choose_back),
            ("swap_sides", "Swap front and back", self.swap_sides),
            ("pair_pdf", "Export current pair as PDF...", self.export_pair),
        ]

    def sides(self):
        if not self.current or not self.current.pair_id:
            return []
        return sorted(
            (p for p in self.pages if p.pair_id == self.current.pair_id),
            key=lambda p: p.side != "Front",
        )

    def pair_states(self):
        sides = self.sides()
        return {
            "side_bounds": bool(sides and not self.busy),
            "mask": bool(sides and not self.busy),
            "outline": bool(sides and not self.busy),
            "card_ai": bool(sides and not self.busy),
            "front": bool(self.current and not sides and not self.busy),
            "back": len(sides) == 1 and sides[0].side == "Front" and not self.busy,
            "swap_sides": len(sides) == 2 and not self.busy,
            "pair_pdf": bool(sides and not self.busy),
        }

    def start_pair(self):
        if not self.pair_states()["front"]:
            return
        self.current.pair_id, self.current.side = uuid4().hex, "Front"
        self.redraw_pages(self.current)
        self.say("Sensitive front assigned. Flip the card and scan or import the back locally.")

    def choose_back(self):
        if not self.pair_states()["back"]:
            return
        front = self.current
        candidates = [(i, p) for i, p in enumerate(self.pages, 1) if not p.pair_id]
        if not candidates:
            self.say("Scan or import the back, select the front, then choose its back.")
            return
        with wx.SingleChoiceDialog(
            self,
            "Select the page to use as the sensitive back.",
            "Choose back",
            [f"Page {i}" for i, _ in candidates],
        ) as dialog:
            if show_modal_dialog(dialog, "Choose back") != wx.ID_OK:
                return
            back = candidates[dialog.GetSelection()][1]
        back.pair_id, back.side = front.pair_id, "Back"
        self.pages.remove(back)
        self.pages.insert(self.pages.index(front) + 1, back)
        self.redraw_pages(back)
        self.say("Sensitive pair ready. Front precedes back.")

    def swap_sides(self):
        if not self.pair_states()["swap_sides"]:
            return
        front, back = self.sides()
        a, b = self.pages.index(front), self.pages.index(back)
        front.side, back.side = "Back", "Front"
        self.pages[min(a, b)], self.pages[max(a, b)] = back, front
        self.redraw_pages(self.current)
        self.say("Front and back exchanged.")

    def export_pair(self):
        sides = self.sides()
        if not sides or self.busy:
            return
        if (
            len(sides) == 1
            and show_message_box(
                "Export only the assigned side?",
                "Single-sided export",
                wx.YES_NO | wx.NO_DEFAULT,
                self,
            )
            != wx.YES
        ):
            return
        self.export_pdf(sides)

    def review_outline(self):
        from io import BytesIO

        from quill.io.scanning.card_outline import estimate_bounds, render_outline
        from quill.io.scanning.working_page import working_image

        if not self.pair_states()["outline"]:
            return
        page = self.current
        source, turns = page.working_source, page.turns
        self.busy = True
        self.say("Checking the working side for a complete rectangular outline locally.")

        def prepare():
            with working_image(source, turns) as oriented:
                bounds = estimate_bounds(oriented)
            if bounds is None:
                raise ValueError("Four clear edges were unavailable. Retain the full image.")
            return bounds, render_outline(bounds)

        def review(result):
            if result.exception():
                self.finish("No safe border diagram available. Retain the full image.")
                return
            bounds, data = result.result()
            self.finish("Local border diagram ready.")
            if self.current is not page:
                return
            with wx.Dialog(self, title="Local border diagram") as dialog:
                layout = wx.BoxSizer(wx.VERTICAL)
                message = (
                    f"Approximate edge margins in percent: left {bounds.left}, top {bounds.top}, "
                    f"right {100 - bounds.right}, bottom {100 - bounds.bottom}. "
                    "The outline describes framing only. It cannot show blur, glare or text. "
                    "Nothing is sent."
                )
                layout.Add(wx.StaticText(dialog, label=message), 0, wx.ALL, 8)
                diagram = wx.StaticBitmap(dialog, bitmap=wx.Bitmap(wx.Image(BytesIO(data))))
                diagram.SetName("Synthetic border outline")
                layout.Add(diagram, 0, wx.ALL, 8)
                layout.Add(dialog.CreateButtonSizer(wx.OK), 0, wx.ALL, 8)
                dialog.SetSizerAndFit(layout)
                apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
                show_modal_dialog(dialog, "Local border diagram")

        self.worker(prepare, review)
