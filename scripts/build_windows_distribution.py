"""Build a Windows distribution of Quill.

Outputs under ``dist/windows/`` (the offline edition defaults to
``dist/windows-offline/`` so both can coexist):

* ``portable/`` — the runnable bundle (launcher, manifest, README, the
  Quill package source, and optionally an embedded Python runtime with
  all required wheels pre-installed).
* ``installer/quill.iss`` — an Inno Setup script that turns the portable
  bundle into a polished Windows installer (per-user by default, Start
  Menu shortcut, optional Desktop shortcut, optional Open-With entries,
  proper Add/Remove Programs metadata).

The ``--bundle-python`` flag downloads the official Windows embeddable
Python distribution and pre-installs ``wxPython`` and ``pyttsx3`` into
it, so end users do **not** need to install Python or pip themselves.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import textwrap
import tomllib
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

from quill.core.shell_verbs import ShellVerb, default_shell_verbs
from quill.core.storage import write_json_atomic
from quill.core.windows_editor import QUILL as QUILL_EDITOR

# Product-name fallback. The canonical source is build/version.toml; this
# constant from quill.branding is the safety default when the TOML is
# absent or missing the ``product_name`` field.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from quill.branding import APP_COPYRIGHT, APP_DISPLAY_NAME, APP_ORGANIZATION  # noqa: E402

# Architecture note: all bundled binaries below are amd64/x86_64.  The Inno
# Setup script uses ArchitecturesAllowed=x64compatible, which covers both
# genuine x64 hardware and ARM64 Windows (Snapdragon / Surface Pro X), where
# Windows runs x64 binaries under hardware emulation transparently.  Native
# ARM64 builds are not produced because none of the three speech engines
# (DECtalk, Piper, eSpeak-NG) ship ARM64 Windows binaries.  Revisit when any
# of them do: Python (embed-arm64.zip), Pandoc, and Node all have arm64 assets.

# A contributor's local dev-tool caches (mypy/pytest/ruff, stray bytecode)
# must never leak into a shipped build -- they're sizable, irrelevant to end
# users, and only present because *this* machine happened to run those tools.
_DEV_CACHE_IGNORE = shutil.ignore_patterns(
    "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache"
)


#: The retired bug-report credential (feedback is email-only since 2026-09-26).
#: It is gitignored, so a copy left by an older build can sit unseen in a
#: checkout; the quill/ copy below must never carry it into a distributable.
_RETIRED_CREDENTIAL_IGNORE = shutil.ignore_patterns("_feedback_token.py", "_feedback_token.*.pyc")


def _quill_copy_ignore(directory: str, names: list[str]) -> set[str]:
    """copytree ignore for the quill/ package: dev caches plus the retired token."""
    return set(_DEV_CACHE_IGNORE(directory, names)) | set(
        _RETIRED_CREDENTIAL_IGNORE(directory, names)
    )


def _assert_no_retired_credential(target_dir: Path) -> None:
    """Refuse to ship a distributable carrying ``_feedback_token.py`` or feedback_hub.

    No QuillVille build may bundle the old GitHub bug-report token or the
    package that used it (owner decision, 2026-09-26). The copy above already
    skips a stale token file; this walks the finished runtime so a
    ``feedback_hub`` left installed in the build interpreter fails the build
    too, instead of shipping silently.
    """
    try:
        from scripts.check_no_credentials import find_forbidden
    except ImportError:  # run as a script: scripts/ itself is on sys.path
        from check_no_credentials import find_forbidden  # type: ignore[no-redef]

    offenders = find_forbidden(target_dir)
    if offenders:
        raise RuntimeError(
            "The distributable carries the retired bug-report credential: "
            + ", ".join(offenders)
            + ". Delete quill/_feedback_token.py from the checkout and uninstall "
            "feedback-hub from the build interpreter, then rebuild."
        )


# Pinned Windows embeddable Python. Bumping these values is the only
# thing needed to ship on a new Python point release.
EMBEDDED_PYTHON_VERSION = "3.14.8"
EMBEDDED_PYTHON_URL = (
    f"https://www.python.org/ftp/python/{EMBEDDED_PYTHON_VERSION}/"
    f"python-{EMBEDDED_PYTHON_VERSION}-embed-amd64.zip"
)
# SHA-256 of the official embeddable zip. If python.org rotates the file
# the build will fail loudly rather than ship an unverified runtime.
EMBEDDED_PYTHON_SHA256 = "a93abe456ab01bd96d7a085b3cdb6566b3063f4241360d114142fbdb07f0a310"

# Pinned Pandoc Windows release. _download_and_stage_pandoc() downloads exactly
# this, verified by hash; never an unpinned "latest" (#4704 Row 32).
PANDOC_PINNED_VERSION = "3.10"
PANDOC_PINNED_URL = (
    "https://github.com/jgm/pandoc/releases/download/3.10/pandoc-3.10-windows-x86_64.zip"
)
PANDOC_PINNED_SHA256 = "bb808d00fd58762299d64582a9b4c3e4b106cd929e62c5f19bcdcb496f1e54ae"

# Pinned eSpeak-NG Windows release, verified by hash.
ESPEAK_PINNED_VERSION = "1.52.0"
ESPEAK_PINNED_URL = "https://github.com/espeak-ng/espeak-ng/releases/download/1.52.0/espeak-ng.msi"
ESPEAK_PINNED_SHA256 = "7f673c709ea5dd579d3b5ebb98688cc575328a6ab7438d2bc405b88cedaeafb9"

# Piper is no longer bundled by the installer (PRD 10.2.x footprint unbundle):
# fresh installs download the engine + voice on demand from the Voice Picker, so
# there is no build-time Piper staging and no pinned Piper release to track here.

# Pinned whisper.cpp Windows release. _download_and_stage_whisper() downloads
# exactly this, verified by hash; never an unpinned "latest" (#4704 Row 32).
# The plain CPU x64 zip ships whisper-cli.exe (under Release/) alongside its
# whisper.dll / ggml*.dll dependencies -- the offline speech engine (#617, #742).
# whisper.cpp is the DEFAULT offline transcription/dictation provider, so unlike
# the other speech engines it MUST ship: the build raises rather than producing
# an installer whose selected "speechwhisper" component has no payload.
WHISPERCPP_PINNED_URL = (
    "https://github.com/ggml-org/whisper.cpp/releases/download/v1.9.1/whisper-bin-x64.zip"
)
WHISPERCPP_PINNED_SHA256 = "7d8be46ecd31828e1eb7a2ecdd0d6b314feafd82163038ab6092594b0a063539"

# Kokoro neural-TTS model + voices. Always STAGED into the portable bundle under
# kokoro-models/, but the INSTALLER gates the copy behind the optional
# "speechkokoro" component (Types: full custom) -- so Full installs still ship it
# while Custom installs can drop ~120 MB; the generic ..\portable\* copy excludes
# kokoro-models\* to avoid installing it unconditionally. The runtime resolves
# {app}\kokoro-models (quill.core.read_aloud._bundled_kokoro_model_dir) and, when
# skipped, downloads on demand to %APPDATA%\Quill\kokoro-models, which it prefers
# over the bundled copy (default_kokoro_model_dir). The filenames mirror
# KOKORO_ONNX_MODEL_FILENAME / KOKORO_ONNX_VOICES_FILENAME in read_aloud.py; keep
# them in sync. _stage_kokoro downloads + SHA-256 verifies these unless a local
# --kokoro-dir is provided.
KOKORO_MODEL_FILENAME = "kokoro-v1.0.int8.onnx"
KOKORO_VOICES_FILENAME = "voices-v1.0.bin"
KOKORO_MODEL_URL = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/download/"
    "model-files-v1.0/kokoro-v1.0.int8.onnx"
)
KOKORO_MODEL_SHA256 = "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb"
KOKORO_VOICES_URL = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"
)
KOKORO_VOICES_SHA256 = "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"

# Pip package trees for every on-demand engine engine_install.py can install.
# Each is `pip download`ed into portable/wheels/<name>/ under --bundle-offline
# using the same embedded Python that will later `pip install --no-index` from
# them at runtime (see _stage_pip_wheelhouse and
# engine_install._bundled_wheelhouse_dir), so the wheel tags always match and
# the Offline Edition never needs PyPI for any of these. Kept in sync with the
# matching _*_REQUIREMENTS tuples in quill.core.speech.engine_install and the
# pyproject extras.
# kokoro-onnx resolves from the patched wheel in vendor/wheels on 3.14 (every
# PyPI release caps Requires-Python <3.14); see _stage_patched_wheels.
KOKORO_WHEELHOUSE_REQUIREMENTS = ("kokoro-onnx>=0.6.1", "soundfile>=0.14.0")
FASTER_WHISPER_WHEELHOUSE_REQUIREMENTS = ("faster-whisper>=1.0", "huggingface_hub>=0.20")
VOSK_WHEELHOUSE_REQUIREMENTS = ("vosk>=0.3.45",)
MP3_WHEELHOUSE_REQUIREMENTS = ("mutagen>=1.48.1",)
# sherpa-onnx (and sherpa-onnx-core, its native half) for the shared speech
# models (dict.md D-26): the "nemotron" pack name is what engine_install's
# install_nemotron asks _bundled_wheelhouse_dir for. Pinned exactly, as the
# pyproject extras are.
SHERPA_WHEELHOUSE_REQUIREMENTS = ("sherpa-onnx==1.13.8", "numpy>=1.24.0")

# GLOW is hidden for 0.5.0 (the core.glow feature is locked off), so the heavy
# `glow` extra (quill-glow-core[glow], not yet on a public index) is NOT bundled
# in the shipping build. The vendored contract wheel (see _install_vendored_glow)
# still installs the safe GLOW seam. Re-add "glow" here when GLOW is re-enabled
# and its wheels are published.
# "speech" bundles sounddevice (PortAudio) so offline dictation works out of the
# box (#617) without a separate pip install. The whisper.cpp engine itself is a
# separate InnoSetup component (tools/speech/whispercpp), not a pip wheel.
# Vosk (the very-low-resource CPU-only offline engine, #669) IS bundled as of
# 2026-08-20 -- see DEFAULT_BUNDLED_DEPENDENCY_GROUPS below for the measurement
# that decided it. It is ~51 MB of self-contained wheel (it ships libvosk) plus
# a 40 MB model staged by _stage_vosk_model, and it is not the dictation default
# (whisper.cpp still is): it is bundled so podcast chapters can be worked out on
# first launch with no download. Tools > Speech > Download Vosk and the
# engine-pack install path both still exist for source runs and for anybody who
# removes the bundled copy.
# The default whisper.cpp engine is itself already on-demand (~8 MB, excluded from the
# installer in quill.iss and fetched via release_assets / the dictation pre-flight), so no
# offline engine is bundled -- the installer stays small and the first offline use fetches
# the tiny default in-flow.
# "kokoro" is intentionally NOT bundled: kokoro-onnx pulls in onnxruntime (large),
# phonemizer, espeakng-loader and babel. Kokoro is an on-demand feature -- its
# models already download on first use, and install_kokoro_onnx() pip-installs the
# package tree into an engine-pack (activated on sys.path), so bundling it just
# bloated the installer. Keeping it out trims the installer substantially and lets
# babel arrive with the on-demand install (#881). See the guided-installer spec.
# "github" bundles PyGithub so File > Open > GitHub Repository... works in the
# shipped app. The menu item is always shown, so without PyGithub in the bundle
# it raises GitHubDependencyError ("pip install quill[github]") -- advice a user
# of the packaged app cannot act on. Keep it optional for library installs but
# ship it in the built distribution.
# "office-text" bundles pdfplumber + pypdf + openpyxl (~16 MB) so a packaged
# install can read PDF text and .xlsx/.xls sheets out of the box (#1279). Before
# this, neither worked until the user found Help > Download Optional Components;
# Word opened on a bare paragraph dump. The full MarkItDown pack ("pdf-ocr") is
# deliberately NOT bundled: magika pulls onnxruntime + numpy and its spreadsheet
# converters pull pandas, ~150 MB installed for a better-but-not-required reader.
# It stays a one-click download.
# "vosk" IS bundled, and it is the one offline engine that is (2026-08-20).
# Not for dictation -- whisper.cpp remains the dictation default and Parakeet
# its promotion. It is here for **chapters**. Measured against hand-built
# reference chapter lists, Vosk small scored 0.372 where Whisper medium scored
# 0.316, at 40 MB against 1.5 GB and 2.7 minutes per hour against 12.7. It does
# not win on transcription quality; it wins because its cues break at natural
# pauses, so its cue edges are already plausible section starts. ~51 MB of
# wheel plus a 40 MB model, and the payoff is that chapters work on first
# launch with no download, no network and no setup step -- which for this
# audience is the difference between a feature they meet and one they never
# find. The model stages beside it (see _stage_vosk_model).
DEFAULT_BUNDLED_DEPENDENCY_GROUPS = (
    "ui",
    "spellcheck",
    "ocr",
    "speech",
    "vosk",
    "github",
    "office-text",
)

# Pinned rcedit release (electron/rcedit). Build-tool only -- never copied into
# the portable bundle or the installer payload. Used to stamp the bundled
# launcher's VERSIONINFO so JAWS's Ctrl+JAWSKey+V (which reads the foreground
# window's owning .exe, not the window title) reports "QUILL for All" instead
# of the embeddable Python runtime's own "Python 3.x.x" (issue #615).
RCEDIT_PINNED_VERSION = "2.0.0"
RCEDIT_PINNED_URL = (
    f"https://github.com/electron/rcedit/releases/download/v{RCEDIT_PINNED_VERSION}/rcedit-x64.exe"
)
RCEDIT_PINNED_SHA256 = "3e7801db1a5edbec91b49a24a094aad776cb4515488ea5a4ca2289c400eade2a"


def _sign_paths(paths: list[Path], *, label: str, version: str | None = None) -> list[Path]:
    """Authenticode-sign build outputs (opt-in; see scripts/code_signing.py).

    A thin, import-safe wrapper: ``code_signing`` lives beside this module in
    ``scripts/`` and is imported as ``scripts.code_signing`` under pytest but as
    a top-level ``code_signing`` when this file is run directly as a script.
    Signing is a no-op unless ``QUILL_SIGN=1`` (fail-open unless
    ``QUILL_SIGN_REQUIRED=1``), so calling it unconditionally is safe. A Beta,
    Release Candidate or Dev *version* is never signed (owner decision
    2026-10-04), whatever the environment says.
    """
    try:
        from scripts.code_signing import sign_paths
    except ModuleNotFoundError:
        from code_signing import sign_paths  # type: ignore[no-redef]
    return sign_paths(paths, label=label, version=version)


def _signing_decision(version: str) -> bool:
    """Whether this build of *version* signs, said once in a plain line when not.

    The same helper every ``build_release.ps1`` asks through
    ``Resolve-QuillSigning``: only a final-numbered version (the display
    version ``1.0.0``, not ``1.0.0 Beta 1`` or ``1.0.0 Dev``) may be signed.
    """
    try:
        from scripts.code_signing import build_decision
    except ModuleNotFoundError:
        from code_signing import build_decision  # type: ignore[no-redef]
    return build_decision(version)


def _inno_sign_args(version: str | None = None) -> list[str]:
    """ISCC args that activate the generated ``.iss`` ``#ifdef Sign`` SignTool
    block, or ``[]`` when code signing is not requested -- or when *version* is
    a Beta, Release Candidate or Dev build, which is never signed.

    Mirrors the standalone ``build_release.ps1`` wiring: ``/DSign`` plus a
    ``/Squilltrusted=`` mapping whose command signs ``$f`` (Inno's ``$q`` -> a
    double quote, ``$f`` -> the file being signed) through
    ``scripts/code_signing.py``. With this passed, Inno signs the compiled
    ``Setup.exe`` and the generated uninstaller. Gated on ``QUILL_SIGN`` so a
    plain build compiles the inert directives away and stays unsigned.
    """
    try:
        from scripts.code_signing import signing_refused, signing_requested
    except ModuleNotFoundError:
        from code_signing import (  # type: ignore[no-redef]
            signing_refused,
            signing_requested,
        )
    if not signing_requested() or (version is not None and signing_refused(version)):
        return []
    signer = Path(__file__).resolve().parent / "code_signing.py"
    sign_cmd = f"$q{sys.executable}$q $q{signer}$q sign $f"
    return ["/DSign", f"/Squilltrusted={sign_cmd}"]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate portable and Inno Setup packaging artefacts for Windows.",
    )
    parser.add_argument("--pyproject", type=Path, default=Path("pyproject.toml"))
    parser.add_argument("--output-dir", type=Path, default=Path("dist") / "windows")
    parser.add_argument(
        "--bundle-python",
        action="store_true",
        help=(
            "Download an embedded Python runtime and install wxPython/pyttsx3 "
            "into the portable bundle so end users do not need Python."
        ),
    )
    parser.add_argument(
        "--source-root",
        type=Path,
        default=Path("."),
        help="Repository root that contains the quill/ package source to ship.",
    )
    parser.add_argument(
        "--pandoc-dir",
        type=Path,
        default=None,
        help="Optional local Pandoc directory to bundle under portable\\tools\\pandoc.",
    )
    parser.add_argument(
        "--espeak-dir",
        type=Path,
        default=None,
        help="Optional local eSpeak-NG runtime directory to bundle under portable\\tools\\speech\\espeak-ng.",
    )
    parser.add_argument(
        "--kokoro-dir",
        type=Path,
        default=None,
        help=(
            "Optional local directory holding the Kokoro model files "
            "(kokoro-v1.0.int8.onnx, voices-v1.0.bin) to stage under "
            "portable\\kokoro-models. When omitted, --bundle-offline stages them "
            "anyway -- downloaded from the pinned kokoro-onnx release and SHA-256 "
            "verified -- so an Offline Edition build never needs this flag. The "
            "Kokoro Python package (kokoro-onnx, onnxruntime, ...) is staged "
            "separately and automatically under --bundle-offline (see "
            "_stage_pip_wheelhouse); there is no matching --*-dir override for it. "
            "Faster Whisper, Vosk, and MP3 support get the same automatic pip "
            "wheelhouse treatment -- none of the four need a --*-dir flag."
        ),
    )
    parser.add_argument(
        "--whisper-dir",
        type=Path,
        default=None,
        help=(
            "Optional local whisper.cpp directory (containing whisper-cli.exe and its "
            "DLLs) to bundle under portable\\tools\\speech\\whispercpp for the offline "
            "speech engine (#617). Installed via the 'speechwhisper' component."
        ),
    )
    parser.add_argument(
        "--braille-pack-dir",
        type=Path,
        default=None,
        help=(
            "Local braille pack directory (containing lou_translate.exe, tables/, "
            "brf_profiles.json) to bundle under portable\\vendor\\braille-pack. "
            "Defaults to liblouis/vendor/braille/pack relative to the source root. "
            "Run scripts/build_braille_pack.py first to generate the catalog and profiles."
        ),
    )
    parser.add_argument(
        "--compile-installer",
        action="store_true",
        help="Compile the generated Inno Setup script into an installer executable.",
    )
    parser.add_argument(
        "--iscc-path",
        type=Path,
        default=None,
        help="Optional explicit path to ISCC.exe for installer compilation.",
    )
    parser.add_argument(
        "--bundle-offline",
        action="store_true",
        help=(
            "Build a fully self-contained 'Offline Edition' installer: any optional "
            "component staged via --pandoc-dir/--espeak-dir/"
            "--whisper-dir/--kokoro-dir/--braille-pack-dir is INCLUDED in the "
            "compiled .exe instead of being stripped by the default [Files] "
            "Excludes. Without this flag (the default, smaller/regular installer), "
            "any locally staged copy is still written to the portable bundle for "
            "the ZIP output, but excluded from the .exe -- optional components "
            "always download on demand in that installer, matching the standard "
            "release. Has no effect on the portable ZIP, which always includes "
            "whatever was staged. Also auto-stages Kokoro's model files and "
            "whisper.cpp's default GGML model (no --kokoro-dir/--whisper-dir "
            "needed for either) and, when --bundle-python is also set, the pip "
            "package wheelhouse for every on-demand engine (Kokoro, Faster "
            "Whisper, Vosk, MP3 support) -- installing any of them, and "
            "transcribing with whisper.cpp itself, needs zero network access "
            "under a genuine Offline Edition build. Node.js and the WordPress "
            "Practice Site runtime are always bundled. Piper still needs its "
            "separate offline staging path. Also writes the quill/_offline_edition.py "
            "marker (read by quill.build_info.is_offline_edition()) so the running "
            "app knows it IS the Offline Edition -- it suppresses the redundant "
            "Download action in Download Optional Components and shows each bundled "
            "component as 'Bundled' instead."
        ),
    )
    args = parser.parse_args()

    output_dir = args.output_dir
    # The offline edition must never clobber a slim build's dist/windows/
    # output. When the caller did not override --output-dir, land it in its own
    # dist/windows-offline/ tree so both can coexist.
    if args.bundle_offline and output_dir == Path("dist") / "windows":
        output_dir = Path("dist") / "windows-offline"

    bundle = build_windows_distribution(
        args.pyproject,
        output_dir,
        bundle_python=args.bundle_python,
        source_root=args.source_root,
        braille_pack_dir=args.braille_pack_dir,
        bundle_offline=args.bundle_offline,
        bundled_tool_dirs={
            tool_id: path
            for tool_id, path in {
                "pandoc": args.pandoc_dir,
                "speech/espeak-ng": args.espeak_dir,
                "speech/whispercpp": args.whisper_dir,
            }.items()
            if path is not None
        },
        kokoro_dir=args.kokoro_dir,
        compile_installer=args.compile_installer,
        iscc_path=args.iscc_path,
        offline_edition=args.bundle_offline,
    )
    print(f"Wrote portable bundle to {bundle['portable_dir']}")
    print(f"Wrote installer template to {bundle['installer_script']}")
    if bundle.get("python_runtime"):
        print(f"Bundled embedded Python to {bundle['python_runtime']}")
    if bundle.get("installer_exe"):
        print(f"Built installer executable at {bundle['installer_exe']}")
    return 0


def build_windows_distribution(
    pyproject: Path,
    output_dir: Path,
    bundle_python: bool = False,
    source_root: Path | None = None,
    bundled_tool_dirs: dict[str, Path] | None = None,
    kokoro_dir: Path | None = None,
    braille_pack_dir: Path | None = None,
    bundle_offline: bool = False,
    compile_installer: bool = False,
    iscc_path: Path | None = None,
    offline_edition: bool = False,
) -> dict[str, str]:
    identity = _build_identity(pyproject.parent)
    version = identity.display_version
    resolved_source_root = source_root or Path(".")
    portable_dir = output_dir / "portable"
    installer_dir = output_dir / "installer"
    reference_installer_dir = pyproject.parent / "installer"
    # Start from an empty portable/ every time. The bundle is generated whole, so
    # nothing here is worth preserving -- and reusing a dirty directory made the
    # build non-idempotent: a previous run (especially a failed one) leaves
    # residue such as a root ``__pycache__``, which then trips the
    # flatten-collision guard below and fails the NEXT build with a message about
    # clobbering a "staged bundle entry" that is really just leftovers. A build
    # must not depend on whether the last one succeeded.
    if portable_dir.exists():
        shutil.rmtree(portable_dir)
    portable_dir.mkdir(parents=True)
    installer_dir.mkdir(parents=True, exist_ok=True)
    reference_installer_dir.mkdir(parents=True, exist_ok=True)

    # The portable bundle ships a ``data/`` folder so the install is recognised
    # as portable from first launch with zero setup. ``data/`` is the user's
    # deliberate opt-in: a folder with quill.exe but no data/ is not portable
    # (see quill.core.storage_mode._has_portable_evidence). The keep-file makes
    # the folder non-empty so it survives zipping/unzipping -- many archivers
    # drop empty directories, which would silently break portable detection.
    #
    # No ``storage-mode.json`` is seeded here and none is needed: since
    # 2026-09-09 a verified portable bundle *is* portable until the user says
    # otherwise (quill/core/paths.py::app_data_dir). Before that an unanswered
    # question meant %APPDATA%, so extracting this zip and running it put a
    # folder on the host machine's hard drive -- the one thing somebody who
    # chose the portable build was relying on it not to do.
    data_dir = portable_dir / "data"
    data_dir.mkdir(exist_ok=True)
    (data_dir / "README.txt").write_text(
        "This folder holds your QUILL data: settings, keymap, and anything you\n"
        "keep here. It ships empty and QUILL fills it the first time you run the\n"
        "app, so nothing is written to this computer's profile.\n"
        "\n"
        "Keeping this folder next to quill.exe is what marks the bundle as\n"
        "portable -- do not delete it. If you would rather QUILL used your\n"
        "Windows profile after all, choose that in Preferences; your choice is\n"
        "remembered and overrides this folder.\n",
        encoding="utf-8",
    )

    staged_docs = _stage_distribution_docs(portable_dir, resolved_source_root)
    _stage_dictation_models(portable_dir, resolved_source_root)
    effective_bundled_tools = dict(bundled_tool_dirs or {})
    # Optional tools may be staged explicitly when their IDs are supported.
    bundled_tools = _stage_bundled_tools(portable_dir, effective_bundled_tools)
    bundled_tools.extend(_stage_practice_site_tools(portable_dir, resolved_source_root))
    bundled_tools.extend(_stage_codex_tools(portable_dir, resolved_source_root))
    # Kokoro is NO LONGER bundled by default (PRD 10.2.4 unbundle): fresh installs
    # download it on demand from QUILL's pinned, SHA-256-verified release asset, and
    # the runtime prefers the %APPDATA% copy. A build may still opt to stage a local
    # copy into the portable bundle by passing --kokoro-dir. bundle_offline stages it
    # automatically (auto-download + SHA-256 verify, same as a plain --kokoro-dir-less
    # build already does) so the Offline Edition never requires a manual staging step;
    # the model-file pip wheelhouse is staged separately below, once the embedded
    # runtime's python.exe exists to guarantee matching wheel tags. Upgraders keep
    # their existing {app}/kokoro-models (Inno never removes it).
    if kokoro_dir is not None or bundle_offline:
        _stage_kokoro(portable_dir, kokoro_dir)
    # whisper.cpp is the default, REQUIRED offline engine (not opt-in like the
    # above), so bundle_offline stages its default model unconditionally --
    # otherwise the Offline Edition would ship the engine binary (once
    # --whisper-dir is given) with nothing to transcribe with, requiring a
    # network call the very first time the "offline" build tries to transcribe
    # anything. No --*-dir override exists for this; see _stage_whisper_model.
    # Vosk's model stages on every build, not only the Offline Edition: it is
    # what works podcast chapters out, and a chapter feature that needs a
    # download before it can answer is one nobody meets. See _stage_vosk_model.
    _stage_vosk_model(portable_dir)
    if bundle_offline:
        _stage_whisper_model(portable_dir)
        # Piper closes the last tracked speech gap in the Offline Edition:
        # the engine zip (SHA-256-verified at stage time AND re-verified by
        # install_piper at install time) plus starter voice models, so
        # choosing Piper never needs the internet. See
        # quill/core/speech/piper_install.py (bundled_piper_offline_dir).
        _stage_piper_offline(portable_dir)

    readme = portable_dir / "README.txt"
    readme.write_text(
        _render_readme(
            version,
            bundle_python,
            product_name=identity.product_name,
            publisher=identity.publisher,
            bundled_tools=bundled_tools,
            staged_docs=staged_docs,
        ),
        encoding="utf-8",
    )

    # quill-app-version.ini beside quill.exe: the installer copies the whole
    # portable folder into {app}, so one file serves both editions
    # (quill.core.app_version; every family installer writes one).
    write_app_version_marker(portable_dir, identity)

    manifest_path = portable_dir / "manifest.json"
    manifest = {
        "project": "quill",
        "productName": identity.product_name,
        "version": version,
        "baseVersion": identity.base_version,
        "channel": identity.channel,
        "prereleaseNumber": identity.prerelease_number,
        "publisher": identity.publisher,
        "portableEntry": str(portable_dir / "quill.exe"),
        "installerScript": str(installer_dir / "quill.iss"),
        "bundledPython": bool(bundle_python),
        "embeddedPythonVersion": EMBEDDED_PYTHON_VERSION if bundle_python else None,
        "bundledTools": bundled_tools,
        "docs": [str(path.relative_to(portable_dir)) for path in staged_docs],
        "speechAssets": _speech_asset_manifest(portable_dir, bundled_tools),
        "offlineEdition": bool(offline_edition),
    }
    write_json_atomic(manifest_path, manifest)

    braille_pack_staged = _stage_braille_pack(
        portable_dir, braille_pack_dir, source_root=resolved_source_root
    )

    # The Offline Edition stages every optional component into the portable bundle
    # so the installer ships them (no on-demand downloads) and writes the marker the
    # running app reads to suppress Download Optional Components. The slim build
    # (offline_edition=False) skips this entirely -- its behaviour is unchanged.
    offline_staged: list[str] = []
    if offline_edition:
        offline_staged = _stage_offline_extras(
            portable_dir,
            source_root=resolved_source_root,
            kokoro_dir=kokoro_dir,
            braille_pack_dir=braille_pack_dir,
            bundled_tool_dirs=effective_bundled_tools,
        )
        print(
            "Offline Edition staged components: "
            f"{', '.join(offline_staged) if offline_staged else '(none)'}"
        )

    iss_numeric_version = _iss_numeric_version(
        identity.base_version,
        identity.channel,
        identity.prerelease_number,
        identity.release_build,
    )
    installer_script = installer_dir / "quill.iss"
    reference_installer_script = reference_installer_dir / "quill.iss"
    installer_script_text = build_inno_setup_script(
        version=version,
        product_name=identity.product_name,
        publisher=identity.publisher,
        bundle_braille_pack=braille_pack_staged,
        bundle_offline_components=bundle_offline,
        numeric_version=iss_numeric_version,
        offline_edition=offline_edition,
    )
    # newline="\n" explicitly: text mode otherwise translates "\n" to os.linesep,
    # so the same generator emitted LF on CI (Linux) and CRLF on a Windows build
    # machine. The tracked reference copy then flipped line endings on every
    # local build -- a 665-line diff with no content change -- and the sync test
    # compared bytes across platforms. Inno Setup accepts either.
    installer_script.write_text(installer_script_text, encoding="utf-8", newline="\n")
    # The tracked reference copy is the STANDARD installer script -- that is what
    # `test_committed_installer_iss_is_in_sync_with_generator` compares against.
    # An Offline Edition build generates a deliberately different script (its own
    # AppId, AppName, OutputBaseFilename, and a much shorter Excludes list), so
    # letting it write here silently replaced the tracked file with the offline
    # variant and left the working tree dirty and the sync gate red after every
    # `--bundle-offline` build.
    if not offline_edition:
        reference_installer_script.write_text(installer_script_text, encoding="utf-8", newline="\n")

    installer_readme = build_installer_readme(version, identity)
    write_installer_readme(installer_dir / "README-installer.txt", installer_readme)
    write_installer_readme(reference_installer_dir / "README-installer.txt", installer_readme)

    # Copy LICENSE into the installer dir so ISCC can resolve "LicenseFile=LICENSE"
    # regardless of where output_dir sits relative to the repo root.
    repo_license = resolved_source_root / "LICENSE"
    if repo_license.exists():
        shutil.copy2(repo_license, installer_dir / "LICENSE")
    # The license-page fix the generated script #includes (#3981).
    # Guarded like LICENSE; test_installer_license_radios.py proves the real one exists.
    radio_fragment = resolved_source_root / "installer" / LICENSE_RADIO_FRAGMENT
    if radio_fragment.exists():
        shutil.copy2(radio_fragment, installer_dir / LICENSE_RADIO_FRAGMENT)
    # The desktop icon and Launch boxes it #includes, the same way.
    choices_fragment = resolved_source_root / "installer" / FAMILY_CHOICES_FRAGMENT
    if choices_fragment.exists():
        shutil.copy2(choices_fragment, installer_dir / FAMILY_CHOICES_FRAGMENT)
    # The documentation box, and the progress report desktop-and-launch.isi
    # #includes: ISCC looks for both beside the script.
    for name in (DOCS_CHOICE_FRAGMENT, PROGRESS_REPORT_FRAGMENT):
        fragment = resolved_source_root / "installer" / name
        if fragment.exists():
            shutil.copy2(fragment, installer_dir / name)

    python_runtime_dir: Path | None = None
    if bundle_python:
        staged_runtime = bundle_embedded_python(
            portable_dir / "python",
            source_root=resolved_source_root,
            pyproject=pyproject,
            identity=identity,
            launcher_file_version=iss_numeric_version,
            build_cache_dir=output_dir / "_build-tools",
            offline_edition=offline_edition,
        )
        # Flatten the runtime to the bundle root. quill.exe (a VERSIONINFO-stamped
        # pythonw.exe) can only bootstrap when its python314.dll/zip/_pth sit next
        # to it; nesting them in python\ orphaned the root quill.exe (#722). With
        # the runtime at the root, double-clicking quill.exe loads its own
        # interpreter and the sitecustomize self-run hook starts QUILL -- no
        # python\, no -m, no console, no .cmd. The runtime ships none of the
        # already-staged bundle entries (data/docs/tools/vendor/kokoro-models/
        # manifest.json/README.txt), so the move cannot clobber them; a future
        # collision fails loudly rather than overwriting. The full launcher
        # contract is documented in docs/design/portable-launcher.md.
        for entry in sorted(staged_runtime.iterdir()):
            dest = portable_dir / entry.name
            if entry.name == "LICENSE.txt" and dest.exists():
                # Python's own licence and QUILL's both ship; keep both, side by side.
                dest = portable_dir / "PYTHON-LICENSE.txt"
            if dest.exists():
                raise RuntimeError(
                    f"Embedded-runtime file {entry.name!r} collides with a staged "
                    f"bundle entry at {dest}; flatten would clobber it."
                )
            shutil.move(str(entry), str(dest))
        staged_runtime.rmdir()
        python_runtime_dir = portable_dir
        _stage_patched_wheels(portable_dir, resolved_source_root)

        # Stage every on-demand engine's pip wheelhouse now that the embedded
        # runtime's own python.exe is at its final location -- using that
        # exact interpreter guarantees the downloaded wheel tags match what
        # will later `pip install --no-index` from them at runtime (see
        # engine_install._bundled_wheelhouse_dir). Only meaningful for an
        # Offline Edition build; a regular build skips this entirely so it
        # stays fast and small.
        if bundle_offline:
            python_exe = portable_dir / "python.exe"
            _stage_pip_wheelhouse(
                portable_dir,
                python_exe,
                "kokoro",
                KOKORO_WHEELHOUSE_REQUIREMENTS,
                find_links=(resolved_source_root / "vendor" / "wheels",),
            )
            _stage_pip_wheelhouse(
                portable_dir,
                python_exe,
                "faster-whisper",
                FASTER_WHISPER_WHEELHOUSE_REQUIREMENTS,
            )
            _stage_pip_wheelhouse(
                portable_dir,
                python_exe,
                "vosk",
                VOSK_WHEELHOUSE_REQUIREMENTS,
                exclude=("srt",),
            )
            _stage_pip_wheelhouse(portable_dir, python_exe, "mp3", MP3_WHEELHOUSE_REQUIREMENTS)
            _stage_pip_wheelhouse(
                portable_dir, python_exe, "nemotron", SHERPA_WHEELHOUSE_REQUIREMENTS
            )
    elif bundle_offline:
        print(
            "Warning: --bundle-offline without --bundle-python cannot stage any "
            "pip wheelhouse (no embedded interpreter to match wheel tags "
            "against); model/binary files still stage, but installing "
            "Kokoro, Faster Whisper, Vosk, or MP3 support will still require "
            "PyPI on first use."
        )

    # No bug-report credential may ship (2026-09-26): fail before signing or
    # packaging if a stale _feedback_token.py or a feedback_hub install reached
    # the assembled payload.
    _assert_no_retired_credential(portable_dir)

    # Authenticode code signing (opt-in via QUILL_SIGN; docs/code-signing.md).
    # Sign the fully-assembled payload BEFORE the installer compiles so the
    # signed launcher/binaries are what Inno embeds; the Setup.exe itself is
    # signed after compile below. A plain build (QUILL_SIGN unset) is unchanged.
    # A Beta or Dev build is never signed (owner decision 2026-10-04): the
    # decision says so once, and both calls below then do nothing.
    _signing_decision(version)
    _sign_paths([portable_dir], label="portable payload", version=version)
    # Signing leaves tools\codex alone (code_signing.VENDOR_SIGNED_TOOL_DIRS);
    # check again afterwards that both of OpenAI's programs are still byte for
    # byte the pinned ones, so a QUILL without a working Codex never packages.
    _assert_codex_staged(portable_dir)

    result = {
        "portable_dir": str(portable_dir),
        "installer_script": str(installer_script),
        "reference_installer_script": str(reference_installer_script),
    }
    if python_runtime_dir is not None:
        result["python_runtime"] = str(python_runtime_dir)
    if compile_installer:
        installer_exe = compile_inno_setup_installer(
            installer_script,
            version=version,
            iscc_path=iscc_path,
            offline_edition=offline_edition,
        )
        # No post-compile signing of the Setup.exe here: when QUILL_SIGN is set,
        # compile_inno_setup_installer passes /DSign + /Squilltrusted so Inno
        # itself signs the Setup.exe AND the generated uninstaller during compile
        # (see _inno_sign_args). The payload was already signed above.
        result["installer_exe"] = str(installer_exe)
    return result


# The sitecustomize.py written next to the bundled quill.exe. Auto-imported at
# interpreter startup (the embeddable runtime's python<ver>._pth enables site),
# it makes quill.exe both self-running (bare double-click) and file-association
# aware, so quill.exe never needs "-m quill", a console window, or a .cmd shim.
# See docs/design/portable-launcher.md.
_SELF_RUN_SITECUSTOMIZE = '''\
"""Launcher hook for the bundled quill.exe (build-generated).

