"""The question asked before Studio Voice (beta) is taken as the voice filtering method.

Studio Voice rebuilds a voice far more than Auphonic's other filtering methods
and is still a beta there, so Presets and Fields does not take it silently: the
moment a person sets the Voice filtering method to it, this asks. The window is
the shared consent screen (:mod:`quill.ui.converter_auphonic_consent_dialog`):
the words sit in a read-only box that has the focus, so a screen reader reads
them once and nothing is announced on top; the default button is Cancel, so
Enter declines. Declining leaves the field exactly as it was and says so in one
sentence. A plan that already holds Studio Voice is not asked about again.

The words are :data:`quill.core.publish.auphonic_fields.STUDIO_VOICE_CONSENT`.
They name no price, because none could be confirmed (UNVERIFIED there), and say
so. Nothing here contacts Auphonic.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.publish.auphonic_fields import (
    SET,
    STUDIO_VOICE,
    STUDIO_VOICE_CONSENT,
    FieldChoice,
    FieldPlan,
)
from quill.ui.converter_auphonic_consent_dialog import consent

STUDIO_VOICE_TITLE = "Use Studio Voice (Beta)?"
DECLINED = "Studio Voice was not chosen. The voice filtering method is as it was."


def allowed(
    parent: Any,
    show_modal: Callable[[Any, str], int] | None,
    announce: Callable[[str], None],
    plan: FieldPlan,
    key: str,
    choice: FieldChoice,
) -> bool:
    """Whether *choice* may be taken for field *key*; asks only for a new Studio Voice.

    True for every other choice, and for Studio Voice when *plan* already holds
    it. Otherwise the consent screen decides, and a No is announced once.
    """
    if key != "filter_method" or choice != FieldChoice(SET, STUDIO_VOICE) or plan.studio_voice:
        return True
    agreed = consent(
        parent,
        show_modal,
        title=STUDIO_VOICE_TITLE,
        text=STUDIO_VOICE_CONSENT,
        ok_label="Use Studio Voice",
        ok_help="Sets the voice filtering method to Studio Voice (beta). Nothing is sent yet.",
        cancel_help="Leaves the voice filtering method as it was.",
        name="converter.auphonic_studio_voice_consent",
        body_help=(
            "What Studio Voice (beta) is, what it can do to a voice and what is known "
            "about its cost, read-only. Nothing has been sent."
        ),
    )
    if not agreed:
        announce(DECLINED)
    return agreed
