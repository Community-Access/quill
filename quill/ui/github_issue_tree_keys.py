"""Navigation never runs in the Navigator, a filter or the details pane."""

from quill.core.github.issue_tree import IssueNode
from quill.core.github.issue_tree_keys import TREE_KEYS


def run_key(state, chord, focus):
    if not state or not state.current() or not state.model or state.frame.list is not focus:
        return False
    frame = state.frame
    row = frame.selected_row()
    if not isinstance(row, IssueNode) or not chord:
        return False
    keys = getattr(frame, "_keys", {})
    commands = [key for key, value in keys.items() if value.lower() == chord.lower()]
    if len(commands) != 1 or commands[0] not in TREE_KEYS:
        return False
    command = commands[0]
    verb = command.rsplit(".", 1)[-1]
    if verb.startswith("move_sub_issue"):
        frame.run(command)
        return True
    step = -1 if verb.startswith("previous") else 1
    index = frame.rows.index(row)
    indices = range(index + step, len(frame.rows) if step == 1 else -1, step)
    if verb == "top_of_plan":
        indices = range(index, -1, -1)
    for other in indices:
        candidate = frame.rows[other]
        if candidate.placeholder or candidate.leaf_reason:
            continue
        if verb == "top_of_plan":
            match = candidate.depth == 0
        elif verb.endswith("_sibling"):
            match = candidate.ancestors == row.ancestors
        else:
            match = candidate.state == "open" and not candidate.is_pr
        if match:
            frame.rows_view.focus_index(other)
            return True
    frame._say("No matching loaded issue in that direction. Expand a branch or load more.")
    return True


def handle(state, event, focus):
    from quill.ui.github_workbench_marks import tree_key
    from quill.ui.workbench_frame_help import _accelerator

    if not state or state.frame.list is not focus:
        return False
    if tree_key(state, event, focus):
        return True
    return run_key(state, _accelerator(state.frame._wx, event), focus)
