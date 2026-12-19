"""Keys handled in the issue pane only, after the describer and before text entry."""

_ROWS = {
    "move_sub_issue": ("Alt+Shift+Up", "Move the issue up one place"),
    "move_sub_issue_down": ("Alt+Shift+Down", "Move the issue down one place"),
    "next_issue_sibling": ("Alt+Shift+PageDown", "Next sibling issue"),
    "previous_issue_sibling": ("Alt+Shift+PageUp", "Previous sibling issue"),
    "next_open_below": ("F8", "Next loaded open issue"),
    "previous_open_below": ("Shift+F8", "Previous loaded open issue"),
    "top_of_plan": ("Ctrl+Alt+Home", "Top of this issue plan"),
}
TREE_KEYS = {"github.workbench." + verb: key for verb, (key, _) in _ROWS.items()}
TREE_LABELS = {
    "github.workbench." + verb: label + " (issue tree)" for verb, (_, label) in _ROWS.items()
}
