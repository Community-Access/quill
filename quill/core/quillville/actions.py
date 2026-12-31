"""Install, update, repair, uninstall and open: every action as a result, never a raise.

``quillville-hub.md`` section 6. The rules every action keeps (section 2,
promise 3, "It is safe to trust"):

* **Only the family's own release assets, checked against their digest.** A
  download goes through :func:`quill.core.updates.download_release_asset`
  (HTTPS, the trusted-host list, every redirect re-checked) with the SHA-256
  GitHub published beside the asset. A release with no digest is refused
  outright: QuillVille never runs, or unpacks, what it could not check (#2649).
* **And signed by the family.** Windows says who signed an installer, or every
  program in a portable zip, before it runs; anything else is refused (:mod:`.install_trust`).
* **Only launchers inside the app's own folder** (:mod:`.local` found them
  there, and they are checked again here).
* **Only an** ``unins*.exe`` **inside the registered install folder** is run
  to uninstall; the arguments in the registry are never used.
* **A portable app is removed by deleting its folder** only when the caller
  passes that exact folder back as the second confirmation, the folder sits
  beside QuillVille's own under the catalogue's name, holds the app's
  launcher, and is not an installed copy (no uninstaller) or QuillVille itself.

Every action returns an :class:`ActionResult` with one sentence for the
person; the caller runs it on the task manager and speaks that sentence once.
Every OS touch goes through :class:`ActionEnvironment`, so tests run nothing.
wx-free and strict-typed.
"""

from __future__ import annotations

import contextlib
import re
import sys
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from quill.core.app_version import write_marker
from quill.core.quillville import setup_run
from quill.core.quillville.catalog import AppEntry
from quill.core.quillville.fetch import (
    AppRelease,
    app_releases,
    find_release_for_version,
    latest_release,
)
from quill.core.quillville.install_handoff import SetupRun
from quill.core.quillville.install_trust import (
    Verifier,
    default_publisher_for,
    default_verify,
    download_problem,
    not_verified_sentence,
)
from quill.core.quillville.local import (
    LocalEnvironment,
    LocalInstall,
    find_launcher,
    portable_home,
    portable_homes,
)
from quill.core.updater.setup_progress import SetupState

__all__ = [
    "ActionEnvironment",
    "ActionResult",
    "Progress",
    "UpdateAllResult",
    "UpdateItem",
    "choose_release",
    "default_action_environment",
    "install_app",
    "launch_app",
    "parse_uninstall_exe",
    "release_edition_portable",
    "repair_app",
    "uninstall_app",
    "update_all",
    "update_app",
]

#: ``progress(bytes_done, total)``; total is 0 when the server did not say. Raising
#: ``DownloadCancelled`` from it cancels the download and deletes the partial file.
Progress = Callable[[int, int], None]
#: ``phase(step)``: "verify", then "run" or "unpack" (``download_progress.PHASE_WORDS``).
Phase = Callable[[str], None]
SetupReport = Callable[[SetupState], None]

_UNINSTALLER_RE = re.compile(r"^unins\d*\.exe$", re.IGNORECASE)
_BARE_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._()+-]*$")


@dataclass(frozen=True, slots=True)
class ActionResult:
    """What one action did, in one sentence."""

    ok: bool
    action: str
    app_key: str
    message: str
    #: True when nothing was done because the caller must ask first ("... open. Update?").
    needs_confirmation: bool = False
    #: For a portable install or update, the folder now ready to open.
    installed_dir: str = ""
    #: The technical reason, for the log and a support report.
    detail: str = ""
    #: True when an installer was started but could not be waited for.
    still_running: bool = False


def _download(url: str, destination: Path, progress: Progress | None, sha256: str) -> None:
    from quill.core.updates import download_release_asset

    download_release_asset(url, destination, progress=progress, expected_sha256=sha256)


def _extract(archive: Path, destination: Path) -> None:
    from quill.core.updates import extract_portable_update

    extract_portable_update(archive, destination)