Auto-imported at startup because the embeddable runtime's python<ver>._pth
enables site. See docs/design/portable-launcher.md.
"""
import os
import sys


def _is_quill_exe():
    return os.path.basename(sys.executable).lower() == "quill.exe"


def _bare_launch():
    # A bare double-click gives the no-script interactive argv: [''] (or empty).
    return len(sys.argv) <= 1 and (not sys.argv or sys.argv[0] == "")


def _associated_file():
    # The OS opened a document with quill.exe (a renamed pythonw.exe): pythonw
    # treats the document path as the "script" in sys.argv[0]. Return it so we
    # open it in QUILL instead of letting Python run the document as code.
    # Skipped for `quill.exe -m quill ...`, where argv[0] is quill's __main__.py.
    if not sys.argv:
        return None
    first = sys.argv[0]
    if not first or os.path.basename(first).lower() == "__main__.py":
        return None
    return first if os.path.isfile(first) else None


def _run(paths):
    try:
        sys.argv = ["quill", *paths]
        from quill.__main__ import main

        main()
    except SystemExit:
        raise
    except BaseException:
        import traceback

        traceback.print_exc()
    finally:
        os._exit(0)


if _is_quill_exe():
    if _bare_launch():
        _run([])
    else:
        _doc = _associated_file()
        if _doc is not None:
            _run([_doc])
'''


def _self_run_sitecustomize_source() -> str:
    """The sitecustomize.py that makes quill.exe self-running and
    file-association aware (docs/design/portable-launcher.md). A bare
    double-click launches QUILL; opening a document with quill.exe set as the
    default app forwards that document to QUILL instead of letting pythonw try
    to run it as a script. ``python.exe``, ``pip``, and ``quill.exe -m quill``
    take the no-op path and behave normally.
    """
    return _SELF_RUN_SITECUSTOMIZE


def app_version_marker_text(identity: BuildIdentity) -> str:
    """The ``quill-app-version.ini`` QUILL ships, in the family's format.

    ``[app] version=`` is the release's version (``1.0.0``, or ``1.0.0-beta.2``
    for a pre-release channel) and ``version_build=`` repeats it with the build
    (``1.0.0+2``), as every installer in ``standalone/`` writes it; build 0
    leaves the key bare, which ``quill.core.app_version.read_marker`` reads as
    build 0.
    """
    version = identity.base_version
    if identity.channel in {"alpha", "beta", "rc"} and identity.prerelease_number:
        version = f"{version}-{identity.channel}.{identity.prerelease_number}"
    built = f"{version}+{identity.release_build}" if identity.release_build else version
    return f"[app]\r\nversion={version}\r\nversion_build={built}\r\n"


def write_app_version_marker(portable_dir: Path, identity: BuildIdentity) -> Path:
    """Write :func:`app_version_marker_text` into *portable_dir*; returns the path."""
    marker = portable_dir / "quill-app-version.ini"
    marker.write_bytes(app_version_marker_text(identity).encode("ascii"))
    return marker


def _render_readme(
    version: str,
    bundle_python: bool,
    *,
    product_name: str,
    publisher: str,
    bundled_tools: list[str],
    staged_docs: list[Path],
) -> str:
    if bundle_python:
        runtime_paragraph = (
            "This bundle ships a private Python runtime in the python\\ folder,\n"
            "so you do NOT need to install Python, pip, wxPython, or anything\n"
            "else. Just double-click quill.exe and start writing."
        )
    else:
        runtime_paragraph = (
            "This bundle does not include a Python runtime. To run it,\n"
            "install Python 3.14+ from https://www.python.org/downloads/windows/\n"
            "and run:  pip install wxPython pyttsx3\n"
            "Then double-click quill.exe."
        )

    docs_paragraph = ""
    if staged_docs:
        docs_paragraph = (
            "\nIncluded guides:\n"
            "- docs\\userguide.html - the user guide's contents; its chapters\n"
            "  are in docs\\quill-guide\n"
            "Internal engineering docs are published on the Quill GitHub Pages site\n"
            "instead of being bundled in the installer.\n"
        )
    bundled_tools_paragraph = ""
    if bundled_tools:
        bundled_tools_paragraph = (
            "\nBundled external tools:\n"
            + "\n".join(f"- {tool_id}" for tool_id in bundled_tools)
            + (
                "\nQuill can also detect additional tools installed system-wide "
                "and guide users through what they unlock.\n"
            )
        )

    return (
        textwrap.dedent(
            f"""
            {product_name} Portable {version}
            Publisher: {publisher}

            {runtime_paragraph}

            Quill is a screen-reader-first writing, reading, review, and document-intelligence
            environment for Windows. It is designed to stay calm on the keyboard while still
            giving power users deep navigation, structured editing, comparison, GLOW review,
            diagnostics, and optional external-tool workflows.

            Optional tool onboarding is built into Quill itself. If Pandoc, Tesseract OCR,
            or other supported tools are installed or bundled, Quill explains what they unlock
            and offers guided touch points such as the Pandoc Conversion Wizard.

            {bundled_tools_paragraph}{docs_paragraph}

            On first run, Quill asks whether to store its data in your
            Windows AppData folder (default) or alongside this bundle
            (portable mode). Choose portable if you are running Quill from
            a USB stick or a managed work laptop where AppData is volatile.

            To rebuild the installer from this portable bundle, open
            ..\\installer\\quill.iss (the installer folder next to this
            portable folder) in Inno Setup 7.
            """
        ).strip()
        + "\r\n"
    )


def build_text_editor_registry_lines() -> list[str]:
    """Return Inno ``[Registry]`` lines that register QUILL as a text editor.

    Always written and never a takeover: a ProgID, an entry in each type's
    ``OpenWithProgids``, ``Applications\\quill.exe`` and the ``Capabilities`` +
    ``RegisteredApplications`` pair that lists QUILL in Settings > Default apps.
    The choice of default stays the user's (a ``UserChoice`` key nothing here
    touches). Generated from ``quill.core.windows_editor.QUILL`` -- the profile
    Settings' Make QUILL My Text Editor writes for one account -- so the installer
    and the command cannot offer different types. HKA is HKCU for a per-user
    install and HKLM for an administrator one.
    """
    from quill.core.windows_installer_lines import inno_registry_lines

    return inno_registry_lines(
        QUILL_EDITOR,
        launcher="{app}\\{#AppExeName}",
        launcher_arguments=f"-m {QUILL_EDITOR.module}",
        application="{#AppExeName}",
        icon='"{app}\\{#AppExeName},0"',
        header=(
            "; QUILL tells Windows it is a text editor that CAN open these types, on",
            "; every install, and takes nothing over. Windows keeps the choice of which",
            "; app opens a type for the user alone; these keys put QUILL in Open With and",
            "; in Settings > Apps > Default apps, where that choice is made. Tools > Make",
            "; QUILL My Text Editor writes the same keys for one account and opens that",
            "; page. Generated from quill.core.windows_editor.QUILL (HKA: this user for",
            "; a per-user install, the whole machine for an administrator one).",
        ),
    )


def build_media_player_registry_lines() -> list[str]:
    """Return the ``[Registry]`` lines that register Quill Radio as a media player.

    The same generator as QUILL's text-editor block, with Quill Radio's
    profile (:data:`quill.core.windows_media.RADIO`): Open with for music,
    video and playlists, a place in Default apps, and the Play with Quill Radio
    and Add to Quill Radio Playlist verbs. ``quill-radio.iss`` keeps them
    between the generated-block marks; ``scripts/sync_radio_installer_registry.py``
    rewrites them and ``tests/unit/scripts/test_radio_media_player_installer.py``
    fails when they drift.
    """
    from quill.core.windows_installer_lines import inno_registry_lines
    from quill.core.windows_media import RADIO

    return inno_registry_lines(
        RADIO,
        launcher=f"{{app}}\\{RADIO.launcher_name}",
        application=RADIO.exe_name,
        icon=f'"{{app}}\\{RADIO.icon_name}"',
        header=(
            "; Quill Radio tells Windows it is a media player that CAN open these",
            "; types, on every install, and takes nothing over: these keys put it in",
            "; Open with and in Settings > Apps > Default apps, where the person",
            "; chooses. Preferences > Make Quill Radio My Media Player writes the same",
            "; keys for one account. Generated from quill.core.windows_media.RADIO.",
        ),
    )


#: Settings' Open QUILL instead of Notepad points every Notepad launch at this
#: install through Image File Execution Options. Left behind by an uninstall,
#: Notepad would stop opening at all, so the uninstaller takes those Debugger
#: values out again: only values naming a program in this install's folder
#: together with --notepad, in the parent key and the Windows 11 per-path
#: subkeys. Another program's value -- QUILL Lite's included -- and
#: Microsoft's own values are left alone. An event procedure, so it runs
#: beside the data-removal prompt in the main CurUninstallStepChanged.
# Top-level entries QUILL itself creates in its data folder. The uninstaller
# removes only these from a user-chosen custom data folder (which can be a
# Dropbox/OneDrive root holding the user's own files) and never the folder.
QUILL_OWNED_DATA_NAMES: tuple[str, ...] = tuple(
    (
        "QuillVille agents ai ai-activity ai_audio_settings.json "
        "audio-studio-recent-audiobooks.json audio-studio-recent-source-folders.json "
        "autosave backups bookmarks.json browser-preview browser-reader cache "
        "comtypes_gen converter crash-reports custom-profiles.json diagnostics "
        "dictionaries engine-packs features.json github-temp github_documents "
        "github_inbox_rules.json header_footer.json inbox installed.json ipc "
        "keyboard-shortcuts keymap.json keys.enc kokoro-models library logs "
        "macros.json media_bookmarks.json menu_customization.json mobi-pictures "
        "models new-install-marker-consumed.json ocr ocr_jobs palette-usage.json "
        "piper-models podcast-chapter-ai podcast-clips.json podcasts prompts.json "
        "radio radio_recordings recent-pinned.json recent.json recovery "
        "recovery_state.json restore_points running.pid safety scribe "
        "search-history.json sessions settings.json shared skills speech "
        "speech-engine speech-models speech-providers speech-settings.json spell "
        "ssh ssh-temp sticky-notes.json studio-capture-ai.json "
        "studio-capture-workspaces.json studio-captures studio-descriptions tools "
        "trusted_locations.json undo unlock_codes.json updates user-guide vendor "
        "voice-blacklist.json watch webview2 whats-new storage-mode.json "
        "pending-data-location.json data-location-migration-notice.json "
        "pending-legacy-import.json legacy-import-declined.json"
    ).split()
)

_NOTEPAD_UNINSTALL_CODE: tuple[str, ...] = (
    "// -- Uninstall: put Notepad back, if QUILL replaced it ------------------------",
    "const",
    "  NotepadIfeoKey = 'SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Image File"
    " Execution Options\\notepad.exe';",
    "",
    "  NotepadRemovalToolHint = 'To put Notepad back, run the QUILL Emergency Removal Tool ' +",
    "    '(QuillRemovalTool.ps1, from"
    " https://github.com/Community-Access/quill/blob/main/docs/emergency-removal.md) ' +",
    "    'and allow administrator rights when Windows asks.';",
    "",
    "function CommandExeStem(Command: String): String;",
    "var",
    "  Text: String;",
    "  Stop: Integer;",
    "begin",
    "  Text := Trim(Command);",
    "  if Copy(Text, 1, 1) = '\"' then",
    "  begin",
    "    Text := Copy(Text, 2, Length(Text));",
    "    Stop := Pos('\"', Text);",
    "  end",
    "  else",
    "    Stop := Pos(' ', Text);",
    "  if Stop > 0 then",
    "    Text := Copy(Text, 1, Stop - 1);",
    "  Result := Lowercase(ChangeFileExt(ExtractFileName(Text), ''));",
    "end;",
    "",
    "// QUILL's Notepad command wherever it points -- this folder, an older install",
    '// elsewhere, or a source run\'s "python -m quill" -- by the rule the app itself',
    "// uses (quill/platform/windows/windows_editor.py): --notepad, and a quill",
    "// launcher or the quill module. Matching only {app}\\ left a hook from a",
    "// previous install path behind, and with it a Notepad that no longer opened",
    "// (#5101). QUILL Lite's hook (QuillLite.exe, -m quill.apps.lite) is its own.",
    "function DebuggerPointsHere(Key: String): Boolean;",
    "var",
    "  Value, Text: String;",
    "begin",
    "  Result := False;",
    "  if not RegQueryStringValue(HKLM64, Key, 'Debugger', Value) then",
    "    Exit;",
    "  Text := Lowercase(' ' + Value + ' ');",
    "  Result := (Pos(' --notepad ', Text) > 0) and",
    "    ((CommandExeStem(Value) = 'quill') or (Pos(' -m quill ', Text) > 0));",
    "end;",
    "",
    "function NotepadKeysPointingHere(var Keys: TArrayOfString): Integer;",
    "var",
    "  Names: TArrayOfString;",
    "  I: Integer;",
    "begin",
    "  SetArrayLength(Keys, 0);",
    "  if DebuggerPointsHere(NotepadIfeoKey) then",
    "  begin",
    "    SetArrayLength(Keys, 1);",
    "    Keys[0] := NotepadIfeoKey;",
    "  end;",
    "  if RegGetSubkeyNames(HKLM64, NotepadIfeoKey, Names) then",
    "    for I := 0 to GetArrayLength(Names) - 1 do",
    "      if DebuggerPointsHere(NotepadIfeoKey + '\\' + Names[I]) then",
    "      begin",
    "        SetArrayLength(Keys, GetArrayLength(Keys) + 1);",
    "        Keys[GetArrayLength(Keys) - 1] := NotepadIfeoKey + '\\' + Names[I];",
    "      end;",
    "  Result := GetArrayLength(Keys);",
    "end;",
    "",
    "<event('CurUninstallStepChanged')>",
    "procedure PutNotepadBack(CurUninstallStep: TUninstallStep);",
    "var",
    "  Keys: TArrayOfString;",
    "  I: Integer;",
    "begin",
    "  if (CurUninstallStep <> usUninstall) or not IsAdmin then",
    "    Exit;",
    "  if NotepadKeysPointingHere(Keys) = 0 then",
    "    Exit;",
    "  for I := 0 to GetArrayLength(Keys) - 1 do",
    "    RegDeleteValue(HKLM64, Keys[I], 'Debugger');",
    "end;",
    "",
    "// Without administrator rights the Debugger values cannot be removed here, and",
    "// removing the program anyway would leave every Notepad launch failing. So the",
    "// change is asked for up front, and if Notepad would still point here (a silent",
    "// uninstall, or a declined prompt) the uninstall stops: QUILL stays, and so does",
    "// a working Notepad (#4704 Row 33).",
    "<event('InitializeUninstall')>",
    "function NotepadStillWorks: Boolean;",
    "var",
    "  Keys: TArrayOfString;",
    "  I, ResultCode: Integer;",
    "  Params: String;",
    "begin",
    "  Result := True;",
    "  if IsAdmin or (NotepadKeysPointingHere(Keys) = 0) then",
    "    Exit;",
    "  if not UninstallSilent then",
    "  begin",
    "    // One administrator prompt for every key, the same command the app runs.",
    "    Params := '/d /s /c \"';",
    "    for I := 0 to GetArrayLength(Keys) - 1 do",
    "    begin",
    "      if I > 0 then",
    "        Params := Params + ' & ';",
    "      Params := Params + '\"' + ExpandConstant('{sys}\\reg.exe') + '\" delete \"HKLM\\' +",
    "        Keys[I] + '\" /v Debugger /f /reg:64';",
    "    end;",
    "    Params := Params + '\"';",
    "    MsgBox('QUILL is still opening in place of Notepad. To put Notepad back, ' +",
    "      'Windows will ask for administrator approval next.', mbInformation, MB_OK);",
    "    if not ShellExec('runas', ExpandConstant('{cmd}'), Params, '', SW_HIDE,",
    "      ewWaitUntilTerminated, ResultCode) then",
    "      Log('The administrator prompt to put Notepad back was declined or failed:"
    " ' + SysErrorMessage(ResultCode));",
    "  end;",
    "  if NotepadKeysPointingHere(Keys) > 0 then",
    "  begin",
    "    Result := False;",
    "    // A silent uninstall stops too, and says why where it can: the log, and",
    "    // the exit code the caller sees.",
    "    Log('Uninstall stopped: Notepad is still set to open QUILL, and removing that needs ' +",
    "      'administrator rights. ' + NotepadRemovalToolHint);",
    "    if not UninstallSilent then",
    "      MsgBox('Notepad is still set to open QUILL, because Windows did not allow"
    " the change. ' +",
    "        'The uninstall has stopped so that Notepad keeps working.' + #13#10 + #13#10 +",
    "        'Turn off Open QUILL Instead of Notepad in QUILL, or uninstall as an"
    " administrator. ' +",
    "        NotepadRemovalToolHint, mbError, MB_OK);",
    "  end;",
    "end;",
    "",
)


def build_shell_verb_registry_lines(
    verbs: tuple[ShellVerb, ...] | list[ShellVerb] | None = None,
) -> list[str]:
    """Return Inno ``[Registry]`` lines for the "Send to Quill" verbs (SHELL-3).

    Driven entirely by :func:`quill.core.shell_verbs.default_shell_verbs` so the
    installer, the runtime registry writer
    (``quill/platform/windows/shell_integration.py``), the CLI ``--action`` map,
    and the Settings toggles can never drift. Each verb is registered per file
    extension under
    ``Software\\Classes\\SystemFileAssociations\\<ext>\\shell\\Quill.<verb_id>``
    so QUILL appears in the file right-click menu without owning the file's
    default association. Every key is gated behind the opt-in "Send to Quill"
    checkbox (``Check: WantsShellVerbs``)
    and tagged ``uninsdeletekey`` so a full uninstall removes the verbs cleanly.

    The launch command is ``"{app}\\{#AppExeName}" -m quill --action <action>
    "%1"``. quill.exe is the bundled launcher (a stamped copy of pythonw.exe);
    the ``-m quill`` is required so pythonw runs QUILL with the verb and file as
    arguments rather than trying to execute the selected file as a script, and
    the file path and verb then reach the same dispatch as the in-app menu.
    """

    selected = tuple(verbs) if verbs is not None else default_shell_verbs()
    lines: list[str] = []
    for verb in selected:
        key_name = f"Quill.{verb.verb_id}"
        label = verb.label.replace('"', '""')
        # Inno escapes a literal double-quote inside a string value as "".
        command = f'"""{{app}}\\{{#AppExeName}}"" -m quill --action {verb.action} ""%1"""'
        for extension in verb.extensions:
            base = f"Software\\Classes\\SystemFileAssociations\\{extension}\\shell\\{key_name}"
            lines.append(
                f'Root: HKCU; Subkey: "{base}";'
                f' ValueType: string; ValueName: ""; ValueData: "{label}";'
                " Flags: uninsdeletekey; Check: WantsShellVerbs"
            )
            lines.append(
                f'Root: HKCU; Subkey: "{base}";'
                f' ValueType: string; ValueName: "MUIVerb"; ValueData: "{label}";'
                " Check: WantsShellVerbs"
            )
            lines.append(
                f'Root: HKCU; Subkey: "{base}\\command";'
                f' ValueType: string; ValueName: ""; ValueData: {command};'
                " Check: WantsShellVerbs"
            )
    return lines


def build_installer_readme(version: str, identity: BuildIdentity) -> str:
    """Return the post-install info page shown by the full installer.

    Deliberately separate from portable\\README.txt which targets users
    running Quill from a USB stick or without an installer.

    Each paragraph is one line: Inno wraps the text itself, and a hard wrap
    in the middle of a sentence is read aloud as a line break. The lines are
    joined with CRLF here and written with :func:`write_installer_readme`,
    which must not translate them again -- until 2026-12 the text was written
    in text mode on Windows, every CRLF became CR CR LF, and the info page ran
    every line into the next ("InstallerPublisher", #3980).
    """
    lines = [
        f"{identity.product_name} {version} — Windows Installer",
        f"Publisher: {identity.publisher}",
        "",
        "Thank you for installing Quill.",
        "",
        "WHERE YOUR DATA LIVES",
        "Quill stores settings, autosaves, dictionaries, and session data in:",
        "%APPDATA%\\Quill",
        "",
        "This folder is separate from the install folder. When you uninstall, "
        "you are asked whether to remove it. Upgrades never touch it.",
        "",
        "GETTING STARTED",
        "Launch Quill from the Start menu, or from the desktop shortcut if you chose one.",
        "Press F1, or open Help > User Guide, for the full guided manual.",
        "A short setup runs the first time Quill starts, to introduce the key features.",
        "",
        "OPTIONAL TOOLS",
        "Extra voices, braille translation, document conversion and similar tools are "
        "not part of this install. Quill offers each one when you first need it, and "
        "you can add any of them at any time from Help > Download Optional Components.",
        "",
        "PORTABLE EDITION",
        "A portable build, which needs no installer and runs from a USB stick or a "
        "managed machine, is available from the Quill releases page on GitHub.",
        "",
        "SUPPORT",
        "https://github.com/Community-Access/quill",
    ]
    return "\r\n".join(lines) + "\r\n"


def write_installer_readme(path: Path, text: str) -> None:
    """Write the installer info page exactly as built, CRLF and all.

    ``newline=""`` turns off text-mode translation: without it, Windows turns
    each CRLF the builder wrote into CR CR LF (#3980).
    """
    path.write_text(text, encoding="utf-8", newline="")


#: The Inno fragment that keeps the arrow keys on the license radio buttons
#: (#3981). It lives in ``installer/``; the generated script includes it by name.
LICENSE_RADIO_FRAGMENT = "license-radio-group.isi"
#: The desktop icon and Launch boxes every family installer offers, worded and
#: defaulted the same (test_installer_desktop_and_launch.py). Copied and
#: included like the license fragment.
FAMILY_CHOICES_FRAGMENT = "desktop-and-launch.isi"

#: "Install the documentation" on the Additional Tasks page, in place of the
#: components list a screen reader cannot read.
DOCS_CHOICE_FRAGMENT = "components-as-tasks.isi"

#: Included by FAMILY_CHOICES_FRAGMENT itself.
PROGRESS_REPORT_FRAGMENT = "progress-report.isi"


def build_inno_setup_script(
    version: str,
    *,
    product_name: str = APP_DISPLAY_NAME,
    publisher: str = APP_ORGANIZATION,
    bundle_braille_pack: bool = False,
    bundle_offline_components: bool = False,
    numeric_version: str | None = None,
    offline_edition: bool = False,
) -> str:
    """Return a production-quality Inno Setup script for the portable bundle.

    The script is assembled line-by-line to avoid the f-string + triple-
    quote pitfalls of templating Inno (which uses ``""`` as its own
    quote-escape) inside a Python triple-quoted string.

    ``product_name`` and ``publisher`` come from ``build/version.toml``
    (via :func:`_build_identity`) so the installer's Add/Remove Programs
    metadata, Start Menu shortcut, and About dialog never drift apart.

    ``offline_edition`` ships the self-contained Offline Edition: a distinct
    AppId + display name so it coexists with (never upgrades) a slim install,
    an ``Offline-Setup`` filename, and -- critically -- the optional
    components are NOT excluded from ``[Files]`` so they install alongside
    the core and the app's resolvers find them bundled (no on-demand fetch).
    """
    # The Offline Edition is a separate app: a distinct AppId means Inno never
    # treats installing it as an upgrade of a slim QUILL (which would reuse the
    # slim install dir and clobber it). The "(Offline Edition)" suffix on the
    # display name gives it its own Program Files folder, Start Menu group, and
    # Add/Remove Programs entry, so it can live on a thumb drive / air-gapped
    # machine next to a regular install without touching it.
    display_name = f"{product_name} (Offline Edition)" if offline_edition else product_name
    app_id = (
        "{{B7F23E91-7A4E-4F2B-9C6D-1E8A0F52B3C7}}"
        if offline_edition
        else "{{6E0A1C52-4A90-4C6E-A8A1-3C2A16E2B7F2}}"
    )

    lines: list[str] = [
        "; Generated by scripts/build_windows_distribution.py",
        "; Edit build_inno_setup_script(), not this file, to change packaging.",
        "",
        f'#define AppName "{display_name}"',
        f'#define AppVersion "{version}"',
        f'#define AppPublisher "{publisher}"',
        '#define AppURL "https://github.com/Community-Access/quill"',
        '#define AppExeName "quill.exe"',
        "",
        "[Setup]",
        "#ifdef Sign",
        "; Code signing (opt-in). Present only when ISCC is invoked with /DSign",
        "; plus a matching /Squilltrusted=<sign command> (see",
        "; compile_inno_setup_installer + scripts/code_signing.py). Inno then signs",
        "; the compiled Setup.exe AND the generated uninstaller. A plain build",
        "; passes neither, so these directives are absent and the unsigned build",
        "; compiles unchanged. See docs/code-signing.md.",
        "SignTool=quilltrusted",
        "SignedUninstaller=yes",
        "#endif",
        f"AppId={app_id}",
        "AppName={#AppName}",
        "AppVersion={#AppVersion}",
        "AppPublisher={#AppPublisher}",
        "AppCopyright=Copyright (c) 2026 Jeff Bishop",
        "VersionInfoCopyright=Copyright (c) 2026 Jeff Bishop",
        "AppPublisherURL={#AppURL}",
        "AppSupportURL={#AppURL}",
        "AppUpdatesURL={#AppURL}",
        # Inno Setup's VersionInfoVersion directive requires a numeric
        # quadruple (Major.Minor.Build.Revision) for the Windows VERSIONINFO
        # resource; the user-visible "0.7.0 Beta 1" string cannot be
        # parsed. Default to <base>.0.0 if the caller did not pass an
        # explicit numeric_version.
        f"VersionInfoVersion={numeric_version or '0.0.0.0'}",
        "VersionInfoCompany={#AppPublisher}",
        "VersionInfoDescription={#AppName} accessible writing environment",
        "DefaultDirName={autopf}\\{#AppName}",
        "DefaultGroupName={#AppName}",
        "DisableDirPage=no",
        "DisableProgramGroupPage=auto",
        "AllowNoIcons=yes",
        "PrivilegesRequired=lowest",
        "PrivilegesRequiredOverridesAllowed=dialog",
        "; The bundle ships the amd64 embedded Python runtime, so refuse to",
        "; install it on a non-x64-compatible CPU and place it in the real",
        "; 64-bit Program Files (not the x86 folder). x64compatible also covers",
        "; ARM64 Windows, which runs the x64 runtime under emulation.",
        "; (Requires Inno Setup 7, like every script in the family.)",
        "ArchitecturesAllowed=x64compatible",
        "ArchitecturesInstallIn64BitMode=x64compatible",
        "; Quill targets Windows 10 and 11: the zero-install OCR backend, winget",
        "; Node bootstrap, and modern wxPython all assume Windows 10+.",
        "MinVersion=10.0",
        "; The file-association and Send-to-Quill tasks write Explorer keys, so",
        "; tell Windows to refresh association/icon caches after install.",
        "ChangesAssociations=yes",
        (
            f"OutputBaseFilename=Quill-Offline-Setup-{version}"
            if offline_edition
            else f"OutputBaseFilename=Quill-for-All-Setup-{version}"
        ),
        "; 64-bit Setup (Inno 7) for parity across the family (and high-entropy ASLR).",
        "; No enlarged dictionary: QUILL fetches ffmpeg on demand rather than bundling",
        "; the near-identical ffmpeg/ffprobe pair, so there is no big twin to dedupe",
        "; and a large dictionary would only tax the installing machine's memory.",
        "SetupArchitecture=x64",
        "Compression=lzma2/ultra",
        "SolidCompression=yes",
        "WizardStyle=modern",
        "; Force-close any processes that lock app files before copying new ones.",
        "; This avoids silent upgrade failures on in-use binaries.",
        "CloseApplications=force",
        "RestartApplications=no",
        "UninstallDisplayName={#AppName} {#AppVersion}",
        "; The bundled launcher carries a real icon so Add/Remove Programs",
        "; shows one. BundledLauncherPath (see [Code]) is {app}\\quill.exe -- a",
        "; VERSIONINFO-stamped copy of pythonw.exe (see _stamp_quill_launcher)",
        "; that sits next to the flattened embedded runtime -- then plain",
        "; pythonw.exe, and gracefully returns blank when no bundled runtime",
        "; is present (e.g. a dev build), in which case no icon is shown.",
        "UninstallDisplayIcon={code:BundledLauncherPath}",
        "LicenseFile=LICENSE",
        "InfoAfterFile=README-installer.txt",
        "SetupLogging=yes",
        "",
        "[Languages]",
        'Name: "english"; MessagesFile: "compiler:Default.isl"',
        "",
        "; There is no [Tasks] section and no postinstall [Run] entry, on purpose.",
        "; Both put their checkboxes in the wizard's TNewCheckListBox, a custom-drawn",
        "; control that does not expose its checked state: a screen reader announces",
        '; every box as "not checked" whatever it is. The [Code] section builds the',
        "; same choices out of native Windows checkboxes (TNewCheckBox), which",
        "; announce checked and not checked: the four former tasks on an Additional",
        "; Tasks page (WantsFileAssoc, WantsShellVerbs, WantsCompanionIcons,",
        "; WantsAddToPath), all unchecked, and the former run entries on the Finished",
        "; page. The desktop icon box at the top of that page and the Launch box on",
        "; the Finished page are the family's, from desktop-and-launch.isi, worded",
        "; and defaulted as in every family installer.",
        "; tests/unit/scripts/test_installer_accessible_checkboxes.py keeps it so.",
        "",
        "; The documentation is the one choice, as in every family installer: a",
        "; checkbox on the Additional Tasks page (components-as-tasks.isi), never a",
        "; components page. Every optional tool is fetched on demand from its",
        "; verified source instead. Pandoc, Piper, Node.js, the braille",
        "; pack, whisper.cpp, Kokoro, DECtalk, and eSpeak-NG all download at point",
        "; of use (PRD 10.2.x footprint unbundle). Quill's core -- the Writing",
        "; Assistant and everything else -- ships unconditionally in the main",
        "; bundle below.",
        "[Types]",
        'Name: "full"; Description: "Full installation (recommended)"',
        'Name: "compact"; Description: "Compact installation (program only, no bundled documentation)"',
        'Name: "custom"; Description: "Custom installation"; Flags: iscustom',
        "",
        "[Components]",
        'Name: "main"; Description: "{#AppName} (required)"; Types: full compact custom; Flags: fixed',
        'Name: "docs"; Description: "Documentation (User Guide, GitHub Guide, Release Notes)";'
        " Types: full custom",
        "",
        "[InstallDelete]",
        "; Upgrade hygiene -- the single most important fix for reliable upgrades.",
        "; Inno only overlays the new [Files] on top of an existing install; it",
        "; never removes files the new build no longer ships. So a first-party",
        "; module renamed, moved, or deleted between releases (and any stale",
        "; __pycache__) would otherwise linger next to the new code and cause the",
        "; ImportError / AttributeError version-skew crashes we hit on upgrade.",
        ";",
        "; Scope this to exactly what changes release-to-release and is the proven",
        "; risk: our own 'quill' package. Wiping it before [Files] re-lays it makes",
        "; every install a clean, self-consistent copy of our code, while leaving",
        "; the embedded Python runtime and third-party site-packages in place --",
        "; those keep stable module names, are overwritten as needed by the",
        "; ignoreversion [Files] entry, and re-extracting the whole runtime every",
        "; upgrade would only make installs slow for no safety gain. Bundled",
        "; tools/voices/braille live under {app}\\tools and {app}\\vendor; user",
        "; documents live in %APPDATA%\\Quill -- neither is touched here.",
        'Type: filesandordirs; Name: "{app}\\Lib\\site-packages\\quill"',
        'Type: filesandordirs; Name: "{app}\\__pycache__"',
        "; Upgrade cleanup (flat layout). A pre-flatten install kept the embedded",
        "; runtime under {app}\\python with an orphaned root quill.exe. The runtime",
        "; now lives flattened in {app}, so installing this build OVER an old nested",
        "; install must wipe the stale {app}\\python tree -- Inno only overlays new",
        "; [Files] and never removes it, so it would otherwise linger forever as",
        "; orphaned cruft (~150 MB, and a second dead quill.exe). It holds no user",
        "; data (that is %APPDATA%\\Quill or {app}\\data), so this is always safe;",
        "; on a clean or already-flat install the dir is absent and this is a no-op.",
        'Type: filesandordirs; Name: "{app}\\python"',
        "; NOTE: user CONFIG in %APPDATA%\\Quill (settings.json, keymap.json,",
        "; features.json) is intentionally NOT deleted here. Those stores now",
        "; carry forward safely across releases -- each is a delta of the user's",
        "; overrides stamped with a schema version, so changed/added defaults",
        "; reach the user automatically while their customizations are preserved,",
        "; and a pre-migration backup is written before any one-time conversion",
        "; (see quill.core.settings_migration / keymap.merge_keymaps). An earlier",
        "; beta reset these on every install for a clean slate; that is no longer",
        "; needed now that migration protects the data.",
        "",
        "[Files]",
    ]
    # Node.js and WordPress Playground are bundled for the Workbench's fully
    # local Practice Site.
    # The build-artifact/dev-only entries are excluded
    # either way, including DECtalk, whose redistribution rights are unconfirmed.
    # The remaining four (Pandoc, eSpeak-NG, whisper.cpp's binary and the braille
    # pack) are only excluded for the regular/smaller installer;
    # --bundle-offline lifts the exclusion so a locally staged copy (via --pandoc-dir/
    # --espeak-dir/--whisper-dir/--braille-pack-dir) ships inside the
    # compiled .exe. Kokoro's model files (kokoro-models\*) are handled the same way
    # but auto-stage under --bundle-offline with no flag required (see the
    # kokoro_dir/_stage_kokoro call site above), as does whisper.cpp's default GGML
    # model and Piper's engine zip + starter voices (speech-models-bundled\*,
    # see _stage_whisper_model / _stage_piper_offline -- auto-staged, so there
    # is no matching --*-dir override for either). Every
    # on-demand engine's pip package tree (wheels\<name>\*: kokoro, faster-whisper,
    # vosk, mp3 -- see _stage_pip_wheelhouse) auto-stages the same way. Together
    # these mean whisper.cpp (the default), Kokoro, Piper, Faster Whisper, Vosk,
    # and MP3 support all work with zero network access under a genuine Offline
    # Edition. (tools\speech\piper\* stays excluded: that path is only ever a
    # legacy locally-staged binary; the offline bundle lives under
    # speech-models-bundled\piper and installs to user data on demand.)
    _always_excluded = "docs\\QUILL-PRD.md,tools\\speech\\piper\\*,tools\\speech\\dectalk\\*,_tool-download\\*,_speech-download\\*,*\\__pycache__\\*"
    _optional_component_excludes = (
        "tools\\pandoc\\*,tools\\speech\\espeak-ng\\*,"
        "tools\\speech\\whispercpp\\*,vendor\\braille-pack\\*,kokoro-models\\*,"
        # Not speech-models-bundled\\* wholesale any more: the Vosk model
        # inside it ships in every build (chapters have to work on first
        # launch), so only the Offline-Edition members are excluded here.
        "speech-models-bundled\\whispercpp\\*,speech-models-bundled\\piper\\*,"
        "wheels\\kokoro\\*,wheels\\faster-whisper\\*,wheels\\vosk\\*,wheels\\mp3\\*"
    )
    _files_excludes = (
        _always_excluded
        if bundle_offline_components
        else f"{_always_excluded},{_optional_component_excludes}"
    )
    lines += [
        f'Source: "..\\portable\\*"; DestDir: "{{app}}";'
        " Flags: ignoreversion recursesubdirs createallsubdirs;"
        f' Excludes: "\\docs\\*,{_files_excludes}"',
        "; The guides are the Documentation box's; the changelog and What's New",
        "; always go in, because Help opens them (quill.ui.whats_new).",
        *(
            f'Source: "..\\portable\\docs\\{name}"; DestDir: "{{app}}\\docs"; Components: main;'
            " Flags: ignoreversion skipifsourcedoesntexist"
            for name in ("CHANGELOG.html", "CHANGELOG.md", "whats-new-*.html")
        ),
        'Source: "..\\portable\\docs\\*"; DestDir: "{app}\\docs"; Components: docs;'
        " Flags: ignoreversion recursesubdirs createallsubdirs;"
        ' Excludes: "QUILL-PRD.md,CHANGELOG.html,CHANGELOG.md,whats-new-*.html"',
    ]
    if bundle_offline_components:
        lines += [
            "; Offline Edition: every optional component (Pandoc, Piper, whisper.cpp,",
            "; Kokoro, eSpeak-NG, the braille pack) staged via --*-dir flags",
            "; ships inside this installer, so no internet connection is ever needed",
            "; after install. [InstallDelete] never touches an upgrader's existing",
            "; {app} copies.",
            "",
        ]
    else:
        lines += [
            "; Only Quill's core bundle is installed. Every optional component --",
            "; Pandoc, Piper, Node.js, the braille pack, whisper.cpp, Kokoro,",
            "; and eSpeak-NG -- is fetched on demand to %APPDATA%\\Quill (verified,",
            "; pinned release assets or official builds), which the app's resolvers",
            "; prefer. The Excludes above keep any locally staged copy (from a --*-dir",
            "; dev build) out of the shipped installer; [InstallDelete] never touches",
            "; an upgrader's existing {app} copies.",
            "",
        ]
    lines += [
        "[Icons]",
        'Name: "{group}\\{#AppName}"; Filename: "{code:BundledLauncherPath}"; Parameters: "-m quill"; WorkingDir: "{app}"; Check: HasBundledLauncher',
        'Name: "{group}\\{#AppName}"; Filename: "{app}\\{#AppExeName}"; WorkingDir: "{app}"; Check: not HasBundledLauncher',
        'Name: "{group}\\{#AppName} README"; Filename: "{app}\\README.txt"',
        (
            'Name: "{group}\\{#AppName} User Guide"; Filename: "{app}\\docs\\userguide.html"; Components: docs'
        ),
        (
            'Name: "{group}\\{#AppName} GitHub Guide";'
            ' Filename: "{app}\\docs\\github-guide\\github-guide.html"; Components: docs'
        ),
        'Name: "{group}\\Uninstall {#AppName}"; Filename: "{uninstallexe}"',
        "; The desktop icon is the family's opt-in box (desktop-and-launch.isi).",
        'Name: "{autodesktop}\\{#AppName}"; Filename: "{code:BundledLauncherPath}"; Parameters: "-m quill";'
        ' WorkingDir: "{app}"; Check: WantsDesktopIcon and HasBundledLauncher',
        'Name: "{autodesktop}\\{#AppName}"; Filename: "{app}\\{#AppExeName}";'
        ' WorkingDir: "{app}"; Check: WantsDesktopIcon and not HasBundledLauncher',
        "; Explorer's Send To > Convert with Scribe for Documents (Scribe PRD 8.10),",
        "; opt-in: QUILL starts (or the running QUILL comes forward) with the files",
        "; and opens the Convert dialog, which asks before anything is sent.",
        'Name: "{usersendto}\\Convert with Scribe for Documents";'
        ' Filename: "{code:BundledLauncherPath}"; Parameters: "-m quill --action scribe";'
        ' WorkingDir: "{app}"; Check: WantsScribeSendTo and HasBundledLauncher',
        'Name: "{usersendto}\\Convert with Scribe for Documents";'
        ' Filename: "{app}\\{#AppExeName}"; Parameters: "--action scribe";'
        ' WorkingDir: "{app}"; Check: WantsScribeSendTo and not HasBundledLauncher',
        "; Companion apps: Quill Radio runs Radio standalone (quill/apps/*;",
        "; PRD 5.89e). QUILL Cast is gated out of public 1.0.0 builds",
        "; (RELEASED_APPS) so it gets no shortcuts. Start Menu entry always;",
        "; the desktop icon is the opt-in companion-icons checkbox (see [Code]).",
        'Name: "{group}\\Quill Radio"; Filename: "{code:BundledLauncherPath}";'
        ' Parameters: "-m quill.apps.radio"; WorkingDir: "{app}"; Check: HasBundledLauncher',
        'Name: "{group}\\Quill Radio"; Filename: "{app}\\{#AppExeName}";'
        ' Parameters: "-m quill.apps.radio"; WorkingDir: "{app}"; Check: not HasBundledLauncher',
        'Name: "{autodesktop}\\Quill Radio"; Filename: "{code:BundledLauncherPath}";'
        ' Parameters: "-m quill.apps.radio"; WorkingDir: "{app}";'
        " Check: WantsCompanionIcons and HasBundledLauncher",
        'Name: "{autodesktop}\\Quill Radio"; Filename: "{app}\\{#AppExeName}";'
        ' Parameters: "-m quill.apps.radio"; WorkingDir: "{app}";'
        " Check: WantsCompanionIcons and not HasBundledLauncher",
        "",
        "[Registry]",
        "; Register Quill in the OpenWithList for common text formats. We",
        "; never overwrite the user's chosen default app for any extension.",
        # Inno uses "" as an escaped quote inside a string; we feed it via
        # Python str.format-style concatenation to keep the file readable.
        (
            "Root: HKCU;"
            ' Subkey: "Software\\Classes\\Applications\\{#AppExeName}\\shell\\open\\command";'
            ' ValueType: string; ValueName: "";'
            ' ValueData: """{app}\\{#AppExeName}"" -m quill ""%1""";'
            " Flags: uninsdeletekey; Check: WantsFileAssoc"
        ),
    ]
    for extension in (".txt", ".md", ".rst", ".log", ".csv", ".json"):
        lines.append(
            f'Root: HKCU; Subkey: "Software\\Classes\\{extension}\\OpenWithList\\{{#AppExeName}}";'
            " Flags: uninsdeletekey; Check: WantsFileAssoc"
        )
    lines += [
        "; The formats quill/io actually reads and writes were missing from this",
        "; list until 2026-09-16: somebody who installed QUILL to open .docx files",
        "; could not reach it from Explorer's Open With, which is the one menu",
        '; Windows offers for "open this in something else" (bad.md A2). Still',
        "; never the default handler.",
    ]
    for extension in (".rtf", ".docx", ".odt", ".html", ".htm", ".epub"):
        lines.append(
            f'Root: HKCU; Subkey: "Software\\Classes\\{extension}\\OpenWithList\\{{#AppExeName}}";'
            " Flags: uninsdeletekey; Check: WantsFileAssoc"
        )
    lines += [""]
    lines += build_text_editor_registry_lines()
    lines += [
        "",
        '; "Send to Quill" file right-click verbs (SHELL-3). Generated from',
        "; quill.core.shell_verbs so the installer, runtime registry writer, CLI",
        "; --action map, and Settings toggles stay in lockstep. Opt-in via the",
        "; WantsShellVerbs checkbox; uninsdeletekey removes them on uninstall.",
    ]
    lines += build_shell_verb_registry_lines()
    lines += [
        "",
        "; community#941: opt-in PATH registration (WantsAddToPath). Per-user only",
        "; (HKCU) -- no elevation needed and no other account is touched. The",
        "; actual add/remove happens in [Code] (EnvAddToPath / EnvRemoveFromPath",
        "; below), not a declarative [Registry] entry -- that gives install *and*",
        "; uninstall symmetry (a plain [Registry] value has no safe way to undo a",
        "; delimited PATH append on uninstall) plus a live WM_SETTINGCHANGE",
        "; broadcast so an already-open shell picks up the change immediately.",
        "",
        "[UninstallDelete]",
        "; Always remove install-dir build junk. Whether to also remove the",
        "; user's data in %APPDATA%\\Quill is decided by an explicit prompt in",
        "; [Code] below -- we never silently keep or wipe it.",
        'Type: filesandordirs; Name: "{app}\\__pycache__"',
        "; {app}\\Lib is the bundled embedded runtime's library tree: wholly owned",
        "; by Quill, no user data lives there (that's %APPDATA%\\Quill). Python",
        "; generates __pycache__ dirs across Lib\\site-packages on first run (the",
        "; build uses --no-compile), and those nest arbitrarily deep, so the only",
        "; reliable cleanup is removing the whole tree rather than chasing",
        "; specific __pycache__ paths.",
        'Type: filesandordirs; Name: "{app}\\Lib"',
        "",
        "[Code]",
        "// -- Bundled launcher resolution ------------------------------------------------",
        "// The embedded runtime is flattened into {app}: python314.dll, python314.zip,",
        "// the .pyd modules and python314._pth sit at the install root next to",
        "// {app}\\quill.exe (a VERSIONINFO-stamped copy of pythonw.exe, issue #615).",
        "// So {app}\\quill.exe loads the bundled interpreter in isolation (correct",
        "// sys.prefix, pywin32 bootstrap runs) and the sitecustomize self-run hook",
        "// starts QUILL. pythonw.exe is the no-stamp fallback; both are absent only",
        "// in a dev build with no bundled runtime, where this returns blank and no",
        "// shortcut/icon is wired.",
        "function BundledLauncherPath(Param: String): String;",
        "begin",
        "  if FileExists(ExpandConstant('{app}\\quill.exe')) then",
        "    Result := ExpandConstant('{app}\\quill.exe')",
        "  else if FileExists(ExpandConstant('{app}\\pythonw.exe')) then",
        "    Result := ExpandConstant('{app}\\pythonw.exe')",
        "  else",
        "    Result := '';",
        "end;",
        "",
        "function HasBundledLauncher(): Boolean;",
        "begin",
        "  Result := BundledLauncherPath('') <> '';",
        "end;",
        "",
        "// -- The family's desktop icon and Launch boxes ---------------------------",
        "// desktop-and-launch.isi builds both, as in every family installer; QUILL",
        "// starts through its bundled launcher, so it says how to launch.",
        "#define FamilyLaunchCustom",
        "procedure FamilyLaunchApp();",
        "var",
        "  ErrorCode: Integer;",
        "begin",
        "  if HasBundledLauncher() then",
        "    ExecAsOriginalUser(BundledLauncherPath(''), '-m quill', ExpandConstant('{app}'),",
        "      SW_SHOWNORMAL, ewNoWait, ErrorCode)",
        "  else",
        "    ExecAsOriginalUser(ExpandConstant('{app}\\{#AppExeName}'), '',",
        "      ExpandConstant('{app}'), SW_SHOWNORMAL, ewNoWait, ErrorCode);",
        "end;",
        "",
        f'#include "{FAMILY_CHOICES_FRAGMENT}"',
        f'#include "{DOCS_CHOICE_FRAGMENT}"',
        "",
        "[Code]",
        "// -- Native checkboxes (no [Tasks], no postinstall [Run]) -----------------",
        "// TNewCheckBox is a real Windows BUTTON control, so a screen reader hears",
        "// 'checked' and 'not checked'. The check list box that [Tasks] and",
        "// postinstall [Run] entries use is custom-drawn and always reads as not",
        "// checked.",
        "var",
        "  FileAssocCheck: TNewCheckBox;",
        "  ShellVerbsCheck: TNewCheckBox;",
        "  ScribeSendToCheck: TNewCheckBox;",
        "  CompanionIconsCheck: TNewCheckBox;",
        "  AddToPathCheck: TNewCheckBox;",
        "  ViewReadmeCheck: TNewCheckBox;",
        "  ViewGuideCheck: TNewCheckBox;",
        "",
        "// One checkbox and, under it, a wrapped line of detail. TNewCheckBox cannot",
        "// wrap, so the caption -- which is what a screen reader speaks -- is kept",
        "// short enough to fit and carries the whole choice; the detail line holds",
        "// the rest of the former task description. Top advances past both.",
        "function AddTaskCheck(Page: TWizardPage; var Top: Integer;",
        "  Caption, Detail: String): TNewCheckBox;",
        "var",
        "  Note: TNewStaticText;",
        "begin",
        "  Result := TNewCheckBox.Create(Page);",
        "  Result.Parent := Page.Surface;",
        "  Result.Left := 0;",
        "  Result.Top := Top;",
        "  Result.Width := Page.SurfaceWidth;",
        "  Result.Caption := Caption;",
        "  Result.Checked := False;",
        "  Note := TNewStaticText.Create(Page);",
        "  Note.AutoSize := False;",
        "  Note.WordWrap := True;",
        "  Note.Left := ScaleX(18);",
        "  Note.Top := Result.Top + Result.Height + ScaleY(2);",
        "  Note.Width := Page.SurfaceWidth - Note.Left;",
        "  Note.Caption := Detail;",
        "  Note.Parent := Page.Surface;",
        "  Note.AdjustHeight;",
        "  Top := Note.Top + Note.Height + ScaleY(10);",
        "end;",
        "",
        "procedure InitializeWizard;",
        "var",
        "  TasksPage: TWizardPage;",
        "  Top: Integer;",
        "begin",
        "  // Where the [Tasks] page was (after the Start Menu folder page), with the",
        "  // same four choices, all unchecked by default as the tasks were, under",
        "  // the family's desktop icon box (desktop-and-launch.isi).",
        "  TasksPage := FamilyTasksPage();",
        "  Top := DesktopIconCheck.Top + DesktopIconCheck.Height + ScaleY(10);",
        "  FileAssocCheck := AddTaskCheck(TasksPage, Top,",
        "    'Add Quill to the &Open With menu for text files',",
        "    'Common text and document formats (.txt, .md, .rst, .log, .csv, .json' +",
        "    ' and more). Never makes Quill the default app.');",
        "  ShellVerbsCheck := AddTaskCheck(TasksPage, Top,",
        "    'Add \"&Send to Quill\" to the file right-click menu',",
        "    'OCR, Open and Read aloud actions for supported files.');",
        "  ScribeSendToCheck := AddTaskCheck(TasksPage, Top,",
        "    'Add \"&Convert with Scribe for Documents\" to Send To',",
        "    'Sends the files you choose to Scribe for Documents, an online service.' +",
        "    ' QUILL shows what will be sent and asks first, every time.');",
        "  CompanionIconsCheck := AddTaskCheck(TasksPage, Top,",
        "    'Create a desktop icon for Quill &Radio',",
        "    'Quill Radio is the standalone internet radio app.');",
        "  // community#941: launching quill from a terminal or a shortcut's Target",
        "  // field needs the install directory on PATH. Opt-in, like the others --",
        "  // PATH is shared system/user state, so this is never silently applied.",
        "  AddToPathCheck := AddTaskCheck(TasksPage, Top,",
        "    'Add Quill to &PATH',",
        "    'Lets you run \"quill\" from a terminal or a shortcut Target field' +",
        "    ' without the full path.');",
        "end;",
        "",
        "function WantsFileAssoc(): Boolean;",
        "begin",
        "  Result := (FileAssocCheck <> nil) and FileAssocCheck.Checked;",
        "end;",
        "",
        "function WantsShellVerbs(): Boolean;",
        "begin",
        "  Result := (ShellVerbsCheck <> nil) and ShellVerbsCheck.Checked;",
        "end;",
        "",
        "function WantsScribeSendTo(): Boolean;",
        "begin",
        "  Result := (ScribeSendToCheck <> nil) and ScribeSendToCheck.Checked;",
        "end;",
        "",
        "function WantsCompanionIcons(): Boolean;",
        "begin",
        "  Result := (CompanionIconsCheck <> nil) and CompanionIconsCheck.Checked;",
        "end;",
        "",
        "function WantsAddToPath(): Boolean;",
        "begin",
        "  Result := (AddToPathCheck <> nil) and AddToPathCheck.Checked;",
        "end;",
        "",
        "function AddFinishedCheck(Top: Integer; Caption: String): TNewCheckBox;",
        "begin",
        "  Result := TNewCheckBox.Create(WizardForm);",
        "  Result.Parent := WizardForm.FinishedPage;",
        "  Result.Left := WizardForm.FinishedLabel.Left;",
        "  Result.Top := Top;",
        "  Result.Width := WizardForm.FinishedLabel.Width;",
        "  Result.Caption := Caption;",
        "  Result.Checked := False;",
        "end;",
        "",
        "procedure CurPageChanged(CurPageID: Integer);",
        "begin",
        "  // The two former postinstall view entries, built when the Finished page",
        "  // is reached (its label is only laid out by then), each unchecked as the",
        "  // entries were, under the family's Launch box (desktop-and-launch.isi).",
        "  // FamilyLaunchCheck is nil in a silent install (they were skipifsilent)",
        "  // and when the page is asking to restart (Setup hides its run list then).",
        "  if (CurPageID = wpFinished) and (ViewReadmeCheck = nil)",
        "     and (FamilyLaunchCheck() <> nil) then",
        "  begin",
        "    ViewReadmeCheck := AddFinishedCheck(LaunchCheck.Top +",
        "      LaunchCheck.Height + ScaleY(8), 'View the Quill &README');",
        "    if WizardIsComponentSelected('docs') then",
        "      ViewGuideCheck := AddFinishedCheck(ViewReadmeCheck.Top +",
        "        ViewReadmeCheck.Height + ScaleY(8), 'View the User &Guide');",
        "  end;",
        "end;",
        "",
        "function NextButtonClick(CurPageID: Integer): Boolean;",
        "var",
        "  ErrorCode: Integer;",
        "begin",
        "  Result := True;",
        "  // The Finish button arrives here as wpFinished. As the original",
        "  // (non-elevated) user and without waiting, which is what Setup did for",
        "  // the postinstall nowait / shellexec entries these replace. The Launch box",
        "  // is desktop-and-launch.isi's, and starts QUILL through FamilyLaunchApp.",
        "  if (CurPageID <> wpFinished) or (ViewReadmeCheck = nil) or WizardSilent then",
        "    Exit;",
        "  if ViewReadmeCheck.Checked then",
        "    ShellExecAsOriginalUser('', ExpandConstant('{app}\\README.txt'), '', '',",
        "      SW_SHOWNORMAL, ewNoWait, ErrorCode);",
        "  if (ViewGuideCheck <> nil) and ViewGuideCheck.Checked then",
        "    ShellExecAsOriginalUser('', ExpandConstant('{app}\\docs\\userguide.html'), '', '',",
        "      SW_SHOWNORMAL, ewNoWait, ErrorCode);",
        "end;",
        "",
        "// -- PATH management (opt-in WantsAddToPath checkbox, #941) ----------------",
        "// Adds/removes {app} in HKCU\\Environment\\Path (per-user, no admin needed --",
        "// matches PrivilegesRequired=lowest) so 'quill <file>' works from a shell",
        "// without typing the full install path. TStringList does the split/join so",
        "// there is no fragile substring-offset arithmetic on a system-important value.",
        "const",
        "  EnvHWND_BROADCAST = $FFFF;",
        "  EnvWM_SETTINGCHANGE = $001A;",
        "  EnvSMTO_ABORTIFHUNG = $0002;",
        "",
        "function SendMessageTimeoutA(hWnd: Longint; Msg: Longint; wParam: Longint;",
        "  lParam: String; fuFlags: Longint; uTimeout: Longint; var lpdwResult: Longint): Longint;",
        "  external 'SendMessageTimeoutA@user32.dll stdcall';",
        "",
        "procedure EnvBroadcastChange();",
        "var",
        "  ResultCode: Longint;",
        "begin",
        "  // Lets already-running Explorer pick up the new PATH so a freshly opened",
        "  // Command Prompt/PowerShell sees it without a full sign-out; a 5s timeout",
        "  // keeps a hung listener from blocking the installer.",
        "  SendMessageTimeoutA(EnvHWND_BROADCAST, EnvWM_SETTINGCHANGE, 0, 'Environment',",
        "    EnvSMTO_ABORTIFHUNG, 5000, ResultCode);",
        "end;",
        "",
        "function EnvIndexOfPath(Paths, Dir: String): Integer;",
        "var",
        "  List: TStringList;",
        "  I: Integer;",
        "begin",
        "  Result := -1;",
        "  List := TStringList.Create;",
        "  try",
        "    List.Delimiter := ';';",
        "    List.StrictDelimiter := True;",
        "    List.DelimitedText := Paths;",
        "    for I := 0 to List.Count - 1 do",
        "    begin",
        "      if Lowercase(Trim(List[I])) = Lowercase(Trim(Dir)) then",
        "      begin",
        "        Result := I;",
        "        Break;",
        "      end;",
        "    end;",
        "  finally",
        "    List.Free;",
        "  end;",
        "end;",
        "",
        "procedure EnvAddToPath(Dir: String);",
        "var",
        "  Paths: String;",
        "begin",
        "  if not RegQueryStringValue(HKEY_CURRENT_USER, 'Environment', 'Path', Paths) then",
        "    Paths := '';",
        "  if EnvIndexOfPath(Paths, Dir) >= 0 then",
        "    Exit;  // already present -- an upgrade or a re-run of the task",
        "  if (Paths <> '') and (Paths[Length(Paths)] <> ';') then",
        "    Paths := Paths + ';';",
        "  Paths := Paths + Dir;",
        "  RegWriteExpandStringValue(HKEY_CURRENT_USER, 'Environment', 'Path', Paths);",
        "  EnvBroadcastChange();",
        "end;",
        "",
        "procedure EnvRemoveFromPath(Dir: String);",
        "var",
        "  Paths: String;",
        "  List: TStringList;",
        "  Idx: Integer;",
        "begin",
        "  if not RegQueryStringValue(HKEY_CURRENT_USER, 'Environment', 'Path', Paths) then",
        "    Exit;",
        "  Idx := EnvIndexOfPath(Paths, Dir);",
        "  if Idx < 0 then",
        "    Exit;  // never added, or already removed",
        "  List := TStringList.Create;",
        "  try",
        "    List.Delimiter := ';';",
        "    List.StrictDelimiter := True;",
        "    List.DelimitedText := Paths;",
        "    List.Delete(Idx);",
        "    RegWriteExpandStringValue(HKEY_CURRENT_USER, 'Environment', 'Path', List.DelimitedText);",
        "  finally",
        "    List.Free;",
        "  end;",
        "  EnvBroadcastChange();",
        "end;",
        "",
        "// -- Post-install: write the new-install marker -----------------------------",
        "// The new-install marker tells the app to re-run the setup wizard on first",
        "// launch even when %APPDATA% settings from a prior install say it completed.",
        "// Node.js is no longer bundled or offered here; the app installs it on",
        "// demand (quill/core/node_install.py) if a Node Quillin needs it.",
        "procedure CurStepChanged(CurStep: TSetupStep);",
        "var",
        "  StaleShortcut: String;",
        "begin",
        "  if CurStep = ssInstall then",
        "  begin",
        "    // Remove any pre-existing desktop shortcut before [Icons] recreates",
        "    // it, so an upgrade never leaves a shortcut pointing at a launcher",
        "    // that no longer exists. Earlier installs targeted run-quill.cmd",
        "    // (beta 1) or, in the nested layout, quill.exe inside the old python",
        "    // subfolder -- both now invalid (the runtime is flattened into {app}",
        "    // and the stale python subfolder is wiped by [InstallDelete] above).",
        "    // [Icons] then recreates the shortcut, when the desktop icon box is",
        "    // checked (it starts checked when one was there), pointing at the flat,",
        "    // self-running {app}\\quill.exe (via BundledLauncherPath).",
        "    StaleShortcut := ExpandConstant('{autodesktop}\\{#AppName}.lnk');",
        "    if FileExists(StaleShortcut) then",
        "      DeleteFile(StaleShortcut);",
        "  end;",
        "  if CurStep = ssPostInstall then",
        "  begin",
        "    SaveStringToFile(ExpandConstant('{app}\\quill-new-install.txt'), 'new-install', False);",
        "    if WantsAddToPath() then",
        "      EnvAddToPath(ExpandConstant('{app}'));",
        "  end;",
        "end;",
        "",
        "// -- Uninstall: discover a custom data location ----------------------------",
        "// When the user chose a custom data folder, save_storage_mode writes",
        '// {"mode":"custom","path":"..."} into storage-mode.json under',
        "// %APPDATA%\\Quill (quill.core.storage_mode). The pointer therefore lives",
        "// INSIDE the folder the uninstaller deletes, so it must be read first --",
        "// otherwise the custom directory is silently orphaned on 'remove all data'.",
        "// JSON stores backslashes doubled, so they are collapsed after extraction.",
        "// Win32 UTF-8 decode (CP_UTF8 = 65001); Inno's String(AnsiString) would",
        "// use the ANSI code page instead.",
        "function MultiByteToWideChar(CodePage: Cardinal; Flags: Cardinal; Src: AnsiString; SrcLen: Integer; Dst: String; DstLen: Integer): Integer;",
        "  external 'MultiByteToWideChar@kernel32.dll stdcall';",
        "",
        "function Utf8ToString(const Raw: AnsiString): String;",
        "var",
        "  N: Integer;",
        "begin",
        "  Result := '';",
        "  if Length(Raw) = 0 then",
        "    Exit;",
        "  N := MultiByteToWideChar(65001, 0, Raw, Length(Raw), Result, 0);",
        "  if N <= 0 then",
        "  begin",
        "    Result := String(Raw);",
        "    Exit;",
        "  end;",
        "  SetLength(Result, N);",
        "  MultiByteToWideChar(65001, 0, Raw, Length(Raw), Result, N);",
        "end;",
        "",
        "// JSON writes a backslash in a path as a doubled backslash.",
        "function JsonUnescape(const S: String): String;",
        "begin",
        "  Result := S;",
        "  StringChangeEx(Result, '\\\\', '\\', True);",
        "end;",
        "",
        "function ReadCustomDataDir(): String;",
        "var",
        "  ModeFile: String;",
        "  Raw: AnsiString;",
        "  S: String;",
        "  P, Q: Integer;",
        "begin",
        "  Result := '';",
        "  ModeFile := ExpandConstant('{userappdata}\\Quill\\storage-mode.json');",
        "  if not FileExists(ModeFile) then",
        "    Exit;",
        "  if not LoadStringFromFile(ModeFile, Raw) then",
        "    Exit;",
        "  // write_json_atomic writes UTF-8: decode it as such, not as the ANSI code",
        "  // page, or a path with an accented letter never matches DirExists.",
        "  S := Utf8ToString(Raw);",
        "  // Only honour an explicit custom mode; appdata/portable have no path.",
        "  if Pos('\"custom\"', S) = 0 then",
        "    Exit;",
        "  P := Pos('\"path\"', S);",
        "  if P = 0 then",
        "    Exit;",
        "  S := Copy(S, P + 6, Length(S));",
        "  P := Pos(':', S);",
        "  if P = 0 then",
        "    Exit;",
        "  S := Copy(S, P + 1, Length(S));",
        "  P := Pos('\"', S);",
        "  if P = 0 then",
        "    Exit;",
        "  S := Copy(S, P + 1, Length(S));",
        "  Q := Pos('\"', S);",
        "  if Q = 0 then",
        "    Exit;",
        "  S := Copy(S, 1, Q - 1);",
        "  Result := JsonUnescape(S);",
        "end;",
        "",
        "// Check every component of the path. Refuse reparse points and unreadable paths.",
        "function QuillFileFlags(Path: String): Integer;",
        "  external 'GetFileAttributesW@kernel32.dll stdcall';",
        "",
        "function PlainLocalPath(Path: String): Boolean;",
        "var",
        "  Flags: Integer;",
        "  Parent: String;",
        "begin",
        "  Result := False;",
        "  if (Length(Path) < 4) or (Copy(Path, 2, 2) <> ':\\') then Exit;",
        "  while Length(Path) > 3 do",
        "  begin",
        "    Flags := QuillFileFlags(Path);",
        "    if (Flags = -1) or ((Flags and $400) <> 0) then Exit;",
        "    Parent := ExtractFileDir(Path);",
        "    if Length(Parent) >= Length(Path) then Exit;",
        "    Path := Parent;",
        "  end;",
        "  Result := True;",
        "end;",
        "",
        "// A name is only a candidate. Require a local manifest entry and the matching",
        "// stream on an unchanged file. Copies without the stream stay in place.",
        "function VerifiedDataFile(Path, Name: String): Boolean;",
        "var",
        "  Receipt, Token: AnsiString;",
        "  Entry: String;",
        "begin",
        "  Result := False;",
        "  try",
        "    if not FileExists(Path) or not PlainLocalPath(Path) then Exit;",
        "    Entry := ExpandConstant('{userappdata}\\Quill\\owned-files-v1\\') + Name;",
        "    if not PlainLocalPath(Entry) then Exit;",
        "    if not LoadStringFromFile(Entry, Receipt) then Exit;",
        "    if not LoadStringFromFile(Path + ':QuillOwnerV1', Token) then Exit;",
        "    if Length(Token) <> 32 then Exit;",
        "    Result := Utf8ToString(Receipt) =",
        "      Utf8ToString(Token) + '|' + Lowercase(GetSHA256OfFile(Path)) + '|' + Path;",
        "  except",
        "    Result := False;",
        "  end;",
        "end;",
        "",
        "function RemoveQuillOwnedEntries(Dir: String): Boolean;",
        "var",
        "  Names, Name, Path: String;",
        "  P: Integer;",
        "begin",
        "  Result := False;",
        "  Names := '" + "|".join(QUILL_OWNED_DATA_NAMES) + "' + '|';",
        "  while Names <> '' do",
        "  begin",
        "    P := Pos('|', Names);",
        "    Name := Copy(Names, 1, P - 1);",
        "    Names := Copy(Names, P + 1, Length(Names));",
        "    if Name = '' then",
        "      Continue;",
        "    Path := AddBackslash(Dir) + Name;",
        "    if VerifiedDataFile(Path, Name) then",
        "      if DeleteFile(Path) then",
        "        Result := True;",
        "  end;",
        "end;",
        "",
        "function NormalizedDir(Dir: String): String;",
        "begin",
        "  Result := Lowercase(RemoveBackslashUnlessRoot(Dir));",
        "end;",
        "",
        "// Guard: never let a stray or hostile storage-mode.json point the",
        "// uninstaller at a drive root, the install dir, or a well-known shell",
        "// folder. Only an existing directory more specific than a drive root",
        "// (Length > 3, e.g. not 'c:\\') and outside those locations is eligible.",
        "function IsSafeCustomDataDir(Dir: String): Boolean;",
        "var",
        "  N: String;",
        "begin",
        "  Result := False;",
        "  if Dir = '' then",
        "    Exit;",
        "  if not DirExists(Dir) then",
        "    Exit;",
        "  N := NormalizedDir(Dir);",
        "  if Length(N) <= 3 then",
        "    Exit;",
        "  if N = NormalizedDir(ExpandConstant('{app}')) then Exit;",
        "  if N = NormalizedDir(ExpandConstant('{userappdata}')) then Exit;",
        "  if N = NormalizedDir(ExpandConstant('{userappdata}\\Quill')) then Exit;",
        "  if N = NormalizedDir(ExpandConstant('{localappdata}')) then Exit;",
        "  if N = NormalizedDir(ExpandConstant('{userprofile}')) then Exit;",
        "  if N = NormalizedDir(ExpandConstant('{userdocs}')) then Exit;",
        "  if N = NormalizedDir(ExpandConstant('{win}')) then Exit;",
        "  if N = NormalizedDir(ExpandConstant('{sys}')) then Exit;",
        "  Result := True;",
        "end;",
        "",
        *_NOTEPAD_UNINSTALL_CODE,
        "// -- Uninstall: ask before wiping personal data ----------------------------",
        "procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);",
        "var",
        "  DataDir: String;",
        "  CustomDir: String;",
        "  Prompt: String;",
        "  HasCustom: Boolean;",
        "begin",
        "  if CurUninstallStep = usUninstall then",
        "  begin",
        "    // Safe no-op if Add to PATH was never chosen (not found -> Exit).",
        "    EnvRemoveFromPath(ExpandConstant('{app}'));",
        "    DataDir := ExpandConstant('{userappdata}\\Quill');",
        "    // Read the custom-location pointer BEFORE DataDir is deleted below.",
        "    CustomDir := ReadCustomDataDir();",
        "    HasCustom := (CustomDir <> '') and IsSafeCustomDataDir(CustomDir);",
        "    // Never recursively clear app data when it also contains a custom folder.",
        "    if (CustomDir <> '') and",
        "       (Pos(AddBackslash(NormalizedDir(DataDir)), AddBackslash(NormalizedDir(CustomDir))) = 1) then",
        "      Exit;",
        "    if (DirExists(DataDir) or HasCustom) and not UninstallSilent then",
        "    begin",
        "      Prompt := 'Also remove your Quill data?' + #13#10 + #13#10 +",
        "                'This deletes your settings, dictionaries, autosaves, backups,' + #13#10 +",
        "                'and onboarding state in:';",
        "      if DirExists(DataDir) then",
        "        Prompt := Prompt + #13#10 + DataDir;",
        "      if HasCustom then",
        "        Prompt := Prompt + #13#10 + CustomDir + ' (only verified, unchanged Quill files; the folder and anything else in it stay)';",
        "      Prompt := Prompt + #13#10 + #13#10 +",
        "                'Choose No to keep your documents and settings for a future' + #13#10 +",
        "                'reinstall. Choose Yes to remove the listed data.';",
        "      if SuppressibleMsgBox(Prompt, mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES then",
        "      begin",
        "        if HasCustom then",
        "          RemoveQuillOwnedEntries(CustomDir);",
        "        if DirExists(DataDir) then",
        "          DelTree(DataDir, True, True, True);",
        "      end;",
        "    end;",
        "  end;",
        "end;",
        "",
        # #3981: keep Up and Down on the license radio buttons; the fragment
        # says why. It is copied next to the generated script, like LICENSE.
        f'#include "{LICENSE_RADIO_FRAGMENT}"',
    ]
    return "\n".join(lines) + "\n"


def compile_inno_setup_installer(
    installer_script: Path,
    *,
    version: str,
    iscc_path: Path | None = None,
    offline_edition: bool = False,
) -> Path:
    compiler = iscc_path or find_inno_setup_compiler()
    if compiler is None:
        raise RuntimeError(
            "Inno Setup 7 not found (Inno Setup 6 is not supported: quill.iss "
            "uses the v7 SetupArchitecture directive). Install Inno Setup 7 or "
            "pass --iscc-path."
        )
    subprocess.run([str(compiler), *_inno_sign_args(version), str(installer_script)], check=True)
    # The Offline Edition uses a distinct OutputBaseFilename (Quill-Offline-Setup)
    # so it never overwrites a coexisting slim installer; the slim build keeps the
    # long-standing Quill-for-All-Setup name.
    base = "Quill-Offline-Setup" if offline_edition else "Quill-for-All-Setup"
    expected_name = f"{base}-{version}.exe"
    for installer_exe in (
        installer_script.parent / expected_name,
        installer_script.parent / "Output" / expected_name,
    ):
        if installer_exe.exists():
            return installer_exe
    raise RuntimeError(
        "Expected installer executable at "
        f"{installer_script.parent / expected_name} or "
        f"{installer_script.parent / 'Output' / expected_name}"
    )


def inno_setup_search_roots() -> list[Path]:
    """Directories that may contain an Inno Setup installation.

    Environment-derived first (so a non-English Windows, a D: system drive, or a
    non-default Program Files location all work), then the usual literals as a
    backstop. ``%LOCALAPPDATA%\\Programs`` matters as much as Program Files:
    Inno Setup's "install for me only" option -- the one you get without
    administrator rights -- lands there, and a build machine set up by a
    non-admin will have it nowhere else. Missing it once made the compile step
    fail with "Install Inno Setup" on a machine that had it installed.
    """
    roots: list[Path] = []
    for var in ("ProgramFiles(x86)", "ProgramFiles", "ProgramW6432"):
        value = os.environ.get(var, "").strip()
        if value:
            roots.append(Path(value))
    local_app_data = os.environ.get("LOCALAPPDATA", "").strip()
    if local_app_data:
        roots.append(Path(local_app_data) / "Programs")
    roots += [Path(r"C:\Program Files (x86)"), Path(r"C:\Program Files")]
    # Preserve order while dropping duplicates (the literals usually repeat the
    # environment-derived ones).
    seen: set[str] = set()
    unique: list[Path] = []
    for root in roots:
        key = str(root).lower()
        if key not in seen:
            seen.add(key)
            unique.append(root)
    return unique


#: The only Inno Setup the family builds with. ``quill.iss`` uses
#: ``SetupArchitecture``, a version 7 directive that a version 6 compiler
#: rejects with "Unrecognized [Setup] section directive" -- an error that reads
#: like a fault in the script rather than in the compiler choice. Version 6 used
#: to be a fallback here; it was removed (2026-09-26) so a machine without
#: Inno Setup 7 fails up front with a message that says so, the same rule
#: ``scripts/BuildEnv.ps1`` ``Resolve-QuillIscc`` enforces for every app.
_INNO_SETUP_DIRS = ("Inno Setup 7",)


def _is_other_inno_version(compiler: Path) -> bool:
    """True when ``compiler`` sits in a versioned folder that is not 7's.

    ISCC.exe carries no version resource, so the folder name is the only
    cheap signal; an unversioned folder on PATH is given the benefit of the
    doubt (a v6 compiler then fails on ``SetupArchitecture`` anyway).
    """
    folder = compiler.parent.name.lower()
    return folder.startswith("inno setup") and folder not in {d.lower() for d in _INNO_SETUP_DIRS}


def find_inno_setup_compiler() -> Path | None:
    """The installed Inno Setup 7 compiler, or None.

    The versioned directories are checked *before* ``PATH``. An ISCC on PATH
    that lives in another version's folder (``Inno Setup 6``) is skipped rather
    than returned, so the caller reports Inno Setup 7 missing.
    """
    for root in inno_setup_search_roots():
        for version_dir in _INNO_SETUP_DIRS:
            candidate = root / version_dir / "ISCC.exe"
            if candidate.exists():
                return candidate
    for candidate_name in ("ISCC.exe", "iscc"):
        discovered = shutil.which(candidate_name)
        if discovered and not _is_other_inno_version(Path(discovered)):
            return Path(discovered)
    return None


def bundle_embedded_python(
    target_dir: Path,
    source_root: Path,
    pyproject: Path,
    identity: BuildIdentity | None = None,
    launcher_file_version: str | None = None,
    build_cache_dir: Path | None = None,
    download_url: str = EMBEDDED_PYTHON_URL,
    expected_sha256: str | None = EMBEDDED_PYTHON_SHA256,
    offline_edition: bool = False,
) -> Path:
    """Download the official Windows embeddable Python and prepare it for use.

    The embeddable distribution is a small (~10 MB) zip that does NOT
    include pip and disables ``sys.path`` discovery of site-packages by
    default. To ship Quill as a single self-contained bundle we:

    1. Download and SHA-256 verify the official zip from python.org.
    2. Extract it to ``target_dir``.
    3. Patch the ``python<ver>._pth`` file so ``site`` is enabled
       (otherwise ``pip``-installed wheels are invisible).
    4. Bootstrap pip via the official ``get-pip.py``.
    5. ``pip install`` the runtime dependencies (wxPython, pyttsx3).
    6. Drop the Quill package source into the runtime so
       ``python -m quill`` resolves without a wheel build step.
    7. Copy ``pythonw.exe`` to ``quill.exe`` and stamp its VERSIONINFO with
       the Quill identity (issue #615), when ``identity`` is supplied.

    Returns the path to the prepared runtime directory.
    """

    target_dir = target_dir.resolve()
    if target_dir.exists():
        shutil.rmtree(target_dir)
    target_dir.mkdir(parents=True)

    archive = target_dir.parent / f"python-{EMBEDDED_PYTHON_VERSION}-embed-amd64.zip"
    print(f"Downloading {download_url}...")
    _download_with_verification(download_url, archive, expected_sha256)

    print(f"Extracting embedded Python to {target_dir}...")
    with zipfile.ZipFile(archive) as zf:
        _safe_extractall(zf, target_dir)

    # Enable site-packages discovery in the embedded distribution.
    pth_files = list(target_dir.glob("python*._pth"))
    if not pth_files:
        raise RuntimeError("Embedded Python zip did not contain a ._pth file")
    pth = pth_files[0]
    pth_text = pth.read_text(encoding="utf-8")
    if "#import site" in pth_text:
        pth_text = pth_text.replace("#import site", "import site")
        pth.write_text(pth_text, encoding="utf-8")

    # Make the stamped quill.exe a self-running launcher (no console window, no
    # "-m quill" argument, no .cmd shim). site is enabled above, so Python
    # auto-imports this sitecustomize at startup; it launches QUILL only when the
    # running executable is quill.exe and no script/args were given (a bare
    # double-click). Every other use of the runtime -- python.exe, pip during
    # this build, an explicit "quill.exe -m quill" -- is left untouched.
    sitecustomize = target_dir / "sitecustomize.py"
    sitecustomize.write_text(_self_run_sitecustomize_source(), encoding="utf-8")

    python_exe = target_dir / "python.exe"
    if not python_exe.exists():
        raise RuntimeError(f"Embedded Python missing python.exe at {python_exe}")

    print("Bootstrapping pip into the embedded runtime...")
    get_pip = target_dir / "get-pip.py"
    _download_with_verification(
        "https://bootstrap.pypa.io/get-pip.py",
        get_pip,
        expected_sha256=None,
    )
    subprocess.run([str(python_exe), str(get_pip), "--no-warn-script-location"], check=True)
    get_pip.unlink(missing_ok=True)

    # Embedded Python has no setuptools; install it before any sdist-only packages.
    subprocess.run(
        [
            str(python_exe),
            "-m",
            "pip",
            "install",
            "--no-warn-script-location",
            "--no-compile",
            "setuptools",
        ],
        check=True,
    )

    runtime_dependencies = bundled_runtime_dependencies(pyproject)
    print(f"Installing runtime dependencies ({', '.join(runtime_dependencies)})...")
    subprocess.run(
        [
            str(python_exe),
            "-m",
            "pip",
            "install",
            "--no-warn-script-location",
            "--no-compile",
            *runtime_dependencies,
        ],
        check=True,
    )

    # Offline Edition: pip-install the remaining pure-Python optional pack (MP3
    # chapter markers) straight into the bundled runtime's site-packages so its
    # modules are importable via find_spec at run time with no on-demand download
    # and no app-data engine-pack activation. is_mp3_available checks
    # importability, so installing into site-packages (already on sys.path) makes
    # it read as Bundled. Kept in sync with the mp3 extra in pyproject.toml.
    # PDF/Office text extraction is no longer listed here: since #1279 the pdf-ocr
    # extra is in DEFAULT_BUNDLED_DEPENDENCY_GROUPS, so *every* build installs it
    # above, not just the Offline Edition.
    if offline_edition:
        offline_pip_extras = [
            "mutagen>=1.48.1",
        ]
        print(f"Installing offline-edition optional packs ({', '.join(offline_pip_extras)})...")
        subprocess.run(
            [
                str(python_exe),
                "-m",
                "pip",
                "install",
                "--no-warn-script-location",
                "--no-compile",
                *offline_pip_extras,
            ],
            check=True,
        )

    # Bundle the Podcast Index application credential
    # (quill/_podcast_index_key.py) so a shipped build reaches the open podcast
    # index with no user setup. Deliberately LENIENT (no --require-token):
    # unset QUILL_PODCAST_INDEX_KEY/SECRET bakes an empty pair, and
    # every Podcast Index feature reports itself unavailable rather than
    # failing -- iTunes discovery, subscriptions and playback are untouched.
    # The module is gitignored, never committed; the values live only in the
    # build environment. See tools/generate_podcast_index_key.py.
    print("Generating bundled Podcast Index credential (quill/_podcast_index_key.py)...")
    subprocess.run(
        [str(python_exe), str(source_root / "tools" / "generate_podcast_index_key.py")],
        check=True,
    )
    # Quill Radio's last.fm API pair for scrobbling, equally lenient: unset, the
    # listener pastes their own pair in Preferences. See tools/generate_lastfm_api_key.py.
    subprocess.run(
        [str(python_exe), str(source_root / "tools" / "generate_lastfm_api_key.py")],
        check=True,
    )

    # Offline Edition marker. A build-time-generated module read by
    # quill.build_info.is_offline_edition() so the running app knows it is the
    # self-contained Offline Edition and suppresses Download Optional Components
    # (the extras are bundled, not downloadable). Written here -- next to the
    # other generated modules and before the quill package copytree below bakes it into the
    # bundle -- and ALWAYS written (True for the offline build, False otherwise) so a
    # slim build following an offline build can never accidentally ship a stale True
    # marker. Like _build_info.py it is gitignored, never in src.
    offline_marker = source_root / "quill" / "_offline_edition.py"
    offline_marker.write_text(
        '"""Build-time marker: is this the Offline Edition? (generated, do not edit).\n\n'
        "Read by quill.build_info.is_offline_edition(). True only for the\n"
        "--offline-edition build, where every optional component is bundled and the\n"
        "Download Optional Components dialog suppresses the Download action. False\n"
        "(or absent, for a source/dev run) means a normal install where extras fetch\n"
        'on demand.\n"""\n'
        f"OFFLINE_EDITION = {bool(offline_edition)}\n",
        encoding="utf-8",
    )

    # Copy the Quill package source into site-packages so `python -m quill`
    # works without requiring a separate wheel build.
    site_packages = target_dir / "Lib" / "site-packages"
    site_packages.mkdir(parents=True, exist_ok=True)
    quill_source = source_root / "quill"
    if not quill_source.is_dir():
        raise RuntimeError(f"Could not find quill/ package source under {source_root.resolve()}.")
    print(f"Copying Quill package source from {quill_source} into runtime...")
    shutil.copytree(
        quill_source, site_packages / "quill", dirs_exist_ok=True, ignore=_quill_copy_ignore
    )

    # The offline-edition marker is copied into the bundled quill/ package by the
    # copytree above (so the running app reads is_offline_edition() correctly), but
    # the build also wrote it into source_root/quill/. Remove that source-tree copy
    # so a developer who runs the offline build and then launches QUILL from source
    # (python -m quill) does not see a stale OFFLINE_EDITION = True leak into dev
    # runs and tests -- the marker is a build artifact that belongs only in the
    # bundle, never in the source tree. (Mirrors how _build_info.py is
    # regenerated per-build and gitignored, but that doesn't affect runtime
    # behavior in a dev checkout the way a stale True marker does.)
    if offline_edition:
        shipped_marker = site_packages / "quill" / "_offline_edition.py"
        if not shipped_marker.is_file():
            raise RuntimeError(
                "Offline Edition marker did not land in the bundled quill package; "
                "is_offline_edition() would read False at runtime and the Download "
                "Optional Components dialog would offer downloads it cannot fulfill."
            )
    # Always clean the source-tree marker (True from an offline build, or False
    # from a slim build that wrote it to clear a stale True) so the source tree
    # stays a clean dev state.
    source_marker = source_root / "quill" / "_offline_edition.py"
    try:
        source_marker.unlink()
    except FileNotFoundError:
        pass

    # Stage the changelog inside the package so the running build can show
    # abbreviated "What's New" / Check-for-Updates release notes offline
    # (quill.core.release_notes.find_changelog reads quill/CHANGELOG.md).
    changelog_src = source_root / "CHANGELOG.md"
    if changelog_src.is_file():
        shutil.copy2(changelog_src, site_packages / "quill" / "CHANGELOG.md")

    _install_vendored_glow(python_exe, source_root)
    _stage_table_uia(site_packages, source_root)
    _stage_optilab_adapter(target_dir, source_root)
    _prune_embedded_runtime(site_packages)
    _check_word_support(python_exe)

    if identity is not None:
        _stamp_quill_launcher(
            target_dir,
            identity=identity,
            file_version=launcher_file_version or "0.0.0.0",
            build_cache_dir=build_cache_dir or target_dir.parent / "_build-tools",
        )

    archive.unlink(missing_ok=True)
    return target_dir


def _stamp_quill_launcher(
    runtime_dir: Path,
    *,
    identity: BuildIdentity,
    file_version: str,
    build_cache_dir: Path,
) -> None:
    """Copy pythonw.exe to quill.exe and stamp its VERSIONINFO (issue #615).

    JAWS's Ctrl+JAWSKey+V reads VersionInfo from the foreground window's
    owning .exe at the OS layer, not from the window title -- the earlier
    fix (window-title version) cannot reach that channel because the
    process actually running the whole session is pythonw.exe, whose
    VersionInfo says "Python 3.x.x". quill.exe is a byte-for-byte copy of
    that same interpreter binary; rcedit only edits its resource section in
    place, so behavior is unchanged and only its reported identity differs.
    """
    pythonw_exe = runtime_dir / "pythonw.exe"
    if not pythonw_exe.exists():
        print(f"Warning: {pythonw_exe} not found; skipping launcher VersionInfo stamp.")
        return
    quill_exe = runtime_dir / "quill.exe"
    shutil.copy2(pythonw_exe, quill_exe)

    rcedit_path = _download_rcedit(build_cache_dir)
    print(f"Stamping {quill_exe} VersionInfo as {identity.product_name} {file_version}...")
    subprocess.run(
        [
            str(rcedit_path),
            str(quill_exe),
            "--set-version-string",
            "ProductName",
            identity.product_name,
            "--set-version-string",
            "FileDescription",
            f"{identity.product_name} accessible writing environment",
            "--set-version-string",
            "CompanyName",
            identity.publisher,
            "--set-version-string",
            "LegalCopyright",
            APP_COPYRIGHT,
            "--set-version-string",
            "OriginalFilename",
            quill_exe.name,
            "--set-version-string",
            "InternalName",
            "quill",
            "--set-file-version",
            file_version,
            "--set-product-version",
            file_version,
        ],
        check=True,
    )


def _download_rcedit(cache_dir: Path) -> Path:
    """Download and SHA-256-verify rcedit-x64.exe into cache_dir, reusing it if present.

    rcedit patches the Windows VERSIONINFO/icon resources of an existing PE
    executable in place; it is a build-time tool only and is never copied
    into the portable bundle or the installer payload.
    """
    cache_dir.mkdir(parents=True, exist_ok=True)
    rcedit_exe = cache_dir / "rcedit-x64.exe"
    if rcedit_exe.exists():
        return rcedit_exe
    print(f"Downloading rcedit from {RCEDIT_PINNED_URL}...")
    _download_with_verification(RCEDIT_PINNED_URL, rcedit_exe, expected_sha256=RCEDIT_PINNED_SHA256)
    return rcedit_exe


def _stage_table_uia(site_packages: Path, source_root: Path) -> None:
    """Build (best-effort) and stage the optional Table Studio native UIA
    provider (`_quill_table_uia.pyd`) into site-packages so it is importable.

    Entirely optional: Table Studio / CSV Studio run with the wx.Accessible
    MSAA fallback when the module is absent, so a missing MSVC/Windows-SDK
    toolchain never fails the distribution build. A prebuilt .pyd already in
    quill/native/table_uia is staged as-is.
    """
    native_dir = source_root / "quill" / "native" / "table_uia"
    if not native_dir.is_dir():
        return
    existing = next(native_dir.glob("_quill_table_uia*.pyd"), None)
    if existing is None:
        build_script = source_root / "scripts" / "build_table_uia.py"
        if build_script.is_file():
            try:
                subprocess.run([sys.executable, str(build_script)], cwd=source_root, check=False)
            except Exception as exc:  # noqa: BLE001 - optional; never fail the build
                print(f"Table Studio native UIA provider build skipped: {exc}")
        existing = next(native_dir.glob("_quill_table_uia*.pyd"), None)
    if existing is not None:
        shutil.copy2(existing, site_packages / existing.name)
        print(f"Staged native UIA provider {existing.name} into the runtime.")
    else:
        print("No native UIA provider built; Table Studio ships with the MSAA fallback.")


def _stage_optilab_adapter(runtime_dir: Path, source_root: Path) -> None:
    """Build (best-effort) and stage ``quill-optilab``, the OptiLab Core adapter.

    OptiLab Core is by Lanes Audio / dgl1984, vendored at v1.4.0 under
    ``quill/native/optilab/upstream`` (Apache-2.0 WITH Commons Clause); its
    LICENSE and NOTICE ship beside the executable, which is a real obligation
    now that the engine is redistributed rather than merely imitated.

    Entirely optional, exactly like the native UIA provider above: with no C++
    toolchain the adapter is absent, "exact OptiLab processing" says so in the
    UI, and everything else works as before. It goes next to the app rather than
    into site-packages because it is an executable QUILL runs, not a module it
    imports (``optilab_adapter.find_adapter`` looks beside the app first).
    """
    native_dir = source_root / "quill" / "native" / "optilab"
    if not native_dir.is_dir():
        return
    exe_name = "quill-optilab.exe"
    existing = native_dir / exe_name
    if not existing.is_file():
        build_script = source_root / "scripts" / "build_native_optilab.py"
        if build_script.is_file():
            try:
                subprocess.run([sys.executable, str(build_script)], cwd=source_root, check=False)
            except Exception as exc:  # noqa: BLE001 - optional; never fail the build
                print(f"OptiLab adapter build skipped: {exc}")
    if existing.is_file():
        shutil.copy2(existing, runtime_dir / exe_name)
        for notice in ("LICENSE", "NOTICE"):
            source = native_dir / "upstream" / notice
            if source.is_file():
                shutil.copy2(source, runtime_dir / f"OptiLabCore-{notice}.txt")
        print("Staged the OptiLab adapter (with its LICENSE and NOTICE) into the build.")
    else:
        print("No OptiLab adapter built; exact OptiLab processing will be unavailable.")


def _prune_embedded_runtime(site_packages: Path) -> None:
    """Remove packages that are only needed during the build, not at runtime.

    setuptools and wheel are bootstrapped to install dependencies, then stripped
    so they don't bloat the installer.  The pywin32 extras (pythonwin, isapi,
    adodbapi, PyWin32.chm) are also removed.

    pip is deliberately *kept*: the optional Faster Whisper engine is installed
    on demand at runtime (wheel-only, into a user-writable engine-pack folder --
    see ``quill/core/speech/engine_install.py``), which needs ``python -m pip``.
    Modern pip vendors its own dependencies, so removing setuptools/wheel does not
    break a wheel-only ``pip install``.

    ``quill/devtools`` (the in-app Developer Console) and ``quill/tools``
    (``kqp_validator`` backs the runtime "Import Keyboard Pack" command) are
    imported by ``quill/ui`` and ``quill/core`` at runtime, so they must ship
    even though most of ``quill/tools`` is otherwise CI-only.

    Babel is intentionally NOT pruned. QUILL's own i18n uses stdlib ``gettext``
    and never imports ``babel`` at runtime, so it looks build-only -- but
    ``kokoro-onnx`` pulls it in transitively (``kokoro_onnx -> phonemizer ->
    segments -> csvw -> babel.numbers``). Pruning it broke Kokoro's onnx path on
    a clean build (#881), so babel stays bundled.
    """
    removable = [
        # Build tools - used during pip install, not at runtime. pip stays (it
        # powers the optional on-demand Faster Whisper engine install).
        "setuptools",
        "setuptools-*",
        "wheel",
        "wheel-*",
        "pkg_resources",
        # pywin32 extras not used by Quill (~21 MB)
        "pythonwin",
        "PyWin32.chm",
        "adodbapi",
        "isapi",
        # NOTE: babel is NOT pruned. It looks build-only (we compile translations
        # with it and runtime i18n uses stdlib gettext), but kokoro-onnx pulls it
        # in transitively at runtime -- kokoro_onnx -> phonemizer -> segments ->
        # csvw -> `import babel.numbers`. Pruning it made Kokoro's onnx path fail
        # to import on a clean build, silently falling back to the torch path and
        # showing "Kokoro needs one more component" (#881). Keep babel bundled.
    ]
    total_removed = 0
    for pattern in removable:
        for path in site_packages.glob(pattern):
            size = (
                sum(f.stat().st_size for f in path.rglob("*") if f.is_file())
                if path.is_dir()
                else path.stat().st_size
            )
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
            total_removed += size
    mb = total_removed / 1_048_576
    print(f"Pruned {mb:.0f} MB of build-only packages from the runtime.")


#: The step that proves Word documents open and save in the bundle just built.
WORD_SUPPORT_CHECK = (
    "import quill.io.word_selfcheck as w; w.assert_word_round_trip(); print('Word support ok')"
)


def _check_word_support(python_exe: Path) -> None:
    """Fail the build when Word documents would not open and save as Word.

    2026-10-17: the shared QuillVille runtime had excluded lxml for months, so
    python-docx could not import and every installed copy opened Word files as
    plain text -- with every build exiting 0. This bundle installs python-docx
    (a base dependency) and lxml with it; this asks the bundle to do the job
    (quill.io.word_selfcheck: import, write a .docx, open it, save it back).
    """
    result = subprocess.run(
        [str(python_exe), "-c", WORD_SUPPORT_CHECK],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "Word support check failed in the embedded runtime -- QUILL would open "
            "Word files as plain text and could not save a real .docx:\n"
            + (result.stderr or result.stdout)
        )
    print(result.stdout.strip() or "Word support ok")


def _install_vendored_glow(python_exe: Path, source_root: Path) -> None:
    """Install the vendored GLOW contract wheel into the runtime, fully offline.

    GLOW now ships as part of the base bundle: the full ``quill-glow-core[glow]``
    engine is installed into the runtime by ``bundle_embedded_python`` via the
    ``glow`` group in :data:`DEFAULT_BUNDLED_DEPENDENCY_GROUPS`. This step is the
    offline fallback — it bundles the lightweight ``quill-glow-core`` contract
    wheel from ``vendor/wheels`` (``--no-index`` keeps it offline) so the GLOW
    seam and its safe behavior are present even if the online extra install was
    skipped, and the consented GLOW updater (GLOW-8) can still refresh the engine.
    When no vendored wheel is present the build continues rather than failing.
    """
    wheels_dir = source_root / "vendor" / "wheels"
    if not wheels_dir.is_dir():
        print("No vendor/wheels directory found; skipping GLOW bundling.")
        return
    contract_wheels = sorted(wheels_dir.glob("quill_glow_core-*.whl"))
    if not contract_wheels:
        print("No vendored quill-glow-core wheel found; skipping GLOW bundling.")
        return
    print(f"Installing vendored GLOW contract wheel from {wheels_dir} (offline)...")
    subprocess.run(
        [
            str(python_exe),
            "-m",
            "pip",
            "install",
            "--no-warn-script-location",
            "--no-compile",
            "--no-index",
            "--find-links",
            str(wheels_dir),
            "quill-glow-core",
        ],
        check=True,
    )
    # Smoke check: the contract package must import in the built runtime.
    result = subprocess.run(
        [str(python_exe), "-c", "import quill_glow_core; print('glow contract ok')"],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "GLOW contract wheel was installed but failed to import in the "
            f"built runtime:\n{result.stderr}"
        )
    print(result.stdout.strip() or "glow contract ok")


def bundled_runtime_dependencies(pyproject: Path) -> list[str]:
    with pyproject.open("rb") as handle:
        data = tomllib.load(handle)
    project = data.get("project", {})
    if not isinstance(project, dict):
        return ["wxPython>=4.2.2", "pyttsx3>=2.99"]
    dependencies: list[str] = []
    raw_dependencies = project.get("dependencies", [])
    if isinstance(raw_dependencies, list):
        dependencies.extend(item for item in raw_dependencies if isinstance(item, str))
    optional = project.get("optional-dependencies", {})
    if isinstance(optional, dict):
        for group in DEFAULT_BUNDLED_DEPENDENCY_GROUPS:
            values = optional.get(group, [])
            if isinstance(values, list):
                dependencies.extend(item for item in values if isinstance(item, str))
    unique: list[str] = []
    for dependency in dependencies:
        if dependency not in unique:
            unique.append(dependency)
    return unique or ["wxPython>=4.2.2", "pyttsx3>=2.99"]


#: What QUILL ships in its docs folder: each Markdown file with the HTML and EPUB
#: beside it. Until 2026-10-15 this was the user guide's Markdown alone, so the
#: package had no HTML or EPUB of anything (reported by Jeff).
_SHIPPED_DOCS = (
    Path("docs") / "user guide" / "userguide.md",
    Path("docs") / "user guide" / "tutorials.md",
    Path("docs") / "keyboard-reference.md",
    Path("docs") / "f1-help-reference.md",
    Path("docs") / "release notes" / "release1.0.0.md",
    Path("CHANGELOG.md"),
)

#: Folders shipped whole beside those files (quill/core/user_guide_files.py).
_SHIPPED_DOC_FOLDERS = (
    Path("docs") / "user guide" / "quill-guide",
    Path("docs") / "user guide" / "wordpress-and-forms",
    Path("docs") / "user guide" / "github-guide",
)


def _stage_distribution_docs(portable_dir: Path, source_root: Path) -> list[Path]:
    docs_dir = portable_dir / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    staged: list[Path] = []
    for relative in _SHIPPED_DOCS:
        source = source_root / relative
        if not source.exists():
            continue
        target = docs_dir / source.name
        shutil.copy2(source, target)
        for rendered in (source.with_suffix(".html"), source.with_suffix(".epub")):
            if rendered.is_file():
                shutil.copy2(rendered, docs_dir / rendered.name)
        staged.append(target)
    # Help > What's New opens QUILL's own page for the running version, by the
    # family's one naming rule: whats-new-quill-<v> in the source, shipped as
    # docs\whats-new-<v> (quill.core.whats_new_names).
    from quill import __version__ as quill_version
    from quill.core.whats_new_names import release_page, shipped_name

    for suffix in (".md", ".html", ".epub"):
        page = release_page(source_root, "quill", quill_version, suffix)
        if page is not None and page.is_file():
            shutil.copy2(page, docs_dir / shipped_name(quill_version, suffix))
    # The user guide is a contents page plus a folder of chapters, and its
    # WordPress and Forms chapters link the shared manual's folder beside it;
    # both keep their names so the guide's relative links still work here.
    for relative in _SHIPPED_DOC_FOLDERS:
        folder = source_root / relative
        if folder.is_dir():
            shutil.copytree(folder, docs_dir / folder.name, dirs_exist_ok=True)
    _complete_docs(docs_dir, source_root)
    # The licences sit beside quill.exe, where Help > Open Third-Party Notices
    # finds them (quill/tools/build_third_party_notices.py generates the first).
    for name, source in (
        (
            "THIRD-PARTY-NOTICES.txt",
            source_root / "docs" / "legal" / "THIRD-PARTY-NOTICES-QUILL.txt",
        ),
        ("LICENSE.txt", source_root / "LICENSE"),
    ):
        if source.is_file():
            shutil.copy2(source, portable_dir / name)
    return staged


def _complete_docs(docs_dir: Path, source_root: Path) -> None:
    """Render any HTML or EPUB still missing beside a staged Markdown file.

    scripts/complete_docs_folder.py, the step every app's build runs. A failure
    is reported rather than raised here: the release gate is the check after
    the build, and a unit test that stages one file has no Pandoc.
    """
    script = source_root / "scripts" / "complete_docs_folder.py"
    if not script.is_file():
        return
    result = subprocess.run([sys.executable, str(script), str(docs_dir)], check=False)
    if result.returncode != 0:
        print(f"WARNING: some docs in {docs_dir} have no HTML or EPUB (see above).")


def _stage_dictation_models(portable_dir: Path, source_root: Path) -> None:
    """Put Live Dictation's speech models beside quill.exe.

    The same Moonshine and Whisper models QUILL Lite ships, fetched and checked
    against their pinned digests by scripts/fetch_dictation_models.py, so the
    shared dictation code finds them at QUILL_APP_ROOT/dictation-models in
    either editor. Shipped, not downloaded on first use: dictation that has to
    fetch 230 MB before it can hear anything is not dictation anybody tries twice.
    """
    models = source_root / "build" / "dictation-models"
    fetch = subprocess.run(
        [
            sys.executable,
            str(source_root / "scripts" / "fetch_dictation_models.py"),
            "--out",
            str(models),
        ],
        check=False,
    )
    if fetch.returncode != 0:
        raise RuntimeError("Dictation models are missing or failed verification.")
    target = portable_dir / "dictation-models"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(models, target)


def _stage_braille_pack(
    portable_dir: Path,
    braille_pack_dir: Path | None,
    *,
    source_root: Path | None = None,
) -> bool:
    """Copy the braille pack into portable/vendor/braille-pack/. Returns True if staged.

    Footprint unbundle: the pack (~68 MB of translation tables) is NO LONGER
    bundled by default. Fresh installs fetch it on demand from QUILL's pinned,
    SHA-256-verified assets-v1 release (quill/core/braille_pack.py) the first
    time Translation/BRF export is used. A build may still stage a local copy by
    passing --braille-pack-dir. Upgraders keep their existing {app} copy.
    """
    _ = source_root  # retained for signature stability; default staging removed.
    if braille_pack_dir is None:
        return False
    if not braille_pack_dir.is_dir():
        raise RuntimeError(f"Braille pack directory not found: {braille_pack_dir}")
    target = portable_dir / "vendor" / "braille-pack"
    shutil.copytree(braille_pack_dir, target, dirs_exist_ok=True)
    print(f"Staged braille pack from {braille_pack_dir} to {target}")
    return True


def _stage_bundled_tools(portable_dir: Path, bundled_tool_dirs: dict[str, Path]) -> list[str]:
    if not bundled_tool_dirs:
        return []
    supported_tools = frozenset({
        "codex",
        "nodejs",
        "wp-playground-cli",
        "pandoc",
        "speech/espeak-ng",
        "speech/piper",
        "speech/whispercpp",
    })
    unsupported = sorted(set(bundled_tool_dirs) - supported_tools)
    if unsupported:
        raise RuntimeError(f"Unsupported bundled tool IDs: {', '.join(unsupported)}")
    tools_root = portable_dir / "tools"
    tools_root.mkdir(parents=True, exist_ok=True)
    bundled: list[str] = []
    for tool_id, source in bundled_tool_dirs.items():
        if not source.exists():
            raise RuntimeError(f"Bundled tool path does not exist: {source}")
        target = tools_root / tool_id
        shutil.copytree(source, target, dirs_exist_ok=True)
        bundled.append(tool_id)
    return sorted(bundled)


def _stage_practice_site_tools(portable_dir: Path, source_root: Path) -> list[str]:
    """Bundle the pinned Node and WordPress Playground payload into QUILL."""
    fetcher = source_root / "scripts" / "fetch_build_deps.py"
    result = subprocess.run(
        [
            sys.executable,
            str(fetcher),
            "--only",
            "nodejs",
            "--only",
            "wp-playground-cli",
        ],
        cwd=source_root,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "Could not stage the local WordPress Practice Site runtime:\n"
            + (result.stderr or result.stdout)
        )
    deps_override = os.environ.get("QUILL_BUILD_DEPS_DIR", "").strip()
    deps = Path(deps_override) if deps_override else source_root / "build" / "deps"
    _stage_bundled_tools(
        portable_dir,
        {
            "nodejs": deps / "nodejs",
            "wp-playground-cli": deps / "wp-playground-cli",
        },
    )
    print(
        "Bundled Node.js, WordPress Playground, PHP.wasm and WordPress core for the Practice Site."
    )
    return ["nodejs", "wp-playground-cli"]


#: OpenAI's Codex app-server, its code-mode helper and their licence and NOTICE,
#: staged into tools\codex beside quill.exe, where quill.core.ai.codex_binary
#: looks under QUILL_APP_ROOT. The same pinned files fetch_build_deps.py stages
#: for the shared runtime (``--only codex``); the installer takes them with the
#: rest of portable\*. Codex runs tasks in QUILL, so a build without both
#: programs is refused rather than shipped with Codex silently missing.
CODEX_TOOL_FILES = (
    "codex-app-server.exe",
    "codex-code-mode-host.exe",
    "CODEX-LICENSE.txt",
    "CODEX-NOTICE.txt",
)


def _codex_pins() -> dict[str, str]:
    """The pinned SHA-256 of each Codex program, from the one place that pins them."""
    try:
        from scripts.fetch_build_deps import (
            CODEX_APP_SERVER_SHA256,
            CODEX_CODE_MODE_HOST_EXE_SHA256,
        )
    except ImportError:  # pragma: no cover - run as a plain script from scripts/
        from fetch_build_deps import (  # type: ignore[no-redef]
            CODEX_APP_SERVER_SHA256,
            CODEX_CODE_MODE_HOST_EXE_SHA256,
        )
    return {
        "codex-app-server.exe": CODEX_APP_SERVER_SHA256,
        "codex-code-mode-host.exe": CODEX_CODE_MODE_HOST_EXE_SHA256,
    }


def _assert_codex_staged(portable_dir: Path) -> None:
    """Refuse a bundle whose tools/codex lacks either Codex program or carries a changed one."""
    codex_dir = portable_dir / "tools" / "codex"
    problems: list[str] = []
    for name, pin in _codex_pins().items():
        path = codex_dir / name
        if not path.is_file():
            problems.append(f"{name} is missing")
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != pin:
            problems.append(f"{name} is not the pinned build (SHA-256 {digest})")
    if problems:
        raise RuntimeError(
            f"QUILL's tools\\codex is incomplete at {codex_dir}: "
            + "; ".join(problems)
            + ". Run python scripts/fetch_build_deps.py --only codex."
        )


def _stage_codex_tools(portable_dir: Path, source_root: Path) -> list[str]:
    """Bundle OpenAI's Codex app-server and code-mode helper into QUILL's tools/codex."""
    fetcher = source_root / "scripts" / "fetch_build_deps.py"
    result = subprocess.run(
        [sys.executable, str(fetcher), "--only", "codex"],
        cwd=source_root,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError("Could not stage Codex:\n" + (result.stderr or result.stdout))
    deps_override = os.environ.get("QUILL_BUILD_DEPS_DIR", "").strip()
    deps = Path(deps_override) if deps_override else source_root / "build" / "deps"
    source = deps / "codex"
    missing = [name for name in CODEX_TOOL_FILES if not (source / name).is_file()]
    if missing:
        raise RuntimeError(f"Staged Codex at {source} is missing: {', '.join(missing)}")
    target = portable_dir / "tools" / "codex"
    target.mkdir(parents=True, exist_ok=True)
    for name in CODEX_TOOL_FILES:
        shutil.copy2(source / name, target / name)
    _assert_codex_staged(portable_dir)
    print("Bundled OpenAI's Codex app-server and code-mode helper in tools\\codex.")
    return ["codex"]


def _stage_offline_extras(
    portable_dir: Path,
    *,
    source_root: Path,
    kokoro_dir: Path | None,
    braille_pack_dir: Path | None,
    bundled_tool_dirs: dict[str, Path],
) -> list[str]:
    """Stage every optional component into the portable bundle for the Offline Edition.

    Each component lands in the location its runtime resolver checks via
    ``QUILL_APP_ROOT`` (``tools/speech/<x>``, ``tools/pandoc``, ``tools/ffmpeg``,
    ``vendor/braille-pack``, ``kokoro-models``), so the bundled detectors in
    :mod:`quill.core.optional_components` report Installed and the Download Optional
    Components dialog shows each as Bundled -- no on-demand fetch, no internet
    needed to use them.

    Reuses the app's own install helpers (``install_piper`` / ``install_espeak`` /
    ``install_ffmpeg``, which accept ``dest_dir``) and the build's existing
    pandoc/whisper/kokoro/braille stagers. Components already staged by a ``--*-dir``
    flag are left in place. Each component is staged independently: a transient
    network or asset failure is logged and skipped rather than aborting the whole
    offline build, and the returned list names exactly what landed so the build log
    is honest about coverage. Any component that did not stage reads as "requires
    internet" in the offline-edition dialog rather than silently shipping absent.
    """
    tools = portable_dir / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    staged: list[str] = []

    def _try(label: str, fn) -> None:  # type: ignore[no-untyped-def]
        try:
            fn()
            staged.append(label)
            print(f"  [offline] staged {label}")
        except Exception as exc:  # noqa: BLE001 - one component must not kill the build
            print(f"  [offline] WARNING: could not stage {label}: {exc}")

    # Pandoc -> tools/pandoc/pandoc.exe (resolver: external_tools._bundled_tool_path).
    def _do_pandoc() -> None:
        if (tools / "pandoc" / "pandoc.exe").exists():
            return
        stage = _download_and_stage_pandoc(portable_dir)
        _stage_bundled_tools(portable_dir, {"pandoc": stage})

    _try("pandoc", _do_pandoc)

    # whisper.cpp -> tools/speech/whispercpp (resolver: whispercpp.engine_search_dirs).
    def _do_whisper() -> None:
        if (tools / "speech" / "whispercpp" / "whisper-cli.exe").exists() or (
            tools / "speech" / "whispercpp" / "main.exe"
        ).exists():
            return
        stage = _download_and_stage_whisper(portable_dir)
        _stage_bundled_tools(portable_dir, {"speech/whispercpp": stage})

    _try("whispercpp", _do_whisper)

    # Kokoro models -> kokoro-models (resolver: read_aloud._bundled_kokoro_model_dir).
    def _do_kokoro() -> None:
        if not _stage_kokoro(portable_dir, kokoro_dir):
            raise RuntimeError("Kokoro model files could not be staged")

    _try("kokoro", _do_kokoro)

    # braille pack -> vendor/braille-pack (resolver: braille_pack._pack_file_candidates).
    def _do_braille() -> None:
        if (portable_dir / "vendor" / "braille-pack" / "lou_translate.exe").exists():
            return
        pack_dir = braille_pack_dir or (source_root / "liblouis" / "vendor" / "braille" / "pack")
        if not Path(pack_dir).is_dir():
            raise RuntimeError(
                f"no braille pack at {pack_dir}; run scripts/build_braille_pack.py "
                f"or pass --braille-pack-dir"
            )
        if not _stage_braille_pack(portable_dir, Path(pack_dir), source_root=source_root):
            raise RuntimeError("braille pack staging reported nothing")

    _try("braille", _do_braille)

    # Piper -> tools/speech/piper (resolver: read_aloud.discover_piper_executable).
    def _do_piper() -> None:
        from quill.core.speech.piper_install import install_piper

        install_piper(dest_dir=tools / "speech" / "piper")

    _try("piper", _do_piper)

    # eSpeak-NG -> tools/speech/espeak-ng (resolver: read_aloud.discover_espeak_executable).
    def _do_espeak() -> None:
        from quill.core.speech.espeak_install import install_espeak

        install_espeak(dest_dir=tools / "speech" / "espeak-ng")

    _try("espeak", _do_espeak)

    # FFmpeg -> tools/ffmpeg (resolver: speech.ffmpeg.ffmpeg_search_dirs).
    def _do_ffmpeg() -> None:
        from quill.core.speech.ffmpeg_install import FFMPEG_NOTICE_FILES, install_ffmpeg

        dest = tools / "ffmpeg"
        install_ffmpeg(dest_dir=dest)
        # GPLv3 build: it ships with its licence or not at all. _try logs and
        # moves on, so remove the binaries rather than leave them unlicensed.
        missing = [name for name in FFMPEG_NOTICE_FILES if not (dest / name).is_file()]
        if missing:
            shutil.rmtree(dest, ignore_errors=True)
            raise RuntimeError(f"FFmpeg staged without {', '.join(missing)}; not shipping it.")

    _try("ffmpeg", _do_ffmpeg)

    # Node.js -> tools/nodejs (resolver: node_install.bundled_node_dir). Downloads
    # the official Node LTS build via the app's own installer, the same artifact
    # the on-demand flow fetches, so a Node Quillin runs with no internet.
    def _do_node() -> None:
        from quill.core.node_install import install_node_runtime

        dest = tools / "nodejs"
        if (dest / "node.exe").is_file():
            return
        install_node_runtime(dest_dir=dest)

    _try("node", _do_node)

    # MathCAT -> tools/mathcat (resolver: mathcat_engine.pack_dir). The pinned,
    # SHA-256-verified release asset (libmathcat_c.dll + Rules/).
    def _do_mathcat() -> None:
        from quill.core.release_assets import fetch_component

        dest = tools / "mathcat"
        if (dest / "libmathcat_c.dll").is_file():
            return
        fetch_component("mathcat", dest, label="Staging MathCAT (math speech)...")

    _try("mathcat", _do_mathcat)

    # libmpv -> tools/mpv (resolver: mpv_engine.find_libmpv + the _libmpv_installed
    # detector). The pinned, SHA-256-verified mpv playback library.
    def _do_libmpv() -> None:
        from quill.core.release_assets import fetch_component

        dest = tools / "mpv"
        if any((dest / name).is_file() for name in ("libmpv-2.dll", "mpv-2.dll", "libmpv.dll")):
            return
        fetch_component("libmpv", dest, label="Staging libmpv (Audio Studio player)...")

    _try("libmpv", _do_libmpv)

    # Spell-check dictionaries -> dictionaries/hunspell (resolver:
    # spellcheck.managed_spell_dir -> {app}/dictionaries when present). Stage every
    # pinned Hunspell language asset so spell-check works offline for each.
    def _do_spell_dicts() -> None:
        from quill.core.release_assets import ASSETS, fetch_component

        hunspell = portable_dir / "dictionaries" / "hunspell"
        hunspell.mkdir(parents=True, exist_ok=True)
        langs = sorted(k for k in ASSETS if k.startswith("spell-"))
        if not langs:
            raise RuntimeError("no pinned spell-check dictionary assets to stage")
        for key in langs:
            lang = key[len("spell-") :]
            if (hunspell / f"{lang}.dic").is_file():
                continue
            fetch_component(key, hunspell, label=f"Staging {lang} spell-check dictionary...")

    _try("spell-dicts", _do_spell_dicts)

    print(
        f"  [offline] staged {len(staged)} components: {', '.join(staged) if staged else '(none)'}"
    )
    return staged


def _stage_kokoro(portable_dir: Path, source_dir: Path | None) -> bool:
    """Stage the Kokoro ONNX model + voices into portable/kokoro-models/.

    The runtime (quill.core.read_aloud._bundled_kokoro_model_dir) resolves a
    bundled Kokoro copy from {app}/kokoro-models, so the two files ship via the
    generic ..\\portable\\* installer copy rather than a dedicated component.

    When *source_dir* is given (the --kokoro-dir flag) the model and voices are
    copied from there; otherwise they are downloaded from the pinned kokoro-onnx
    release and SHA-256 verified. An already-staged pair is reused. Returns True
    when both files are present after staging.
    """
    target = portable_dir / "kokoro-models"
    target.mkdir(parents=True, exist_ok=True)
    model_dst = target / KOKORO_MODEL_FILENAME
    voices_dst = target / KOKORO_VOICES_FILENAME
    if model_dst.exists() and voices_dst.exists():
        print("Kokoro models already staged; skipping.")
        return True

    if source_dir is not None:
        model_src = source_dir / KOKORO_MODEL_FILENAME
        voices_src = source_dir / KOKORO_VOICES_FILENAME
        missing = [str(p) for p in (model_src, voices_src) if not p.exists()]
        if missing:
            raise RuntimeError(
                "Kokoro source directory is missing required files: " + ", ".join(missing)
            )
        shutil.copy2(model_src, model_dst)
        shutil.copy2(voices_src, voices_dst)
        print(f"Kokoro models copied from {source_dir} to {target}")
        return True

    print(f"Downloading Kokoro model from {KOKORO_MODEL_URL}...")
    _download_with_verification(KOKORO_MODEL_URL, model_dst, expected_sha256=KOKORO_MODEL_SHA256)
    print(f"Downloading Kokoro voices from {KOKORO_VOICES_URL}...")
    _download_with_verification(KOKORO_VOICES_URL, voices_dst, expected_sha256=KOKORO_VOICES_SHA256)
    print(f"Kokoro models staged to {target}")
    return True


#: The model whisper.cpp -- Quill's default, required offline transcription
#: engine -- transcribes with immediately after an Offline Edition install.
#: "tiny" (the smallest tier) is also what guided_setup.default_model_id
#: preselects on a first-run guided setup ("meet people where they are"), so
#: bundling it matches the model a fresh install would reach for anyway.
DEFAULT_BUNDLED_WHISPER_MODEL_ID = "tiny"


def _stage_whisper_model(
    portable_dir: Path, model_id: str = DEFAULT_BUNDLED_WHISPER_MODEL_ID
) -> bool:
    """Auto-download + SHA-256 verify a whisper.cpp GGML model into
    portable/speech-models-bundled/whispercpp/.

    Unlike the optional engines (Kokoro, Faster Whisper, Vosk, MP3 support),
    whisper.cpp ships no --*-dir override -- it is the default, required
    offline engine, not an opt-in one, so this always fetches from the same
    pinned, verified Hugging Face source the runtime's own on-demand download
    already uses (quill.core.speech.catalog), the same way _stage_kokoro
    auto-fetches when no local --kokoro-dir is given. An Offline Edition build
    can then transcribe with zero network access immediately after install --
    not even the smallest model requires a first-use download. An
    already-staged model is reused. Returns True when the model file is
    present after staging.
    """
    from quill.core.speech.catalog import model_by_id

    info = model_by_id(model_id)
    if info is None or not info.download_url or not info.hf_filename:
        raise RuntimeError(f"No whisper.cpp catalog entry for model {model_id!r}")

    target = portable_dir / "speech-models-bundled" / "whispercpp" / f"ggml-{model_id}.bin"
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        print(f"whisper.cpp {model_id!r} model already staged; skipping.")
        return True

    revision = info.revision or "main"
    url = f"https://huggingface.co/{info.download_url}/resolve/{revision}/{info.hf_filename}"
    print(f"Downloading whisper.cpp {model_id!r} model from {url}...")
    _download_with_verification(url, target, expected_sha256=info.sha256)
    return target.exists()


#: Written last into a staged folder, so "already staged" means "finished", not
#: "something got there first" (#2663).
STAGE_COMPLETE_MARKER = ".complete"


def _stage_vosk_model(portable_dir: Path, model_id: str = "") -> bool:
    """Download + MD5 verify the small Vosk model into
    portable/speech-models-bundled/vosk/<model_id>/.

    Staged on **every** build, not only the Offline Edition, because unlike the
    other optional engines this one has a job that has to work the first time
    somebody tries it. Podcast chapters are inferred from a transcript; if the
    engine that produces the transcript needs a download first, then the honest
    answer on first use is "no chapters could be found", and nobody ever meets
    the feature. 40 MB is the price of that, and it is the whole reason the
    small model won the evaluation over models thirty-five times its size.

    Alphacephei publishes MD5 rather than SHA-256 for these and the catalog
    already pins it (``catalog.VOSK_MODELS``), so this verifies the same digest
    the runtime's own on-demand download verifies rather than inventing a second
    source of truth. An already-staged model is reused.
    """
    from quill.core.speech.catalog import VOSK_RECOMMENDED_MODEL_ID, vosk_model_by_id

    wanted = model_id or VOSK_RECOMMENDED_MODEL_ID
    info = vosk_model_by_id(wanted)
    if info is None or not info.download_url:
        raise RuntimeError(f"No Vosk catalog entry for model {wanted!r}")

    target = portable_dir / "speech-models-bundled" / "vosk" / wanted
    if _vosk_model_staged(target):
        print(f"Vosk {wanted!r} model already staged; skipping.")
        return True
    # No completion marker: a half-extracted folder from an interrupted build
    # (one that got past conf/) must not be reused. Extract into a sibling and
    # rename on success, so the target is only ever absent or whole.
    partial = target.parent / f"{wanted}.partial"
    for stale in (partial, target):
        if stale.exists():
            shutil.rmtree(stale)
    partial.mkdir(parents=True, exist_ok=True)

    print(f"Downloading Vosk {wanted!r} model from {info.download_url}...")
    with urllib.request.urlopen(info.download_url, timeout=300) as response:  # noqa: S310
        data = response.read()
    expected = (info.md5 or "").strip().lower()
    if expected:
        digest = hashlib.md5(data).hexdigest()  # noqa: S324 - the publisher pins MD5
        if digest != expected:
            raise RuntimeError(
                f"MD5 mismatch for {info.download_url}\n"
                f"  expected: {expected}\n  got:      {digest}"
            )
    archive = target.parent / f"{wanted}.zip"
    archive.write_bytes(data)
    try:
        with zipfile.ZipFile(archive) as zf:
            # The same zip-slip refusal the runtime's own extractor performs. A
            # build machine is not a reason to trust an archive less carefully.
            root = partial.resolve()
            for member in zf.namelist():
                resolved = (root / member).resolve()
                if root not in resolved.parents and resolved != root:
                    raise RuntimeError(f"Unsafe path in the Vosk model archive: {member!r}")
            _safe_extractall(zf, root)
    except BaseException:
        shutil.rmtree(partial, ignore_errors=True)
        raise
    finally:
        archive.unlink(missing_ok=True)
    (partial / STAGE_COMPLETE_MARKER).write_text("complete\n", encoding="utf-8")
    os.replace(partial, target)
    return _vosk_model_staged(target)


def _vosk_model_staged(target: Path) -> bool:
    """Whether *target* already holds a loadable Vosk model.

    A Vosk archive extracts one ``vosk-model-.../`` folder, so the marker is
    ``conf`` either directly inside *target* or one level down -- the same two
    shapes ``providers.vosk._vosk_model_root`` accepts at runtime.
    """
    if not target.is_dir():
        return False
    # Only a model whose extraction finished (marker written last) counts.
    if not (target / STAGE_COMPLETE_MARKER).is_file():
        return False
    if (target / "conf").is_dir():
        return True
    return any((child / "conf").is_dir() for child in target.iterdir() if child.is_dir())


#: Starter Piper voices staged under --bundle-offline: one good default per
#: catalog accent family keeps the bundle small while making Piper genuinely
#: usable offline out of the box (more voices install from the bundle-free
#: HuggingFace path whenever the user is online).
DEFAULT_BUNDLED_PIPER_VOICES: tuple[str, ...] = ("en_US-ljspeech-medium",)


def _stage_piper_offline(
    portable_dir: Path, voice_ids: tuple[str, ...] = DEFAULT_BUNDLED_PIPER_VOICES
) -> bool:
    """Stage the Piper engine zip + starter voices into portable/speech-models-bundled/piper/.

    The engine zip is fetched from the pinned rhasspy release and SHA-256
    verified against ``PIPER_DOWNLOAD_SHA256`` (the runtime's ``install_piper``
    re-verifies the same hash before extracting, so a tampered bundle still
    fails closed). Voice models come from the pinned
    ``rhasspy/piper-voices`` HuggingFace repo over HTTPS — the exact URLs the
    runtime's own on-demand voice download uses
    (``quill.core.voice_catalog.piper_voice_download_urls``); their SHA-256s
    are printed for the build log. Already-staged files are reused. Returns
    True when the engine zip and every requested voice are present.
    """
    from quill.core.speech.piper_install import PIPER_DOWNLOAD_SHA256, PIPER_DOWNLOAD_URL
    from quill.core.voice_catalog import piper_voice_download_urls

    root = portable_dir / "speech-models-bundled" / "piper"
    zip_target = root / "piper_windows_amd64.zip"
    if zip_target.exists():
        print("Piper engine zip already staged; skipping.")
    else:
        print(f"Downloading Piper engine from {PIPER_DOWNLOAD_URL}...")
        _download_with_verification(
            PIPER_DOWNLOAD_URL, zip_target, expected_sha256=PIPER_DOWNLOAD_SHA256
        )

    voices_dir = root / "voices"
    all_present = zip_target.exists()
    for voice_id in voice_ids:
        urls = piper_voice_download_urls(voice_id)
        if urls is None:
            raise RuntimeError(f"No Piper voice URL derivable for {voice_id!r}")
        for url, name in zip(urls, (f"{voice_id}.onnx", f"{voice_id}.onnx.json"), strict=True):
            target = voices_dir / name
            if target.exists():
                print(f"Piper voice file {name} already staged; skipping.")
                continue
            print(f"Downloading Piper voice file {name} from {url}...")
            _download_with_verification(url, target, expected_sha256=None)
            print(f"  staged {name} sha256={hashlib.sha256(target.read_bytes()).hexdigest()}")
            all_present = all_present and target.exists()
    return all_present


def _stage_pip_wheelhouse(
    portable_dir: Path,
    python_exe: Path,
    name: str,
    requirements: tuple[str, ...],
    *,
    exclude: tuple[str, ...] = (),
    find_links: tuple[Path, ...] = (),
) -> bool:
    """``pip download`` an on-demand engine's package tree into portable/wheels/<name>/.

    Model/binary files alone are not enough to use some engines offline: Kokoro,
    Faster Whisper, Vosk, and MP3 support each also need a pip package (pulling
    in onnxruntime, ctranslate2, cffi, ... transitively) that normally installs
    on demand from PyPI. Downloading the wheels here, with the *same* embedded
    Python that will later install them (see
    engine_install._bundled_wheelhouse_dir), guarantees the wheel tags match, so
    an Offline Edition install can resolve the engine entirely from local disk
    (``pip install --no-index --find-links``) with no PyPI reachability
    required. An already-staged wheelhouse is reused. Returns True when at
    least one wheel is present after staging.

    ``exclude`` names transitive dependencies to strip from normal recursive
    resolution (e.g. ``vosk``'s ``srt`` -- an unused subtitle-export helper,
    never imported anywhere in quill/, that publishes no wheel on PyPI at all
    and so unconditionally fails ``--only-binary=:all:``). When non-empty,
    resolution runs in two passes: the top-level requirements with
    ``--no-deps`` (so pip never even looks at the excluded package), then a
    second pass with ordinary recursive resolution for every *other* runtime
    dependency, read back from the first pass's own wheel METADATA rather
    than hand-duplicated here (so this never silently drifts from whatever
    the pinned version actually declares).

    ``find_links`` adds local wheel folders beside PyPI -- Kokoro's points at
    vendor/wheels, the only place a 3.14-installable kokoro-onnx exists.
    """
    target = portable_dir / "wheels" / name
    target.mkdir(parents=True, exist_ok=True)
    marker = target / STAGE_COMPLETE_MARKER
    if marker.is_file() and any(target.glob("*.whl")):
        print(f"{name} wheelhouse already staged; skipping.")
        return True
    # Wheels without the marker are the remains of an interrupted or failed
    # pip download (each wheel lands as it goes): reusing them would ship an
    # Offline Edition missing dependencies. Start the folder clean.
    for leftover in (*target.glob("*.whl"), marker):
        leftover.unlink(missing_ok=True)

    base_command = [
        str(python_exe),
        "-m",
        "pip",
        "download",
        "--no-input",
        "--disable-pip-version-check",
        "--only-binary=:all:",
        *(arg for folder in find_links for arg in ("--find-links", str(folder))),
        "--dest",
        str(target),
    ]
    if not exclude:
        print(f"Downloading {name} wheelhouse to {target}...")
        subprocess.run([*base_command, *requirements], check=True)
        return _mark_wheelhouse_complete(target)

    print(f"Downloading {name} wheelhouse to {target} (excluding {', '.join(exclude)})...")
    subprocess.run([*base_command, "--no-deps", *requirements], check=True)
    deps = _wheel_metadata_dependency_names(target) - {n.lower() for n in exclude}
    if deps:
        subprocess.run([*base_command, *sorted(deps)], check=True)
    return _mark_wheelhouse_complete(target)


def _mark_wheelhouse_complete(target: Path) -> bool:
    """Record a finished wheelhouse (every pip pass returned); True if it has wheels."""
    wheels = sorted(path.name for path in target.glob("*.whl"))
    if not wheels:
        return False
    (target / STAGE_COMPLETE_MARKER).write_text("\n".join(wheels) + "\n", encoding="utf-8")
    return True


#: Wheels from vendor/wheels that every bundled-Python build ships under
#: wheels\patched, for engine_install._patched_wheels_dir.
PATCHED_WHEEL_GLOBS = ("kokoro_onnx-*.whl",)


def _stage_patched_wheels(portable_dir: Path, source_root: Path) -> list[Path]:
    """Copy QUILL's patched wheels into portable/wheels/patched/.

    kokoro-onnx 0.6.1 with its ``Requires-Python <3.14`` cap lifted (nothing
    else changed; upstream PR thewh1teagle/kokoro-onnx#195) is the only
    kokoro-onnx the 3.14 runtime can install, so install_kokoro_onnx() offers
    this folder beside PyPI. 26 KB, so it ships in every build rather than
    only the Offline Edition. Returns the staged files.
    """
    vendor = source_root / "vendor" / "wheels"
    wheels = [w for pattern in PATCHED_WHEEL_GLOBS for w in sorted(vendor.glob(pattern))]
    if not wheels:
        print(f"Warning: no patched wheels in {vendor}; Kokoro cannot install on demand.")
        return []
    target = portable_dir / "wheels" / "patched"
    target.mkdir(parents=True, exist_ok=True)
    staged = []
    for wheel in wheels:
        shutil.copy2(wheel, target / wheel.name)
        staged.append(target / wheel.name)
    return staged


def _wheel_metadata_dependency_names(wheel_dir: Path) -> set[str]:
    """Read ``Requires-Dist`` package names (no version specifiers) from every
    wheel already downloaded into ``wheel_dir``, via stdlib zipfile + email
    parsing -- no extra dependency needed for a one-shot build-time read."""
    import email
    import re
    import zipfile

    names: set[str] = set()
    for whl in wheel_dir.glob("*.whl"):
        with zipfile.ZipFile(whl) as zf:
            metadata_path = next(
                (n for n in zf.namelist() if n.endswith(".dist-info/METADATA")), None
            )
            if metadata_path is None:
                continue
            metadata = email.message_from_bytes(zf.read(metadata_path))
            for raw in metadata.get_all("Requires-Dist", []):
                # Drop environment markers/extras (e.g. "requests; extra == 'x'")
                # and version specifiers, keeping just the bare package name.
                match = re.match(r"[A-Za-z0-9_.-]+", raw.split(";", 1)[0].strip())
                if match:
                    names.add(match.group(0).lower())
    return names


def _speech_asset_manifest(
    portable_dir: Path, bundled_tools: list[str]
) -> dict[str, dict[str, object]]:
    speech_root = portable_dir / "tools" / "speech"
    manifest: dict[str, dict[str, object]] = {}
    engine_dirs = {
        "dectalk": "dectalk",
        "espeak": "espeak-ng",
        "piper": "piper",
        "whispercpp": "whispercpp",
    }
    for engine, dir_name in engine_dirs.items():
        engine_dir = speech_root / dir_name
        manifest[engine] = {
            "bundled": f"speech/{dir_name}" in bundled_tools,
            "path": str(engine_dir) if engine_dir.exists() else "",
            "exists": engine_dir.exists(),
            "downloadable": engine != "dectalk",
        }
    # Kokoro lives at the bundle root (kokoro-models/), not under tools/speech,
    # because that is where the runtime resolves a bundled copy via QUILL_APP_ROOT.
    kokoro_dir = portable_dir / "kokoro-models"
    kokoro_ready = (kokoro_dir / KOKORO_MODEL_FILENAME).exists() and (
        kokoro_dir / KOKORO_VOICES_FILENAME
    ).exists()
    manifest["kokoro"] = {
        "bundled": kokoro_ready,
        "path": str(kokoro_dir) if kokoro_ready else "",
        "exists": kokoro_ready,
        "downloadable": True,
    }
    # The pip package tree (kokoro-onnx + onnxruntime + ...) is a separate
    # staging step from the model files above -- both are required for Kokoro
    # to work with zero network access; see _stage_pip_wheelhouse.
    wheelhouse_dir = portable_dir / "wheels" / "kokoro"
    wheelhouse_ready = wheelhouse_dir.is_dir() and any(wheelhouse_dir.glob("*.whl"))
    manifest["kokoro_wheelhouse"] = {
        "bundled": wheelhouse_ready,
        "path": str(wheelhouse_dir) if wheelhouse_ready else "",
        "exists": wheelhouse_ready,
        "downloadable": True,
    }
    # whisper.cpp's default GGML model, like Kokoro's model files, lives outside
    # tools/speech/whispercpp/ (that dir is the engine binary only) -- see
    # _stage_whisper_model.
    whisper_model_path = (
        portable_dir
        / "speech-models-bundled"
        / "whispercpp"
        / f"ggml-{DEFAULT_BUNDLED_WHISPER_MODEL_ID}.bin"
    )
    whisper_model_ready = whisper_model_path.is_file()
    manifest["whispercpp_model"] = {
        "bundled": whisper_model_ready,
        "path": str(whisper_model_path) if whisper_model_ready else "",
        "exists": whisper_model_ready,
        "downloadable": True,
    }
    return manifest


def _safe_extractall(zf: zipfile.ZipFile, dest: Path) -> None:
    """Extract every member of *zf* under *dest*, refusing any that would land outside.

    A member named ``../x`` or ``C:/x`` (zip-slip) would otherwise write wherever
    it pleases on the build machine (#4704 Row 32).
    """
    root = dest.resolve()
    for member in zf.infolist():
        target = (root / member.filename).resolve()
        if target != root and root not in target.parents:
            raise RuntimeError(f"Refusing archive member outside the folder: {member.filename!r}")
    zf.extractall(root)


def _download_and_stage_pandoc(portable_dir: Path) -> Path:
    """Download Pandoc for Windows and return a staging directory for _stage_bundled_tools.

    Always the pinned version, verified against its pinned SHA-256: a release
    build never takes an unidentified "latest" download (#4704 Row 32).
    Stages to portable/_tool-download/pandoc/ so _stage_bundled_tools() copies
    from there to tools/pandoc/. Re-uses a prior download to avoid redundant calls.
    """
    stage_dir = portable_dir / "_tool-download" / "pandoc"
    stage_dir.mkdir(parents=True, exist_ok=True)
    if (stage_dir / "pandoc.exe").exists():
        print("Pandoc already downloaded; skipping.")
        return stage_dir

    url = PANDOC_PINNED_URL
    sha256 = PANDOC_PINNED_SHA256

    archive = stage_dir / "pandoc-windows-x86_64.zip"
    print(f"Downloading Pandoc from {url}...")
    _download_with_verification(url, archive, expected_sha256=sha256)

    with zipfile.ZipFile(archive) as zf:
        for member in zf.namelist():
            if member.endswith("/pandoc.exe") or member == "pandoc.exe":
                (stage_dir / "pandoc.exe").write_bytes(zf.read(member))
                break
    archive.unlink(missing_ok=True)
    if not (stage_dir / "pandoc.exe").exists():
        raise RuntimeError("Pandoc zip did not contain pandoc.exe")
    print(f"Pandoc staged to {stage_dir}")
    return stage_dir


def _download_and_stage_whisper(portable_dir: Path) -> Path:
    """Download the whisper.cpp engine for Windows and return a staging directory.

    Always the pinned ggml-org/whisper.cpp release, verified against its pinned
    SHA-256 (#4704 Row 32). Stages to portable/_tool-download/whispercpp/stage/ so
    _stage_bundled_tools() copies it to tools/speech/whispercpp/. Re-uses a prior
    download. The staged folder keeps whisper-cli.exe alongside its whisper.dll /
    ggml*.dll dependencies so resolve_whisper_executable() finds a runnable engine.

    whisper.cpp is the default offline transcription/dictation provider (#617), so
    this download is not optional: a failure raises rather than letting the build
    produce an installer whose selected "speechwhisper" component ships no engine
    (the empty-component regression behind #742).
    """
    stage_dir = portable_dir / "_tool-download" / "whispercpp" / "stage"
    if (stage_dir / "whisper-cli.exe").exists() or (stage_dir / "main.exe").exists():
        print("whisper.cpp already downloaded; skipping.")
        return stage_dir

    url = WHISPERCPP_PINNED_URL
    if not re.fullmatch(r"[0-9a-f]{64}", WHISPERCPP_PINNED_SHA256):
        raise RuntimeError(
            "WHISPERCPP_PINNED_SHA256 is not a real SHA-256. Set WHISPERCPP_PINNED_URL / "
            "WHISPERCPP_PINNED_SHA256 to a verified release, or supply --whisper-dir "
            "with a local engine."
        )
    sha256 = WHISPERCPP_PINNED_SHA256

    tmp_dir = portable_dir / "_tool-download" / "whispercpp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    archive = tmp_dir / "whisper-bin-x64.zip"
    print(f"Downloading whisper.cpp from {url}...")
    _download_with_verification(url, archive, expected_sha256=sha256)

    extract_dir = tmp_dir / "extracted"
    if extract_dir.exists():
        shutil.rmtree(extract_dir)
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as zf:
        _safe_extractall(zf, extract_dir)

    # Newer releases ship whisper-cli.exe; older ones shipped main.exe. Either is
    # on resolve_whisper_executable()'s allowlist, so accept whichever is present.
    exe_candidates = list(extract_dir.rglob("whisper-cli.exe")) or list(
        extract_dir.rglob("main.exe")
    )
    if not exe_candidates:
        raise RuntimeError("whisper.cpp zip did not contain whisper-cli.exe or main.exe")
    engine_root = exe_candidates[0].parent
    stage_dir.mkdir(parents=True, exist_ok=True)
    shutil.copytree(engine_root, stage_dir, dirs_exist_ok=True)
    archive.unlink(missing_ok=True)
    print(f"whisper.cpp staged to {stage_dir}")
    return stage_dir


def _download_with_verification(
    url: str,
    target: Path,
    expected_sha256: str | None,
) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=120) as response:  # noqa: S310 - URL is pinned
        data = response.read()
    if expected_sha256:
        digest = hashlib.sha256(data).hexdigest()
        if digest != expected_sha256:
            raise RuntimeError(
                f"SHA-256 mismatch for {url}\n  expected: {expected_sha256}\n  got:      {digest}"
            )
    target.write_bytes(data)


def _project_version(pyproject: Path) -> str:
    # ``build/version.toml`` is the single source of truth for the release
    # identity (see tools/generate_build_info.py). It feeds the installer
    # filename, the About dialog, and the embedded ``quill._build_info``.
    # Keep the resolution in sync with ``tools/generate_build_info.py`` so
    # every consumer agrees.
    return _build_identity(pyproject.parent).display_version


def _build_identity(source_root: Path) -> BuildIdentity:
    """Return the build identity derived from ``build/version.toml``.

    Falls back to ``quill/__init__.py`` and a default publisher string if
    the file is missing (e.g. in test sandboxes). Importing this helper
    keeps ``build_inno_setup_script()`` and ``manifest.json`` honest about
    where the version number comes from.
    """
    version_file = source_root / "build" / "version.toml"
    if version_file.exists():
        with version_file.open("rb") as handle:
            data = tomllib.load(handle)
        base = str(data.get("base_version", "")).strip()
        channel = str(data.get("channel", "dev")).strip().lower()
        pre = int(data.get("prerelease_number", 0))
        product_name = str(data.get("product_name", APP_DISPLAY_NAME))
        publisher = str(data.get("publisher", APP_ORGANIZATION))
    else:
        base = _base_version_from_init_py(source_root)
        channel = "dev"
        pre = 0
        product_name = APP_DISPLAY_NAME
        publisher = APP_ORGANIZATION
    display = _display_version(base, channel, pre)
    return BuildIdentity(
        base_version=base,
        channel=channel,
        prerelease_number=pre,
        release_build=0 if channel == "dev" else _release_build_from_init_py(source_root),
        display_version=display,
        product_name=product_name,
        publisher=publisher,
    )


def _base_version_from_init_py(source_root: Path) -> str:
    """Last-resort version resolver: parse ``quill/__init__.py``.

    Used only when ``build/version.toml`` is missing (legacy checkout,
    tests, partial clones). Matches ``tools/generate_build_info.py`` by
    stripping prerelease/build suffixes so the installer version is just
    the base.
    """
    import re

    init_py = source_root / "quill" / "__init__.py"
    if init_py.exists():
        match = re.search(
            r'^__version__\s*=\s*["\']([^"\']+)["\']', init_py.read_text(encoding="utf-8"), re.M
        )
        if match:
            raw = match.group(1)
            # Keep only the leading "X.Y.Z" — drop a/b/rc/dev suffixes.
            head = re.match(r"^\d+(?:\.\d+){0,2}", raw)
            if head:
                return head.group(0)
    return "unknown"


def _release_build_from_init_py(source_root: Path) -> int:
    """``quill.__build__``, the release build number (docs/release/RELEASE.md,
    "Build numbers"), read as text; 0 when the checkout predates it."""
    import re

    init_py = source_root / "quill" / "__init__.py"
    if init_py.exists():
        match = re.search(r"^__build__\s*=\s*(\d+)", init_py.read_text(encoding="utf-8"), re.M)
        if match:
            return int(match.group(1))
    return 0


def _display_version(base: str, channel: str, pre: int) -> str:
    """User-facing release label, matching tools/generate_build_info.py.

    Examples: "0.7.0", "0.7.0 Beta 1", "0.7.0 Release Candidate 2".
    """
    if channel == "stable":
        return base
    if channel == "alpha":
        return f"{base} Alpha {pre}"
    if channel == "beta":
        return f"{base} Beta {pre}"
    if channel == "rc":
        return f"{base} Release Candidate {pre}"
    return f"{base} Dev"


def _iss_numeric_version(base: str, channel: str, pre: int, release_build: int = 0) -> str:
    """Return a Major.Minor.Build.Revision quadruple for Inno Setup.

    Inno Setup's ``VersionInfoVersion`` directive (which feeds the
    Windows VERSIONINFO resource) requires a numeric quadruple, not
    the user-visible "0.7.0 Beta 1" string. The ``base`` is split on
    dots; missing segments are filled with zeros. The Revision slot is the
    release build number (``1.0.0.2`` for 1.0.0 build 2, so Windows shows
    which build is installed); without one, ``pre`` fills it for
    alpha/beta/rc channels so beta 1 is distinguishable from the final.
    """
    parts = base.split(".")
    while len(parts) < 3:
        parts.append("0")
    major, minor, build = parts[0], parts[1], parts[2]
    if release_build > 0:
        revision = str(release_build)
    else:
        revision = str(pre) if channel in {"alpha", "beta", "rc"} else "0"
    return f"{major}.{minor}.{build}.{revision}"


@dataclass(frozen=True)
class BuildIdentity:
    """A snapshot of the values that drive installer, manifest, and About."""

    base_version: str
    channel: str
    prerelease_number: int
    display_version: str
    product_name: str
    publisher: str
    release_build: int = 0


if __name__ == "__main__":
    sys.exit(main())
