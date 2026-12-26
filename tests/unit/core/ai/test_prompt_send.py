"""Safe prompt submission (#2549): what Enter does in an AI prompt box, wx-free."""

from __future__ import annotations

import pytest

from quill.core.ai import prompt_send as ps
from quill.core.ai.prompt_send import (
    CTRL_ENTER,
    ENTER,
    FENCE_NEW_LINE,
    NEW_LINE,
    NOTHING,
    SEND,
    STEER,
    decide,
    in_open_code_block,
)


def _enter(mode: str, text: str, caret: int | None = None, **mods: bool) -> str | None:
    at = len(text) if caret is None else caret
    return decide(
        mode,
        text,
        at,
        ctrl=mods.get("ctrl", False),
        shift=mods.get("shift", False),
        alt=mods.get("alt", False),
        can_steer=mods.get("can_steer", False),
    )


def test_enter_sends_by_default() -> None:
    assert ps.DEFAULT_MODE == ENTER
    assert _enter(ENTER, "Summarise this.") == SEND


@pytest.mark.parametrize("mode", [ENTER, CTRL_ENTER])
def test_control_enter_always_sends(mode: str) -> None:
    assert _enter(mode, "Summarise this.", ctrl=True) == SEND


@pytest.mark.parametrize("mode", [ENTER, CTRL_ENTER])
def test_shift_enter_always_makes_a_new_line(mode: str) -> None:
    assert _enter(mode, "First line", shift=True) == NEW_LINE


def test_in_control_enter_mode_plain_enter_is_a_new_line() -> None:
    assert _enter(CTRL_ENTER, "Summarise this.") == NEW_LINE


@pytest.mark.parametrize("mode", [ENTER, CTRL_ENTER])
@pytest.mark.parametrize("text", ["", "   ", "\n\n", " \t\n "])
def test_an_empty_or_blank_box_sends_nothing(mode: str, text: str) -> None:
    assert _enter(mode, text, ctrl=True) == NOTHING
    if mode == ENTER:
        assert _enter(mode, text) == NOTHING


def test_alt_enter_is_left_to_others() -> None:
    assert _enter(ENTER, "x", alt=True) is None


def test_control_shift_enter_steers_only_where_a_window_can() -> None:
    assert _enter(ENTER, "Skip the tests.", ctrl=True, shift=True, can_steer=True) == STEER
    assert _enter(ENTER, "Skip the tests.", ctrl=True, shift=True) is None


def test_enter_inside_an_open_code_block_makes_a_new_line() -> None:
    text = "Fix this:\n```python\ndef f():"
    assert _enter(ENTER, text) == FENCE_NEW_LINE
    # On the opening fence line itself, too: that is where Enter is first pressed.
    assert _enter(ENTER, "Fix this:\n```python") == FENCE_NEW_LINE


def test_enter_after_the_block_is_closed_sends_again() -> None:
    assert _enter(ENTER, "Fix this:\n```python\nx = 1\n```") == SEND
    assert _enter(ENTER, "Fix this:\n```python\nx = 1\n```\nThanks") == SEND


def test_control_enter_sends_from_inside_a_code_block() -> None:
    assert _enter(ENTER, "```\nx = 1", ctrl=True) == SEND


def test_only_the_text_before_the_cursor_decides() -> None:
    text = "```\nx = 1\n```"
    assert _enter(ENTER, text, caret=len("```\nx = 1")) == FENCE_NEW_LINE
    assert _enter(ENTER, text) == SEND


def test_fence_rules_follow_markdown() -> None:
    assert in_open_code_block("~~~\ncode", 99)
    assert not in_open_code_block("~~~\ncode\n~~~", 99)
    # A backtick fence is not closed by tildes, nor by a shorter fence.
    assert in_open_code_block("````\ncode\n```", 99)
    assert in_open_code_block("```\ncode\n~~~", 99)
    # A closing line with words after it is not a closing line.
    assert in_open_code_block("```\ncode\n``` more", 99)
    # Backticks in a sentence are inline code, never a fence.
    assert not in_open_code_block("Use ``` x ``` here", 99)
    assert not in_open_code_block("Use `x` here", 99)
    # Four spaces in front is an indented line, not a fence.
    assert not in_open_code_block("    ```\ncode", 99)
    # Windows line breaks read the same.
    assert in_open_code_block("```\r\ncode", 99)


def test_pasted_text_with_line_breaks_is_not_a_key() -> None:
    """Pasting never sends: only :func:`decide` sends, and it is only asked about keys."""
    pasted = "line one\nline two\nline three"
    assert _enter(CTRL_ENTER, pasted) == NEW_LINE
    assert _enter(ENTER, pasted) == SEND  # only when Enter is then pressed


def test_unknown_stored_values_are_the_default() -> None:
    assert ps.normalize_mode("ctrl+enter") == CTRL_ENTER
    assert ps.normalize_mode("CTRL_ENTER") == CTRL_ENTER
    assert ps.normalize_mode(None) == ENTER
    assert ps.normalize_mode("shift") == ENTER


def test_field_help_names_the_keys_for_the_mode() -> None:
    enter = ps.field_help(ENTER, "Type a message")
    assert enter.startswith("Type a message. Enter sends it")
    assert "Control Enter always sends" in enter
    ctrl = ps.field_help(CTRL_ENTER, "Type a message.")
    assert "Control Enter sends it; Enter and Shift Enter make a new line" in ctrl


def test_the_chooser_wording_is_one_table() -> None:
    assert set(ps.SEND_KEY_LABELS) == set(ps.MODES)


def test_both_editors_store_the_same_field() -> None:
    from quill.core.lite.settings import Settings as LiteSettings
    from quill.core.settings import Settings

    assert Settings().ai_prompt_send_key == ENTER
    assert LiteSettings().ai_prompt_send_key == ENTER


def test_a_saved_choice_loads_and_a_bad_one_is_the_default() -> None:
    from quill.core.transcription_settings import editor_fields

    assert editor_fields({"ai_prompt_send_key": "ctrl_enter"})["ai_prompt_send_key"] == CTRL_ENTER
    assert editor_fields({"ai_prompt_send_key": 7})["ai_prompt_send_key"] == ENTER
    assert editor_fields({})["ai_prompt_send_key"] == ENTER


def test_quill_settings_lists_the_choice() -> None:
    from quill.core.settings_specs import SETTING_SPECS

    spec = next(s for s in SETTING_SPECS if s.key == ps.SETTING)
    assert spec.label == ps.SEND_KEY_TITLE
    assert dict(spec.choices) == ps.SEND_KEY_LABELS


def test_send_key_name_follows_the_mode() -> None:
    assert ps.send_key_name(ps.ENTER) == "Enter"
    assert ps.send_key_name(ps.CTRL_ENTER) == "Control+Enter"
    assert ps.send_key_name("nonsense") == "Enter"
