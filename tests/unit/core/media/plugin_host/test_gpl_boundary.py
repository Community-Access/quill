"""Pedalboard (GPLv3) stays in the helper process (``winamp.md`` 5.2).

The helper module is the only file in ``quill/`` that may import pedalboard,
and no module in ``quill/`` may import the helper -- it is only ever *run*,
as ``python -m``, so the GPL code never loads into Player's process.
"""

from __future__ import annotations

import ast
from pathlib import Path

import quill

ROOT = Path(quill.__file__).parent
HELPER = ROOT / "core" / "media" / "plugin_host" / "helper.py"
HELPER_MODULE = "quill.core.media.plugin_host.helper"


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module)
            names.update(f"{node.module}.{alias.name}" for alias in node.names)
    return names


def _modules_mentioning(word: str) -> list[Path]:
    """Modules whose text names *word*; only those are worth parsing."""
    found = []
    for path in ROOT.rglob("*.py"):
        if "__pycache__" in path.parts:
            continue
        if word in path.read_text(encoding="utf-8", errors="replace"):
            found.append(path)
    return found


def test_only_the_helper_imports_pedalboard() -> None:
    offenders = [
        str(p.relative_to(ROOT))
        for p in _modules_mentioning("pedalboard")
        if p != HELPER
        and any(n == "pedalboard" or n.startswith("pedalboard.") for n in _imports(p))
    ]
    assert offenders == []


def test_the_helper_does_import_pedalboard_so_this_gate_is_live() -> None:
    assert any(n.startswith("pedalboard") for n in _imports(HELPER))


def test_nothing_imports_the_helper() -> None:
    offenders = [
        str(p.relative_to(ROOT))
        for p in _modules_mentioning("plugin_host")
        if p != HELPER and HELPER_MODULE in _imports(p)
    ]
    assert offenders == []


def test_the_helpers_audio_sources_load_only_in_the_helper() -> None:
    sources = "quill.core.media.plugin_host.sources"
    offenders = [
        str(p.relative_to(ROOT))
        for p in _modules_mentioning("plugin_host")
        if p != HELPER and sources in _imports(p)
    ]
    assert offenders == []


def test_the_helpers_audio_engine_loads_only_in_the_helper() -> None:
    """The callback and the decode thread are the helper's: Player never loads them."""
    engine = "quill.core.media.plugin_host.engine"
    inside = {HELPER, HELPER.with_name("sources.py")}
    offenders = [
        str(p.relative_to(ROOT))
        for p in _modules_mentioning("plugin_host")
        if p not in inside and engine in _imports(p)
    ]
    assert offenders == []
