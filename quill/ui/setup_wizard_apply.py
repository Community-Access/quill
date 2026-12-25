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

from quill.core.i18n import lazy_gettext
from quill.core.keymap_packs import KEYBOARD_PACK_CUSTOM, KEYBOARD_PACK_DEFAULT, KEYBOARD_PACKS

__all__ = [
    "apply_feature_wishes",
    "canonical_pack_id",
    "failure_sentence",
    "pack_label",
    "pack_to_apply",
    "wizard_pack_ids",
]

_log = logging.getLogger(__name__)

# Keyboard packs: a stable id is stored, a translated label is shown (#4712 row 3).
#
# The page used to store ``GetStringSelection()`` -- the *translated* label --
# so the saved value changed with the interface language and matched nothing
# afterwards. It was also a list of four packs ("JAWS Compatible", ...) that do
# not exist: the id it stored named no pack in ``KEYBOARD_PACKS``, the choice
# was never applied to the keymap, and the real packs were not offered at all.
# The ids below are the keys of ``KEYBOARD_PACKS``; only the label is localized.
_PACK_LABELS: dict[str, Any] = {
    KEYBOARD_PACK_DEFAULT: lazy_gettext("QUILL Default"),
    "Quill Writer": lazy_gettext("QUILL Writer"),
    "Quill Navigation": lazy_gettext("QUILL Navigation"),
    "Quill Review": lazy_gettext("QUILL Review"),
    "Windows Notepad": lazy_gettext("Windows Notepad"),
    "VS Code": lazy_gettext("VS Code"),
    "Microsoft Word": lazy_gettext("Microsoft Word"),
    KEYBOARD_PACK_CUSTOM: lazy_gettext("Custom (your own keys)"),
}


def canonical_pack_id(stored: str) -> str:
    """The pack id a stored ``keyboard_pack`` value means.

    Forgiving on purpose: an older build stored "QUILL Default" (the label, in
    a different case from the id) and the names of packs that never existed.
    A value that names no pack means the default keys, which is what such a
    user has been typing on all along.
    """
    text = str(stored or "").strip()
    for pack_id in (*KEYBOARD_PACKS, KEYBOARD_PACK_CUSTOM):
        if text.casefold() == pack_id.casefold():
            return pack_id
    return KEYBOARD_PACK_DEFAULT


def wizard_pack_ids(stored: str) -> list[str]:
    """The ids the wizard offers: every real pack, plus Custom when that is in use.

    Custom is not something to choose -- it is what hand-edited keys are
    called -- but when it is the current answer it has to be in the list, or
    walking through the wizard would silently replace it.
    """
    ids = list(KEYBOARD_PACKS)
    if canonical_pack_id(stored) == KEYBOARD_PACK_CUSTOM:
        ids.append(KEYBOARD_PACK_CUSTOM)
    return ids


def pack_label(pack_id: str) -> str:
    """The localized label for a pack id (the id itself for one with no label)."""
    canonical = canonical_pack_id(pack_id)
    return str(_PACK_LABELS.get(canonical, canonical))


def pack_to_apply(before: str, after: str) -> str | None:
    """The pack whose keys must now be put in force, or ``None`` for no change.

    ``None`` when the choice did not really change -- including when only the
    spelling of the stored value did -- because applying a pack rewrites the
    whole keymap, and a wizard walked through without touching this page must
    not do that. Custom is never applied: it has no bindings of its own.
    """
    chosen = canonical_pack_id(after)
    if chosen == KEYBOARD_PACK_CUSTOM or chosen == canonical_pack_id(before):
        return None
    return chosen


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
