"""Verify all Windows Cast installer forms quote and own the episode handler."""

from pathlib import Path


def test_cast_registration_is_installer_only_and_cleans_up_only_its_own_command():
    repo = Path(__file__).resolve().parents[3]
    installer = repo / "standalone" / "cast" / "installer"
    forms = sorted(installer.glob("quill-cast*.iss"))
    assert len(forms) >= 2
    assert all('#include "cast-episode-link.isi"' in form.read_text() for form in forms)
    common = (installer / "cast-episode-link.isi").read_text()
    assert 'ValueName: "URL Protocol"' in common
    assert 'ValueData: """{app}\\{#AppExeName}"" --episode-link ""%1"""' in common
    assert "uninsdeletekey" not in common
    assert common.index("RegQueryStringValue(") < common.index("CompareText(Actual, Expected)")
    assert common.index("CompareText(Actual, Expected)") < common.index(
        "RegDeleteKeyIncludingSubkeys("
    )
    launcher = (repo / "standalone" / "cast" / "quill_cast" / "__init__.py").read_text()
    assert "winreg" not in launcher


def test_the_include_opens_with_its_section_header():
    """Both installers include it at the end of [Code], where ";" is Pascal.

    A leading comment there aborted the 2026-12-15 build ("'BEGIN' expected"),
    so the file must start with a section header and keep comments under it.
    """
    repo = Path(__file__).resolve().parents[3]
    common = repo / "standalone" / "cast" / "installer" / "cast-episode-link.isi"
    first = next(line for line in common.read_text().splitlines() if line.strip())
    assert first.startswith("["), first
