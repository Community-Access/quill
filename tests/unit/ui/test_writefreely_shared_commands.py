"""WriteFreely is one implementation that both editors reach (owner-approved 2026-12-27).

QUILL Lite may never be ahead of QUILL, and neither may carry a copy of the
other's feature: the commands live in ``quill/ui/writefreely_commands.py`` and
each editor has an adapter that only answers the host questions.
"""

from __future__ import annotations

import ast
from pathlib import Path

from quill.core.keymap import DEFAULT_KEYMAP
from quill.core.lite.commands import COMMANDS, SHARE
from quill.core.lite.parity import COMMAND_EQUIVALENTS
from quill.ui.main_frame_writefreely import WRITEFREELY_ROWS
from quill.ui.writefreely_commands import WriteFreelyCommandsMixin

ROOT = Path(__file__).resolve().parents[3]
LITE_HANDLERS = {
    "cmd_publish_to_writefreely": "tools.publish_to_writefreely",
    "cmd_writefreely_sign_out": "tools.writefreely_sign_out",
}
HOST_HOOKS = {"_writefreely_source"}


def _methods(relative: str) -> tuple[list[str], list[str]]:
    tree = ast.parse((ROOT / relative).read_text(encoding="utf-8"))
    functions = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    methods = [
        m.name
        for n in tree.body
        if isinstance(n, ast.ClassDef)
        for m in n.body
        if isinstance(m, ast.FunctionDef)
    ]
    return functions, methods


def test_quills_adapter_has_no_commands_of_its_own() -> None:
    functions, methods = _methods("quill/ui/main_frame_writefreely.py")
    assert functions == []
    assert set(methods) == HOST_HOOKS | {
        "_append_writefreely_share_rows",
        "_command_to_menu_id_map",
    }


def test_quill_lites_adapter_only_names_its_host() -> None:
    functions, methods = _methods("quill/apps/lite_writefreely.py")
    assert functions == []
    assert set(methods) == HOST_HOOKS | {"__init__", "_announce_result", "_show_modal_dialog"}


def test_the_main_frame_runs_the_shared_methods() -> None:
    from quill.ui.main_frame import MainFrame

    for _command_id, _label, handler in WRITEFREELY_ROWS:
        assert getattr(MainFrame, handler) is getattr(WriteFreelyCommandsMixin, handler)


def test_both_editors_put_the_same_two_rows_in_tools_share() -> None:
    rows = {row[3]: row for row in COMMANDS if "writefreely" in row[3]}
    assert set(rows) == set(LITE_HANDLERS)
    quill_labels = {command_id: label for command_id, label, _h in WRITEFREELY_ROWS}
    for handler, command_id in LITE_HANDLERS.items():
        assert COMMAND_EQUIVALENTS[handler] == command_id
        assert rows[handler][0] == f"&Tools|{SHARE}"
        assert rows[handler][1] == quill_labels[command_id]  # the same words in both
        assert rows[handler][2] == ""  # keyless, with the reason in test_lite_commands
        assert DEFAULT_KEYMAP[command_id] == ""  # keyless, reason in the bound-command gate
