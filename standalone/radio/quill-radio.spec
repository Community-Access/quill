# Legacy Radio-only PyInstaller recipe. Retained for reference.
#
# To build the Radio installer or portable ZIP, use
# standalone/radio/scripts/build_release.ps1 from the repository.
# That script reuses the shared runtime or invokes
# standalone/runtime/build_runtime.ps1, which runs PyInstaller with
# standalone/runtime/quillville-runtime.spec. Make packaging changes there
# and verify the resulting Radio launchers. Running this legacy recipe
# directly produces a different layout with different collected files.

import os

from PyInstaller.utils.hooks import collect_all

quill_datas, quill_binaries, quill_hiddenimports = collect_all("quill")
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
nacl_datas, nacl_binaries, nacl_hiddenimports = collect_all("nacl")
# yt-dlp: resolves a YouTube link (station, playlist, chapters) to a playable
# audio stream. Bundled rather than downloaded on demand -- the wheel is ~3 MB,
# so making a new user consent to a download before their first YouTube link
# costs more than the disk does. Collected explicitly because yt-dlp loads its
# ~940 site extractors through a lazy registry the tracer cannot follow.
ytdlp_datas, ytdlp_binaries, ytdlp_hiddenimports = collect_all("yt_dlp")
# chat-downloader: the Live Chat window. Lazily imported, with a JSON format
# table (formatting/custom_formats.json) the tracer cannot see.
_chat = collect_all("chat_downloader")
ytdlp_datas += _chat[0]
ytdlp_binaries += _chat[1]
ytdlp_hiddenimports += _chat[2]

a = Analysis(
    ["launcher.py"],
    pathex=[],
    binaries=quill_binaries + nacl_binaries + ytdlp_binaries,
    datas=quill_datas + nacl_datas + ytdlp_datas,
    hiddenimports=quill_hiddenimports + nacl_hiddenimports + ytdlp_hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[
        # The retired bug-report credential and its client (see above).
        "quill._feedback_token",
        "feedback_hub",
        # Basic app: QUILL fetches/uses these only for features Radio never
        # touches (transcription, neural TTS, science stacks).
        "faster_whisper",
        "vosk",
        "kokoro_onnx",
        "onnxruntime",
        "torch",
        "numpy.f2py",
        # Heavy transitive dependencies Radio never imports at runtime (verified
        # by tracing `import quill.apps.radio`). collect_all("quill") force-
        # includes every quill submodule -- AI vision, PDF I/O, publishing, dev
        # tooling -- and PyInstaller then follows their imports into these libs.
        # Radio keeps its real audio stack (bundled ffmpeg.exe + libmpv-2.dll,
        # driven as external binaries, not these Python packages).
        "babel",  # i18n .po/.mo compiler -- build tooling only (~152 MB)
        "pandas",
        "speech_recognition",
        "pdfminer",
        "pdfplumber",
        "pypdfium2",
        "pypdfium2_raw",
        "grpc",
        "psycopg",
        "psycopg2",
        "mypy",  # type checker -- must never ship in a release
        "lxml",
        "PIL",  # AI vision + Windows screen capture only
        "Pillow",
        "av",  # PyAV / video codecs (pulls the libx265 DLL)
        "imageio",
        "imageio_ffmpeg",
        "matplotlib",
        "scipy",
    ],
    noarchive=False,
)

import sys as _sys  # noqa: E402

_sys.path.insert(0, os.path.join(SPECPATH, "..", "..", "scripts"))
from check_no_credentials import assert_toc_clean  # noqa: E402

assert_toc_clean(a.pure)

pyz = PYZ(a.pure)

# This placeholder is part of the old COLLECT layout. The release
# script builds the native launcher separately from this recipe.
exe = EXE(
    pyz,
    a.scripts,
    exclude_binaries=True,
    name="QuillRadio",
    console=False,
    upx=False,
    disable_windowed_traceback=False,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    name="QuillRadio",
    upx=False,
)
