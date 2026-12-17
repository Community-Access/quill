"""Static rules over the installer scripts that Inno itself cannot be run to check.

#2504 Start Menu User Guide shortcuts open a rendered .html, never the .md source
(which has no default app on most machines).
#2510 An installer whose app asks ``installed_version`` writes ``[app] version``
into ``quill-app-version.ini``; otherwise About and Check for Updates report the
shared runtime's code version.
#2311 The QUILL uninstaller never waits on a dialog during a silent uninstall.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
STANDALONE = sorted(REPO.glob("standalone/*/installer/*.iss"))
ALL = STANDALONE + [REPO / "installer" / "quill.iss"]


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _section(text: str, name: str) -> str:
    match = re.search(rf"^\[{name}\]\s*$(.*?)(?=^\[|\Z)", text, re.MULTILINE | re.DOTALL)
    return match.group(1) if match else ""


@pytest.mark.parametrize("script", ALL, ids=lambda p: f"{p.parent.parent.name}/{p.name}")
def test_icon_shortcuts_into_docs_are_never_markdown_source(script: Path) -> None:
    bad = [
        line.strip()
        for line in _section(_text(script), "Icons").splitlines()
        if not line.strip().startswith(";")
        and re.search(r'Filename:\s*"\{app\}\docs\[^"]*\.md"', line)
    ]
    assert not bad, f"{script.name} points a shortcut at a .md file: {bad}"


@pytest.mark.parametrize(
    "script",
    [
        "inkwell/installer/quill-inkwell.iss",
        "studio/installer/quill-audio-studio.iss",
        "weather/installer/quill-weather.iss",
        "cast/installer/quill-cast-shared.iss",
        "converter/installer/quill-converter.iss",
        "radio/installer/quill-radio.iss",
        "quilllite/installer/quilllite.iss",
        "transcribe/installer/quill-transcribe.iss",
        "player/installer/quill-player.iss",
    ],
)
def test_app_installers_write_the_installed_version(script: str) -> None:
    ini = _section(_text(REPO / "standalone" / script), "INI")
    assert re.search(r'Section: "app"; Key: "version"; String: "\{#AppVersion\}"', ini)
    assert re.search(r'Key: "version_build"; String: "\{#AppVersion\}\+\{#AppBuild\}"', ini)


def test_apps_that_read_installed_version_have_an_installer_that_writes_it() -> None:
    """The two that lacked it, tied to the app modules that depend on it."""
    for module, script in (
        ("inkwell", "inkwell/installer/quill-inkwell.iss"),
        ("studio", "studio/installer/quill-audio-studio.iss"),
    ):
        assert "installed_version" in _text(REPO / "quill" / "apps" / f"{module}.py")
        assert 'Key: "version"' in _text(REPO / "standalone" / script)


def _uninstall_data_block(text: str) -> str:
    start = text.index("procedure CurUninstallStepChanged")
    return text[start : start + 6000]


@pytest.mark.parametrize(
    "path",
    [REPO / "installer" / "quill.iss", REPO / "scripts" / "build_windows_distribution.py"],
    ids=["quill.iss", "generator"],
)
def test_uninstall_data_prompt_is_silent_safe(path: Path) -> None:
    block = _uninstall_data_block(_text(path))
    assert "not UninstallSilent" in block
    # No plain MsgBox: only the suppressible form, defaulting to No (keep data).
    assert not re.search(r"(?<!Suppressible)MsgBox\(", block)
    assert "SuppressibleMsgBox(Prompt, mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO)" in block
