"""Every installer with a license page keeps the arrow keys on its radio buttons (#3981).

Inno's wizard lets Up and Down wrap from "I do not accept" into the license
text, which keeps the arrows for scrolling, so a keyboard user is stuck there.
``installer/license-radio-group.isi`` moves the two radio buttons into a group
of their own. A new installer that shows a license page without it brings the
trap back, and nothing else would notice.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FRAGMENT = ROOT / "installer" / "license-radio-group.isi"
_LICENSE = re.compile(r"^LicenseFile\s*=", re.MULTILINE)
_INCLUDE = re.compile(r'^#include\s+"[^"]*license-radio-group\.isi"', re.MULTILINE)


def _license_installers() -> list[Path]:
    scripts = [ROOT / "installer" / "quill.iss", *ROOT.glob("standalone/*/installer/*.iss")]
    return [p for p in scripts if _LICENSE.search(p.read_text(encoding="utf-8", errors="replace"))]


def test_every_license_page_installer_includes_the_radio_group() -> None:
    installers = _license_installers()
    assert len(installers) >= 13
    missing = [
        str(p.relative_to(ROOT))
        for p in installers
        if not _INCLUDE.search(p.read_text(encoding="utf-8", errors="replace"))
    ]
    assert missing == []


def test_each_include_path_resolves_to_the_fragment() -> None:
    for script in _license_installers():
        text = script.read_text(encoding="utf-8", errors="replace")
        match = re.search(r'^#include\s+"([^"]*license-radio-group\.isi)"', text, re.MULTILINE)
        assert match is not None, script
        target = (script.parent / match.group(1).replace("\\", "/")).resolve()
        assert target == FRAGMENT.resolve(), script


def test_the_fragment_hooks_initialize_wizard_and_reparents_both_radios() -> None:
    text = FRAGMENT.read_text(encoding="utf-8")
    assert text.startswith("[Code]")
    assert "<event('InitializeWizard')>" in text
    assert "Accept.Parent := Group;" in text
    assert "Decline.Parent := Group;" in text
    # Inside a Code section a semicolon line is not a comment; it breaks the build.
    assert not any(line.startswith(";") for line in text.splitlines())
