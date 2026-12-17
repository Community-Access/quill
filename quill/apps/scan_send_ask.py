"""Ask before sending to AI, with a box to stop asking (Jeff, 2026-12-08).

Every question QUILL Scan asks before something goes to an AI -- Compare OCR
Results, Describe, alternative text, Ask About This Page, and the Picture
Maker's Make, Change and Check -- is asked here, the same way: **Send** or
**Don't send**, Enter and Escape both Don't send, and a box, **Don't ask again
before sending to AI**. Checked with Send, Scan stops asking
(``ScanOptions.ask_before_ai``); Don't send never changes it, because "don't
ask, and don't send" is not something to remember. The switch to start
asking again is under Scan, Scanning options, and the question says so.

Not asked again here, so still asked every time: the online-reading review,
which is where a page is confirmed as not sensitive, and Scribe, which is not an
AI. A sensitive card side is refused before any question, asked or not.

The question is the native message dialog (as the editor's Untrusted Location
is), so screen readers read the message, the buttons and the box directly. Not
Yes and No: on Windows a Yes/No box with no Cancel ignores Escape, which left a
screen-reader user no way back but finding No. The first line is the question,
read first; the rest is the extended message beneath it.
"""

from dataclasses import replace

import wx

from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog

__all__ = ["DONT_ASK", "TURN_BACK", "confirm_ai_send"]

DONT_ASK = "Don't ask again before sending to AI"
TURN_BACK = "To be asked again, turn on Ask before sending to AI, under Scan, Scanning options."


def confirm_ai_send(frame, message, caption):
    """True when the send may go ahead: Scan does not ask, or the answer was Yes."""
    options = getattr(frame, "options", None)
    if options is not None and not getattr(options, "ask_before_ai", True):
        return True
    question, _gap, details = message.partition("\n\n")
    dialog = wx.RichMessageDialog(
        frame, question, caption, wx.OK | wx.CANCEL | wx.CANCEL_DEFAULT | wx.ICON_QUESTION
    )
    try:
        if details and hasattr(dialog, "SetExtendedMessage"):
            dialog.SetExtendedMessage(details)
        if hasattr(dialog, "SetOKCancelLabels"):
            dialog.SetOKCancelLabels("Send", "Don't send")
        apply_modal_ids(dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_CANCEL)
        dialog.ShowCheckBox(DONT_ASK)
        answer = show_modal_dialog(dialog, caption)
        stop = bool(dialog.IsCheckBoxChecked())
    finally:
        dialog.Destroy()
    if answer not in (wx.ID_OK, wx.OK):
        return False
    if stop:
        stop_asking(frame)
    return True


def stop_asking(frame):
    """Keep "don't ask" in Scanning options, and say once how to undo it."""
    options = getattr(frame, "options", None)
    if options is None:
        return
    frame.options = replace(options, ask_before_ai=False)
    try:
        if getattr(frame, "options_path", None) is not None:
            frame.options.save(frame.options_path)
    except OSError:
        pass  # it still applies until Scan closes
    show = getattr(frame, "show_toggles", None)
    if callable(show):
        show()
    say = getattr(frame, "say", None)
    if callable(say):
        say("Scan will not ask before sending to AI. " + TURN_BACK)
