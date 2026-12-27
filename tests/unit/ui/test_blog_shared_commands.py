"""The blog providers are one implementation that both editors reach (owner-approved 2026-12-27).

QUILL Lite may never be ahead of QUILL, and neither may carry a copy of the
other's feature: each provider's commands live in ``quill/ui/<provider>_commands.py``
and each editor has one adapter that only answers the host questions.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from quill.core.keymap import DEFAULT_KEYMAP
from quill.core.lite.commands import COMMANDS, SHARE
from quill.core.lite.parity import COMMAND_EQUIVALENTS
from quill.ui.blog_publish_commands import BlogCommandsBase
from quill.ui.ghost_commands import GHOST_ROWS, GhostCommandsMixin
from quill.ui.main_frame_blogs import BLOG_SHARE_GROUPS
from quill.ui.micropub_commands import MICROPUB_ROWS, MicropubCommandsMixin
from quill.ui.writefreely_commands import WRITEFREELY_ROWS, WriteFreelyCommandsMixin

ROOT = Path(__file__).resolve().parents[3]
PROVIDERS = [
    (WRITEFREELY_ROWS, WriteFreelyCommandsMixin),
    (MICROPUB_ROWS, MicropubCommandsMixin),
    (GHOST_ROWS, GhostCommandsMixin),
]
LITE_HANDLERS = {
    "cmd_publish_to_writefreely": "tools.publish_to_writefreely",
    "cmd_writefreely_sign_out": "tools.writefreely_sign_out",
    "cmd_publish_to_micropub": "tools.publish_to_micropub",
    "cmd_micropub_sign_out": "tools.micropub_sign_out",
    "cmd_publish_to_ghost": "tools.publish_to_ghost",
    "cmd_ghost_sign_out": "tools.ghost_sign_out",
}
HOST_HOOKS = {"_blog_post_source"}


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
    functions, methods = _methods("quill/ui/main_frame_blogs.py")
    assert functions == []
    assert set(methods) == HOST_HOOKS | {"_append_blog_share_rows", "_command_to_menu_id_map"}


def test_quill_lites_adapter_only_names_its_host() -> None:
    functions, methods = _methods("quill/apps/lite_blogs.py")
    assert functions == []
    assert set(methods) == HOST_HOOKS | {"__init__", "_announce_result", "_show_modal_dialog"}


def test_every_provider_is_on_tools_share_in_quill() -> None:
    assert list(BLOG_SHARE_GROUPS) == [rows for rows, _mixin in PROVIDERS]


@pytest.mark.parametrize(("rows", "mixin"), PROVIDERS)
def test_the_main_frame_runs_the_shared_methods(rows, mixin) -> None:
    from quill.ui.main_frame import MainFrame

    assert issubclass(mixin, BlogCommandsBase)
    for _command_id, _label, handler in rows:
        assert getattr(MainFrame, handler) is getattr(mixin, handler)


def test_both_editors_put_the_same_rows_in_tools_share() -> None:
    rows = {row[3]: row for row in COMMANDS if row[3] in LITE_HANDLERS}
    assert set(rows) == set(LITE_HANDLERS)
    quill_labels = {
        command_id: label for group in BLOG_SHARE_GROUPS for command_id, label, _h in group
    }
    for handler, command_id in LITE_HANDLERS.items():
        assert COMMAND_EQUIVALENTS[handler] == command_id
        assert rows[handler][0] == f"&Tools|{SHARE}"
        assert rows[handler][1] == quill_labels[command_id]  # the same words in both
        assert rows[handler][2] == ""  # keyless, with the reason in test_lite_commands
        assert DEFAULT_KEYMAP[command_id] == ""  # keyless, reason in the bound-command gate


def test_tools_share_claims_each_access_key_once() -> None:
    import re

    labels = [row[1] for row in COMMANDS if row[0] == f"&Tools|{SHARE}" and row[1]]
    keys = [re.search(r"&(\w)", label).group(1).lower() for label in labels]
    assert len(keys) == len(set(keys)), labels
