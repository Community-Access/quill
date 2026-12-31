"""Every family installer offers a desktop icon and "Launch <app> now", the same way.

The owner, 2026-12-26: "quill scan does not offer a desktop icon nor to start
after installation, all apps should do this moving forward". QUILL Scan,
QUILL Capture, Quill GitHub and QuillPress offered neither, and QUILL put its
desktop icon down without asking. Nothing failed, because nothing looked.

Both choices are built once, in ``installer/desktop-and-launch.isi``, from native
checkboxes rather than a [Tasks] entry and a postinstall [Run] entry: Inno
draws those in a check list a screen reader reads as "not checked" whatever
its state (``test_installer_accessible_checkboxes.py``). The fragment keeps the
Inno behaviour they would have had:

* the desktop icon box reads "Create a desktop icon", starts unchecked on a
  first install and as the person left it on an upgrade (UsePreviousTasks),
  so a silent install neither adds an icon nobody asked for nor drops one
  somebody kept;
* the launch box reads "Launch <app> now", starts checked, and is never
  offered or run in a silent install (skipifsilent) -- the updaters pass
  /VERYSILENT and start the app again themselves, so a launch here would start
  it twice.

This gate fails a shipped installer that does not include the fragment, that
leaves its desktop icon ungated, or that builds either box its own way with
its own words.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
FRAGMENT = REPO / "installer" / "desktop-and-launch.isi"

#: Installers with no app of their own to put on the desktop or start, and why.
EXEMPT = {
    "standalone/runtime/installer/quillville-runtime.iss": (
        "the shared QuillVille runtime: a Python every app runs in, with no "
        "window, no shortcut and nothing to launch"
    ),
}

SHIPPED = sorted(REPO.glob("standalone/*/installer/*.iss")) + [REPO / "installer" / "quill.iss"]
CHECKED = [p for p in SHIPPED if p.relative_to(REPO).as_posix() not in EXEMPT]

DESKTOP_CAPTION = "'Create a &desktop icon'"
LAUNCH_CAPTION = "'&Launch {#AppName} now'"

_INCLUDE = re.compile(r'^#include\s+"([^"]*desktop-and-launch\.isi)"', re.MULTILINE)


def _ids(path: Path) -> str:
    return path.relative_to(REPO).as_posix()


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _lines(text: str) -> list[str]:
    return [
        line
        for line in (raw.strip() for raw in text.splitlines())
        if line and not line.startswith(";") and not line.startswith("//")
    ]


def _icon_entries(text: str) -> list[str]:
    parts = re.split(r"^\[Icons\][ \t]*$", text, maxsplit=1, flags=re.MULTILINE)
    if len(parts) < 2:
        return []
    section = re.split(r"^\[[A-Za-z]+\]", parts[1], maxsplit=1, flags=re.MULTILINE)[0]
    return [line for line in _lines(section) if line.startswith("Name:")]


def test_every_installer_is_either_checked_or_exempt_with_a_reason() -> None:
    names = {p.relative_to(REPO).as_posix() for p in SHIPPED}
    assert set(EXEMPT) <= names, "an exemption names an installer that no longer exists"
    assert all(reason.strip() for reason in EXEMPT.values())
    # The apps the owner named; a rename must fail here, not go unchecked.
    for expected in (
        "installer/quill.iss",
        "standalone/quilllite/installer/quilllite.iss",
        "standalone/quillscan/installer/quill-scan.iss",
        "standalone/capture/installer/quill-capture.iss",
        "standalone/converter/installer/quill-converter.iss",
        "standalone/radio/installer/quill-radio.iss",
        "standalone/cast/installer/quill-cast.iss",
        "standalone/player/installer/quill-player.iss",
        "standalone/transcribe/installer/quill-transcribe.iss",
        "standalone/weather/installer/quill-weather.iss",
        "standalone/quillville/installer/quill-quillville.iss",
        "standalone/studio/installer/quill-audio-studio.iss",
        "standalone/inkwell/installer/quill-inkwell.iss",
    ):
        assert expected in {_ids(p) for p in CHECKED}, expected


@pytest.mark.parametrize("script", CHECKED, ids=_ids)
def test_installer_includes_the_shared_choices(script: Path) -> None:
    text = _text(script)
    match = _INCLUDE.search(text)
    assert match, f"{_ids(script)} does not #include installer/desktop-and-launch.isi"
    target = script.parent / match.group(1).replace("\\", "/")
    if script == REPO / "installer" / "quill.iss":
        # The generated script includes the copy build_windows_distribution
        # puts beside it; in the tree that is the fragment itself.
        assert match.group(1) == "desktop-and-launch.isi"
    assert target.resolve() == FRAGMENT.resolve(), _ids(script)


@pytest.mark.parametrize("script", CHECKED, ids=_ids)
def test_installer_says_what_to_launch(script: Path) -> None:
    text = _text(script)
    head = text[: _INCLUDE.search(text).start()]  # type: ignore[union-attr]
    assert re.search(r"^#define AppName\b", head, re.MULTILINE), (
        f"{_ids(script)}: define AppName before the include; it names the icon and the box"
    )
    exe = re.search(r'^#define FamilyLaunchExe\s+"([^"]+)"', head, re.MULTILINE)
    by_name = re.search(r"^#define FamilyLaunchExe\s+AppExeName\s*$", head, re.MULTILINE)
    custom = re.search(r"^#define FamilyLaunchCustom\b", head, re.MULTILINE)
    assert exe or by_name or custom, f"{_ids(script)}: define FamilyLaunchExe"
    if custom:
        assert re.search(r"^procedure FamilyLaunchApp\(\);", head, re.MULTILINE)
    if exe:
        # The box starts the program the Start Menu shortcut starts.
        assert any(f'\\{exe.group(1)}"' in line for line in _icon_entries(text)), (
            f"{_ids(script)}: FamilyLaunchExe {exe.group(1)} is not what its shortcuts run"
        )


@pytest.mark.parametrize("script", CHECKED, ids=_ids)
def test_desktop_icon_exists_and_is_gated_on_the_box(script: Path) -> None:
    entries = [
        line
        for line in _icon_entries(_text(script))
        if line.startswith('Name: "{autodesktop}\\{#AppName}"')
    ]
    assert entries, f"{_ids(script)} has no {{autodesktop}}\\{{#AppName}} icon"
    for line in entries:
        assert re.search(r"\bCheck:[^;]*\bWantsDesktopIcon\b", line), (
            f"{_ids(script)} puts a desktop icon down without asking: {line}"
        )


@pytest.mark.parametrize("script", CHECKED, ids=_ids)
def test_no_installer_builds_either_box_its_own_way(script: Path) -> None:
    text = _text(script)
    for own in (
        "DesktopIconCheck := TNewCheckBox.Create",
        "DesktopIconCheck.Caption",
        "DesktopIconCheck.Checked :=",
        "LaunchCheck := ",
        "LaunchCheck.Caption",
        "LaunchCheck.Checked :=",
        "function WantsDesktopIcon",
        "UsePreviousTasks=no",
    ):
        assert own not in text, f"{_ids(script)}: {own!r} belongs to desktop-and-launch.isi"
    assert not re.search(r"'&?Launch [^']*'", text), f"{_ids(script)} words a launch box itself"
    assert "'Create a &desktop icon'" not in text, f"{_ids(script)} words the desktop box itself"


def test_generator_copies_and_includes_the_fragment() -> None:
    from scripts.build_windows_distribution import (
        FAMILY_CHOICES_FRAGMENT,
        build_inno_setup_script,
    )

    assert FAMILY_CHOICES_FRAGMENT == FRAGMENT.name
    script = build_inno_setup_script("9.9.9")
    assert f'#include "{FAMILY_CHOICES_FRAGMENT}"' in script
    assert "#define FamilyLaunchCustom" in script
    assert "Check: WantsDesktopIcon and HasBundledLauncher" in script
    source = (REPO / "scripts" / "build_windows_distribution.py").read_text(encoding="utf-8")
    assert "shutil.copy2(choices_fragment, installer_dir / FAMILY_CHOICES_FRAGMENT)" in source


# -- the fragment: the wording, the defaults and the silent rules ------------------


def _fragment() -> str:
    return _text(FRAGMENT)


def test_fragment_wording_is_the_family_wording() -> None:
    text = _fragment()
    assert f"DesktopIconCheck.Caption := {DESKTOP_CAPTION};" in text
    assert f"LaunchCheck.Caption := {LAUNCH_CAPTION};" in text
    assert text.count(".Caption :=") == 2


def test_desktop_icon_is_off_on_a_first_install_and_remembered_on_an_upgrade() -> None:
    text = _fragment()
    # A quiet first install from QuillVille passes /DESKTOPICON=yes (owner, 2026-12-29).
    assert (
        "DesktopIconCheck.Checked := FamilyHadIcon or\n"
        "      (Lowercase(ExpandConstant('{param:DESKTOPICON|no}')) = 'yes');"
    ) in text
    assert "FamilyHadIcon := FamilyHadDesktopIcon();" in text
    assert "{userdesktop}\\{#AppName}.lnk" in text
    assert "{commondesktop}\\{#AppName}.lnk" in text
    # Turned off on an upgrade: the old icon goes, not just the new one.
    assert re.search(
        r"\(CurStep = ssPostInstall\) and FamilyHadIcon and not WantsDesktopIcon\(\) then\s+"
        r"DeleteFile\(ExpandConstant\('\{autodesktop\}\\\{#AppName\}\.lnk'\)\);",
        text,
    )


def test_launch_is_on_by_default_and_never_in_a_silent_install() -> None:
    text = _fragment()
    assert "LaunchCheck.Checked := True;" in text
    created = text.split("function FamilyLaunchCheck(): TNewCheckBox;", 1)[1]
    created = created.split("end;\n\n", 1)[0] if "end;\n\n" in created else created
    assert "not WizardSilent" in created
    assert "not WizardForm.YesRadio.Visible" in created
    clicked = text.split("function NextButtonClick_FamilyLaunch", 1)[1]
    assert "(CurPageID = wpFinished)" in clicked
    assert "LaunchCheck.Checked" in clicked
    assert "not WizardSilent" in clicked
    # Started without waiting, as the person who ran setup (postinstall nowait).
    assert "ExecAsOriginalUser(" in text
    assert "ewNoWait" in text


def test_fragment_hooks_the_wizard_through_event_attributes() -> None:
    text = _fragment()
    for event in ("InitializeWizard", "CurPageChanged", "NextButtonClick", "CurStepChanged"):
        assert f"<event('{event}')>" in text, event
    # A main implementation here would collide with the script's own.
    for main in (
        "procedure InitializeWizard;",
        "procedure CurPageChanged(",
        "function NextButtonClick(",
        "procedure CurStepChanged(",
    ):
        assert main not in text, main


def test_fragment_is_a_code_section_with_pascal_comments_only() -> None:
    text = _fragment()
    assert text.startswith("[Code]")
    # Inside a Code section a semicolon line is not a comment; it breaks the build.
    assert not any(line.startswith(";") for line in text.splitlines())
    assert "[Tasks]" not in _lines(text)
    assert "postinstall" not in "\n".join(_lines(text))


def test_updaters_install_silently_so_the_installer_never_launches() -> None:
    """The silent rule is what stops a second launch; the updaters rely on it."""
    # The script's setup line moved to apply_script.setup_block (2026-12-29).
    assert "'/VERYSILENT'" in _text(REPO / "quill/core/updater/apply_script.py")
    assert "setup_block(" in _text(REPO / "quill/core/self_update.py")
