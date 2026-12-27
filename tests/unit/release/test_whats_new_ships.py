"""Every app's Help > What's New has its document in every package.

Quill Radio 4.0.0 (2026-12-27): "What's New was not found in this build." The
changelog What's New opens (``docs\\CHANGELOG.html``, quill.ui.whats_new) was in
the installers' optional Documentation component, which the Compact type leaves
out and an upgrade remembers having left out. This gate holds every app that
answers What's New to four things:

* its source tree has the rendered changelog the builds stage;
* every installer puts that changelog in the required ``main`` component, and
  keeps it out of the optional docs line;
* the portable builder refuses to finish without it;
* What's New has a published page to fall back to.

The apps are found from the code, not listed by hand, so a new app that wires
What's New is held to the same rules the day it does.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest

from quill.ui import whats_new

REPO = Path(__file__).resolve().parents[3]

#: An app's family key -> its folder under standalone/ (the same everywhere).
_CALL = re.compile(r'(?:open_whats_new|append_whats_new_item)\((?:[^()"]*?,\s*)?"([a-z]+)"')


def _apps_with_whats_new() -> set[str]:
    found: set[str] = set()
    for path in (REPO / "quill").rglob("*.py"):
        if path.name == "whats_new.py" and path.parent.name == "ui":
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        found.update(_CALL.findall(text))
        if "import open_whats_new as show" in text:  # Quill Radio's Help menu
            found.update(re.findall(r'\bshow\("([a-z]+)"', text))
        if "open_whats_new(_APP" in text:
            match = re.search(r'^_APP = "([a-z]+)"', text, re.MULTILINE)
            if match:
                found.add(match.group(1))
    return found


APPS = _apps_with_whats_new()
STANDALONE_APPS = sorted(APPS - {"quill"})


def test_the_scan_finds_the_family() -> None:
    # A regex that silently matched nothing would pass every check below.
    assert {"radio", "cast", "weather", "quilllite", "beacon", "studio", "quill"} <= APPS


@pytest.mark.parametrize("app", STANDALONE_APPS)
def test_the_source_has_the_rendered_changelog(app: str) -> None:
    docs = REPO / "standalone" / app / "docs"
    assert (docs / "CHANGELOG.html").is_file(), f"{app}: no docs/CHANGELOG.html to stage"
    assert (docs / "CHANGELOG.md").is_file(), f"{app}: no docs/CHANGELOG.md"


@pytest.mark.parametrize("app", sorted(APPS))
def test_whats_new_has_a_page_to_fall_back_to(app: str) -> None:
    assert app in whats_new.ONLINE_CHANGELOGS, f"{app} has no online changelog entry"


def _source_lines(script: Path) -> list[str]:
    text = script.read_text(encoding="utf-8")
    match = re.search(r"^\[Files\]\s*$(.*?)(?=^\[|\Z)", text, re.MULTILINE | re.DOTALL)
    body = match.group(1) if match else ""
    return [
        line.strip()
        for line in body.splitlines()
        if line.strip().startswith("Source:") and "{app}\\docs" in line
    ]


def _installers(app: str) -> list[Path]:
    return sorted((REPO / "standalone" / app / "installer").glob("*.iss"))


INSTALLER_CASES = [
    pytest.param(script, id=f"{app}/{script.name}")
    for app in STANDALONE_APPS
    for script in _installers(app)
    if _source_lines(script)
]


def test_every_app_with_an_installer_is_checked() -> None:
    checked = {case.values[0].parent.parent.name for case in INSTALLER_CASES}
    with_installer = {app for app in STANDALONE_APPS if _installers(app)}
    assert with_installer <= checked, with_installer - checked


@pytest.mark.parametrize("script", INSTALLER_CASES)
def test_the_changelog_is_in_the_required_component(script: Path) -> None:
    lines = _source_lines(script)
    required = [
        line
        for line in lines
        if re.search(r'\\docs\\CHANGELOG\.html"', line) and "Components: main" in line
    ]
    assert required, f"{script.name}: CHANGELOG.html is not in the required main component"
    for line in lines:
        if "Components: docs" in line and re.search(r'\\docs\\\*"', line):
            assert "CHANGELOG.html" in line, (
                f"{script.name}: the optional docs line still carries the changelog"
            )


def _load_build_portable():
    path = REPO / "standalone" / "studio" / "scripts" / "build_portable.py"
    spec = importlib.util.spec_from_file_location("quill_build_portable_whats_new", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # its dataclasses look themselves up there
    spec.loader.exec_module(module)
    return module


def test_the_portable_builder_requires_the_changelog_of_every_app_it_builds() -> None:
    bp = _load_build_portable()
    built = {product.key for product in bp.PRODUCTS.values()} & APPS
    assert built - {"quill"} <= bp.WHATS_NEW_APPS, built - bp.WHATS_NEW_APPS


def test_the_portable_builder_fails_without_the_changelog(tmp_path: Path) -> None:
    bp = _load_build_portable()
    product = bp.PRODUCTS["radio"]
    (tmp_path / "docs").mkdir()
    with pytest.raises(SystemExit, match="CHANGELOG"):
        bp._require_whats_new(tmp_path, product)
    (tmp_path / "docs" / "CHANGELOG.html").write_text("<p>x</p>", encoding="utf-8")
    bp._require_whats_new(tmp_path, product)


@pytest.mark.parametrize("app", ["cast"])
def test_a_build_that_stages_docs_by_name_names_the_changelog(app: str) -> None:
    """Cast copies its documents one by one rather than the whole folder."""
    script = (REPO / "standalone" / app / "scripts" / "build_release.ps1").read_text(
        encoding="utf-8"
    )
    assert 'docs\\CHANGELOG.html"' in script
