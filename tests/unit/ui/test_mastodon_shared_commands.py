"""Mastodon is one implementation that both editors reach (owner decision 2026-12-25).

QUILL Lite may never be ahead of QUILL, and neither may carry a copy of the
other's feature: the commands live in ``quill/ui/mastodon_commands.py`` and each
editor has an adapter with no commands of its own.
"""

from __future__ import annotations

import ast
from pathlib import Path

from quill.core.lite.commands import COMMANDS
from quill.core.lite.parity import COMMAND_EQUIVALENTS
from quill.ui.mastodon_commands import MastodonCommandsMixin

ROOT = Path(__file__).resolve().parents[3]
SHARED = ("post_to_mastodon", "manage_mastodon_accounts", "view_mastodon_profile")
LITE_HANDLERS = {
    "cmd_post_to_mastodon": "tools.post_to_mastodon",
    "cmd_mastodon_accounts": "tools.manage_mastodon_accounts",
    "cmd_view_mastodon_profile": "tools.view_mastodon_profile",
    "cmd_mastodon_add_user_to_list": "tools.mastodon_add_user_to_list",
}


def _defined(relative: str) -> dict[str, list[str]]:
    tree = ast.parse((ROOT / relative).read_text(encoding="utf-8"))
    found: dict[str, list[str]] = {"functions": [], "methods": []}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            found["functions"].append(node.name)
        if isinstance(node, ast.ClassDef):
            found["methods"] += [n.name for n in node.body if isinstance(n, ast.FunctionDef)]
    return found


def test_quills_adapter_has_no_commands_of_its_own() -> None:
    assert _defined("quill/ui/main_frame_mastodon_social.py") == {"functions": [], "methods": []}


def test_quill_lites_adapter_only_names_its_host() -> None:
    found = _defined("quill/apps/lite_mastodon.py")
    assert found["functions"] == []
    assert sorted(found["methods"]) == ["__init__", "_announce_result", "_show_modal_dialog"]


def test_the_main_frame_runs_the_shared_methods() -> None:
    from quill.ui.main_frame import MainFrame

    for name in (*SHARED, "mastodon_add_user_to_list"):
        assert getattr(MainFrame, name) is getattr(MastodonCommandsMixin, name), name


def test_quill_lite_has_quills_four_commands_and_no_others() -> None:
    rows = {row[3]: row for row in COMMANDS if "mastodon" in row[3]}
    assert set(rows) == set(LITE_HANDLERS)
    for handler, command_id in LITE_HANDLERS.items():
        assert COMMAND_EQUIVALENTS[handler] == command_id
        assert rows[handler][0] == "&Tools|Share &via Mastodon"
        assert rows[handler][2] == ""  # keyless, with the reason in test_lite_commands