def _spawn(argv: Sequence[str], cwd: Path | None) -> None:
    import subprocess

    from quill.core.app_launcher import sibling_environment

    flags = 0
    if sys.platform.startswith("win"):
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
            subprocess, "CREATE_NEW_PROCESS_GROUP", 0
        )
    # CREATE_BREAKAWAY_FROM_JOB first: QuillVille's launcher ends its job, and every
    # ordinary child in it, when QuillVille closes; an app it opened must outlive it.
    for extra in (0x01000000, 0) if flags else (0,):
        try:
            subprocess.Popen(  # noqa: S603 - argv is a launcher QuillVille found, or python -m
                list(argv),
                close_fds=True,
                creationflags=flags | extra,
                env=sibling_environment(),
                cwd=str(cwd) if cwd is not None else None,
            )
            return
        except OSError:
            if not extra:
                raise


def _remove_tree(path: Path) -> None:
    import shutil

    shutil.rmtree(path)


@dataclass(frozen=True, slots=True)
class ActionEnvironment:
    """Every way an action touches the computer, each replaceable."""

    download: Callable[[str, Path, Progress | None, str], None] = _download
    extract: Callable[[Path, Path], None] = _extract
    run_installer: Callable[[Path, SetupRun], int | None] = setup_run.run_installer
    #: Options, Show Each Installer's Full Setup Window (the family's preference).
    show_setup_window: Callable[[], bool] = setup_run.wants_wizard
    spawn: Callable[[Sequence[str], Path | None], None] = _spawn
    remove_tree: Callable[[Path], None] = _remove_tree
    write_version_marker: Callable[[Path, str], None] = write_marker  # its own zip has none
    unlink: Callable[[Path], None] = lambda path: path.unlink(missing_ok=True)
    #: The portable folder the welcome chose may not exist yet.
    make_dir: Callable[[Path], None] = lambda path: path.mkdir(parents=True, exist_ok=True)
    download_dir: Path = field(default_factory=lambda: Path(tempfile.gettempdir()) / "QuillVille")
    python: str = sys.executable
    #: Windows' answer about a program's signature, and who must have signed it.
    verify_signature: Verifier = default_verify
    publisher_for: Callable[[str], str] = default_publisher_for


def default_action_environment() -> ActionEnvironment:
    """The real computer."""
    return ActionEnvironment()


# -- choosing what to install -------------------------------------------------------


def release_edition_portable(local: LocalInstall, local_env: LocalEnvironment) -> bool:
    """Which download an app takes (section 6): the edition already here, else the app's
    own choice, else the welcome's "installed or portable?", else QuillVille's own edition."""
    if local.kind == "portable":
        return True
    if local.kind in ("installed", "registered"):
        return False
    choice = local_env.edition_choices.get(local.app_key)
    if choice is not None:
        return bool(choice)
    if local_env.default_portable is not None:
        return local_env.default_portable
    return local_env.portable


def choose_release(
    app: AppEntry,
    apps: Sequence[AppEntry],
    payload: object,
    local: LocalInstall,
    local_env: LocalEnvironment,
    *,
    version: str = "",
    include_prereleases: bool = False,
) -> AppRelease | None:
    """The release to install: the newest, or exactly *version* (Repair)."""
    portable = release_edition_portable(local, local_env)
    releases = app_releases(app, apps, payload, portable=portable)
    if version:
        return find_release_for_version(releases, version)
    return latest_release(releases, include_prereleases=include_prereleases)


# -- install, update, repair ---------------------------------------------------------


def _fail(action: str, app: AppEntry, message: str, detail: str = "") -> ActionResult:
    return ActionResult(False, action, app.key, message, detail=detail)


