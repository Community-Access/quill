"""What is on this computer: installed copies, launchers, and running apps.

``quillville-hub.md`` section 5, in its order:

1. **The Windows Uninstall key** whose ``DisplayName`` is the app's
   ``uninstall_display_name`` (each installer writes ``<AppName> <version>``,
   so ``Quill Radio 3.0.4`` matches ``Quill Radio``; Inno Setup's own default,
   ``<AppName> version <version>``, matches too), HKCU then HKLM, the
   64-bit view then the 32-bit one: its ``InstallLocation``,
   ``DisplayVersion`` and ``UninstallString``. An app whose catalogue row
   names its ``uninstall_key`` (``{<AppId>}_is1``: an app released from its
   own repository) is found by that key first, whatever it is called.
2. **The shared runtime's registrations** (:mod:`quill.core.runtime_refs`):
   an app registered there whose Uninstall key carries another name is found
   by looking for its launcher in every registered install folder, as
   :func:`quill.core.runtime_apps.installed_launcher` does.
3. **A portable sibling folder** next to QuillVille's own.

The launcher is looked for **inside that folder only**, by the bare names
the catalogue gives. *Running* is read from the app's single-instance guard
without claiming it (:func:`quill.core.ipc.probe_primary_instance`, or the
named mutex for the two apps whose guard is ``wx.SingleInstanceChecker``);
an app with no guard QuillVille can read is ``None`` -- "cannot tell" --
never a guess.

Every OS access goes through :class:`LocalEnvironment`, so the tests run with
no registry, no processes and no real folders. wx-free and strict-typed.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from quill.core.quillville.catalog import AppEntry

__all__ = [
    "LEGACY_DISPLAY_NAMES",
    "InstallKind",
    "LocalEnvironment",
    "LocalInstall",
    "UninstallEntry",
    "default_environment",
    "display_name_matches",
    "hashed_mutex_name",
    "find_launcher",
    "portable_home",
    "portable_homes",
    "probe_running",
    "read_uninstall_entries",
    "resolve_all",
    "resolve_local",
]

InstallKind = Literal["installed", "portable", "registered", "none"]

#: Uninstall display names an app's older installers wrote.
LEGACY_DISPLAY_NAMES: dict[str, tuple[str, ...]] = {
    "studio": ("QUILL Audio Studio",),
    "beacon": ("QuillBeacon",),
}

#: Apps whose single-instance guard is a ``wx.SingleInstanceChecker`` -- on
#: Windows a named mutex ``<prefix>-<user>`` -- rather than :mod:`quill.core.ipc`.
_MUTEX_PREFIXES: dict[str, str] = {
    "quilllite": "QuillLite",  # quill/apps/lite.py: f"{APP_ID}-{wx.GetUserId()}"
    "studio": "quill-audio-studio",  # quill/apps/studio.py
    # Not a guard, only a marker: family_backup_commands.hold_running_marker.
    "capture": "quill-capture",
    "social": "quill-social",
    "beacon": "quill-beacon",
}


def running_mutex_prefix(app_key: str) -> str:
    """The mutex prefix *app_key* holds while it is open."""
    return _MUTEX_PREFIXES[app_key]


#: Apps whose ``wx.SingleInstanceChecker`` is named ``<prefix>-<hash>``, the
#: hash being the first 20 hex digits of the SHA-256 of the user name
#: (Perspective Meetings' ``single_instance.py``, in its own repository).
_HASHED_MUTEX_PREFIXES: dict[str, str] = {
    "perspectivemeetings": "PerspectiveMeetings",
}

_UNINSTALL_SUBKEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"


@dataclass(frozen=True, slots=True)
class UninstallEntry:
    """One program in Windows' Installed apps list."""

    display_name: str
    install_location: str = ""
    display_version: str = ""
    uninstall_string: str = ""
    #: ``HKCU`` or ``HKLM``.
    hive: str = ""
    #: ``64`` or ``32``.
    view: str = ""
    #: The Uninstall subkey's own name (Inno Setup's ``{<AppId>}_is1``).
    key_name: str = ""


@dataclass(frozen=True, slots=True)
class LocalInstall:
    """What this computer has of one app."""

    app_key: str
    #: ``installed`` (Uninstall key with a folder), ``portable`` (a folder
    #: beside QuillVille's), ``registered`` (the runtime knows it but no
    #: folder was found) or ``none``.
    kind: InstallKind
    folder: Path | None = None
    #: The launcher found inside :attr:`folder`; None when there is none.
    launcher: Path | None = None
    version: str = ""
    uninstall: UninstallEntry | None = None
    runtime_registered: bool = False
    #: True / False when the single-instance guard was read; None when it cannot be.
    running: bool | None = None

    @property
    def installed(self) -> bool:
        return self.kind != "none"


