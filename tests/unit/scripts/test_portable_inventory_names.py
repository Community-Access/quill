"""A portable inventory names what its build actually stages at gate time.

QUILL Player's signed build (2026-12-23) failed the portable inventory gate
on seven differences, all from a baseline that had never matched a build:

* it declared ``quillmediaplayer.exe`` and ``readme-quillmediaplayer.md``, but
  the launcher has been ``QuillPlayer.exe`` since Player got its own installer
  (2026-12-15; ``app_launcher.py``, the catalogue and the removal tool keep the
  old names as aliases, which is where they belong);
* it declared ``quill-app-version.ini``, which ``build_release.ps1`` writes
  *after* ``build_portable.py`` and its gate have run, so no build can produce
  it at gate time -- no other app's inventory lists it;
* it predated olefile becoming a base dependency every app ships (2026-12-22).

These pin the first two for every app with a baseline, and the third for
Player through ``test_runtime_inventory.py``.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[3]
_STANDALONE = _ROOT / "standalone"


def _products() -> dict[str, object]:
    path = _STANDALONE / "studio" / "scripts" / "build_portable.py"
    spec = importlib.util.spec_from_file_location("_build_portable_for_names", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look their module up
    spec.loader.exec_module(module)
    return dict(module.PRODUCTS)


_PRODUCTS = _products()
_INVENTORIES = sorted(p.parent.name for p in _STANDALONE.glob("*/portable-inventory.json"))
_PORTABLE_SCRIPTS = sorted(
    p.parents[1].name
    for p in _STANDALONE.glob("*/scripts/build_release.ps1")
    if "build_portable.py" in p.read_text(encoding="utf-8")
)


def _root_entries(app: str) -> list[str]:
    manifest = json.loads(
        (_STANDALONE / app / "portable-inventory.json").read_text(encoding="utf-8")
    )
    return list(manifest["root"])


def test_player_is_covered() -> None:
    assert "player" in _INVENTORIES
    assert "player" in _PORTABLE_SCRIPTS


@pytest.mark.parametrize("app", _INVENTORIES)
def test_the_inventory_names_the_launcher_the_build_makes(app: str) -> None:
    exe = _PRODUCTS[app].exe  # type: ignore[attr-defined]
    root = _root_entries(app)
    assert f"{exe.lower()}.exe" in root, f"{app}: the build stages {exe}.exe"
    assert f"readme-{exe.lower()}.md" in root, f"{app}: the build stages README-{exe}.md"
    stale = [n for n in root if n.endswith(".exe") and n not in {f"{exe.lower()}.exe"}]
    assert set(stale) <= {"python.exe", "pythonw.exe"}, f"{app}: launchers {stale}"


@pytest.mark.parametrize("app", _INVENTORIES)
def test_the_inventory_does_not_declare_the_version_marker(app: str) -> None:
    # build_release.ps1 writes it after the gate has run (see the next test).
    assert "quill-app-version.ini" not in _root_entries(app)


@pytest.mark.parametrize("app", _PORTABLE_SCRIPTS)
def test_the_portable_copy_reports_its_own_version(app: str) -> None:
    """Step 2a: every portable zip carries the app's quill-app-version.ini."""
    text = (_STANDALONE / app / "scripts" / "build_release.ps1").read_text(encoding="utf-8")
    write = re.search(
        r'Set-Content -LiteralPath \(Join-Path \$appDir "quill-app-version\.ini"\) '
        r'-Value "\[app\]`r`nversion=\$version`r`nversion_build=\$version\+\$build"',
        text,
    )
    assert write, f"{app}: build_release.ps1 does not write the portable version marker"
    portable = text.index("build_portable.py")
    zipped = re.search(r"\.zip", text[write.end() :])
    assert write.start() > portable, f"{app}: the marker is written before the portable build"
    assert zipped, f"{app}: the marker is written after the zip is made"
