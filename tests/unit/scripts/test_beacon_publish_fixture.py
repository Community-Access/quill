"""Beacon's publish-fixture script imports the package that exists (#4704 Row 43).

It imported ``quill_beacon``, which is no longer in the tree, so the axe-core
fixture could not be generated at all. Builds the fixture in a temp database.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

_SCRIPT = (
    Path(__file__).resolve().parents[3]
    / "standalone"
    / "beacon"
    / "scripts"
    / "generate_publish_fixture.py"
)


def test_the_fixture_builds_from_quill_apps_beacon() -> None:
    spec = importlib.util.spec_from_file_location("generate_publish_fixture", _SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    html = module.build_fixture()
    assert "Reading List" in html
    assert "Designing Accessible Applications" in html
