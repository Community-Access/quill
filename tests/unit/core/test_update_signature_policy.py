"""Every downloaded family build that is about to run is Authenticode-checked first.

The policy (:mod:`quill.core.updater.signature_policy`) with fake WinVerifyTrust
answers, then each door that runs a download: every app's own Check for
Updates (:func:`quill.core.self_update.begin_self_update`, QuillVille's
included), the shared "Install and restart" bridge, and a sibling fetched from
another app. The last tests ask Windows about the real signed Perspective
Meetings 2.1.0 setup and portable zip, and are skipped where they are absent.
"""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path, PurePath

import pytest

import quill.core.self_update as su
from quill.core.updater import signature_policy as sp
from quill.core.updater import update_trust
from quill.platform.windows.authenticode import (
    INVALID,
    UNAVAILABLE,
    UNSIGNED,
    VALID,
    SignatureCheck,
)

FAMILY = "Jeffrey Bishop"
OURS = SignatureCheck(VALID, signer=FAMILY)
PROGRAM = b"MZ" + b"\0" * 62


def _problem(name: str, check: SignatureCheck, *, prerelease: bool = False) -> str:
    return sp.file_problem(PurePath(name), check, FAMILY, prerelease=prerelease)


# -- the rule, file by file -------------------------------------------------------


def test_the_policy_matches_what_the_signer_signs() -> None:
    from scripts import code_signing as cs

    assert sp.SIGNED_SUFFIXES == tuple(p.removeprefix("*") for p in cs.DEFAULT_SIGN_PATTERNS)
    assert sp.VENDOR_SIGNED_TOOL_DIRS == cs.VENDOR_SIGNED_TOOL_DIRS


@pytest.mark.parametrize("name", ["App/App.exe", "App/_internal/python313.dll"])
def test_on_stable_an_exe_or_dll_is_the_publishers(name: str) -> None:
    assert _problem(name, OURS) == ""
    assert _problem(name, SignatureCheck(VALID, signer="jeffrey bishop")) == ""
    assert "not signed" in _problem(name, SignatureCheck(UNSIGNED))
    assert "Somebody Else" in _problem(name, SignatureCheck(VALID, signer="Somebody Else"))
    assert "invalid" in _problem(name, SignatureCheck(INVALID, detail="0x80096010"))
    assert "unavailable" in _problem(name, SignatureCheck(UNAVAILABLE))


def test_a_microsoft_signed_runtime_dll_is_accepted_but_not_a_microsoft_exe() -> None:
    microsoft = SignatureCheck(VALID, signer="Microsoft Corporation")
    assert _problem("App/_internal/vcruntime140.dll", microsoft) == ""
    assert "Microsoft" in _problem("App/App.exe", microsoft)


def test_a_vendor_signed_tool_keeps_its_makers_signature() -> None:
    openai = SignatureCheck(VALID, signer="OpenAI OpCo, LLC")
    assert _problem("App/_internal/tools/codex/codex.exe", openai) == ""
    assert _problem("App/tools/nodejs/node.exe", openai) == ""
    assert "not signed" in _problem("App/tools/nodejs/node.exe", SignatureCheck(UNSIGNED))
    assert "invalid" in _problem("App/tools/codex/codex.exe", SignatureCheck(INVALID))
    # Anywhere else, the same signature is not the family's.
    assert "OpenAI" in _problem("App/tools/ripgrep/rg.exe", openai)


@pytest.mark.parametrize("name", ["App/_internal/wx/_core.pyd", "App/tools/copilot/runtime.node"])
def test_a_program_the_signer_never_signs_may_be_unsigned_but_never_broken(name: str) -> None:
    assert _problem(name, SignatureCheck(UNSIGNED)) == ""
    assert _problem(name, SignatureCheck(VALID, signer="Python Software Foundation")) == ""
    assert "invalid" in _problem(name, SignatureCheck(INVALID))
    assert "unavailable" in _problem(name, SignatureCheck(UNAVAILABLE))


