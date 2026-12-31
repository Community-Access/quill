"""Install, update, repair, uninstall, open and Update All -- with nothing run for real."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from quillville_fakes import FakeComputer, entry, write_portable_zip

from quill.core.quillville.actions import (
    ActionEnvironment,
    UpdateItem,
    choose_release,
    install_app,
    launch_app,
    parse_uninstall_exe,
    release_edition_portable,
    repair_app,
    uninstall_app,
    update_all,
    update_app,
)
from quill.core.quillville.catalog import AppEntry
from quill.core.quillville.fetch import AppRelease
from quill.core.quillville.local import LocalInstall, UninstallEntry
from quill.platform.windows.authenticode import INVALID, UNSIGNED, VALID, SignatureCheck

DIGEST = "b" * 64


def release(
    version: str = "3.1.0",
    *,
    kind: str = "installer",
    digest: str = DIGEST,
    key: str = "radio",
    prerelease: bool = False,
) -> AppRelease:
    name = (
        f"Quill-Radio-Setup-{version}.exe"
        if kind == "installer"
        else f"Quill-Radio-Portable-{version}.zip"
    )
    return AppRelease(
        key, version, f"quill-radio-v{version}", "", "", prerelease, kind, name,
        f"https://github.com/Community-Access/quill/releases/download/t/{name}", digest,
    )  # fmt: skip


@dataclass
class Recorder:
    """Every OS action, recorded instead of done."""

    downloads: list[tuple[str, Path, str]] = field(default_factory=list)
    extracted: list[tuple[Path, Path]] = field(default_factory=list)
    installers: list[Path] = field(default_factory=list)
    spawned: list[tuple[list[str], Path | None]] = field(default_factory=list)
    removed: list[Path] = field(default_factory=list)
    exit_code: int | None = 0
    fail_download: bool = False
    #: What Windows says about every downloaded installer (and program in a zip).
    signature: SignatureCheck = field(
        default_factory=lambda: SignatureCheck(VALID, signer="Jeffrey Bishop")
    )
    #: Per file name, when one program in a zip answers differently.
    signatures: dict[str, SignatureCheck] = field(default_factory=dict)
    #: The programs a downloaded portable zip holds.
    programs: tuple[str, ...] = ("QuillRadio/QuillRadio.exe",)
    checked: list[Path] = field(default_factory=list)
    unlinked: list[Path] = field(default_factory=list)

    def env(self, tmp_path: Path) -> ActionEnvironment:
        def download(url: str, dest: Path, progress: object, sha: str) -> None:
            if self.fail_download:
                raise ValueError("The downloaded update did not match its published checksum")
            self.downloads.append((url, dest, sha))
            if dest.suffix == ".zip":
                write_portable_zip(dest, self.programs)

        def run(path: Path, _how: object = None) -> int | None:
            self.installers.append(path)
            return self.exit_code

        def spawn(argv: Sequence[str], cwd: Path | None) -> None:
            self.spawned.append((list(argv), cwd))

        def verify(path: Path) -> SignatureCheck:
            self.checked.append(path)
            return self.signatures.get(path.name, self.signature)

        return ActionEnvironment(
            download=download,
            extract=lambda archive, dest: self.extracted.append((archive, dest)),
            run_installer=run,
            spawn=spawn,
            remove_tree=self.removed.append,
            unlink=self.unlinked.append,
            download_dir=tmp_path / "downloads",
            python="python.exe",
            verify_signature=verify,
            publisher_for=lambda _key: "Jeffrey Bishop",
        )


@pytest.fixture
def rec() -> Recorder:
    return Recorder()


# -- install / update / repair -----------------------------------------------------


def test_install_downloads_with_the_digest_and_runs_the_installer(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    result = install_app(radio, release(), local_env=computer.env(), env=rec.env(tmp_path))
    assert result.ok, result.message
    assert result.message == "Quill Radio 3.1.0 is installed."
    assert rec.downloads[0][2] == DIGEST
    assert rec.installers == [tmp_path / "downloads" / "Quill-Radio-Setup-3.1.0.exe"]


def test_no_digest_means_nothing_is_downloaded_or_run(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    result = install_app(radio, release(digest=""), local_env=computer.env(), env=rec.env(tmp_path))
    assert not result.ok
    assert "checksum" in result.message
    assert rec.downloads == [] and rec.installers == []


def test_a_bad_checksum_is_a_sentence_not_a_crash(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    rec.fail_download = True
    result = install_app(radio, release(), local_env=computer.env(), env=rec.env(tmp_path))
    assert not result.ok and "could not be installed" in result.message
    assert rec.installers == []


def test_another_apps_release_is_refused(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    result = install_app(
        radio, release(key="weather"), local_env=computer.env(), env=rec.env(tmp_path)
    )
    assert not result.ok and rec.downloads == []


def test_an_asset_name_with_a_path_is_refused(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    from dataclasses import replace

    hostile = replace(release(), asset_name="..\\..\\evil.exe")
    result = install_app(radio, hostile, local_env=computer.env(), env=rec.env(tmp_path))
    assert not result.ok and rec.downloads == []


# -- the installer's Authenticode signature (qv.md section 3) -------------------------

_NOT_VERIFIED = (
    "Quill Radio was not installed: the download could not be verified. "
    "Nothing on your computer was changed."
)


def test_the_signature_is_checked_after_the_download_and_before_the_installer(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    result = install_app(radio, release(), local_env=computer.env(), env=rec.env(tmp_path))
    assert result.ok, result.message
    setup = tmp_path / "downloads" / "Quill-Radio-Setup-3.1.0.exe"
    assert rec.checked == [setup] and rec.installers == [setup]


@pytest.mark.parametrize(
    "check",
    [
        SignatureCheck(UNSIGNED, detail="WinVerifyTrust 0x800B0100"),
        SignatureCheck(INVALID, detail="WinVerifyTrust 0x80096010"),
        SignatureCheck(VALID, signer="Somebody Else"),
        SignatureCheck("unavailable", detail="wintrust.dll could not be loaded"),
    ],
)
def test_an_installer_that_is_not_the_familys_is_refused_and_deleted(
    check: SignatureCheck, radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    rec.signature = check
    result = install_app(radio, release(), local_env=computer.env(), env=rec.env(tmp_path))
    assert not result.ok
    assert result.message == _NOT_VERIFIED
    assert result.detail  # the technical reason, for the log
    assert rec.installers == []
    assert rec.unlinked == [tmp_path / "downloads" / "Quill-Radio-Setup-3.1.0.exe"]


def test_the_refusal_names_what_was_being_done(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    rec.signature = SignatureCheck(UNSIGNED)
    local = LocalInstall("radio", "installed", tmp_path, None, "3.0.4")
    result = update_app(radio, release(), local, local_env=computer.env(), env=rec.env(tmp_path))
    assert result.message == (
        "Quill Radio was not updated: the download could not be verified. "
        "Nothing on your computer was changed."
    )


def test_the_signer_is_compared_without_regard_to_case(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    rec.signature = SignatureCheck(VALID, signer="JEFFREY BISHOP")
    assert install_app(radio, release(), local_env=computer.env(), env=rec.env(tmp_path)).ok


def test_an_unsigned_beta_runs_on_its_digest_but_a_bad_signature_never_does(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    beta = release("3.2.0-beta.1", prerelease=True)
    rec.signature = SignatureCheck(UNSIGNED)
    assert install_app(radio, beta, local_env=computer.env(), env=rec.env(tmp_path)).ok
    rec.signature = SignatureCheck(VALID, signer="Somebody Else")
    refused = install_app(radio, beta, local_env=computer.env(), env=rec.env(tmp_path))
    assert not refused.ok and "could not be verified" in refused.message
    rec.signature = SignatureCheck(INVALID)
    assert not install_app(radio, beta, local_env=computer.env(), env=rec.env(tmp_path)).ok


def test_every_program_in_a_portable_zip_is_asked_before_it_is_unpacked(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    rec.programs = ("QuillRadio/QuillRadio.exe", "QuillRadio/_internal/python313.dll")
    result = install_app(
        radio, release(kind="portable"), local_env=computer.env(), env=rec.env(tmp_path)
    )
    assert result.ok, result.message
    # Only the programs, unpacked to one side; the page beside them is not asked.
    assert sorted(p.name for p in rec.checked) == ["QuillRadio.exe", "python313.dll"]
    assert all("Quill-Radio-Portable-3.1.0-check" in str(p) for p in rec.checked)
    assert not (tmp_path / "downloads" / "Quill-Radio-Portable-3.1.0-check").exists()


@pytest.mark.parametrize(
    "check",
    [
        SignatureCheck(UNSIGNED),
        SignatureCheck(INVALID, detail="WinVerifyTrust 0x80096010"),
        SignatureCheck(VALID, signer="Somebody Else"),
    ],
)
def test_a_stable_zip_with_one_program_not_the_familys_is_refused_and_deleted(
    check: SignatureCheck, radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    rec.programs = ("QuillRadio/QuillRadio.exe", "QuillRadio/_internal/evil.dll")
    rec.signatures["evil.dll"] = check
    local = LocalInstall("radio", "portable", tmp_path, None, "3.0.4")
    result = update_app(
        radio, release(kind="portable"), local, local_env=computer.env(), env=rec.env(tmp_path)
    )
    assert not result.ok
    assert result.message == (
        "Quill Radio was not updated: the download could not be verified. "
        "Nothing on your computer was changed."
    )
    assert "evil.dll" in result.detail
    assert rec.extracted == []  # nothing was put in place
    assert rec.unlinked == [tmp_path / "downloads" / "Quill-Radio-Portable-3.1.0.zip"]
    assert not (tmp_path / "downloads" / "Quill-Radio-Portable-3.1.0-check").exists()


def test_an_unsigned_beta_zip_runs_on_its_digest_but_a_broken_signature_never_does(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    beta = release("3.2.0-beta.1", kind="portable", prerelease=True)
    rec.signature = SignatureCheck(UNSIGNED)
    assert install_app(radio, beta, local_env=computer.env(), env=rec.env(tmp_path)).ok
    rec.signatures["QuillRadio.exe"] = SignatureCheck(INVALID)
    refused = install_app(radio, beta, local_env=computer.env(), env=rec.env(tmp_path))
    assert not refused.ok and "could not be verified" in refused.message


def test_a_zip_that_will_not_open_is_not_verified(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    def broken(url: str, dest: Path, progress: object, sha: str) -> None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"not a zip")

    from dataclasses import replace

    env = replace(rec.env(tmp_path), download=broken)
    result = install_app(radio, release(kind="portable"), local_env=computer.env(), env=env)
    assert not result.ok and "could not be verified" in result.message
    assert rec.extracted == []


def test_the_expected_signer_comes_from_the_signs(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    from dataclasses import replace

    from quill.core.quillville.signs import FAMILY_PUBLISHER, publisher_for

    assert publisher_for("radio", {}) == FAMILY_PUBLISHER == "Jeffrey Bishop"
    assert publisher_for("radio", {"radio": {"publisher": "Community Access"}}) == (
        "Community Access"
    )
    env = replace(rec.env(tmp_path), publisher_for=lambda _key: "Community Access")
    assert not install_app(radio, release(), local_env=computer.env(), env=env).ok
    rec.signature = SignatureCheck(VALID, signer="Community Access")
    assert install_app(radio, release(), local_env=computer.env(), env=env).ok


def test_the_real_check_is_windows_own() -> None:
    from quill.core.quillville.actions import default_action_environment
    from quill.core.quillville.signs import FAMILY_PUBLISHER

    env = default_action_environment()
    assert env.publisher_for("radio") == FAMILY_PUBLISHER
    assert env.verify_signature(Path("no-such-installer.exe")).status == "unavailable"


def test_a_portable_install_unpacks_beside_quillville(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    result = install_app(
        radio, release(kind="portable"), local_env=computer.env(), env=rec.env(tmp_path)
    )
    assert result.ok
    assert computer.quillville_dir is not None
    assert rec.extracted[0][1] == computer.quillville_dir.parent
    assert result.installed_dir == str(computer.quillville_dir.parent / "QuillRadio")
    assert rec.installers == []


@pytest.mark.parametrize(
    ("code", "word"), [(2, "before installing"), (5, "put things back"), (1, "could not start")]
)
def test_an_installer_that_does_not_finish_says_so(
    code: int, word: str, radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    """A quiet setup nobody could cancel: 2 and 5 are never "you cancelled"."""
    rec.exit_code = code
    result = install_app(radio, release(), local_env=computer.env(), env=rec.env(tmp_path))
    assert not result.ok and word in result.message
    assert result.message.startswith("Quill Radio 3.1.0 could not be installed: ")
    assert "cancelled" not in result.message


def test_the_setup_is_run_quietly_and_its_stages_reach_the_window(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    """The installer is faked: it writes the progress file and log a real one would."""
    from quill.core.quillville.install_handoff import log_path_for, progress_path_for
    from quill.core.updater.setup_progress import SetupState

    seen: list[SetupState] = []
    env = rec.env(tmp_path)

    def fake_setup(path: Path, run: object) -> int:
        rec.installers.append(path)
        assert "/VERYSILENT" in run.args  # type: ignore[attr-defined]
        log, progress = log_path_for(path), progress_path_for(path)
        log.write_text("2026-12-24 15:50:16.084   Log opened.\r\n", encoding="utf-8")
        run.on_poll()  # type: ignore[attr-defined]
        progress.write_text("stage=installing\r\npercent=40\r\ncancel=no\r\n", encoding="utf-8")
        with log.open("a", encoding="utf-8") as handle:
            handle.write(
                "2026-12-24 15:50:35.411   Dest filename: \\\\?\\C:\\Users\\Someone\\AppData"
                "\\Local\\QuillVille\\Runtime\\3.14\\QuillVilleRuntime.exe\r\n"
            )
        run.on_poll()  # type: ignore[attr-defined]
        progress.write_text("stage=done\r\npercent=100\r\ncancel=no\r\n", encoding="utf-8")
        run.on_poll()  # type: ignore[attr-defined]
        return 0

    from dataclasses import replace

    env = replace(env, run_installer=fake_setup, show_setup_window=lambda: False)
    result = install_app(radio, release(), local_env=computer.env(), env=env, on_setup=seen.append)
    assert result.ok, result.message
    assert [state.line("Quill Radio 3.1.0") for state in seen] == [
        "Preparing to install",
        "Installing the shared runtime: 40 percent",
        "Finishing",
    ]
    assert not progress_path_for(rec.installers[0]).exists()  # tidied away
    assert log_path_for(rec.installers[0]).exists()  # kept, for support


def test_an_elevated_installer_is_left_running(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    rec.exit_code = None
    result = install_app(radio, release(), local_env=computer.env(), env=rec.env(tmp_path))
    assert result.ok and result.still_running
    assert "installer is running" in result.message


def test_updating_a_running_app_asks_first(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    local = LocalInstall("radio", "installed", tmp_path, None, "3.0.4", running=True)
    asked = update_app(radio, release(), local, local_env=computer.env(), env=rec.env(tmp_path))
    assert asked.needs_confirmation
    assert asked.message == "Quill Radio is open. Close it and update?"
    assert rec.downloads == []
    done = update_app(
        radio,
        release(),
        local,
        local_env=computer.env(),
        env=rec.env(tmp_path),
        confirmed_close=True,
    )
    assert done.ok and done.message == "Quill Radio 3.1.0 is updated."


def test_repair_reinstalls_the_installed_version(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    local = LocalInstall("radio", "installed", tmp_path, None, "3.0.4")
    result = repair_app(
        radio,
        [release("3.1.0"), release("3.0.4")],
        local,
        local_env=computer.env(),
        env=rec.env(tmp_path),
    )
    assert result.ok and result.message == "Quill Radio 3.0.4 is repaired."
    assert rec.downloads[0][1].name == "Quill-Radio-Setup-3.0.4.exe"


def test_repair_without_that_release_says_so(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    local = LocalInstall("radio", "installed", tmp_path, None, "2.0.0")
    result = repair_app(
        radio, [release("3.1.0")], local, local_env=computer.env(), env=rec.env(tmp_path)
    )
    assert not result.ok and "Update it instead" in result.message


def test_the_edition_follows_the_app_then_quillville(computer: FakeComputer) -> None:
    computer.portable = True
    env = computer.env()
    assert release_edition_portable(LocalInstall("radio", "none"), env) is True
    assert release_edition_portable(LocalInstall("radio", "installed"), env) is False
    assert release_edition_portable(LocalInstall("radio", "portable"), env) is True


def test_choose_release_from_the_shared_payload(radio: AppEntry, computer: FakeComputer) -> None:
    payload = [
        {
            "tag_name": "quill-radio-v3.1.0",
            "assets": [
                {
                    "name": "Quill-Radio-Setup-3.1.0.exe",
                    "browser_download_url": "https://github.com/a/Quill-Radio-Setup-3.1.0.exe",
                    "digest": "sha256:" + DIGEST,
                }
            ],
        }
    ]
    found = choose_release(radio, [radio], payload, LocalInstall("radio", "none"), computer.env())
    assert found is not None and found.digest == DIGEST


# -- uninstall ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("string", "exe"),
    [
        ('"C:\\Apps\\Quill Radio\\unins000.exe"', "C:\\Apps\\Quill Radio\\unins000.exe"),
        ('"C:\\Apps\\Quill Radio\\unins000.exe" /SILENT', "C:\\Apps\\Quill Radio\\unins000.exe"),
        ("C:\\Apps\\QR\\unins001.exe /x", "C:\\Apps\\QR\\unins001.exe"),
    ],
)
def test_parse_uninstall_exe(string: str, exe: str) -> None:
    assert parse_uninstall_exe(string) == exe


def _installed_with(tmp_path: Path, uninstall_string: str) -> LocalInstall:
    folder = tmp_path / "Quill Radio"
    folder.mkdir(exist_ok=True)
    return LocalInstall(
        "radio",
        "installed",
        folder,
        None,
        "3.0.4",
        uninstall=UninstallEntry("Quill Radio 3.0.4", str(folder), "3.0.4", uninstall_string),
    )


def test_uninstall_runs_the_registered_uninstaller_without_its_arguments(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    local = _installed_with(tmp_path, "")
    assert local.folder is not None
    exe = local.folder / "unins000.exe"
    exe.write_bytes(b"MZ")
    local = _installed_with(tmp_path, f'"{exe}" /VERYSILENT /SUPPRESSMSGBOXES')
    result = uninstall_app(radio, local, local_env=computer.env(), env=rec.env(tmp_path))
    assert result.ok, result.message
    assert rec.spawned == [([str(exe.resolve())], exe.resolve().parent)]


def test_uninstall_refuses_an_exe_outside_the_install_folder(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    outside = tmp_path / "unins000.exe"
    outside.write_bytes(b"MZ")
    local = _installed_with(tmp_path, f'"{outside}"')
    result = uninstall_app(radio, local, local_env=computer.env(), env=rec.env(tmp_path))
    assert not result.ok and "was not found in its install folder" in result.message
    assert rec.spawned == []


def test_uninstall_refuses_a_traversal_back_out(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    outside = tmp_path / "unins000.exe"
    outside.write_bytes(b"MZ")
    local = _installed_with(tmp_path, f'"{tmp_path / "Quill Radio" / ".." / "unins000.exe"}"')
    result = uninstall_app(radio, local, local_env=computer.env(), env=rec.env(tmp_path))
    assert not result.ok and rec.spawned == []


@pytest.mark.parametrize("name", ["cmd.exe", "uninstall.exe", "unins000.bat", "notunins000.exe"])
def test_uninstall_runs_only_an_unins_exe(
    name: str, radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    local = _installed_with(tmp_path, "")
    assert local.folder is not None
    exe = local.folder / name
    exe.write_bytes(b"MZ")
    local = _installed_with(tmp_path, f'"{exe}"')
    result = uninstall_app(radio, local, local_env=computer.env(), env=rec.env(tmp_path))
    assert not result.ok and rec.spawned == []


def test_uninstall_refuses_a_running_app(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    local = LocalInstall("radio", "installed", tmp_path, None, "3.0.4", running=True)
    result = uninstall_app(radio, local, local_env=computer.env(), env=rec.env(tmp_path))
    assert not result.ok and result.message == "Close Quill Radio, then uninstall it."


def _portable(computer: FakeComputer) -> LocalInstall:
    assert computer.quillville_dir is not None
    folder = computer.quillville_dir.parent / "QuillRadio"
    folder.mkdir(parents=True, exist_ok=True)
    computer.add_file(folder / "QuillRadio.exe")
    return LocalInstall("radio", "portable", folder, folder / "QuillRadio.exe", "3.0.4")


def test_a_portable_app_is_deleted_only_with_its_folder_confirmed(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    local = _portable(computer)
    refused = uninstall_app(radio, local, local_env=computer.env(), env=rec.env(tmp_path))
    assert not refused.ok and rec.removed == []
    wrong = uninstall_app(
        radio,
        local,
        local_env=computer.env(),
        env=rec.env(tmp_path),
        confirm_portable_folder=tmp_path,
    )
    assert not wrong.ok and rec.removed == []
    done = uninstall_app(
        radio,
        local,
        local_env=computer.env(),
        env=rec.env(tmp_path),
        confirm_portable_folder=local.folder,
    )
    assert done.ok and rec.removed == [local.folder]


def test_a_portable_folder_with_an_uninstaller_is_not_deleted(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    local = _portable(computer)
    assert local.folder is not None
    (local.folder / "unins000.exe").write_bytes(b"MZ")
    result = uninstall_app(
        radio,
        local,
        local_env=computer.env(),
        env=rec.env(tmp_path),
        confirm_portable_folder=local.folder,
    )
    assert not result.ok and rec.removed == []


def test_quillvilles_own_folder_is_never_deleted(
    computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    app = entry(key="quillville", portable_dir="QuillVille", launcher_exe="QuillVille.exe")
    assert computer.quillville_dir is not None
    folder = computer.quillville_dir
    computer.add_file(folder / "QuillVille.exe")
    local = LocalInstall("quillville", "portable", folder, folder / "QuillVille.exe")
    result = uninstall_app(
        app, local, local_env=computer.env(), env=rec.env(tmp_path), confirm_portable_folder=folder
    )
    assert not result.ok and rec.removed == []


# -- open --------------------------------------------------------------------------


def test_open_starts_the_launcher_in_its_folder(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    launcher = computer.add_file(tmp_path / "QuillRadio.exe")
    local = LocalInstall("radio", "installed", tmp_path, launcher, "3.0.4")
    result = launch_app(radio, local, local_env=computer.env(), env=rec.env(tmp_path))
    assert result.ok and rec.spawned == [([str(launcher)], tmp_path)]


def test_open_refuses_a_launcher_that_is_not_in_the_folder(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    launcher = computer.add_file(tmp_path / "elsewhere" / "QuillRadio.exe")
    local = LocalInstall("radio", "installed", tmp_path, launcher, "3.0.4")
    result = launch_app(radio, local, local_env=computer.env(), env=rec.env(tmp_path))
    assert not result.ok and rec.spawned == []


def test_open_from_source_uses_python_m(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    computer.frozen = False
    result = launch_app(
        radio, LocalInstall("radio", "none"), local_env=computer.env(), env=rec.env(tmp_path)
    )
    assert result.ok and rec.spawned == [(["python.exe", "-m", "quill.apps.radio"], None)]


def test_open_something_not_installed_says_so(
    radio: AppEntry, computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    result = launch_app(
        radio, LocalInstall("radio", "none"), local_env=computer.env(), env=rec.env(tmp_path)
    )
    assert not result.ok and result.message == "Quill Radio is not installed."


# -- Update All --------------------------------------------------------------------


def test_update_all_ends_with_one_summary(
    computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    radio = entry()
    weather = entry(key="weather")
    cast = entry(key="cast", name="QUILL Cast")
    installed = LocalInstall("x", "installed", tmp_path, None, "1.0.0")
    items = [
        UpdateItem(radio, release(), installed),
        UpdateItem(weather, release(key="weather"), installed),
        UpdateItem(cast, release(key="cast", digest=""), installed),
    ]
    result = update_all(items, local_env=computer.env(), env=rec.env(tmp_path))
    assert result.summary.startswith("Updated 2 apps. QUILL Cast 3.1.0 could not be updated")
    assert len(result.results) == 3


def test_update_all_skips_and_names_an_open_app(
    computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    running = LocalInstall("radio", "installed", tmp_path, None, "1.0.0", running=True)
    result = update_all(
        [UpdateItem(entry(), release(), running)], local_env=computer.env(), env=rec.env(tmp_path)
    )
    assert result.skipped_running == ("Quill Radio",)
    assert result.summary == "Quill Radio is open and is not updated yet."
    assert rec.downloads == []


def test_update_all_with_nothing_to_do(
    computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    assert (
        update_all([], local_env=computer.env(), env=rec.env(tmp_path)).summary
        == "Every app is up to date."
    )


def test_update_all_when_everything_fails(
    computer: FakeComputer, rec: Recorder, tmp_path: Path
) -> None:
    installed = LocalInstall("radio", "installed", tmp_path, None, "1.0.0")
    result = update_all(
        [UpdateItem(entry(), release(digest=""), installed)],
        local_env=computer.env(),
        env=rec.env(tmp_path),
    )
    assert result.summary.startswith("Nothing was updated. Quill Radio 3.1.0 could not be updated")
