"""Launch a sibling QUILL app in its own window and process.

QUILL, Quill Radio, and Quill Weather are separate apps that can reach each
other: Radio can open Weather, Weather can open Radio, and QUILL can open either
-- each in its own window, with its own system-tray icon. Because every app is a
single-instance (``core.ipc``), launching one that is already running simply
brings it to the front instead of opening a second copy.

``build_launch_argv`` is the pure, tested piece: from source it runs
``python -m quill.apps.<app>``; a frozen build runs the sibling's own ``.exe``
sitting next to the current one (and reports it cannot when that exe is not
installed, so the caller can say so instead of failing silently).
``launch_app`` is the thin, best-effort spawn -- detached so the child outlives
the launcher, and never raising.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Sequence
from pathlib import Path

from quill.core.release_catalog import PRODUCTS

#: app key -> (module for ``-m`` from source, candidate frozen exe basenames).
_APPS: dict[str, tuple[str, tuple[str, ...]]] = {
    "quill": ("quill", ("QUILL.exe", "Quill.exe", "quill.exe")),
    "quilllite": ("quill.apps.lite", ("QuillLite.exe",)),
    "radio": ("quill.apps.radio", ("QuillRadio.exe", "Quill Radio.exe")),
    "weather": ("quill.apps.weather", ("QuillWeather.exe", "Quill Weather.exe")),
    "cast": ("quill.apps.podcasts", ("QuillCast.exe", "QUILLCast.exe", "Quill Cast.exe")),
    # The display rename does not rename the installed launcher.
    "studio": (
        "quill.apps.studio",
        ("QuillAudioStudio.exe", "QuillStudio.exe", "Quill Studio.exe"),
    ),
    "converter": (
        "quill.apps.converter",
        ("QuillConverter.exe", "Quill Converter.exe"),
    ),
    # QuillPlayer.exe since the 2.0 rename; the old names stay as aliases.
    "player": (
        "quill.apps.player",
        ("QuillPlayer.exe", "QuillMediaPlayer.exe", "Quill Media Player.exe"),
    ),
    "inkwell": ("quill.apps.inkwell", ("QuillInkwell.exe", "Quill Inkwell.exe")),
    "transcribe": ("quill.apps.transcribe", ("QuillTranscribe.exe", "QUILL Transcribe.exe")),
    # The family's own app, which installs and opens all of the above.
    "quillville": ("quill.apps.quillville", ("QuillVille.exe",)),
}

#: app key -> the folder name each app's portable bundle unpacks to. Portable
#: siblings live as adjacent folders under a shared parent (…/QuillRadio/,
#: …/QuillWeather/), so a sibling's exe is found one level over, not only in the
#: current app's own folder. Installed builds usually co-locate, so both the
#: same-folder and the adjacent-folder layouts are searched.
_PORTABLE_DIRNAMES: dict[str, str] = {
    "quill": "QUILL",
    "quilllite": "QuillLite",
    "radio": "QuillRadio",
    "weather": "QuillWeather",
    "cast": "QuillCast",
    "studio": "QuillAudioStudio",
    "converter": "QuillConverter",
    "player": "QuillPlayer",
    "inkwell": "QuillInkwell",
    "transcribe": "QuillTranscribe",
    "quillville": "QuillVille",
}

_PORTABLE_DIR_ALIASES: dict[str, tuple[str, ...]] = {"studio": ("QuillStudio",)}


def portable_sibling_dirname(app_key: str) -> str | None:
    """The adjacent folder name a portable ``app_key`` bundle unpacks to."""
    return _PORTABLE_DIRNAMES.get(app_key)


#: Friendly names, for menu labels and announcements.
APP_NAMES: dict[str, str] = {
    item.key: item.name for item in PRODUCTS if item.key in _APPS and item.key != "quilllite"
}


def app_name(app_key: str) -> str:
    return APP_NAMES.get(app_key, app_key)


#: Apps that may be surfaced (launched/advertised) in a public 1.0.0 build. Quill
#: Cast, Audio Studio, the Media Player, and QuillBeacon are built
#: but gated for now -- add a key here when it ships publicly. This is the single
#: source of truth every launcher/menu should gate on (via :func:`is_app_released`).
#: Quill Inkwell ships in 1.0.0: it is the system-wide half of the editor's own
#: abbreviation expansion, sharing one library with it, so gating it would leave
#: that feature visibly half-present.
#: Quill Converter ships on 2026-09-27 (1.0.0), with its own installer and portable zip.
#: QUILL Transcribe ships on 2026-11-01 (1.0.0), with its own installer and
#: portable zip (Jeff, 2026-10-16). It is the system-wide half of dictation, as
#: Inkwell is of abbreviation expansion. Releasing it shows Edit > Dictate Here
#: (Ctrl+F11) in public Quill Cast and Quill Radio builds (only QUILL Transcribe
#: answers it, so ``dictate_here_ui`` hid it until now), and lists it in the
#: companion-install offer. (The QuillVille menu and the trays' "Open <app>"
#: rows, which listed every released app, were removed on 2026-12-01.)
#:
#: This is the *editor's* gate on family features, not QuillVille's list. It
#: used to be read off a hand-set ``released`` flag in
#: :data:`quill.core.release_catalog.PRODUCTS`; that flag is gone (owner
#: decision 2026-12-23, ``qv.md``): whether an app is offered in QuillVille is
#: now read from its signs (:mod:`quill.core.quillville.signs`), and this set
#: keeps exactly the public features the owner released, by name. Changing it
#: is a decision about what QUILL shows, made here and in
#: ``tests/unit/core/test_app_gating.py``.
RELEASED_APPS: frozenset[str] = frozenset({
    "converter",
    "inkwell",
    "quill",
    "radio",
    "transcribe",
    "weather",
})


def is_dev_build() -> bool:
    """Whether this is a developer/admin build (``QUILL_DEV_BUILD=1``).

    The single source of truth for the release gate: gated companion apps
    (:func:`is_app_released`) and unreleased editor features
    (``feature_catalog.FeatureDefinition.released``) both ask this one question,
    so a developer build reveals all of them and a public build reveals none.

    Deliberately reads the environment on every call rather than caching at
    import time, and deliberately *not* ``paths._DEV_BUILD`` (which the test
    suite forces True session-wide for data-directory isolation).
    """
    return os.environ.get("QUILL_DEV_BUILD") == "1"


def is_app_released(app_key: str) -> bool:
    """Whether ``app_key`` may be surfaced in this build.

    True for a publicly-released app always, and for *every* app in a
    developer/admin build (``QUILL_DEV_BUILD=1``) so internal builds can still
    reach the gated apps. The one gate every launcher, menu, shell verb, and
    download offer checks.
    """
    return app_key in RELEASED_APPS or is_dev_build()


def build_launch_argv(app_key: str) -> list[str] | None:
    """The argv that launches sibling ``app_key`` in its own process, or None
    when it cannot be launched (unknown key, or a frozen build whose sibling
    ``.exe`` is not installed next to this one)."""
    entry = _APPS.get(app_key)
    if entry is None:
        return None
    module, exe_names = entry
    from quill.core.app_command import is_generic_interpreter

    if is_generic_interpreter(sys.executable):
        launcher = _sibling_launcher(app_key, module, exe_names)
        if launcher is not None:
            return [str(launcher)]
    if getattr(sys, "frozen", False) and is_generic_interpreter(sys.executable):
        # Every QuillVille app shares one runtime: a sibling is the same
        # interpreter with a different module (2026-09-27; searching for a
        # sibling .exe beside the runtime found nothing).
        return [sys.executable, "-m", module]
    if getattr(sys, "frozen", False):
        here = Path(sys.executable).resolve().parent
        # 1) Same folder as the current app (co-located / shared-folder install).
        # 2) An adjacent folder under the shared parent (the portable layout,
        #    …/QuillRadio/ next to …/QuillWeather/).
        search_dirs = [here]
        sibling_dir = _PORTABLE_DIRNAMES.get(app_key)
        if sibling_dir:
            search_dirs.append(here.parent / sibling_dir)
        search_dirs.extend(here.parent / name for name in _PORTABLE_DIR_ALIASES.get(app_key, ()))
        for folder in search_dirs:
            for name in exe_names:
                candidate = folder / name
                if candidate.exists():
                    return [str(candidate)]
        if app_key == "quilllite":
            from quill.core.runtime_apps import RUNTIME_APPS, installed_launcher

            lite = next((app for app in RUNTIME_APPS if app.ref_id == "quilllite"), None)
            if lite is not None:
                found = installed_launcher(lite)
                if found is not None:
                    return [str(found)]
        return None  # sibling app is not installed alongside this one
    return [sys.executable, "-m", module]


def _sibling_launcher(app_key: str, module: str, exe_names: tuple[str, ...]) -> Path | None:
    """The sibling's own native launcher, when this app was started by one.

    Only a packaged app has a launcher (it exports ``QUILL_LAUNCHER_DIR``); a
    dev run does not, and keeps ``python -m``. Started through its launcher the
    sibling learns its *own* folder -- its documents, its installed version --
    where ``<runtime> -m <module>`` left it with none, or until 4.0.1 with the
    caller's: Quill Radio opened from QUILL Cast looked in Cast's folder for its
    changelog and version file (2026-12-27).

    Looked for beside this app's launcher, in the portable layout's adjacent
    folder, then where Windows says the sibling is installed.
    """
    launcher_dir = (os.environ.get("QUILL_LAUNCHER_DIR") or "").strip()
    if not launcher_dir:
        return None
    here = Path(launcher_dir)
    folders = [here]
    sibling_dir = _PORTABLE_DIRNAMES.get(app_key)
    if sibling_dir:
        folders.append(here.parent / sibling_dir)
    folders.extend(here.parent / name for name in _PORTABLE_DIR_ALIASES.get(app_key, ()))
    try:
        for folder in folders:
            for name in exe_names:
                candidate = folder / name
                if candidate.is_file():
                    return candidate
        from quill.core.runtime_apps import app_for_module, installed_launcher

        runtime_app = app_for_module(module)
        return installed_launcher(runtime_app) if runtime_app is not None else None
    except OSError:
        return None


#: Variables this app's own launcher set for *this* process that must not reach
#: a sibling. ``PYTHONFAULTHANDLER=1`` is set by the native launcher, which gives
#: its child a log to write to; a sibling started from here is detached with no
#: stderr at all, and with nowhere to write the interpreter refuses to start
#: (exit 1, before any QUILL code). That is why Open Quill Radio from Quill
#: Weather's tray (since removed) did nothing (2026-12-01). The ``QUILL_PRODUCT_*`` names are this
#: app's identity, not the sibling's. ``QUILL_LAUNCHER_DIR`` is this app's
#: folder: inherited, the sibling looked there for its own documents and
#: version file, so Quill Radio opened from QUILL Cast opened Cast's
#: changelog as its own What's New, or none at all (2026-12-27). A sibling's
#: own launcher sets it again for itself.
_NOT_INHERITED: tuple[str, ...] = (
    "QUILL_LAUNCHER_DIR",
    "PYTHONFAULTHANDLER",
    "QUILL_PRODUCT_NAME",
    "QUILL_PRODUCT_DISPLAY",
    "QUILL_PRODUCT_VERSION",
)


def sibling_environment(base: dict[str, str] | None = None) -> dict[str, str]:
    """The environment a sibling app starts with: this one's, minus what was ours."""
    env = dict(os.environ if base is None else base)
    for name in _NOT_INHERITED:
        env.pop(name, None)
    return env