def test_a_beta_zip_runs_unsigned_but_never_with_a_broken_signature() -> None:
    for name in ("App/App.exe", "App/_internal/x.dll", "App/_internal/x.pyd"):
        assert _problem(name, SignatureCheck(UNSIGNED), prerelease=True) == ""
        assert _problem(name, SignatureCheck(VALID, signer="Intel"), prerelease=True) == ""
        assert _problem(name, SignatureCheck(INVALID), prerelease=True)
        assert _problem(name, SignatureCheck(UNAVAILABLE), prerelease=True)


def test_an_installer_keeps_its_own_rule() -> None:
    assert sp.signature_problem(OURS, FAMILY, prerelease=False) == ""
    assert sp.signature_problem(SignatureCheck(UNSIGNED), FAMILY, prerelease=True) == ""
    assert sp.signature_problem(SignatureCheck(UNSIGNED), FAMILY, prerelease=False)
    other = SignatureCheck(VALID, signer="Somebody Else")
    assert sp.signature_problem(other, FAMILY, prerelease=True)  # a Beta's must be ours too


def test_beta_and_dev_are_read_from_the_version() -> None:
    assert sp.is_prerelease_version("3.2.0-beta.1")
    assert sp.is_prerelease_version("3.3.0-dev.20261003.2")
    assert not sp.is_prerelease_version("3.2.0")
    assert not sp.is_prerelease_version("3.2.0+2")
    assert not sp.is_prerelease_version("")  # unknown is held to Stable's rule
    assert not sp.is_prerelease_version("nonsense")


# -- a whole zip ---------------------------------------------------------------