def install_app(
    app: AppEntry,
    release: AppRelease,
    *,
    local_env: LocalEnvironment,
    env: ActionEnvironment | None = None,
    progress: Progress | None = None,
    action: str = "install",
    phase: Phase | None = None,
    on_setup: SetupReport | None = None,
) -> ActionResult:
    """Download *release*, check its digest and signer, then run (:mod:`.setup_run`) or unpack it.

    Never raises. *on_setup* hears where a running setup has got.
    """
    from quill.core.quillville.download_progress import CANCELLED_SENTENCE, DownloadCancelled

    env = env or default_action_environment()
    step = _phase_step(phase)
    verb = {"install": "installed", "update": "updated", "repair": "repaired"}.get(action, action)
    try:
        if release.app_key != app.key:
            return _fail(action, app, f"That download is not {app.name}'s.")
        if not release.url.lower().startswith("https://"):
            return _fail(action, app, f"{app.name}'s download is not on a secure address.")
        if not release.digest:
            return _fail(
                action,
                app,
                f"{app.name} {release.version} could not be {verb}: the release published no "
                "checksum, so QuillVille will not run it. Download it from the QUILL website "
                "instead if you trust it.",
            )
        name = release.asset_name
        if not _BARE_NAME_RE.fullmatch(name) or ".." in name:
            return _fail(action, app, f"{app.name}'s download has an unusable file name.")
        portable = release.kind == "portable"
        target_parent = portable_home(local_env)
        if portable and target_parent is None:
            return _fail(action, app, f"QuillVille cannot tell where to put {app.name}.")
        env.download_dir.mkdir(parents=True, exist_ok=True)
        local_file = env.download_dir / name
        try:
            env.download(release.url, local_file, progress, release.digest)
        except DownloadCancelled:
            _quietly(env.unlink, local_file)
            return ActionResult(False, action, app.key, CANCELLED_SENTENCE, detail="cancelled")
        step("verify")
        own = not app.release_repo  # an app from its own repository may leave DLLs as made
        problem = download_problem(env, app.key, local_file, release, own_build=own)
        if problem:
            _quietly(env.unlink, local_file)
            return _fail(action, app, not_verified_sentence(app.name, verb, problem), problem)
        if portable:
            assert target_parent is not None
            step("unpack")
            env.make_dir(target_parent)
            env.extract(local_file, target_parent)
            _quietly(env.unlink, local_file)
            folder = target_parent / app.portable_dir
            if app.release_repo:  # its own build writes no family version marker
                _quietly(lambda path: env.write_version_marker(path, release.version), folder)
            return ActionResult(
                True,
                action,
                app.key,
                f"{app.name} {release.version} is {verb}.",
                installed_dir=str(folder),
            )
        step("run")
        code, sentence = setup_run.run_setup(env, app, release, local_file, action, verb, on_setup)
        if code is None:
            return ActionResult(
                True,
                action,
                app.key,
                f"The {app.name} installer is running. Follow its prompts.",
                still_running=True,
            )
        _quietly(env.unlink, local_file)
        if code == 0:
            return ActionResult(True, action, app.key, sentence)
        return _fail(action, app, sentence, f"exit {code}")
    except Exception as exc:  # noqa: BLE001 - an action never crashes the window
        return _fail(action, app, f"{app.name} could not be {verb}: {exc}", repr(exc))


def _quietly(remove: Callable[[Path], None], path: Path) -> None:
    with contextlib.suppress(OSError):
        remove(path)


def _phase_step(phase: Phase | None) -> Phase:
    def step(name: str) -> None:
        with contextlib.suppress(Exception):  # a closed window never stops an install
            if phase is not None:
                phase(name)

    return step


def update_app(
    app: AppEntry,
    release: AppRelease,
    local: LocalInstall,
    *,
    local_env: LocalEnvironment,
    env: ActionEnvironment | None = None,
    progress: Progress | None = None,
    confirmed_close: bool = False,
    phase: Phase | None = None,
    on_setup: SetupReport | None = None,
) -> ActionResult:
    """Install a newer *release*; while *app* is open, ask first (``needs_confirmation``).

    With ``confirmed_close=True`` the installer closes the app (Inno's Restart Manager);
    a running portable copy cannot be replaced, so it must be closed first.
    """
    if local.running is True and not confirmed_close:
        return ActionResult(
            False,
            "update",
            app.key,
            f"{app.name} is open. Close it and update?",
            needs_confirmation=True,
        )
    if local.running is True and release.kind == "portable":
        return _fail("update", app, f"Close {app.name}, then update it.")
    return install_app(
        app,
        release,
        local_env=local_env,
        env=env,
        progress=progress,
        action="update",
        phase=phase,
        on_setup=on_setup,
    )