def _false(_path: Path) -> bool:
    return False


def _no_entries() -> Sequence[UninstallEntry]:
    return ()


def _no_registrations() -> frozenset[str]:
    return frozenset()


def _unknown(_name: str) -> bool | None:
    return None


def _no_marker(_path: Path) -> str:
    return ""


@dataclass(frozen=True, slots=True)
class LocalEnvironment:
    """Every way :mod:`.local` touches the computer, each replaceable."""

    uninstall_entries: Callable[[], Sequence[UninstallEntry]] = _no_entries
    runtime_registrations: Callable[[], frozenset[str]] = _no_registrations
    #: QuillVille's own folder; portable siblings sit beside it.
    quillville_dir: Path | None = None
    #: Whether QuillVille runs from a packaged build (else a source checkout).
    frozen: bool = False
    #: Whether QuillVille itself is the portable edition.
    portable: bool = False
    #: Where portable apps go when that is not beside QuillVille's own folder
    #: (the welcome's folder, for an installed QuillVille); None is beside it.
    portable_parent: Path | None = None
    #: The welcome's answer to "installed or portable?": True portable, False
    #: installed, None for "match QuillVille's own edition".
    default_portable: bool | None = None
    #: One app's own choice, made with Install with Installer or as Portable.
    edition_choices: Mapping[str, bool] = field(default_factory=dict)
    probe_slot: Callable[[str], bool | None] = _unknown
    probe_mutex: Callable[[str], bool | None] = _unknown
    #: :data:`_HASHED_MUTEX_PREFIXES`'s guard, by prefix.
    probe_hashed_mutex: Callable[[str], bool | None] = _unknown
    is_file: Callable[[Path], bool] = _false
    is_dir: Callable[[Path], bool] = _false
    read_version_marker: Callable[[Path], str] = _no_marker


# -- the real computer -------------------------------------------------------------


def read_uninstall_entries() -> list[UninstallEntry]:
    """Every Uninstall entry, HKCU then HKLM, 64-bit view then 32-bit. Never raises."""
    if sys.platform != "win32":
        return []
    try:
        import winreg
    except ImportError:
        return []
    entries: list[UninstallEntry] = []
    seen: set[tuple[str, str, str]] = set()
    hives = (("HKCU", winreg.HKEY_CURRENT_USER), ("HKLM", winreg.HKEY_LOCAL_MACHINE))
    views = (("64", winreg.KEY_WOW64_64KEY), ("32", winreg.KEY_WOW64_32KEY))
    for hive_name, hive in hives:
        for view_name, view in views:
            try:
                root = winreg.OpenKey(hive, _UNINSTALL_SUBKEY, 0, winreg.KEY_READ | view)
            except OSError:
                continue
            with root:
                index = 0
                while True:
                    try:
                        name = winreg.EnumKey(root, index)
                    except OSError:
                        break
                    index += 1
                    try:
                        with winreg.OpenKey(root, name) as key:
                            values = {
                                field_name: _query(winreg, key, field_name)
                                for field_name in (
                                    "DisplayName",
                                    "InstallLocation",
                                    "DisplayVersion",
                                    "UninstallString",
                                )
                            }
                    except OSError:
                        continue
                    if not values["DisplayName"]:
                        continue
                    marker = (hive_name, values["DisplayName"], values["InstallLocation"])
                    if marker in seen:
                        continue  # the same key seen through both views
                    seen.add(marker)
                    entries.append(
                        UninstallEntry(
                            display_name=values["DisplayName"],
                            install_location=values["InstallLocation"],
                            display_version=values["DisplayVersion"],
                            uninstall_string=values["UninstallString"],
                            hive=hive_name,
                            view=view_name,
                            key_name=name,
                        )
                    )
    return entries


def _query(winreg: object, key: object, name: str) -> str:
    try:
        value = winreg.QueryValueEx(key, name)[0]  # type: ignore[attr-defined]
    except OSError:
        return ""
    return str(value).strip() if value is not None else ""


def _runtime_registrations(data_dir: Path) -> frozenset[str]:
    from quill.core import runtime_refs

    try:
        return frozenset(app for apps in runtime_refs.all_refs(data_dir).values() for app in apps)
    except Exception:  # noqa: BLE001 - an unreadable file is "no registrations"
        return frozenset()


