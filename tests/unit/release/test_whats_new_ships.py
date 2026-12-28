"""Every app's Help > What's New has its document in every package.

Quill Radio 4.0.0 (2026-12-27): "What's New was not found in this build." The
changelog What's New opens (``docs\\CHANGELOG.html``, quill.ui.whats_new) was in
the installers' optional Documentation component, which the Compact type leaves
out and an upgrade remembers having left out. This gate holds every app that
answers What's New to these things:

* its source tree has the rendered changelog the builds stage;
* every installer puts that changelog in the required ``main`` component, and
  keeps it out of the optional docs line;
* the portable builder refuses to finish without it;
* What's New has a published page to fall back to;
* and, since 2026-12-27, when What's New opens the running version's own page
  (``docs\\whats-new-<version>.html``), that page exists in the source, rides in
  the required component and is staged by the portable builder.

The apps are found from the code, not listed by hand, so a new app that wires
What's New is held to the same rules the day it does.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest

from quill.core.whats_new_names import (
    RELEASE_DIR,
    notes_version,
    release_name,
    release_page,
    shipped_name,
)
from quill.ui import whats_new

REPO = Path(__file__).resolve().parents[3]

#: An app's family key -> its folder under standalone/ (the same everywhere).
_CALL = re.compile(
    r'(?:open_whats_new|append_whats_new_item|append_whats_new_rows|insert_whats_new_rows)\((?:[^()"]*?,\s*)?"([a-z]+)"'
)


def _apps_with_whats_new() -> set[str]:
    found: set[str] = set()
    for path in (REPO / "quill").rglob("*.py"):
        if path.name == "whats_new.py" and path.parent.name == "ui":
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        found.update(_CALL.findall(text))
        if "import open_whats_new as open_page" in text:  # Quill Radio's Help menu
            found.update(re.findall(r'\bopen_page\("([a-z]+)"', text))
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
    assert {"quillscan", "capture", "social", "quillpress", "quillgithub"} <= APPS


#: Apps whose changelog sits beside their docs folder, not in it, and whose build
#: copies it in (the staging line named here must be in its build_release.ps1).
CHANGELOG_BESIDE_DOCS = {"capture": r'"$staged\docs\CHANGELOG.html"'}

#: Apps whose docs folder renders at build time (their render_docs.ps1 runs
#: first), so the source holds the Markdown and the build makes the HTML.
RENDERED_AT_BUILD = {"social"}


@pytest.mark.parametrize("app", STANDALONE_APPS)
def test_the_source_has_the_rendered_changelog(app: str) -> None:
    folder = REPO / "standalone" / app
    if app in CHANGELOG_BESIDE_DOCS:
        assert (folder / "CHANGELOG.html").is_file(), f"{app}: no CHANGELOG.html to stage"
        build = (folder / "scripts" / "build_release.ps1").read_text(encoding="utf-8")
        assert CHANGELOG_BESIDE_DOCS[app] in build, f"{app}: the build does not stage it"
        return
    docs = folder / "docs"
    assert (docs / "CHANGELOG.md").is_file(), f"{app}: no docs/CHANGELOG.md"
    if app not in RENDERED_AT_BUILD:
        assert (docs / "CHANGELOG.html").is_file(), f"{app}: no docs/CHANGELOG.html to stage"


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


def _has_components(script: Path) -> bool:
    return bool(re.search(r"^\[Components\]\s*$", script.read_text(encoding="utf-8"), re.M))


#: Installers that offer components: the changelog and the pages must be in main.
INSTALLER_CASES = [
    pytest.param(script, id=f"{app}/{script.name}")
    for app in STANDALONE_APPS
    for script in _installers(app)
    if _source_lines(script) and _has_components(script)
]

#: Installers with no [Components] section install every file they name, so the
#: docs folder only has to be in one of them, whole (QUILL Scan, QUILL Capture,
#: Quill GitHub).
WHOLE_INSTALLER_CASES = [
    pytest.param(script, id=f"{app}/{script.name}")
    for app in STANDALONE_APPS
    for script in _installers(app)
    if not _has_components(script)
]


def test_every_app_with_an_installer_is_checked() -> None:
    checked = {case.values[0].parent.parent.name for case in INSTALLER_CASES}
    checked |= {case.values[0].parent.parent.name for case in WHOLE_INSTALLER_CASES}
    with_installer = {app for app in STANDALONE_APPS if _installers(app)}
    assert with_installer <= checked, with_installer - checked


@pytest.mark.parametrize("script", WHOLE_INSTALLER_CASES)
def test_an_installer_without_components_carries_the_whole_docs_folder(script: Path) -> None:
    text = script.read_text(encoding="utf-8")
    sources = [line for line in text.splitlines() if line.strip().startswith("Source:")]
    whole = [
        line
        for line in sources
        if "recursesubdirs" in line
        and (
            (r'\docs\*"' in line and r"{app}\docs" in line)
            or (re.search(r'\\dist\\[^"\\]+\\\*"', line) and 'DestDir: "{app}"' in line)
        )
        and not re.search(r"Excludes:[^;]*(docs|CHANGELOG|whats-new)", line, re.IGNORECASE)
    ]
    assert whole, f"{script.name}: no line installs the docs folder whole"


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
    (tmp_path / "docs" / "whats-new-4.0.1.html").write_text("<p>x</p>", encoding="utf-8")
    bp._require_whats_new(tmp_path, product, "4.0.1")


# -- What's New is the running version's own page (2026-12-27) --------------

#: Apps with no What's New page yet: What's New offers their changelog instead.
#: May only shrink -- the portable builder's WHATS_NEW_PAGE_EXEMPT must match.
PAGE_EXEMPT: frozenset[str] = frozenset()


def _apps_with_release_pages() -> set[str]:
    pages = (REPO / RELEASE_DIR).glob("whats-new-*.md")
    return {m.group(1) for p in pages if (m := re.match(r"^whats-new-([a-z]+)-\d", p.name))}


#: Every app that answers What's New, and every app that has ever written a page
#: (QUILL Scan's update window reads them too), less the exemptions.
PAGE_APPS = sorted((set(STANDALONE_APPS) | _apps_with_release_pages()) - PAGE_EXEMPT - {"quill"})


def test_the_page_exemptions_only_shrink() -> None:
    bp = _load_build_portable()
    assert bp.WHATS_NEW_PAGE_EXEMPT == PAGE_EXEMPT
    for app in sorted(PAGE_EXEMPT):
        page = whats_new.find_whats_new(app, whats_new.running_version(app), folders=[])
        assert page is None, f"{app} has {page.name} now: remove it from PAGE_EXEMPT"


def _missing_pages(app: str, version: str, shipped_dir: Path | None) -> list[str]:
    """The rule's files for *app* at *version* that are not in the tree."""
    wanted = [release_page(REPO, app, version, ".md")]
    if shipped_dir is not None:
        wanted += [shipped_dir / shipped_name(version, s) for s in (".md", ".html", ".epub")]
    else:  # QUILL: its docs folder is docs/, so the source is rendered in place
        wanted += [release_page(REPO, app, version, s) for s in (".html", ".epub")]
    return [
        path.relative_to(REPO).as_posix()
        for path in wanted
        if path is not None and not path.is_file()
    ]