def repair_app(
    app: AppEntry,
    releases: Sequence[AppRelease],
    local: LocalInstall,
    *,
    local_env: LocalEnvironment,
    env: ActionEnvironment | None = None,
    progress: Progress | None = None,
    phase: Phase | None = None,
    on_setup: SetupReport | None = None,
) -> ActionResult:
    """Reinstall the version that is installed (section 6, Repair)."""
    if local.kind not in ("installed", "registered", "portable"):
        return _fail("repair", app, f"{app.name} is not installed.")
    if local.running is True:
        return _fail("repair", app, f"Close {app.name}, then repair it.")
    release = find_release_for_version(releases, local.version) if local.version else None
    if release is None:
        return _fail(
            "repair",
            app,
            f"The release of {app.name} {local.version or 'that is installed'} could not be "
            "found, so it cannot be repaired. Update it instead.",
        )
    return install_app(
        app,
        release,
        local_env=local_env,
        env=env,
        progress=progress,
        action="repair",
        phase=phase,
        on_setup=on_setup,
    )


# -- uninstall ---------------------------------------------------------------------


def parse_uninstall_exe(uninstall_string: str) -> str:
    """The program an ``UninstallString`` names, without its arguments."""
    text = uninstall_string.strip()
    if text.startswith('"'):
        end = text.find('"', 1)
        return text[1:end] if end > 0 else ""
    match = re.match(r"^(.+?\.exe)(\s|$)", text, re.IGNORECASE)
    return match.group(1) if match else text


def _uninstaller_inside(local: LocalInstall) -> Path | None:
    entry = local.uninstall
    if entry is None or not entry.install_location:
        return None
    exe_text = parse_uninstall_exe(entry.uninstall_string)
    if not exe_text:
        return None
    exe = Path(exe_text)
    if not exe.is_absolute() or not _UNINSTALLER_RE.fullmatch(exe.name):
        return None
    try:
        folder = Path(entry.install_location).resolve()
        resolved = exe.resolve()
    except (OSError, ValueError):
        return None
    if not resolved.is_relative_to(folder) or not resolved.is_file():
        return None
    return resolved


def uninstall_app(
    app: AppEntry,
    local: LocalInstall,
    *,
    local_env: LocalEnvironment,
    env: ActionEnvironment | None = None,
    confirm_portable_folder: Path | None = None,
) -> ActionResult:
    """Run the registered uninstaller, or delete a portable folder. Never raises.

    The caller has confirmed; a portable copy also needs *confirm_portable_folder*.
    """
    env = env or default_action_environment()
    try:
        if local.running is True:
            return _fail("uninstall", app, f"Close {app.name}, then uninstall it.")
        if local.kind in ("installed", "registered"):
            exe = _uninstaller_inside(local)
            if exe is None:
                return _fail(
                    "uninstall",
                    app,
                    f"{app.name}'s uninstaller was not found in its install folder. "
                    "Use Windows Settings, Apps, to remove it.",
                )
            env.spawn([str(exe)], exe.parent)
            return ActionResult(
                True,
                "uninstall",
                app.key,
                f"The {app.name} uninstaller is running. Follow its prompts.",
                still_running=True,
            )
        if local.kind == "portable":
            return _remove_portable(app, local, local_env, env, confirm_portable_folder)
        return _fail("uninstall", app, f"{app.name} is not installed.")
    except Exception as exc:  # noqa: BLE001 - an action never crashes the window
        return _fail("uninstall", app, f"{app.name} could not be removed: {exc}", repr(exc))


