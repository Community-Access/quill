"""Every tool the runtime build gates must be reachable by an installer (#2503).

``runtime-inventory.json`` proves the tools are in the build directory; the
installer then dropped four of them because the gated runtime wildcard in
``shared-runtime.iss`` excludes ``tools``.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
FRAGMENT = REPO / "installer" / "shared-runtime.iss"

#: Tool folders the inventory expects that no installer is asked to carry.
#: Empty: all six are installed by a fragment entry.
INTENTIONALLY_NOT_INSTALLED: set[str] = set()


def _inventory_tools() -> list[str]:
    inventory = json.loads(
        (REPO / "standalone" / "runtime" / "runtime-inventory.json").read_text(encoding="utf-8")
    )
    return list(inventory["tools"])


def test_every_tool_dir_the_inventory_expects_is_in_the_installer_file_list() -> None:
    source = FRAGMENT.read_text(encoding="utf-8")
    tools = _inventory_tools()
    assert tools
    for tool in tools:
        if tool in INTENTIONALLY_NOT_INSTALLED:
            continue
        assert f"{{#RuntimeSourceDir}}\\tools\\{tool}\\" in source, (
            f"tools\\{tool} is gated by runtime-inventory.json but no [Files] entry "
            "in shared-runtime.iss installs it"
        )


def test_the_studio_offline_edition_packs_its_speech_engine_and_model() -> None:
    source = FRAGMENT.read_text(encoding="utf-8")
    offline = source[source.index("#ifdef Offline") :]
    assert "\\tools\\speech\\*" in offline
    assert "\\speech-models-bundled\\*" in offline


def test_quill_lite_declares_the_node_tools_it_uses() -> None:
    lite = (REPO / "standalone/quilllite/installer/quilllite.iss").read_text(encoding="utf-8")
    for define in ("ToolNode", "ToolLanguageServers", "ToolWpPlayground"):
        assert re.search(rf"^#define {define}\s*$", lite, re.MULTILINE), define
