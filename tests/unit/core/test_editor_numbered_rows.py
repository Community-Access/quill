"""No editor command sits on a key a numbered menu row already answers.

File, Open Recent's rows (Alt+Shift+1 to 8) and QUILL Lite's Window rows
(Alt+1 to 9) are built when the menu opens, so they are in no keymap table.
On 2026-12-25 four AI commands were "measured free" against the tables and put
on Alt+Shift+3, 4, 7 and 8. ``quill/core/editor_numbered_rows.py`` says the
rest; this is the gate.
"""

from __future__ import annotations

import ast
from pathlib import Path

from quill.core import editor_numbered_rows as rows
from quill.core import family_chords
from quill.core.keymap import DEFAULT_ALIASES, DEFAULT_KEYMAP
from quill.core.lite.commands import COMMANDS

_ROOT = Path(__file__).resolve().parents[3]


def _lite_bindings() -> dict[str, str]:
    return {
        handler: key
        for _menu, _label, key, handler, kind in COMMANDS
        if kind != "sep" and handler and key
    }


def test_no_quill_command_is_on_a_numbered_rows_key() -> None:
    assert rows.collisions("quill", DEFAULT_KEYMAP) == []
    assert rows.collisions("quill", DEFAULT_ALIASES) == []


def test_no_quill_lite_command_is_on_a_numbered_rows_key() -> None:
    assert rows.collisions("lite", _lite_bindings()) == []


def test_the_bindings_that_caused_this_gate_fail_it() -> None:
    """The four chords the AI commands had on 2026-12-25, in both editors."""
    old = {
        "tools.ai_answer_waiting": "Alt+Shift+3",
        "tools.ai_what_shapes": "Alt+Shift+4",
        "tools.ai_agent_activity": "Alt+Shift+7",
        "tools.ai_turn_status": "Alt+Shift+8",
    }
    for editor in rows.EDITORS:
        problems = rows.collisions(editor, old)
        assert len(problems) == 4, problems
        assert all("File, Open Recent" in problem for problem in problems)
    # Modifier order and case are forgiven, and an alias list is read too.
    assert rows.collisions("quill", {"x": ["Ctrl+Q", "shift+alt+1"]})
    # Alt+Shift+9 is not a recent-file row (it is AutoCorrect Entries).
    assert rows.collisions("quill", {"format.autocorrect_entries": "Alt+Shift+9"}) == []
    # A leader chord that ends on a digit takes no numbered key.
    assert rows.collisions("quill", {"x": "Ctrl+Shift+Grave, 3"}) == []
    # The Window rows are QUILL Lite's alone.
    assert rows.collisions("lite", {"x": "Alt+3"}) and not rows.collisions("quill", {"x": "Alt+3"})


def test_every_numbered_row_the_family_scan_finds_in_an_editor_is_declared() -> None:
    """A new run of numbered rows must be declared here, or said not to be an
    editor's, before it can ship -- otherwise the gate above cannot see it."""
    editor_apps = {"QUILL", "QUILL Lite", "a QuillVille app"}
    scan = [c for c in family_chords.scan_menu_chords() if c.where.endswith("numbered row")]
    sources = {chord.where.split(" ")[0] for chord in scan if chord.app in editor_apps}
    assert rows.unclassified(sources) == []
    # Every declaration is still true: nothing is declared that the scan no
    # longer finds, and each declared run is as long as the scan says it is.
    declared = {run.source for run in rows.EDITOR_ROWS} | set(rows.NOT_THE_EDITORS)
    assert declared <= sources, sorted(declared - sources)
    for run in rows.EDITOR_ROWS:
        scanned = {c.chord for c in scan if c.where == f"{run.source} numbered row"}
        assert scanned == set(run.chords()), run.source


def test_the_window_rows_count_is_quill_lites_own() -> None:
    """``MAX_NUMBERED`` lives beside wx; read it rather than import it."""
    tree = ast.parse((_ROOT / "quill" / "apps" / "lite_shell.py").read_text(encoding="utf-8"))
    values = [
        node.value.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "MAX_NUMBERED" for t in node.targets)
        and isinstance(node.value, ast.Constant)
    ]
    (window_rows,) = [run for run in rows.EDITOR_ROWS if run.where == "the Window menu"]
    assert values == [window_rows.count]


def test_every_reason_is_a_sentence() -> None:
    for source, reason in rows.NOT_THE_EDITORS.items():
        assert len(reason.split()) >= 8 and reason.endswith("."), source