def _zip(path: Path, members: dict[str, bytes]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    return path


def _answers(table: dict[str, SignatureCheck], seen: list[Path] | None = None):
    def verify(path: Path) -> SignatureCheck:
        if seen is not None:
            seen.append(path)
        return table.get(path.name, OURS)

    return verify


def test_only_programs_are_unpacked_and_asked(tmp_path: Path) -> None:
    archive = _zip(
        tmp_path / "App-Portable-1.0.0.zip",
        {
            "App/App.exe": PROGRAM,
            "App/_internal/x.dll": b"not even a PE, but a .dll",
            "App/_internal/mod.pyd": PROGRAM,
            "App/docs/guide.html": b"<html>",
            "App/data/README.txt": b"plain words",
        },
    )
    with zipfile.ZipFile(archive) as opened:
        assert sp.zip_programs(opened) == [
            "App/App.exe",
            "App/_internal/mod.pyd",
            "App/_internal/x.dll",
        ]
    seen: list[Path] = []
    staging = tmp_path / "check"
    assert (
        sp.archive_problem(
            archive, FAMILY, prerelease=False, verify=_answers({}, seen), staging=staging
        )
        == ""
    )
    assert sorted(p.name for p in seen) == ["App.exe", "mod.pyd", "x.dll"]
    assert not staging.exists()  # removed again


def test_a_stable_zip_needs_a_program_of_the_publishers(tmp_path: Path) -> None:
    archive = _zip(tmp_path / "a.zip", {"App/lib.pyd": PROGRAM, "App/readme.txt": b"hi"})
    unsigned = _answers({"lib.pyd": SignatureCheck(UNSIGNED)})
    problem = sp.download_problem(archive, FAMILY, prerelease=False, verify=unsigned)
    assert problem == f"no program signed by {FAMILY}"
    assert sp.download_problem(archive, FAMILY, prerelease=True, verify=unsigned) == ""


def test_one_tampered_program_refuses_the_zip(tmp_path: Path) -> None:
    archive = _zip(tmp_path / "a.zip", {"App/App.exe": PROGRAM, "App/_internal/evil.dll": PROGRAM})
    verify = _answers({"evil.dll": SignatureCheck(INVALID, detail="WinVerifyTrust 0x80096010")})
    problem = sp.download_problem(archive, FAMILY, prerelease=False, verify=verify)
    assert "evil.dll" in problem and "invalid" in problem
    assert not (tmp_path / "a-check").exists()


def test_a_zip_that_cannot_be_opened_is_not_verified(tmp_path: Path) -> None:
    broken = tmp_path / "a.zip"
    broken.write_bytes(b"PK but not really")
    assert "could not be unpacked" in sp.download_problem(
        broken, FAMILY, prerelease=True, verify=_answers({})
    )


def test_a_zip_slip_member_is_refused_not_written(tmp_path: Path) -> None:
    archive = _zip(tmp_path / "a.zip", {"App/App.exe": PROGRAM, "../escape.exe": PROGRAM})
    problem = sp.download_problem(archive, FAMILY, prerelease=False, verify=_answers({}))
    assert "could not be unpacked" in problem
    assert not (tmp_path / "escape.exe").exists()


# -- every app's own Check for Updates ------------------------------------------------


@pytest.fixture
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    install = tmp_path / "install"
    install.mkdir()
    (install / "QuillRadio.exe").write_bytes(b"old")
    monkeypatch.setattr(su, "install_root_and_exe", lambda: (install, install / "QuillRadio.exe"))
    monkeypatch.setattr(update_trust, "_publisher", lambda: FAMILY)
    helpers: list[str] = []
    monkeypatch.setattr(su, "write_and_launch_helper", lambda script, _d: helpers.append(script))
    answers: dict[str, SignatureCheck] = {}
    monkeypatch.setattr(sp, "default_verify", lambda path: answers.get(path.name, OURS))
    return {"helpers": helpers, "answers": answers, "data": tmp_path / "appdata"}


def _setup(tmp_path: Path) -> Path:
    setup = tmp_path / "dl" / "Quill-Radio-Setup-3.1.0.exe"
    setup.parent.mkdir(parents=True)
    setup.write_bytes(PROGRAM)
    return setup


@pytest.mark.parametrize(
    "check",
    [SignatureCheck(UNSIGNED), SignatureCheck(INVALID), SignatureCheck(VALID, signer="Mallory")],
)
def test_a_self_update_installer_that_is_not_the_familys_never_runs(
    check: SignatureCheck, app: dict, tmp_path: Path
) -> None:
    setup = _setup(tmp_path)
    app["answers"][setup.name] = check
    with pytest.raises(update_trust.UpdateNotVerifiedError) as raised:
        su.begin_self_update(
            download_path=setup, portable=False, app_data_dir=app["data"], version="3.1.0"
        )
    assert raised.value.args[0] == (
        "Update 3.1.0 was not installed: the download could not be verified. "
        "Nothing on your computer was changed."
    )
    assert raised.value.code == "QUILL-UPDATE-SELF-UNVERIFIED"
    assert app["helpers"] == []  # nothing will run it
    assert not setup.exists()  # and the download is gone
    assert sorted(p.name for p in (app["data"] / "updates").iterdir()) == []


def test_a_signed_self_update_installer_runs(app: dict, tmp_path: Path) -> None:
    setup = _setup(tmp_path)
    su.begin_self_update(download_path=setup, portable=False, app_data_dir=app["data"], pid=7)
    assert len(app["helpers"]) == 1 and setup.name in app["helpers"][0]


def test_an_unsigned_beta_self_update_runs_on_its_digest(app: dict, tmp_path: Path) -> None:
    setup = _setup(tmp_path)
    app["answers"][setup.name] = SignatureCheck(UNSIGNED)
    # Read from the version when the caller does not say ...
    su.begin_self_update(
        download_path=setup, portable=False, app_data_dir=app["data"], version="3.2.0-beta.1"
    )
    # ... and the release's own word wins when it does: Stable must be signed.
    with pytest.raises(update_trust.UpdateNotVerifiedError):
        su.begin_self_update(
            download_path=setup,
            portable=False,
            app_data_dir=app["data"],
            version="3.2.0-beta.1",
            prerelease=False,
        )
    assert len(app["helpers"]) == 1


def _portable_zip(tmp_path: Path) -> Path:
    return _zip(
        tmp_path / "dl" / "Quill-Radio-Portable-3.1.0.zip",
        {
            "QuillRadio/QuillRadio.exe": PROGRAM,
            "QuillRadio/_internal/python313.dll": PROGRAM,
            "QuillRadio/docs/readme.txt": b"words",
        },
    )


def test_a_portable_self_update_is_checked_where_it_was_staged(app: dict, tmp_path: Path) -> None:
    archive = _portable_zip(tmp_path)
    su.begin_self_update(download_path=archive, portable=True, app_data_dir=app["data"], pid=1)
    assert len(app["helpers"]) == 1
    staged = app["data"] / "updates" / "staging" / "QuillRadio"
    assert (staged / "QuillRadio.exe").is_file()


def test_a_tampered_portable_self_update_is_never_swapped_in(app: dict, tmp_path: Path) -> None:
    archive = _portable_zip(tmp_path)
    app["answers"]["python313.dll"] = SignatureCheck(VALID, signer="Mallory")
    with pytest.raises(update_trust.UpdateNotVerifiedError, match="could not be verified"):
        su.begin_self_update(
            download_path=archive, portable=True, app_data_dir=app["data"], version="3.1.0"
        )
    assert app["helpers"] == []
    assert not archive.exists()
    assert not (app["data"] / "updates" / "staging").exists()


def test_the_real_check_is_windows_own_and_the_publisher_is_the_running_apps(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(su, "running_app_key", lambda: "quillville")
    assert update_trust._publisher() == FAMILY
    assert sp.default_verify(Path("no-such-installer.exe")).status == UNAVAILABLE


# -- the shared "Install and restart" bridge ----------------------------------------


def test_a_refused_update_is_one_sentence_and_no_installing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from quill.ui.update_apply import apply_update_and_restart

    def refuse(**_kw: object) -> None:
        raise update_trust.UpdateNotVerifiedError(
            sp.not_verified_sentence("Update 3.1.0", "installed")
        )

    monkeypatch.setattr(su, "begin_self_update", refuse)
    said: list[str] = []
    errors: list[str] = []
    close = apply_update_and_restart(
        target=tmp_path / "Setup.exe",
        portable=False,
        version="3.1.0",
        app_data_dir=tmp_path,
        announce=said.append,
        show_error=errors.append,
        busy=lambda: "",
    )
    assert close is False
    # The error box is what the screen reader reads (GATE-13): nothing else is said,
    # and there is no "Open folder" -- the download is already deleted.
    assert said == []
    assert errors == [
        "Update 3.1.0 was not installed: the download could not be verified. "
        "Nothing on your computer was changed."
    ]


def test_the_bridge_passes_the_releases_own_channel_through(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from quill.ui.update_apply import apply_update_and_restart

    seen: list[dict] = []
    monkeypatch.setattr(su, "begin_self_update", lambda **kw: seen.append(kw))
    apply_update_and_restart(
        target=tmp_path / "Setup.exe",
        portable=False,
        version="3.1.0",
        app_data_dir=tmp_path,
        announce=lambda _s: None,
        show_error=lambda _s: None,
        busy=lambda: "",
        prerelease=True,
    )
    assert seen[0]["prerelease"] is True


# -- a sibling fetched from another app ------------------------------------------------


def test_a_sibling_installer_that_is_not_the_familys_is_never_launched(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from quill.core import companion_install as ci

    asset = ci.CompanionAsset(
        "radio",
        "installer",
        "Quill-Radio-Setup-3.1.0.exe",
        "https://github.com/Community-Access/quill/releases/download/t/Quill-Radio-Setup-3.1.0.exe",
        "3.1.0",
        "a" * 64,
    )
    monkeypatch.setattr(
        ci.updates, "download_release_asset", lambda _u, dest, **_k: Path(dest).write_bytes(PROGRAM)
    )
    launched: list[str] = []
    monkeypatch.setattr(ci.os, "startfile", launched.append, raising=False)
    monkeypatch.setattr(sp, "default_verify", lambda _p: SignatureCheck(UNSIGNED))
    result = ci.obtain_companion(asset, download_dir=tmp_path)
    assert not result.ok
    assert result.message == (
        "Quill Radio was not installed: the download could not be verified. "
        "Nothing on your computer was changed."
    )
    assert launched == []
    assert list(tmp_path.iterdir()) == []  # the download is deleted


def test_a_sibling_beta_is_read_from_the_listing() -> None:
    from quill.core import companion_install as ci

    url = "https://github.com/Community-Access/quill/releases/download/t/Quill-Radio-Setup-3.2.0-beta.1.exe"
    listing = [
        {
            "tag_name": "quill-radio-v3.2.0-beta.1",
            "prerelease": True,
            "assets": [{"name": url.rsplit("/", 1)[-1], "browser_download_url": url}],
        }
    ]
    asset = ci.resolve_companion_asset("radio", listing, portable=False)
    assert asset is not None and asset.prerelease is True


# -- Windows itself, against the real signed Perspective Meetings 2.1.0 ---------------

_PM = Path(r"C:\code\pm\builds\pm-2.1.0-20261223-final")
_PM_SETUP = _PM / "Perspective-Meetings-2.1.0-setup.exe"
_PM_ZIP = _PM / "Perspective-Meetings-2.1.0-portable.zip"
_real = pytest.mark.skipif(
    sys.platform != "win32" or not (_PM_SETUP.is_file() and _PM_ZIP.is_file()),
    reason="the signed Perspective Meetings 2.1.0 build is not on this computer",
)


def _pm_publisher() -> str:
    from quill.core.quillville.signs import publisher_for

    return publisher_for("perspectivemeetings")


@_real
def test_the_real_signed_setup_passes_and_a_copy_with_one_byte_changed_does_not(
    tmp_path: Path,
) -> None:
    publisher = _pm_publisher()
    assert sp.download_problem(_PM_SETUP, publisher, prerelease=False) == ""
    tampered = tmp_path / _PM_SETUP.name
    data = bytearray(_PM_SETUP.read_bytes())
    data[len(data) // 3] ^= 0xFF
    tampered.write_bytes(bytes(data))
    assert "invalid" in sp.download_problem(tampered, publisher, prerelease=False)


@_real
def test_the_real_signed_portable_zip_passes_every_program(tmp_path: Path) -> None:
    staging = tmp_path / "check"
    assert sp.download_problem(_PM_ZIP, _pm_publisher(), prerelease=False, staging=staging) == ""
    assert not staging.exists()


@_real
def test_a_real_zip_with_one_program_tampered_or_swapped_fails(tmp_path: Path) -> None:
    """A small zip of the genuine programs passes; change one and it does not."""
    with zipfile.ZipFile(_PM_ZIP) as source:
        programs = sp.zip_programs(source)
        exe = next(n for n in programs if n.lower().endswith(".exe"))
        dll = next(n for n in programs if n.lower().endswith(".dll"))
        pyd = next(n for n in programs if n.lower().endswith(".pyd"))
        genuine = {name: source.read(name) for name in (exe, dll, pyd)}
    publisher = _pm_publisher()
    assert sp.download_problem(_zip(tmp_path / "g.zip", genuine), publisher, prerelease=False) == ""

    flipped = dict(genuine)
    data = bytearray(flipped[dll])
    data[len(data) // 2] ^= 0xFF
    flipped[dll] = bytes(data)
    problem = sp.download_problem(_zip(tmp_path / "t.zip", flipped), publisher, prerelease=False)
    assert PurePath(dll).name in problem and "invalid" in problem

    swapped = dict(genuine)
    swapped[exe] = PROGRAM  # an unsigned program where the signed one was
    problem = sp.download_problem(_zip(tmp_path / "s.zip", swapped), publisher, prerelease=False)
    assert PurePath(exe).name in problem
