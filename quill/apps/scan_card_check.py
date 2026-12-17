"""Check redacted copy with AI: one consented, quality-only look at a masked card side (#4044).

Nothing here is automatic. The reader picks a side of a sensitive pair, chooses
what leaves (the side with its accepted solid masks, or only the card's borders
with its interior hidden), reviews the exact prepared pixels and the destination,
and presses Send. One request per side. Safe Mode, a missing mask, a missing
outline, a changed side, a changed connection or Cancel sends nothing. The
answer describes picture quality only and never whether the card is genuine.
"""

import os
import sys

import wx

from quill.apps.scan_context import percent_box
from quill.stability.safe_mode import should_enable_safe_mode
from quill.ui.dialog_contract import show_message_box, show_modal_dialog

TITLE = "Check redacted copy with AI"
MASKED, BORDERS = 0, 1
CHOICES = (
    "This side with its accepted solid masks",
    "Only the card's borders, with everything inside hidden",
)
QUALITY_ONLY = (
    "This answer is about picture quality only. It does not show that the card is "
    "genuine, that it belongs to anyone, or that masked details were read."
)


class CardCheckCommands:
    card_handler = None

    def card_route(self):
        """(service, host, model) of the picture connection in use, or a stated refusal."""
        if should_enable_safe_mode(sys.argv[1:], os.environ):
            raise ValueError("Safe Mode blocks the AI quality check. Nothing was sent.")
        if self.card_handler is None:
            from quill.apps.scan_online_route import SharedOcrRoute

            self.card_handler = SharedOcrRoute(self)
        route = self.card_handler.eligible_route()
        if not route or len(route) != 3 or not all(route):
            raise ValueError(
                "A supported provider with a billing-enabled API key is required. "
                "Use Review local border diagram for a check that sends nothing."
            )
        return tuple(route)

    def accepted_mask(self, page):
        accepted = getattr(self, "share_mask", None)
        return accepted if accepted and accepted[0] == page.page_id else None

    @staticmethod
    def prepare_side(source, turns, mode, accepted):
        """Render the exact bytes that would leave, from the current working side."""
        from quill.core.ai.reviewed_page_inspection import prepare_redacted_side
        from quill.io.scanning.card_outline import estimate_bounds
        from quill.io.scanning.card_regions import regions
        from quill.io.scanning.working_page import working_image

        with working_image(source, turns) as oriented:
            if mode == MASKED:
                if regions(oriented).version != accepted[1]:
                    raise ValueError(
                        "The side changed after its mask was accepted. Review it again."
                    )
                return prepare_redacted_side(oriented, [accepted[2]])
            bounds = estimate_bounds(oriented)
            if bounds is None:
                raise ValueError(
                    "Four clear card edges were not found, so the interior cannot be hidden "
                    "safely. Nothing was sent. Retake the picture or accept a mask."
                )
            return prepare_redacted_side(oriented, borders_only=bounds)

    def check_redacted_card(self):
        from types import SimpleNamespace

        from quill.apps.scan_online import review_dialog

        page = self.current
        if self.busy or page is None or not page.pair_id:
            return
        focus = wx.Window.FindFocus()

        def finish(message):
            self.finish(message)
            if focus and focus.IsShownOnScreen():
                focus.SetFocus()

        try:
            route = self.card_route()
        except ValueError as error:
            self.say(str(error))
            return
        with wx.SingleChoiceDialog(
            self, f"{page.side}. Choose what to send for the check.", TITLE, list(CHOICES)
        ) as chooser:
            if show_modal_dialog(chooser, TITLE) != wx.ID_OK:
                self.say("AI quality check cancelled. Nothing was sent.")
                return
            mode = chooser.GetSelection()
        accepted = self.accepted_mask(page)
        if mode == MASKED and accepted is None:
            self.say(
                "No mask is accepted for this side. Use Suggest mask region first, "
                "or choose borders only. Nothing was sent."
            )
            return
        source, turns, side = page.working_source, page.turns, page.side
        self.busy = True
        self.say("Preparing the redacted copy locally.")

        def unchanged():
            return (
                self.current is page
                and page.working_source == source
                and page.turns == turns
                and self.accepted_mask(page) == accepted
            )

        def ready(result):
            try:
                picture = result.result()
                if not unchanged() or self.card_route() != route:
                    raise ValueError("The side or connection changed. Review again.")
                what = (
                    f"masked at {percent_box(accepted[2])}"
                    if mode == MASKED
                    else "with everything inside its borders hidden"
                )
                if not review_dialog(
                    self,
                    "Review AI quality check",
                    f"{side}, {what}. Only the picture shown leaves this computer, as a new "
                    f"PNG with no file details. It goes to {route[0]} at {route[1]} using "
                    f"{route[2]}. A billing-enabled API key is required, separate from any "
                    "chat subscription, and the provider bills this request. QUILL cannot "
                    "confirm how long the provider keeps pictures. Masks can miss details: "
                    "check the preview, or have someone you trust check it. The answer covers "
                    "upright, cut-off corners, glare, blur and framing only. "
                    "Cancel sends nothing.",
                    raster=SimpleNamespace(pixels=picture.encoded),
                    consent_label=(
                        "I approve sending this redacted copy. "
                        "It shows nothing private that I know of."
                    ),
                    send_label="Send this side",
                ):
                    finish("AI quality check declined. Nothing was sent.")
                    return

                def submit():
                    if self.card_route() != route:
                        raise ValueError("The connection changed. Review again.")
                    if self.prepare_side(source, turns, mode, accepted).encoded != picture.encoded:
                        raise ValueError("The side changed. Review again.")
                    return self.card_handler.check_card(picture.encoded, route)

                self.say("Sending the approved side.")
                self.worker(submit, completed)
            except Exception as error:
                finish(str(error) if isinstance(error, ValueError) else "Redacted copy failed.")

        def completed(result):
            try:
                answer = result.result()
            except Exception as error:
                finish(str(error) if isinstance(error, ValueError) else "AI quality check failed.")
                return
            finish("AI quality check finished.")
            show_message_box(f"{side}: {answer}\n\n{QUALITY_ONLY}", TITLE, wx.OK, self)

        self.worker(lambda: self.prepare_side(source, turns, mode, accepted), ready)
