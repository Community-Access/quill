"""Preferences: the AI consent row (split out of ``lite_preferences``, GATE-11).

Granting or withdrawing consent is the one setting here that takes effect at
once, so it is also the one that is saved at once: a withdrawal that lived only
in memory came back from disk after a crash, and Cancel never undid it (#3165).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

__all__ = ["add_ai_consent_row"]


def add_ai_consent_row(
    dialog: wx.Dialog,
    root: wx.BoxSizer,
    settings: Any,
    *,
    announce: Callable[[str], None] | None,
    save: Callable[[], object] | None,
    pad: int,
) -> None:
    from quill.core.ai.gateway_privacy import AGREEMENT_VERSION, SUMMARY, is_accepted

    ai_accepted = is_accepted(int(getattr(settings, "ai_privacy_accepted_version", 0)))
    ai_check = wx.CheckBox(dialog, label="Use QUILL's free A&I help")
    ai_check.SetValue(ai_accepted)
    ai_check.SetHelpText(SUMMARY + " Turning this on shows the full agreement first.")
    root.Add(ai_check, 0, wx.ALL, pad)

    ai_note = wx.StaticText(dialog, label=SUMMARY)
    root.Add(ai_note, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, pad)

    def _toggle_ai(_event: wx.CommandEvent) -> None:
        """Checking it asks; unchecking it withdraws, and both take effect at once.

        Not deferred to OK like the rest of this window. The other controls here
        are preferences and a preference can wait; this is consent, and consent
        recorded because somebody pressed OK on an unrelated dialog is consent
        of a worse kind. Cancelling the agreement puts the check mark back where it
        was rather than leaving a box that claims something untrue.
        """
        from quill.ui.hosted_ai_dialogs import ask_ai_privacy_agreement

        speak = announce or (lambda _message: None)
        if not ai_check.GetValue():
            settings.ai_privacy_accepted_version = 0
            if save is not None:
                save()
            speak("AI help is off. Nothing is sent anywhere.")
            return
        if ask_ai_privacy_agreement(dialog):
            settings.ai_privacy_accepted_version = AGREEMENT_VERSION
            if save is not None:
                save()
            return
        # The check mark goes back by itself, and a checkbox changed in code is not a
        # checkbox the reader announces -- so this is the one door where
        # declining has to be spoken. It says what the box now says, not
        # "cancelled": the state is the part that cannot be heard.
        ai_check.SetValue(False)
        speak("AI help stays off. Nothing is sent anywhere.")

    ai_check.Bind(wx.EVT_CHECKBOX, _toggle_ai)
