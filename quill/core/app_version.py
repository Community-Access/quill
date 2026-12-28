"""Which version of an app is installed -- asked of the installer, not the runtime.

Every QuillVille installer ships the shared QuillVille Runtime, and the runtime
carries one frozen copy of every app's code, version constants included. So the
constant an app is running with says which runtime is on the machine, not which
app installer ran -- and on 2026-09-29 those disagreed: a runtime from Quill
Radio 3.0.3 made an installed QUILL Lite 1.0.0 call itself 1.1.0, and Check for
Updates then never offered the real 1.1.0.

So each installer writes the version it installed into the app's own folder
(``quill-app-version.ini``, section ``[app]``, key ``version``), and this module
reads it back. The installed version is what Check for Updates compares and what
About reports; the runtime's code version is shown beside it only when the two
differ, which is exactly what support needs to see.

**Where the marker actually is** is the whole trick, and the first version of
this module got it wrong (fixed 2026-09-30, before Quill Radio 3.1.1 shipped it).
The installer writes it into ``{app}`` -- ``C:\\Program Files\\Quill Radio``,
beside ``QuillRadio.exe`` -- but ``install_edition.app_root()`` answers
``QUILL_APP_ROOT``, which on a shared-runtime install is the *runtime's* folder
in ``%LOCALAPPDATA%\\QuillVille\\Runtime``. Looking only there found no marker on
any installed copy, so every one of them fell back to the runtime's constant:
precisely the bug this module exists to prevent, shipped inside the fix for it.
So the search is :func:`quill.core.app_folders.app_folders` -- the launcher's own
folder (``QUILL_LAUNCHER_DIR``) first, then the running interpreter's -- and
``app_root()`` last. That is the same lookup ``app_folders`` was written for when
Help > User Guide could not find the documents its installer had put beside the
program.

A portable copy and a source checkout have no marker: they carry their own code,
so the code's constant is the truth there and is what this returns.

**Build numbers (2026-10).** The installer also writes
``[app] version_build=3.2.0+12`` -- a *separate* key, not ``version=3.2.0+12``,
because the marker is read by every runtime on the machine, including older
ones whose reader rejects anything but a plain version and would then fall back
to their own constant: the very bug above. It repeats the version rather than
holding the bare build because Inno's ``[INI]`` never deletes a key an older
installer does not write: reinstalling 3.1.1 over 3.2.0 build 12 leaves
``version_build=3.2.0+12`` behind, and a key that names its own version is one
:func:`read_marker` can see is stale and ignore. Check for Updates compares
``3.2.0+12``; :func:`describe_version` says it the way a person hears it,
``3.2.0 (build 12)``. A marker with no build (every install made before build
numbers) is build 0, never the code's build: the code is the runtime's, not the
installer's.

**Each app reports its own copy (2026-12-23).** Until then GATE-SIBVER kept
the constant safe to fall back on, by refusing any build whose runtime carried
a sibling ahead of its release; that blocked every app's release on every
other app's version number. It no longer does, so the constant a runtime
carries for *another* app may now be ahead of anything published, and every
site that reports or compares an app's own version must come through here
(``tests/unit/core/test_app_version_sites.py`` fails on a site that reads the
constant directly). The resolution order:

1. the marker in the app's own folder (above), when present and valid;
2. for an installed copy the launcher started (``QUILL_LAUNCHER_DIR``) that
   has no marker -- an install made before its installer wrote one -- the
   ``DisplayVersion`` its Inno Setup Uninstall key records for that folder;
3. else the ``ProductVersion`` and ``FileVersion`` compiled into that
   launcher (``scripts/build_native_launcher.py`` stamps the app's own
   version and build into it when the app's own release is built);
4. only then the code's constant -- a dev run, a test, or a copy with none
   of the three.

Steps 2 and 3 can never be ahead of what was published for the app: both
were written by the build that released the copy on disk, and both say no
build number, so a release of the same version with a build is still offered
(build 0 is below build 1). Each is read once per folder.

wx-free and side-effect free: it only reads.
"""

from __future__ import annotations

import configparser
import os
import re
import sys
from functools import lru_cache
from pathlib import Path

from quill.core.app_folders import app_folders
from quill.core.install_edition import app_root

__all__ = [
    "MARKER_NAME",
    "describe_version",
    "folder_version",
    "full_version",
    "installed_version",
    "launcher_file_version",
    "marker_roots",
    "read_marker",
    "read_marker_value",
    "registry_version",
    "runtime_slot",
    "write_marker",
]

MARKER_NAME = "quill-app-version.ini"
_VERSION_RE = re.compile(r"^\d+(?:\.\d+){1,3}(?:[-.][0-9A-Za-z.]+)?(?:\+[0-9A-Za-z.]+)?$")


