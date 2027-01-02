"""GATE-DOCMENU for QuillVille: what its documents promise, its menus keep.

Built from the real :class:`~quill.apps.quillville.QuillVilleFrame` over an
empty data folder with the release gate closed, so the menu bar is the one a
new install shows (``_app_menu_bar``). Every menu path the changelog, the
guide and the 1.0 release notes write must exist, and every command they name
beside a key must be on that key in the menus.

Nothing here goes online, registers a hotkey, opens a tray icon or reaches the
screen reader: ``_app_menu_bar`` replaces those before the frame is built, and
QuillVille's first check is deferred, so it never runs.
"""

from __future__ import annotations

import pytest

from tests.unit.docs._app_menu_bar import real_menu_bar
from tests.unit.docs.menu_claims import ROOT, check_documents

DOCS = [
    ROOT / "standalone" / "quillville" / "docs" / "CHANGELOG.md",
    ROOT / "standalone" / "quillville" / "docs" / "userguide.md",
    # The key card (#2217) names each command beside its key: the claim this gate reads.
    ROOT / "standalone" / "quillville" / "docs" / "key-card.md",
    ROOT / "standalone" / "quillville" / "docs" / "release-notes-1.0.md",
    ROOT / "standalone" / "quillville" / "docs" / "release-notes-1.1.md",
    ROOT / "standalone" / "quillville" / "docs" / "release-notes-1.2.md",
]

#: Findings allowed on purpose, each with its reason. Empty: fix the document.
ALLOW: dict[str, str] = {}

#: Keys bound outside the menu bar on purpose, named as the guide names them.
EXTRA_KEYS: dict[str, str] = {}


def test_quillville_guide_promises_only_what_its_menus_show(
    quill_data_dir, monkeypatch, request
) -> None:  # type: ignore[no-untyped-def]
    pytest.importorskip("wx")
    with real_menu_bar(monkeypatch, request, "quill.apps.quillville", "QuillVilleFrame") as items:
        assert any(item.path[-1] == "&Apps" for item in items), "no Apps menu was built"
        findings, used = check_documents(DOCS, items, ALLOW, extra_keys=EXTRA_KEYS)
        stale = quill_data_dir / "stale.md"
        stale.write_text("Choose Apps > Start with Windows.\n", encoding="utf-8")
        caught, _ = check_documents([stale], items, {})
    assert findings == []
    assert caught == ["stale.md:1: no menu path 'apps > start with windows'"]
    assert used == set(ALLOW), f"stale allowlist entries: {sorted(set(ALLOW) - used)}"
