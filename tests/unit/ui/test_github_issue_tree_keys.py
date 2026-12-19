"""The native tree owns navigation only while its pane has focus."""

from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

from quill.core import family_chords
from quill.core.app_keymaps import APP_KEYMAPS
from quill.core.github.issue_tree import IssueNode
from quill.core.github.workbench_window_menu import WORKBENCH_KEYS
from quill.ui.github_issue_tree_keys import TREE_KEYS, run_key


def test_tree_keys_have_no_duplicate_or_screen_rotation_chord():
    mapping = APP_KEYMAPS["github_workbench"]
    for command, key in TREE_KEYS.items():
        assert WORKBENCH_KEYS[command] == mapping[command] == key
        assert list(mapping.values()).count(key) == 1
        assert key not in family_chords._SUGGESTIONS
        assert key not in {"Ctrl+Alt+" + arrow for arrow in ("Left", "Right", "Up", "Down")}
    assert mapping["github.workbench.go_parent"] == "Alt+Up"


def test_next_sibling_skips_children_and_move_is_not_parent_navigation():
    root = IssueNode(1, "Root", "open", "one", False, node_id="r")
    child = replace(root, node_id="a", ancestors=("r",), depth=1)
    grandchild = replace(root, node_id="b", ancestors=("r", "a"), depth=2)
    sibling = replace(root, node_id="c", ancestors=("r",), depth=1)
    frame = SimpleNamespace(
        rows=[root, child, grandchild, sibling],
        selected_row=lambda: child,
        rows_view=Mock(),
        _say=Mock(),
        run=Mock(),
        list=object(),
        _keys=WORKBENCH_KEYS,
    )
    state = SimpleNamespace(frame=frame, current=lambda: True, model=True)
    assert not run_key(state, "Alt+Shift+PageDown", object())
    assert run_key(state, "Alt+Shift+PageDown", frame.list)
    frame.rows_view.focus_index.assert_called_once_with(3)
    assert run_key(state, "Ctrl+Alt+Home", frame.list)
    frame.rows_view.focus_index.assert_called_with(0)
    assert not run_key(state, "Alt+Up", frame.list)
    assert run_key(state, "Alt+Shift+Up", frame.list)
    frame.run.assert_called_once_with("github.workbench.move_sub_issue")
