"""AI Hub's Services tab has one control per Alt letter; OK carries none (#4699 D126).

GATE-14's checker cannot see labels read from a tuple table, which is how the
Services tab builds its link buttons -- so "View &Pricing" sat beside
"Add &page delimiters", two "&Website" buttons shared W, and "Auphonic API
D&ocumentation" fought the dialog's own "&OK". This reads every label the
tab and the dialog's own buttons can show, tuple tables included.
"""

from __future__ import annotations

import ast
import inspect
import re

from quill.ui import ai_hub_dialog

_MNEMONIC = re.compile(r"(?<!&)&([A-Za-z0-9])")


def _strings_in(function_name: str) -> list[str]:
    source = inspect.getsource(ai_hub_dialog)
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == function_name:
            return [
                n.value
                for n in ast.walk(node)
                if isinstance(n, ast.Constant) and isinstance(n.value, str)
            ]
    raise AssertionError(f"{function_name} not found")


def _letters(strings: list[str]) -> list[tuple[str, str]]:
    found = []
    for text in strings:
        match = _MNEMONIC.search(text.replace("&&", ""))
        if match:
            found.append((match.group(1).lower(), text))
    return found


def test_ok_and_cancel_carry_no_access_key() -> None:
    labels = _strings_in("_build_ui")
    assert "&OK" not in labels
    assert "OK" in labels and "Cancel" in labels


def test_services_tab_access_keys_are_unique_with_the_dialog_buttons() -> None:
    strings = _strings_in("_build_services_tab") + _strings_in("_build_ui")
    seen: dict[str, str] = {}
    for letter, label in _letters(strings):
        assert letter not in seen, f"{label!r} and {seen[letter]!r} share Alt+{letter.upper()}"
        seen[letter] = label
