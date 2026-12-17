# PyInstaller spec for the QuillVille onedir build.
# Build with: pyinstaller quillville.spec
#
# Onedir, not onefile, on purpose (mirrors every sibling): one built folder
# feeds BOTH products -- zip it for the portable, point Inno Setup at it for the
# system install -- and the app starts instantly instead of re-extracting to a
# temp folder on every launch. collect_all("quill") brings the whole quill
# package, which is what supplies the app shell, the dialog contract, the F1
# help engine, the announcement path and the updater QuillVille downloads with.
#
# The released build does not use this spec: scripts/build_release.ps1 builds
# the portable bundle with standalone/studio/scripts/build_portable.py and the
# installer ships the shared QuillVille Runtime. It is kept, like the siblings'
# specs, for a self-contained diagnostic build.
#
# QuillVille is a list of apps, a downloader and an installer runner. It plays,
# records, converts, reads and writes no documents, so the exclude list below is
# aggressive: no media, no speech or ML engines, no documents stack, no AI. It
# keeps PyNaCl, which verifies the signed app catalogue and update feed.
#
# The entry-point EXE is replaced by the native QuillVille launcher
# (QuillVille.exe) placed at the onedir root by scripts/build_release.ps1 after
# PyInstaller runs. See quill/native/launcher/README.md.

import os

from PyInstaller.utils.hooks import collect_all

quill_datas, quill_binaries, quill_hiddenimports = collect_all("quill")
# No bug-report credential ships in any QuillVille build (2026-09-26; feedback
# is email-only). collect_all("quill") would sweep a stale, gitignored
# quill/_feedback_token.py left in the checkout, so drop it here, exclude it
# below, and let scripts/check_no_credentials.py refuse the build if it or
# feedback_hub reaches the archive anyway.
quill_hiddenimports = [m for m in quill_hiddenimports if m != "quill._feedback_token"]
# PyNaCl (Ed25519 signature verification for the catalogue and update feed).
nacl_datas, nacl_binaries, nacl_hiddenimports = collect_all("nacl")

a = Analysis(
    ["launcher.py"],
    pathex=[],
    binaries=quill_binaries + nacl_binaries,
    datas=quill_datas + nacl_datas,
    hiddenimports=quill_hiddenimports + nacl_hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[
        # The retired bug-report credential and its client (see above).
        "quill._feedback_token",
        "feedback_hub",
        # Media, recording and playback.
        "yt_dlp",
        "mpv",
        "ffmpeg",
        "sounddevice",
        "av",
        "imageio",
        "imageio_ffmpeg",
        # Speech, dictation and ML engines.
        "faster_whisper",
        "vosk",
        "kokoro_onnx",
        "onnxruntime",
        "sherpa_onnx",
        "torch",
        "numpy.f2py",
        "speech_recognition",
        "pandas",
        "scipy",
        "matplotlib",
        # The documents stack and the spell checker.
        "pdfminer",
        "pdfplumber",
        "pypdfium2",
        "pypdfium2_raw",
        "pymupdf",
        "fitz",
        "pptx",
        "openpyxl",
        "markitdown",
        "magika",
        "pillow_heif",
        "enchant",
        # AI and the cloud clients behind it: QuillVille has no AI surface.
        "openai",
        "anthropic",
        "azure",
        "msal",
        "huggingface_hub",
        "quill_glow_core",
        "acb_large_print",
        # Servers, databases and build tooling that a self-contained sweep will
        # otherwise pick up from the build machine's environment.
        "babel",
        "grpc",
        "psycopg",
        "psycopg2",
        "curl_cffi",
        "mypy",  # type checker -- must never ship in a release
    ],
    noarchive=False,
)

import sys as _sys  # noqa: E402

_sys.path.insert(0, os.path.join(SPECPATH, "..", "..", "scripts"))
from check_no_credentials import assert_toc_clean  # noqa: E402

assert_toc_clean(a.pure)

pyz = PYZ(a.pure)

# COLLECT-only build. The EXE() below is a PyInstaller-required placeholder --
# COLLECT() refuses to run without one -- and is overwritten by the native
# launcher at the same path. The placeholder keeps the product's AppExeName so
# the Inno installer ({app}\QuillVille.exe) still resolves.
exe = EXE(
    pyz,
    a.scripts,
    exclude_binaries=True,
    name="QuillVille",
    icon=os.path.join(SPECPATH, "assets", "quillville.ico"),
    console=False,
    upx=False,
    disable_windowed_traceback=False,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    name="QuillVille",
    upx=False,
)