def launch_app(app_key: str, *, extra_args: tuple[str, ...] = ()) -> bool:
    """Spawn sibling ``app_key`` detached (best-effort). True if a launch was
    started, False when it could not be (see :func:`build_launch_argv`). Never
    raises -- a failed launch must not disturb the app the user is in."""
    argv = build_launch_argv(app_key)
    if argv is None:
        return False
    argv = [*argv, *extra_args]
    return launch_argv(argv)


def launch_argv(argv: Sequence[str]) -> bool:
    """Spawn an already-built trusted argv through the shared Windows policy.

    Unlike a raw :mod:`subprocess.Popen` call, this preserves one argument for
    each literal path (including spaces and Unicode), detaches the child,
    strips launcher-only environment values, and reports launch failure.
    """
    if not argv:
        return False
    arg_list = [str(part) for part in argv]
    import subprocess

    try:
        creationflags = 0
        if sys.platform.startswith("win"):
            # Detach so the child keeps running if the launcher exits, and give
            # it its own process group (no shared console window).
            creationflags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
                subprocess, "CREATE_NEW_PROCESS_GROUP", 0
            )
        subprocess.Popen(  # noqa: S603
            arg_list, close_fds=True, creationflags=creationflags, env=sibling_environment()
        )
        return True
    except Exception:  # noqa: BLE001 - a launch failure never disrupts the caller
        return False
