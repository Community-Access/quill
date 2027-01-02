"""Every app's installer shows the license and offers the same choices.

The owner, 2027-01-01: "the quillville offers a license during install and also
offers to create a desktop icon and documentation, we should be doing the same
across all installers". QUILL Scan and QUILL Capture had neither a license page
nor a documentation box, Quill GitHub and QUILL installed the guides without
asking, and Cast, Beacon and Social lost their license page when they moved to
the shared runtime. ``test_installer_desktop_and_launch.py`` covers the desktop
icon; this covers the other two, and two faults found with them: a ``Check``
Inno Setup cannot compile, and AI engines in apps that never offer them.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from quill.core.ai.app_connections import APP_EXCLUDED_CONNECTIONS
from quill.core.ai.connection_caps import CODEX, COPILOT

REPO = Path(__file__).resolve().parents[3]
#: The shared runtime is not an app: it has no guides and nothing to choose.
RUNTIME = REPO / "standalone" / "runtime" / "installer" / "quillville-runtime.iss"
APPS = [
    REPO / "installer" / "quill.iss",
    *(p for p in sorted(REPO.glob("standalone/*/installer/*.iss")) if p != RUNTIME),
]
FRAGMENT = REPO / "installer" / "shared-runtime.iss"


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def _id(path: Path) -> str:
    return path.relative_to(REPO).as_posix()


@pytest.mark.parametrize("script", APPS, ids=_id)
def test_the_license_page_is_shown(script: Path) -> None:
    match = re.search(r"^LicenseFile=(.+?)\s*$", _text(script), re.MULTILINE)
    assert match, f"{_id(script)} has no LicenseFile, so it never shows the license"
    if script.parent != REPO / "installer":  # QUILL's is copied beside it by the build
        assert (script.parent / match.group(1).replace("\\", "/")).is_file()


@pytest.mark.parametrize("script", APPS, ids=_id)
def test_the_documentation_is_offered_and_gates_the_guides(script: Path) -> None:
    text = _text(script)
    assert re.search(r'^Name: "docs"; Description: "Documentation', text, re.MULTILINE), (
        f"{_id(script)} does not offer the documentation"
    )
    assert "components-as-tasks.isi" in text or "shared-runtime.iss" in text
    assert re.search(r"^Source: .*Components: docs;", text, re.MULTILINE)
    # What Help opens in every install stays out of the choice.
    assert re.search(r"^Source: .*CHANGELOG\.html.*Components: main;", text, re.MULTILINE)
    for line in text.splitlines():
        if line.startswith("Name:") and r'Filename: "{app}\docs' in line:
            assert "Components: docs" in line, line


@pytest.mark.parametrize(
    "path",
    sorted([*REPO.glob("standalone/*/installer/*.is[si]"), *REPO.glob("installer/*.is[si]")]),
    ids=_id,
)
def test_a_check_passes_only_constants(path: Path) -> None:
    """``Check: not RegKeyExists(HKCU, ...)`` stopped QUILL Player's installer compiling."""
    for line in _text(path).splitlines():
        if line.lstrip().startswith((";", "//")):
            continue
        for arguments in re.findall(r"\bCheck:[^;]*?\w+\(([^)]*)\)", line):
            rest = re.sub(r"'(?:[^']|'')*'", "", arguments)
            assert not re.search(r"[A-Za-z_]", re.sub(r"\b(?:True|False)\b", "", rest)), line


def test_apps_that_never_offer_codex_or_copilot_do_not_carry_them() -> None:
    fragment = _text(FRAGMENT)
    gated = fragment.split("#ifndef NoAgentEngines", 1)[1].split("#endif", 1)[0]
    assert fragment.count(r"\tools\codex\codex-app-server.exe") == 1
    assert r"\tools\copilot\runtime.node" in gated
    # Codex is for the developer apps only, so its block is asked for by name.
    asked = fragment.split("#ifdef ToolCodex", 1)[1].split("#endif", 1)[0]
    assert r"\tools\codex\codex-app-server.exe" in asked
    without = {"quillville"} | {
        app for app, gone in APP_EXCLUDED_CONNECTIONS.items() if {CODEX, COPILOT} <= gone
    }
    for script in APPS:
        app = re.search(r'^#define AppRefId "([^"]+)"', _text(script), re.MULTILINE)
        if app is None:
            continue
        declared = bool(re.search(r"^#define NoAgentEngines\b", _text(script), re.MULTILINE))
        assert declared == (app.group(1) in without), _id(script)


def test_quill_s_build_copies_every_fragment_its_script_includes() -> None:
    """The generated script sits in the output folder, where ISCC looks for them."""
    from scripts import build_windows_distribution as build

    copied = {
        build.LICENSE_RADIO_FRAGMENT,
        build.FAMILY_CHOICES_FRAGMENT,
        build.DOCS_CHOICE_FRAGMENT,
        build.PROGRESS_REPORT_FRAGMENT,
    }
    pending, needed = ["quill.iss"], set()
    while pending:
        text = _text(REPO / "installer" / pending.pop())
        for name in re.findall(r'^#include "([^"]+)"', text, re.MULTILINE):
            if name not in needed:
                needed.add(name)
                pending.append(name)
    assert needed == copied