@pytest.mark.parametrize("app", PAGE_APPS)
def test_the_current_version_has_its_whats_new_by_rule(app: str) -> None:
    """Bumping a version without writing its What's New fails here, before a build."""
    version = whats_new.running_version(app)
    assert notes_version(version), f"{app}: no version constant to name its page by"
    missing = _missing_pages(app, version, REPO / "standalone" / app / "docs")
    assert missing == [], (
        f"{app} {notes_version(version)} has no What's New by the naming rule "
        f"(quill.core.whats_new_names); missing: {', '.join(missing)}. Write "
        f"{release_name(app, version)}, then run scripts/sync_whats_new_copies.py and "
        "scripts/complete_docs_folder.py on the app's docs folder."
    )
    page = whats_new.find_whats_new(app, version, folders=[])
    assert page == REPO / "standalone" / app / "docs" / shipped_name(version), page


def test_quills_current_version_has_its_whats_new_by_rule() -> None:
    version = whats_new.running_version("quill")
    missing = _missing_pages("quill", version, None)
    assert missing == [], f"QUILL {notes_version(version)}: missing {', '.join(missing)}"
    assert whats_new.find_whats_new("quill", version) is not None


@pytest.mark.parametrize("script", INSTALLER_CASES)
def test_the_whats_new_pages_are_in_the_required_component(script: Path) -> None:
    lines = _source_lines(script)
    assert any(
        re.search(r'\\docs\\whats-new-\*\.html"', line) and "Components: main" in line
        for line in lines
    ), f"{script.name}: whats-new-*.html is not in the required main component"
    for line in lines:
        if "Components: docs" in line and re.search(r'\\docs\\\*"', line):
            assert "whats-new-*.html" in line, (
                f"{script.name}: the optional docs line still carries the What's New pages"
            )


def test_the_portable_builder_fails_without_a_whats_new_page(tmp_path: Path) -> None:
    bp = _load_build_portable()
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "CHANGELOG.html").write_text("<p>x</p>", encoding="utf-8")
    (tmp_path / "docs" / "whats-new-4.0.0.html").write_text("<p>x</p>", encoding="utf-8")
    # Another version's page is not this version's, and the message names both.
    with pytest.raises(SystemExit, match=r"radio 4\.0\.1: docs\\whats-new-4\.0\.1\.html"):
        bp._require_whats_new(tmp_path, bp.PRODUCTS["radio"], "4.0.1+2")
    (tmp_path / "docs" / "whats-new-4.0.1.html").write_text("<p>x</p>", encoding="utf-8")
    bp._require_whats_new(tmp_path, bp.PRODUCTS["radio"], "4.0.1+2")


@pytest.mark.parametrize("app", ["cast"])
def test_a_build_that_stages_docs_by_name_names_the_changelog(app: str) -> None:
    """Cast copies its documents one by one rather than the whole folder."""
    script = (REPO / "standalone" / app / "scripts" / "build_release.ps1").read_text(
        encoding="utf-8"
    )
    assert 'docs\\CHANGELOG.html"' in script
    # Cast 2.0.1 build 1 staged the changelog and not its own page, so both
    # artifacts shipped without docs\whats-new-2.0.1.html (2026-12-27).
    assert 'docs\\whats-new-*.html"' in script, f"{app}: the build does not stage What's New"
