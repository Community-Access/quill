"""Every product's installer has an AppId of its own (#2502).

Inno keys the uninstall entry, the recorded folder and the upgrade decision on
AppId. Quill Inkwell was copied from Quill Weather with the GUID intact, so
installing either replaced the other's uninstall entry and shared its folder.
A product may use one GUID in several scripts (the shared-runtime script and
its legacy onedir sibling are one product), and the runtime's slot variants
are one product too; no GUID may span two folders under ``standalone/``.
"""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SCRIPTS = sorted(REPO.glob("standalone/*/installer/*.iss")) + [REPO / "installer" / "quill.iss"]
_APPID = re.compile(r"^AppId=\{\{([0-9A-Fa-f-]{36})\}", re.MULTILINE)


def _product(script: Path) -> str:
    return (
        "quill"
        if script.parent.name == "installer" and script.parent.parent == REPO
        else (script.parent.parent.name)
    )


def test_every_script_declares_an_appid() -> None:
    for script in SCRIPTS:
        assert _APPID.search(script.read_text(encoding="utf-8")), f"{script} has no AppId"


def test_no_appid_is_shared_between_two_products() -> None:
    owners: dict[str, set[str]] = defaultdict(set)
    for script in SCRIPTS:
        for guid in _APPID.findall(script.read_text(encoding="utf-8")):
            owners[guid.upper()].add(_product(script))
    shared = {guid: sorted(who) for guid, who in owners.items() if len(who) > 1}
    assert not shared, f"AppId reused across products: {shared}"
