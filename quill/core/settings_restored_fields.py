"""Eight settings the loader used to drop, read from a settings file.

Kept out of :mod:`quill.core.settings` (GATE-11), the way the language-server
and dictation fields are: the fields themselves live on
:class:`quill.core.settings.Settings`; this reads them back, each with its
default.

Until #3083 (carried in #4718) ``Settings.from_dict`` never read any of these,
so each one was saved correctly and then reset on the next launch -- and on
every Settings OK, which rebuilds the settings through the same loader. The
file was right the whole time; only the loader was not, which is why
``tests/unit/core/test_settings_every_field_round_trips.py`` now checks every
field rather than these. Its first run found the eighth, ``ai_answer_delivery``
(where an AI answer goes), which #4718 never listed: QUILL forgot it on every
launch while QUILL Lite kept it.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import Any

__all__ = ["restored_fields"]

#: Quill Radio's resume sentence: spoken position, "Resuming." or nothing
#: (``quill.core.radio.resume.VERBOSITIES``; kept literal so the settings loader
#: does not import Radio).
_RESUME_ANNOUNCEMENTS = frozenset({"spoken", "brief", "silent"})


def _choice(data: Mapping[str, Any], key: str, default: str, allowed: Collection[str]) -> str:
    value = str(data.get(key, default)).strip().lower()
    return value if value in allowed else default


def restored_fields(data: Mapping[str, Any]) -> dict[str, Any]:
    """The eight fields in *data*, validated, each falling back to its default."""
    from quill.core.ai.answer_delivery import normalise as answer_delivery
    from quill.core.markdown_profiles import CITATION_STYLES, MARKDOWN_PROFILES

    return {
        "launch_at_windows_startup": bool(data.get("launch_at_windows_startup", False)),
        "start_minimized_at_windows_startup": bool(
            data.get("start_minimized_at_windows_startup", False)
        ),
        "radio_resume_announcement": _choice(
            data, "radio_resume_announcement", "spoken", _RESUME_ANNOUNCEMENTS
        ),
        "markdown_profile_id": _choice(data, "markdown_profile_id", "standard", MARKDOWN_PROFILES),
        "citation_style": _choice(
            data, "citation_style", "footnotes", {value for value, _label in CITATION_STYLES}
        ),
        "auto_clean_html_paste": bool(data.get("auto_clean_html_paste", False)),
        "list_auto_fill_numbers": bool(data.get("list_auto_fill_numbers", False)),
        "ai_answer_delivery": answer_delivery(data.get("ai_answer_delivery", "window")),
    }