def _probe_slot(slot: str) -> bool | None:
    from quill.core.ipc import probe_primary_instance

    try:
        return probe_primary_instance(slot)
    except Exception:  # noqa: BLE001 - cannot tell is an answer
        return None


def _windows_user_name() -> str:
    import ctypes

    size = ctypes.c_ulong(257)
    buffer = ctypes.create_unicode_buffer(size.value)
    if not ctypes.windll.advapi32.GetUserNameW(buffer, ctypes.byref(size)):
        return ""
    return str(buffer.value)


def _probe_mutex(prefix: str) -> bool | None:
    """Whether the named mutex ``<prefix>-<user>`` exists, opened and closed again."""
    return _probe_named_mutex(lambda user: f"{prefix}-{user}")


def hashed_mutex_name(prefix: str, user: str) -> str:
    """``<prefix>-<first 20 hex of sha256(user)>`` (:data:`_HASHED_MUTEX_PREFIXES`)."""
    import hashlib

    return f"{prefix}-{hashlib.sha256(user.encode('utf-8')).hexdigest()[:20]}"


def _probe_hashed_mutex(prefix: str) -> bool | None:
    """Whether the mutex :func:`hashed_mutex_name` names exists, opened and closed again."""
    return _probe_named_mutex(lambda user: hashed_mutex_name(prefix, user))


def _probe_named_mutex(name_for: Callable[[str], str]) -> bool | None:
    """Whether the mutex named for this Windows user exists; None = cannot tell."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes

        user = _windows_user_name()
        if not user:
            return None
        synchronize = 0x00100000
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenMutexW(synchronize, False, name_for(user))
        if handle:
            kernel32.CloseHandle(handle)
            return True
        error = kernel32.GetLastError()
    except Exception:  # noqa: BLE001 - cannot tell is an answer
        return None
    if error == 2:  # ERROR_FILE_NOT_FOUND: nobody holds it
        return False
    if error == 5:  # ERROR_ACCESS_DENIED: it exists, held by someone
        return True
    return None


def _read_marker(folder: Path) -> str:
    from quill.core.app_version import read_marker

    return read_marker(folder)


def default_environment(data_dir: Path | None = None) -> LocalEnvironment:
    """The real computer, read lazily. *data_dir* defaults to the shared data folder."""
    from quill.core.install_edition import PORTABLE, app_root, detect

    if data_dir is None:
        from quill.core.paths import app_data_dir

        data_dir = app_data_dir()
    root = app_root()
    folder = data_dir
    return LocalEnvironment(
        uninstall_entries=read_uninstall_entries,
        runtime_registrations=lambda: _runtime_registrations(folder),
        quillville_dir=root,
        frozen=bool(getattr(sys, "frozen", False)),
        portable=root is not None and detect(root) == PORTABLE,
        probe_slot=_probe_slot,
        probe_mutex=_probe_mutex,
        probe_hashed_mutex=_probe_hashed_mutex,
        is_file=lambda path: path.is_file(),
        is_dir=lambda path: path.is_dir(),
        read_version_marker=_read_marker,
    )


def portable_home(env: LocalEnvironment) -> Path | None:
    """Where a new portable copy goes: the chosen folder, else beside QuillVille."""
    if env.portable_parent is not None:
        return env.portable_parent
    return env.quillville_dir.parent if env.quillville_dir is not None else None


def portable_homes(env: LocalEnvironment) -> tuple[Path, ...]:
    """Every folder a portable copy is looked for in: the chosen one, then beside QuillVille."""
    homes: list[Path] = []
    for home in (
        env.portable_parent,
        env.quillville_dir.parent if env.quillville_dir is not None else None,
    ):
        if home is not None and home not in homes:
            homes.append(home)
    return tuple(homes)


# -- resolution -------------------------------------------------------------------


def display_name_matches(display_name: str, wanted: str) -> bool:
    """``Quill Radio 3.0.4`` and ``Quill Radio`` match ``Quill Radio``.

    So does ``Quill Radio version 3.0.4``, Inno Setup's default display name.
    ``Quill Radio Pro`` does not: what follows the name must be a version.
    """
    name = display_name.strip().lower()
    target = wanted.strip().lower()
    if not target:
        return False
    if name == target:
        return True
    rest = name[len(target) :].lstrip() if name.startswith(target + " ") else ""
    if rest.startswith("version "):
        rest = rest[len("version ") :].lstrip()
    return bool(rest) and rest[:1].isdigit()


def find_launcher(app: AppEntry, folder: Path, env: LocalEnvironment) -> Path | None:
    """The app's launcher inside *folder* (never anywhere else), or None."""
    for name in app.launcher_names:
        candidate = folder / name
        if candidate.parent != folder:
            continue  # a name that is not bare never leaves the folder
        if env.is_file(candidate):
            return candidate
    return None