def full_version(version: str, build: int | str | None = 0) -> str:
    """An app's version constant and its build constant as one version:
    ``full_version("3.2.0", 1)`` is ``3.2.0+1``. Build 0 leaves it bare."""
    from quill.core.versioning import with_build

    return with_build(version, build)


def read_marker(root: Path | None) -> str:
    """The version the installer recorded in *root*, with its build
    (``3.2.0+12``), or "" when there is none."""
    if root is None:
        return ""
    path = root / MARKER_NAME
    parser = configparser.ConfigParser()
    try:
        if not parser.read(path, encoding="utf-8"):
            return ""
    except (OSError, configparser.Error, UnicodeDecodeError):
        return ""
    value = parser.get("app", "version", fallback="").strip()
    if not _VERSION_RE.match(value):
        return ""
    built = parser.get("app", "version_build", fallback="").strip()
    number, plus, build = built.partition("+")
    if plus and number == value.partition("+")[0] and build.isdigit():
        return full_version(number, build)
    return value


def write_marker(root: Path, version: str) -> None:
    """Write the marker :func:`read_marker` reads, for a copy whose own build has none
    (QuillVille, after unpacking an app released from its own repository)."""
    (root / MARKER_NAME).write_text(f"[app]\nversion = {version}\n", encoding="utf-8")


def read_marker_value(root: Path | None, section: str, key: str) -> str:
    """Any other value the installer recorded: ``[app] channel=``, ``[runtime] slot=``.

    The installer writes the channel the install was made for and the runtime
    slot it put the runtime in (release channels, plan 6.5). "" when absent.
    """
    if root is None:
        return ""
    parser = configparser.ConfigParser()
    try:
        if not parser.read(root / MARKER_NAME, encoding="utf-8"):
            return ""
    except (OSError, configparser.Error, UnicodeDecodeError):
        return ""
    return parser.get(section, key, fallback="").strip()


def runtime_slot(root: Path | None = None) -> str:
    """The shared-runtime slot this install runs from (``3.13``, ``3.13-beta``), or ""."""
    roots = [root] if root is not None else marker_roots()
    for candidate in roots:
        slot = read_marker_value(candidate, "runtime", "slot")
        if slot:
            return slot
    return ""


def marker_roots() -> list[Path]:
    """Every folder the installer's marker could be in, most specific first.

    The launcher's own folder is where an installer puts it; the running
    interpreter's folder covers a portable bundle and a single-app frozen
    build; ``app_root()`` is last, and on a shared-runtime install is the
    runtime's folder, which is exactly the folder the marker is *not* in.
    """
    roots = list(app_folders())
    root = app_root()
    if root is not None and root not in roots:
        roots.append(root)
    return roots


def _valid(version: str) -> str:
    version = version.strip()
    return version if _VERSION_RE.match(version) else ""


def _same_folder(a: str | Path, b: Path) -> bool:
    try:
        return os.path.normcase(os.path.abspath(str(a).rstrip("\\/"))) == os.path.normcase(
            os.path.abspath(str(b).rstrip("\\/"))
        )
    except (OSError, ValueError):
        return False


@lru_cache(maxsize=32)
def registry_version(folder: Path) -> str:
    """The ``DisplayVersion`` of the Uninstall entry installed into *folder*, or "".

    Every family installer is Inno Setup, which records the folder as
    ``Inno Setup: App Path`` (and ``InstallLocation``) and the version it
    installed as ``DisplayVersion``. Read-only; "" off Windows.
    """
    if sys.platform != "win32":
        return ""
    try:
        import winreg
    except ImportError:
        return ""
    subkey = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            try:
                root = winreg.OpenKey(hive, subkey, 0, winreg.KEY_READ | view)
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
                            where = [
                                _registry_text(winreg, key, field)
                                for field in ("Inno Setup: App Path", "InstallLocation")
                            ]
                            if not any(w and _same_folder(w, folder) for w in where):
                                continue
                            version = _valid(_registry_text(winreg, key, "DisplayVersion"))
                    except OSError:
                        continue
                    if version:
                        return version
    return ""


def _registry_text(winreg: object, key: object, name: str) -> str:
    try:
        value = winreg.QueryValueEx(key, name)[0]  # type: ignore[attr-defined]
    except OSError:
        return ""
    return str(value).strip() if value is not None else ""


@lru_cache(maxsize=32)
def launcher_file_version(exe: Path) -> str:
    """The app version compiled into the native launcher *exe*, with its build, or "".

    ``ProductVersion`` is the app's version (``3.2.0``) and ``FileVersion``
    its four-part file version (``3.2.0.12``, whose last part is the build).
    """
    if sys.platform != "win32":
        return ""
    try:
        product, file_version = _version_strings(exe)
    except Exception:  # noqa: BLE001 - an unreadable resource is no version
        return ""
    version = _valid(product)
    if not version:
        return ""
    parts = file_version.strip().split(".")
    if len(parts) == 4 and all(p.isdigit() for p in parts):
        if ".".join(parts[:3]) == version.partition("+")[0] and int(parts[3]):
            return full_version(version, parts[3])
    return version


