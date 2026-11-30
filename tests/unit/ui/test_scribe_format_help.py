"""What to know about each format, where a person will meet it (Pneuma, 2026-11-28).

Plan around Scribe's output as it is today and warn rather than wait: every
format's note (``quill.core.scribe.model.FORMAT_NOTES``) is the F1 help on its
check box in the Convert dialog and a bullet in both user guides.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from quill.core.scribe.model import FORMAT_IDS, FORMAT_NOTES, FORMATS, NO_FORMAT_NOTE
from tests.unit.ui.test_scribe_ui import _source, controller, isolated  # noqa: F401
from tests.unit.ui.test_scribe_ui_answers import _dialog, sync  # noqa: F401

_ROOT = Path(__file__).resolve().parents[3]
GUIDES = (
    _ROOT / "docs" / "user guide" / "quill-guide" / "quill-guide-19-scribe-for-documents.md",
    _ROOT / "standalone" / "quilllite" / "docs" / "guide" / "lite-guide-17-scribe-for-documents.md",
)


def _words(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def test_every_format_has_a_note_or_a_reason_it_has_none() -> None:
    assert set(FORMAT_NOTES) | set(NO_FORMAT_NOTE) == set(FORMAT_IDS)
    assert not set(FORMAT_NOTES) & set(NO_FORMAT_NOTE)
    assert all(NO_FORMAT_NOTE.values())


@pytest.mark.parametrize("guide", GUIDES, ids=lambda p: p.name)
def test_both_guides_say_what_to_know_about_each_format(guide: Path) -> None:
    text = _words(guide.read_text(encoding="utf-8"))
    assert "### What to know about each format" in text
    labels = {item.id: item.label for item in FORMATS}
    for format_id, note in FORMAT_NOTES.items():
        assert f"- **{labels[format_id]}.** {_words(note)}" in text, format_id
    assert "makes no MathML in any format" in text  # the Mathematics (beta) limit


@pytest.mark.usefixtures("wx_session_app")
def test_each_format_check_box_carries_its_note_in_f1_help(sync: Any, isolated: Path) -> None:  # noqa: F811
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()  # SetHelpText stores nothing without a provider
    dialog = _dialog(sync, paths=[_source(isolated)])
    try:
        for format_id in FORMAT_IDS:
            help_text = dialog.format_boxes[format_id].GetHelpText()
            assert help_text.startswith("Ask Scribe for ")
            assert FORMAT_NOTES.get(format_id, "") in help_text, format_id
    finally:
        dialog.Destroy()


def test_the_email_and_mathematics_help_say_what_pneuma_confirmed() -> None:
    """2026-11-30: a per-request setting never changes the account's defaults, and
    the Mathematics (beta) setting is in beta so feedback is welcome."""
    import inspect

    from quill.ui import scribe_convert_settings

    joined = re.sub(r'"\s*\n\s*f?"', "", inspect.getsource(scribe_convert_settings))
    source = _words(joined)
    assert "never changes your Scribe account's own email setting" in source
    assert "Results may differ with it on and off" in source
    for guide in GUIDES:
        text = _words(guide.read_text(encoding="utf-8"))
        assert "never changes your Scribe account's own email setting" in text, guide.name
        assert "differ with it on and off" in text, guide.name