def _match_entry(app: AppEntry, entries: Iterable[UninstallEntry]) -> UninstallEntry | None:
    names = (app.uninstall_display_name, *LEGACY_DISPLAY_NAMES.get(app.key, ()))
    ordered = sorted(entries, key=lambda entry: (entry.hive != "HKCU", entry.view != "64"))
    if app.uninstall_key:
        wanted_key = app.uninstall_key.lower()
        for entry in ordered:
            if entry.key_name.lower() == wanted_key:
                return entry
    for wanted in names:
        for entry in ordered:
            if display_name_matches(entry.display_name, wanted):
                return entry
    return None


def probe_running(app: AppEntry, env: LocalEnvironment) -> bool | None:
    """Whether *app* is running, read from its single-instance guard; None = cannot tell."""
    if app.key == "quill":
        return env.probe_slot("")  # QUILL's guard is ipc's unnamed slot
    if app.ipc_slot:
        return env.probe_slot(app.ipc_slot)
    prefix = _MUTEX_PREFIXES.get(app.key)
    if prefix is not None:
        return env.probe_mutex(prefix)
    hashed = _HASHED_MUTEX_PREFIXES.get(app.key)
    if hashed is not None:
        return env.probe_hashed_mutex(hashed)
    return None


def resolve_local(
    app: AppEntry,
    env: LocalEnvironment,
    *,
    entries: Sequence[UninstallEntry] | None = None,
    registrations: frozenset[str] | None = None,
) -> LocalInstall:
    """Everything this computer has of *app* (section 5). Never raises.

    Pass *entries* and *registrations* when resolving many apps so the
    registry and the runtime file are read once (:func:`resolve_all`).
    """
    try:
        return _resolve(app, env, entries, registrations)
    except Exception:  # noqa: BLE001 - one odd entry must not hide every app
        return LocalInstall(app.key, "none")


def _resolve(
    app: AppEntry,
    env: LocalEnvironment,
    entries: Sequence[UninstallEntry] | None,
    registrations: frozenset[str] | None,
) -> LocalInstall:
    all_entries = list(env.uninstall_entries() if entries is None else entries)
    registered_ids = env.runtime_registrations() if registrations is None else registrations
    registered = app.key in registered_ids
    running = probe_running(app, env)

    entry = _match_entry(app, all_entries)
    if entry is not None and entry.install_location:
        folder = Path(entry.install_location)
        # The marker first: it carries the build, which DisplayVersion never does.
        version = env.read_version_marker(folder) or entry.display_version
        return LocalInstall(
            app.key,
            "installed",
            folder=folder,
            launcher=find_launcher(app, folder, env),
            version=version,
            uninstall=entry,
            runtime_registered=registered,
            running=running,
        )

    if registered:
        for other in all_entries:
            if not other.install_location:
                continue
            folder = Path(other.install_location)
            launcher = find_launcher(app, folder, env)
            if launcher is not None:
                version = env.read_version_marker(folder) or other.display_version
                return LocalInstall(
                    app.key,
                    "installed",
                    folder=folder,
                    launcher=launcher,
                    version=version,
                    uninstall=other,
                    runtime_registered=True,
                    running=running,
                )

    for home in portable_homes(env):
        sibling = home / app.portable_dir
        if env.is_dir(sibling):
            launcher = find_launcher(app, sibling, env)
            if launcher is not None:
                return LocalInstall(
                    app.key,
                    "portable",
                    folder=sibling,
                    launcher=launcher,
                    version=env.read_version_marker(sibling),
                    runtime_registered=registered,
                    running=running,
                )

    if registered or entry is not None:
        return LocalInstall(
            app.key,
            "registered",
            version=entry.display_version if entry is not None else "",
            uninstall=entry,
            runtime_registered=registered,
            running=running,
        )
    return LocalInstall(app.key, "none", running=running)


def resolve_all(apps: Iterable[AppEntry], env: LocalEnvironment) -> dict[str, LocalInstall]:
    """:func:`resolve_local` for every app, reading the registry and runtime once."""
    try:
        entries = list(env.uninstall_entries())
    except Exception:  # noqa: BLE001 - no registry is no installs, not a crash
        entries = []
    try:
        registrations = env.runtime_registrations()
    except Exception:  # noqa: BLE001
        registrations = frozenset()
    return {
        app.key: resolve_local(app, env, entries=entries, registrations=registrations)
        for app in apps
    }