def _remove_portable(
    app: AppEntry,
    local: LocalInstall,
    local_env: LocalEnvironment,
    env: ActionEnvironment,
    confirmed: Path | None,
) -> ActionResult:
    folder = local.folder
    own = local_env.quillville_dir
    if folder is None or own is None:
        return _fail("uninstall", app, f"QuillVille cannot tell where {app.name} is.")
    if confirmed is None or Path(confirmed) != folder:
        return _fail(
            "uninstall",
            app,
            f"{app.name}'s folder was not confirmed, so nothing was deleted.",
        )
    homes = portable_homes(local_env)
    if folder.parent not in homes or folder.name != app.portable_dir or folder == own:
        return _fail("uninstall", app, f"{folder} is not {app.name}'s portable folder.")
    if find_launcher(app, folder, local_env) is None:
        return _fail("uninstall", app, f"{folder} does not hold {app.name}, so it was kept.")
    try:
        if any(folder.glob("unins*.exe")):
            return _fail(
                "uninstall",
                app,
                f"{folder} is an installed copy; use its uninstaller instead.",
            )
    except OSError:
        pass
    env.remove_tree(folder)
    return ActionResult(True, "uninstall", app.key, f"{app.name} was removed from {folder}.")


# -- open --------------------------------------------------------------------------


def launch_app(
    app: AppEntry,
    local: LocalInstall,
    *,
    local_env: LocalEnvironment,
    env: ActionEnvironment | None = None,
    extra_args: Sequence[str] = (),
) -> ActionResult:
    """Start the launcher :mod:`.local` found in the app's folder (``python -m`` from source)."""
    env = env or default_action_environment()
    try:
        launcher = local.launcher
        if launcher is not None and local.folder is not None:
            if launcher.parent != local.folder or not local_env.is_file(launcher):
                return _fail("open", app, f"{app.name}'s program was not found. Try Repair.")
            env.spawn([str(launcher), *extra_args], local.folder)
            return ActionResult(True, "open", app.key, f"Opening {app.name}.")
        if not local_env.frozen and app.module:
            env.spawn([env.python, "-m", app.module, *extra_args], None)
            return ActionResult(True, "open", app.key, f"Opening {app.name}.")
        if local.installed:
            return _fail("open", app, f"{app.name}'s program was not found. Try Repair.")
        return _fail("open", app, f"{app.name} is not installed.")
    except Exception as exc:  # noqa: BLE001 - a failed launch never disturbs QuillVille
        return _fail("open", app, f"{app.name} could not be opened: {exc}", repr(exc))


# -- Update All --------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class UpdateItem:
    """One row Update All will update."""

    app: AppEntry
    release: AppRelease
    local: LocalInstall


@dataclass(frozen=True, slots=True)
class UpdateAllResult:
    """Every update's result and the one sentence that ends Update All."""

    results: tuple[ActionResult, ...]
    summary: str
    skipped_running: tuple[str, ...] = ()


def update_all(
    items: Sequence[UpdateItem],
    *,
    local_env: LocalEnvironment,
    env: ActionEnvironment | None = None,
    skip_running: bool = True,
    on_progress: Callable[[UpdateItem, int, int], None] | None = None,
) -> UpdateAllResult:
    """Update every item in turn and say so once: "Updated 3 apps. ..." (section 6).

    An open app is skipped and named, unless *skip_running* is False (its installer closes it).
    """
    results: list[ActionResult] = []
    skipped: list[str] = []
    for item in items:
        if item.local.running is True and skip_running:
            skipped.append(item.app.name)
            continue

        def progress(done: int, total: int, _item: UpdateItem = item) -> None:
            if on_progress is not None:
                on_progress(_item, done, total)

        results.append(
            update_app(
                item.app,
                item.release,
                item.local,
                local_env=local_env,
                env=env,
                progress=progress,
                confirmed_close=not skip_running,
            )
        )
    return UpdateAllResult(tuple(results), _summary(results, skipped), tuple(skipped))


def _summary(results: Sequence[ActionResult], skipped: Sequence[str]) -> str:
    done = [result for result in results if result.ok]
    failed = [result for result in results if not result.ok]
    parts: list[str] = []
    if not results and not skipped:
        return "Every app is up to date."
    if done:
        parts.append("Updated 1 app." if len(done) == 1 else f"Updated {len(done)} apps.")
    for result in failed:
        parts.append(result.message.rstrip(".") + ".")
    if skipped:
        names = ", ".join(skipped)
        verb = "is" if len(skipped) == 1 else "are"
        parts.append(f"{names} {verb} open and {verb} not updated yet.")
    if not done and failed:
        parts.insert(0, "Nothing was updated.")
    return " ".join(parts)
