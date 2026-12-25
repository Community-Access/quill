"""An app released from its own repository may leave its libraries as their makers shipped them.

qv2.md: QuillVille refused Perspective Meetings 2.1.1's portable zip ("the
download could not be verified") because 22 of its DLLs were unsigned or
signed by the Python Software Foundation or Microsoft, while the release tools'
Stable check had passed it. The fixture is the real list of every program in
that zip, with what Windows said about each one on 2026-12-25.

These tests hold four things: the zip now passes for an app built in its own
repository; the same shape still fails for a family app; a broken signature
anywhere, or no publisher's ``.exe``, still fails; and the release tools' check
(``scripts/code_signing.asset_problem``) gives the same answer as the install
check on every case, because it is the same rule.
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path, PurePath

import pytest

from quill.core.updater import signature_policy as sp
from quill.platform.windows.authenticode import INVALID, UNAVAILABLE, VALID, SignatureCheck
from scripts import code_signing as cs

FIXTURE = Path(__file__).parent / "fixtures" / "perspective_meetings_2_1_1_portable_programs.json"
PUBLISHER = "Jeffrey Bishop"
PROGRAM = b"MZ" + b"\0" * 62

#: The 22 programs qv2.md names as refused by the rule QuillVille 1.0.0 build 2 shipped.
REFUSED_BY_BUILD_2 = {
    "MSVCP140.dll",
    "VCRUNTIME140.dll",
    "VCRUNTIME140_1.dll",
    "python3.dll",
    "python314.dll",
    "libcrypto-3.dll",
    "libssl-3.dll",
    "libffi-8.dll",
    "sqlite3.dll",
    "wxbase334u_net_vc140_x64.dll",
    "wxbase334u_vc140_x64.dll",
    "wxmsw334u_core_vc140_x64.dll",
    "wxmsw334u_html_vc140_x64.dll",
    "prism.dll",
    "nvdaControllerClient64.dll",
    "pythoncom314.dll",
    "pywintypes314.dll",
    "libheif-75127e764628a95f6db9f5070bfc87cb.dll",
    "libde265-0-aa0625e0aec56a9d4310a2447674dd8a.dll",
    "libstdc++-6-110c9d51f08f0d1d0f38fa2f49cf7128.dll",
    "libgcc_s_seh-1-70f48b1fbf7790872df2fde4b79a7c3b.dll",
    "libwinpthread-1-1be1ab2940d5d04137beed0ce27c7f8a.dll",
}
MICROSOFT_RUNTIME = {"MSVCP140.dll", "VCRUNTIME140.dll", "VCRUNTIME140_1.dll"}


def _programs() -> dict[str, SignatureCheck]:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return {
        name: SignatureCheck(status, signer=signer) for name, status, signer in data["programs"]
    }


def _zip(path: Path, names: list[str]) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        for name in names:
            archive.writestr(name, PROGRAM)
        archive.writestr("Perspective Meetings/_internal/base_library.zip", b"not a program")
    return path


def _verifier(answers: dict[str, SignatureCheck]):
    def verify(path: Path) -> SignatureCheck:
        relative = path.as_posix()
        for name, check in answers.items():
            if relative.endswith(name):
                return check
        raise AssertionError(f"asked about {path}, which is not in the zip")

    return verify


def _failing(programs: dict[str, SignatureCheck], *, own_build: bool) -> set[str]:
    return {
        PurePath(name).name
        for name, check in programs.items()
        if sp.file_problem(PurePath(name), check, PUBLISHER, prerelease=False, own_build=own_build)
    }


def test_the_fixture_is_the_real_zip() -> None:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    programs = _programs()
    assert data["sha256"] == "3c5ee0d5e10cc856260586e88dd33735d9f28a5c53b5724637e44935b18ef857"
    assert len(programs) == 108
    assert [n for n, c in programs.items() if c.signed_by(PUBLISHER)] == [
        "Perspective Meetings/Perspective Meetings.exe"
    ]
    # Every one of the 22 build 2 refused is in it.
    assert REFUSED_BY_BUILD_2 <= {PurePath(name).name for name in programs}


def test_file_by_file_an_external_app_passes_and_a_family_app_still_does_not() -> None:
    programs = _programs()
    assert _failing(programs, own_build=False) == set()
    # A family build re-signs every DLL, so the same files still fail it -- all but
    # the Visual C++ runtime, whose Microsoft signer name is now accepted.
    assert _failing(programs, own_build=True) == REFUSED_BY_BUILD_2 - MICROSOFT_RUNTIME


def test_the_whole_zip_passes_for_an_external_app_and_fails_for_a_family_app(
    tmp_path: Path,
) -> None:
    programs = _programs()
    archive = _zip(tmp_path / "Perspective-Meetings-2.1.1-portable.zip", list(programs))
    verify = _verifier(programs)
    assert (
        sp.download_problem(archive, PUBLISHER, prerelease=False, verify=verify, own_build=False)
        == ""
    )
    family = sp.download_problem(archive, PUBLISHER, prerelease=False, verify=verify)
    assert family.endswith(("not signed", f"not {PUBLISHER}"))
    assert not (tmp_path / "Perspective-Meetings-2.1.1-portable-check").exists()


@pytest.mark.parametrize("broken", [INVALID, UNAVAILABLE])
@pytest.mark.parametrize(
    "victim",
    [
        "Perspective Meetings/_internal/python314.dll",  # signed by its maker
        "Perspective Meetings/_internal/wx/wxbase334u_vc140_x64.dll",  # unsigned
        "Perspective Meetings/_internal/MSVCP140.dll",  # Microsoft's
    ],
)
def test_a_broken_signature_anywhere_still_fails(tmp_path: Path, victim: str, broken: str) -> None:
    programs = _programs()
    programs[victim] = SignatureCheck(broken, detail="0x80096010")  # type: ignore[arg-type]
    archive = _zip(tmp_path / "pm.zip", list(programs))
    problem = sp.download_problem(
        archive, PUBLISHER, prerelease=False, verify=_verifier(programs), own_build=False
    )
    assert PurePath(victim).name in problem and broken in problem


def test_a_zip_with_no_publishers_exe_still_fails(tmp_path: Path) -> None:
    programs = _programs()
    programs["Perspective Meetings/Perspective Meetings.exe"] = SignatureCheck(
        VALID, signer="Somebody Else"
    )
    archive = _zip(tmp_path / "pm.zip", list(programs))
    problem = sp.download_problem(
        archive, PUBLISHER, prerelease=False, verify=_verifier(programs), own_build=False
    )
    assert "Somebody Else" in problem
    # Take the launcher out altogether: only DLLs, none of them the publisher's.
    del programs["Perspective Meetings/Perspective Meetings.exe"]
    archive = _zip(tmp_path / "pm2.zip", list(programs))
    problem = sp.download_problem(
        archive, PUBLISHER, prerelease=False, verify=_verifier(programs), own_build=False
    )
    assert problem == f"no program signed by {PUBLISHER}"


def test_an_external_apps_exe_must_still_be_the_publishers() -> None:
    other = SignatureCheck(VALID, signer="Python Software Foundation")
    path = PurePath("Perspective Meetings/helper.exe")
    assert "Python Software Foundation" in sp.file_problem(
        path, other, PUBLISHER, prerelease=False, own_build=False
    )


def test_who_is_built_elsewhere_comes_from_the_catalogue() -> None:
    assert sp.built_by_family("perspectivemeetings") is False
    assert sp.built_by_family("weather") is True
    assert sp.built_by_family("quillville") is True
    assert "Microsoft Windows Software Compatibility Publisher" in sp.RUNTIME_SIGNERS


# -- the release tools' check is the install check -----------------------------------


def _case(name: str, change: dict[str, SignatureCheck | None]) -> tuple[str, dict]:
    return name, change


_CASES = [
    _case("as shipped", {}),
    _case(
        "a DLL tampered", {"Perspective Meetings/_internal/sqlite3.dll": SignatureCheck(INVALID)}
    ),
    _case(
        "launcher signed by someone else",
        {"Perspective Meetings/Perspective Meetings.exe": SignatureCheck(VALID, signer="Other")},
    ),
    _case("no launcher", {"Perspective Meetings/Perspective Meetings.exe": None}),
    _case(
        "every DLL re-signed",
        {"*.dll": SignatureCheck(VALID, signer=PUBLISHER)},
    ),
    _case("a check that could not be made", {"*.dll": SignatureCheck(UNAVAILABLE)}),
]


def _apply(programs: dict[str, SignatureCheck], change: dict) -> dict[str, SignatureCheck]:
    result = dict(programs)
    for name, check in change.items():
        if name == "*.dll":
            for member in result:
                if member.endswith(".dll"):
                    result[member] = check
        elif check is None:
            result.pop(name)
        else:
            result[name] = check
    return result


@pytest.mark.parametrize("app_key", ["perspectivemeetings", "weather"])
@pytest.mark.parametrize(("label", "change"), _CASES, ids=[c[0] for c in _CASES])
def test_promotion_and_install_agree(
    tmp_path: Path, app_key: str, label: str, change: dict
) -> None:
    from quill.core.quillville.signs import publisher_for

    programs = _apply(_programs(), change)
    archive = _zip(tmp_path / "Perspective-Meetings-2.1.1-portable.zip", list(programs))
    verify = _verifier(programs)
    install = sp.download_problem(
        archive,
        publisher_for(app_key),
        prerelease=False,
        verify=verify,
        own_build=sp.built_by_family(app_key),
    )
    promotion = cs.asset_problem(archive, app_key, verify=verify)
    assert promotion == install, label
    expected_ok = {
        ("perspectivemeetings", "as shipped"),
        ("perspectivemeetings", "every DLL re-signed"),
        ("weather", "every DLL re-signed"),
    }
    assert (install == "") == ((app_key, label) in expected_ok)


def test_promotion_refuses_what_is_neither_an_installer_nor_a_zip(tmp_path: Path) -> None:
    notes = tmp_path / "notes.txt"
    notes.write_text("x", encoding="utf-8")
    fake_zip = tmp_path / "x.zip"
    fake_zip.write_bytes(b"not a zip")
    assert cs.asset_problem(notes, "weather")
    assert "not a zip" in cs.asset_problem(fake_zip, "weather")
