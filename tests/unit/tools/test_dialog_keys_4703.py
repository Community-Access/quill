"""Check generated dialog labels across builder methods and nested helpers."""

import ast
from pathlib import Path

import pytest

from quill.tools import check_access_keys as gate

UI = Path(__file__).resolve().parents[3] / "quill/ui"


@pytest.mark.parametrize(
    "module,count",
    [
        ("list_speech_dialog", 19),
        ("voice_reply_dialog", 6),
        ("list_studio_dialog", 16),
        ("list_studio_settings_dialog", 9),
        ("quillin_wizard", 18),
        ("recovery_dialog", 6),
        ("spelling_voice_dialog", 13),
        ("translated_speech_export_dialog", 7),
    ],
)
def test_visible_access_keys_across_builders(module, count):
    tree = ast.parse((UI / f"{module}.py").read_text(encoding="utf-8"))
    sites = gate._labeled_constructions(tree)
    assert len(sites) >= count
    assert not gate._collisions_in_scope(module, "dialog", sites)
    if module == "list_studio_dialog":
        entries = next(
            n.value
            for n in ast.walk(tree)
            if isinstance(n, ast.Constant)
            and isinstance(n.value, str)
            and n.value.replace("&", "") == "Entries:"
        )
        assert gate.mnemonic_of(entries) not in {s[2] for s in sites if s[1] != "&Items:"}
    if module == "list_studio_settings_dialog":
        assert not {"A", "T"} & {s[2] for s in sites}


@pytest.mark.parametrize(
    "module", ["guided_speech_dialog", "mastodon_social_dialogs", "vision_prompt_manager_dialog"]
)
def test_standard_dialog_actions_keep_native_key_routes(module):
    tree = ast.parse((UI / f"{module}.py").read_text(encoding="utf-8"))
    actions = [
        gate._label_of(n)
        for n in ast.walk(tree)
        if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "Button"
    ]
    assert not {"&Cancel", "&OK", "&Close"} & set(actions)
    assert {"Cancel", "Close"} & set(actions)


def test_gate_detects_indirect_controls():
    tree = ast.parse('labelled("S&ource", make)\nself._button(panel, "&Open", help_text)')
    assert (
        len(gate._collisions_in_scope("fixture", "builder", gate._labeled_constructions(tree))) == 1
    )