def _version_strings(exe: Path) -> tuple[str, str]:
    """(ProductVersion, FileVersion) from *exe*'s VERSIONINFO, through version.dll."""
    import ctypes
    from ctypes import wintypes

    dll = ctypes.WinDLL("version")
    size = dll.GetFileVersionInfoSizeW(str(exe), None)
    if not size:
        return "", ""
    buffer = ctypes.create_string_buffer(size)
    if not dll.GetFileVersionInfoW(str(exe), 0, size, buffer):
        return "", ""
    pointer = ctypes.c_void_p()
    length = wintypes.UINT()
    dll.VerQueryValueW.argtypes = [
        ctypes.c_void_p,
        wintypes.LPCWSTR,
        ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(wintypes.UINT),
    ]
    translations = ["040904E4", "040904B0"]
    if (
        dll.VerQueryValueW(
            buffer, "\\VarFileInfo\\Translation", ctypes.byref(pointer), ctypes.byref(length)
        )
        and length.value >= 4
    ):
        words = ctypes.cast(pointer, ctypes.POINTER(ctypes.c_ushort))
        translations.insert(0, f"{words[0]:04X}{words[1]:04X}")

    def text(block: str, name: str) -> str:
        if (
            dll.VerQueryValueW(
                buffer,
                f"\\StringFileInfo\\{block}\\{name}",
                ctypes.byref(pointer),
                ctypes.byref(length),
            )
            and length.value
        ):
            return ctypes.wstring_at(pointer, length.value).rstrip("\x00")
        return ""

    for block in translations:
        product = text(block, "ProductVersion")
        if product:
            return product, text(block, "FileVersion")
    return "", ""


def folder_version(folder: Path | None, launcher: Path | None = None) -> str:
    """What an installed or unpacked copy in *folder* says it is, or "".

    The marker; else the Uninstall entry for that folder; else *launcher*'s
    compiled version. Never the running code's constant: that is the caller's
    last resort, and :func:`installed_version`'s.
    """
    if folder is None:
        return ""
    return (
        read_marker(folder)
        or registry_version(folder)
        or (launcher_file_version(launcher) if launcher is not None else "")
    )


def _launcher() -> tuple[Path | None, Path | None]:
    """The folder and exe of this app's own native launcher, if any.

    Through :func:`quill.core.app_folders.own_launcher_dir`, so a folder
    inherited from the sibling that started this app (a build shipped before
    2026-12-27 passes its own along) is never read as this app's version.
    """
    from quill.core.app_folders import own_launcher_dir

    launcher_dir = own_launcher_dir()
    if launcher_dir is None:
        return None, None
    folder = str(launcher_dir)
    try:
        from quill.core.self_update import launcher_exe

        exe = launcher_exe()
    except Exception:  # noqa: BLE001 - no launcher is an answer
        exe = None
    return Path(folder), exe


def installed_version(code_version: str, root: Path | None = None, *, build: int = 0) -> str:
    """The installed app's version: the installer's marker, else *code_version*
    (as build *build*, the app's build constant).

    *root* searches that one folder and nothing else (tests, and any caller that
    already knows where to look). Left out, every folder
    :func:`marker_roots` names is tried in order, and then, for a copy the
    native launcher started, its Uninstall entry and the launcher's own
    version (the module docstring's steps 2 and 3).
    """
    code = full_version(code_version, build)
    if root is not None:
        return read_marker(root) or code
    for candidate in marker_roots():
        marker = read_marker(candidate)
        if marker:
            return marker
    folder, exe = _launcher()
    if folder is not None:
        older = registry_version(folder) or (launcher_file_version(exe) if exe is not None else "")
        if older:
            return older
    return code


def describe_version(code_version: str, root: Path | None = None, *, build: int = 0) -> str:
    """The version as About shows it -- ``3.2.0 (build 12)`` -- plus the
    runtime's code version when a different installer's runtime is what is
    running.

    A marker with no build (an installer from before build numbers) beside code
    of the same number is not a mismatch worth a sentence: it is the same
    release, and the marker simply predates the build key.
    """
    from quill.core.versioning import ReleaseVersion, display_version

    code = full_version(code_version, build)
    installed = installed_version(code_version, root, build=build)
    if installed == code:
        return display_version(installed)
    mine, theirs = ReleaseVersion.try_parse(installed), ReleaseVersion.try_parse(code)
    if mine is not None and theirs is not None and not mine.build and mine.same_number(theirs):
        return display_version(installed)
    return f"{display_version(installed)} (running shared runtime code {display_version(code)})"
