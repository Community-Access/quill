"""#2701 / #2893: an editor's hand-off must not carry its consents into another program."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from quill.core.windows_dictation.anywhere import merge_handoff, take_handoff, write_handoff
from quill.core.windows_dictation.settings_fields import FAMILY_LOCAL_FIELDS, DictationSettings


def _editor_settings() -> DictationSettings:
    return replace(
        DictationSettings(),
        windows_dictation_openai_consent=True,
        windows_dictation_review_consent=True,
        windows_dictation_speech_provider_consent=True,
        windows_dictation_command_prefix_required=False,
        windows_dictation_working_tick=False,
        windows_dictation_history_days=30,
    )


def test_the_handoff_file_carries_no_family_local_field(tmp_path: Path) -> None:
    write_handoff(tmp_path, _editor_settings())
    stored = take_handoff(tmp_path)
    assert stored is not None
    assert not (set(stored) & FAMILY_LOCAL_FIELDS)
    assert stored  # the shareable choices still travel (engine, language, ...)


def test_merge_keeps_the_receivers_own_consents_and_strict_mode() -> None:
    own = {
        "windows_dictation_openai_consent": False,
        "windows_dictation_command_prefix_required": True,
        "windows_dictation_working_tick": True,
        "windows_dictation_share_family": False,
    }
    editor_side = {
        "windows_dictation_openai_consent": True,  # an old hand-off file may still carry it
        "windows_dictation_command_prefix_required": False,
        "windows_dictation_history_days": 30,
        "windows_dictation_engine": "openai",
    }
    merged = merge_handoff(own, editor_side)
    assert merged["windows_dictation_openai_consent"] is False
    assert merged["windows_dictation_command_prefix_required"] is True
    assert merged["windows_dictation_working_tick"] is True
    assert merged["windows_dictation_share_family"] is False
    assert "windows_dictation_history_days" not in merged  # unset: the default applies
    assert merged["windows_dictation_engine"] == "openai"


def test_merge_with_no_prior_settings_sets_no_local_field() -> None:
    merged = merge_handoff(None, {"windows_dictation_openai_consent": True, "x": 1})
    assert merged == {"x": 1}
