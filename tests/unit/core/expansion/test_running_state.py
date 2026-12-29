"""Is Inkwell running? The Running key's sentence (IW-TXT-3)."""

from __future__ import annotations

import pytest

from quill.core.expansion.running_state import expansion_state, running_sentence


@pytest.mark.parametrize(
    ("facts", "state", "sentence"),
    [
        (
            {"safe_mode": False, "enabled": True, "hook_installed": True},
            "on",
            "Quill Inkwell is running, expansion on.",
        ),
        (
            {"safe_mode": False, "enabled": False, "hook_installed": True},
            "paused",
            "Quill Inkwell is running, expansion paused.",
        ),
        (
            {"safe_mode": False, "enabled": True, "hook_installed": False},
            "starting",
            "Quill Inkwell is running, expansion starting.",
        ),
        (
            {"safe_mode": True, "enabled": True, "hook_installed": False},
            "off (Safe Mode)",
            "Quill Inkwell is running in Safe Mode, expansion off.",
        ),
    ],
)
def test_each_state_has_its_word_and_sentence(facts, state, sentence) -> None:
    assert expansion_state(**facts) == state
    assert running_sentence(**facts) == sentence
