# PyInstaller spec for the QUILL Cast onedir build.
# Build with: scripts/build_release.ps1 (stages ffmpeg/docs/data, zips the
# portable, compiles the installer) or pyinstaller quill-cast.spec directly.
#
# Onedir, not onefile, on purpose: one built folder feeds BOTH products --
# zip it for the portable, point Inno Setup at it for the system install --
# and the app starts instantly instead of re-extracting to a temp folder on
# every launch. Same rationale as quill-radio.spec. collect_all("quill")
# brings the entire quill package -- code and package data (schemas, sounds,
# bundled quillins, and assets) -- so
# nothing the shared feature code needs is missing from the frozen build.

import os

from PyInstaller.utils.hooks import collect_all, collect_data_files

# collect_all sweeps whatever is sitting in the package tree, and mypy, pytest
# and ruff all leave caches *inside* quill/. They are gitignored, so invisible
# in a diff, and they were being packaged into the installer: regenerable build
# detritus carrying absolute paths from the build machine. build_portable.py
# already filters them for the portable bundles (_DEV_CACHE_IGNORE).
_DEV_CACHE_PARTS = ("__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache")


def drop_dev_caches(entries):
    """Filter (source, dest) data entries whose path sits in a dev cache."""
    kept = []
    for entry in entries:
        source = str(entry[0]).replace("\\", "/")
        dest = str(entry[1]).replace("\\", "/")
        if any(f"/{part}/" in f"/{source}/" or f"/{part}/" in f"/{dest}/" for part in _DEV_CACHE_PARTS):
            continue
        kept.append(entry)
    return kept


# include_py_files=False (2026-12-28): collect_all's default also copies every
# module's .py into _internal as DATA beside the PYZ the frozen importer
# actually loads -- 5,063 of the portable's 7,661 files, none of them ever run.
# __file__ still names _internal/quill/..., so data reads are unaffected; what
# must stay a loose .py is added back by scripts/frozen_layout.py, shared with
# the runtime spec. An unzip over an older copy is cleaned up by the launcher
# (quill.core.runtime_prune.prune_frozen_app_later, quill-app-files.txt).
_COLLECT = {"include_py_files": False}
import sys as _sys  # noqa: E402

_sys.path.insert(0, os.path.join(SPECPATH, "..", "..", "scripts"))  # noqa: F821
from frozen_layout import loose_quill_sources  # noqa: E402

quill_datas, quill_binaries, quill_hiddenimports = collect_all("quill", **_COLLECT)
quill_datas += loose_quill_sources(
    os.path.abspath(os.path.join(SPECPATH, "..", "..")), _DEV_CACHE_PARTS  # noqa: F821
)
# No bug-report credential ships in any QuillVille build (2026-09-26; feedback
# is email-only). collect_all("quill") would sweep a stale, gitignored
# quill/_feedback_token.py left in the checkout, so drop it here, exclude it
# below, and let scripts/check_no_credentials.py refuse the build if it or
# feedback_hub reaches the archive anyway.
quill_hiddenimports = [m for m in quill_hiddenimports if m != "quill._feedback_token"]
# PyNaCl (Ed25519 signature verification: signed update manifests, Quillin
# verification in the shared feature code). Its imports are lazy inside
# quill.tools.signing, so collect it explicitly rather than trusting the
# tracer -- the wheel's _sodium extension must land in binaries too.
nacl_datas, nacl_binaries, nacl_hiddenimports = collect_all("nacl", **_COLLECT)
# Vosk: the chapter engine. It ships libvosk as a bundled binary, so collect_all
# rather than a hiddenimport -- a name in the import graph with no DLL beside it
# imports and then fails at the first Model(). Guarded because a source checkout
# without the optional `vosk` extra installed must still be able to build; that
# build simply has no local chapter engine, and the app already says so.
try:
    vosk_datas, vosk_binaries, vosk_hiddenimports = collect_all("vosk", **_COLLECT)
except Exception:  # noqa: BLE001 - an absent optional engine is not a build failure
    vosk_datas, vosk_binaries, vosk_hiddenimports = [], [], []

# Word transcripts need python-docx's default template and the lxml backend.
word_datas = collect_data_files("docx")
word_hiddenimports = ["docx", "lxml", "lxml.etree", "lxml._elementpath"]

a = Analysis(
    ["launcher.py"],
    pathex=[],
    binaries=quill_binaries + nacl_binaries + vosk_binaries,
    datas=drop_dev_caches(quill_datas + nacl_datas + vosk_datas + word_datas),
    hiddenimports=quill_hiddenimports + nacl_hiddenimports + vosk_hiddenimports + word_hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[
        # The retired bug-report credential and its client (see above).
        "quill._feedback_token",
        "feedback_hub",
        # yt-dlp (~3 MB) is bundled only in the apps with a YouTube or
        # URL-import path (Radio, Studio, Converter). collect_all("quill")
        # force-includes quill.core.radio.youtube here too, so without this
        # exclude the tracer would follow its import and ship the whole
        # extractor set into an app that can never call it.
        "yt_dlp",
        # The portable includes Vosk for chapters. The shared recording
        # engines load the pinned native package beside their models. Freezing
        # a second copy here could shadow that package or omit its DLLs.
        "sherpa_onnx",
        "faster_whisper",
        "kokoro_onnx",
        "onnxruntime",
        "torch",
        "numpy.f2py",
        # Heavy transitive dependencies this app never imports at runtime
        # (verified by tracing quill.apps.podcasts). collect_all("quill") force-
        # includes every quill submodule; PyInstaller then follows their imports
        # into these libs. Excluding them roughly halves the build (babel ~152 MB).
        "babel",
        "pandas",
        "speech_recognition",
        "pdfminer",
        "pdfplumber",
        "pypdfium2",
        "pypdfium2_raw",
        "grpc",
        "psycopg",
        "psycopg2",
        "mypy",
        "PIL",
        "Pillow",
        "av",
        "imageio",
        "imageio_ffmpeg",
        "matplotlib",
        "scipy",
        # The 2026-08-18 [runtime] declarations put the editor's documents/GLOW
        # stack on every build machine (pymupdf, markitdown, magika, azure,
        # openai, msal). quill.core.glow imports its backend lazily and degrades
        # to absent, and this app can call none of it -- but a self-contained
        # sweep ships whatever is importable, so each is named here.
        "quill_glow_core",
        "acb_large_print",
        "pymupdf",
        "fitz",
        "markitdown",
        "magika",
        "azure",
        "openai",
        # The optional AI and SSH packages: not in [runtime], so they must not
        # ship just because a build machine has them (see quillville-runtime.spec).
        "claude_agent_sdk",
        "agents",
        "paramiko",
        "invoke",
        "msal",
        "curl_cffi",
    ],
    noarchive=False,
)

from check_no_credentials import assert_toc_clean  # noqa: E402

assert_toc_clean(a.pure)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    exclude_binaries=True,
    name="QUILLCast",
    icon="assets/quill-cast.ico",
    console=False,
    upx=False,
    disable_windowed_traceback=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    name="QUILLCast",
    upx=False,
)
