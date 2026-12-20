"""The setup wizard's feature switches, with the ones that failed named (#4698 row 26).

``_apply_pending`` used to wrap each ``set_feature_enabled`` in ``except: pass``,
so a switch that did not take was treated as accepted and Finish closed the
wizard as if everything had worked. This applies them all and returns the ones
that failed, so Finish can say which and stay open for another try.
"""

from __future__ import annotations

import logging
from collections.abc import Container, Iterable, Mapping
from typing import Any

__all__ = ["apply_feature_wishes", "failure_sentence"]

_log = logging.getLogger(__name__)


def apply_feature_wishes(
    manager: Any, wishes: Iterable[tuple[str, bool]], known: Container[str]
) -> list[str]:
    """Set each known feature on or off; the ids that could not be set."""
    failed: list[str] = []
    for feature_id, enabled in wishes:
        if feature_id not in known:
            continue
        try:
            manager.set_feature_enabled(feature_id, enabled)
        except Exception:  # noqa: BLE001 - reported to the person, not swallowed
            _log.warning("Setup could not set %s to %s", feature_id, enabled, exc_info=True)
            failed.append(feature_id)
    return failed


def failure_sentence(failed: list[str], definitions: Mapping[str, Any]) -> str:
    """What Finish says when some switches did not take."""
    names = ", ".join(str(getattr(definitions.get(f), "name", f) or f) for f in failed)
    return (
        f"Setup could not change these features: {names}. Choose Finish to try again, "
        "or Cancel to keep QUILL as it is; Customize Features can change them later."
    )


def commit_settings(draft: Any, live: Any) -> None:
    """Copy only the wizard fields, retaining unrelated settings changed while open."""
    for field in (
        "keyboard_pack",
        "sound_enabled",
        "sound_pack_path",
        "indent_tone_scale",
        "setup_wizard_intent",
        "setup_wizard_wants_ai",
        "setup_wizard_wants_braille",
        "setup_wizard_wants_automation",
    ):
        setattr(live, field, getattr(draft, field))
