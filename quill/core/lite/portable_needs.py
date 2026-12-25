"""What QUILL Lite's portable zip must carry, feature by feature (2026-11-23).

QUILL Lite ships two ways. The installer runs it on the shared QuillVille
runtime, which carries every optional dependency group in pyproject's
``runtime`` extra and the tools ``standalone/runtime/stage_runtime_tools.ps1``
stages. The portable zip carries its own Python and only what
``standalone/studio/scripts/build_portable.py`` installs for product
``quilllite``. Until 2026-11-23 that list was written for "an editor and
nothing else", and the editor had grown: the portable copy offered the GitHub
Workbench, spell check, AI help, the Developer profile and the WordPress
Practice Site, and could not run any of them (Jeff, 2026-11-23: the portable
must carry everything QUILL Lite offers, the same as its installer).

This module is the audit, as data, so it cannot quietly go stale:

* :data:`MENU_NEEDS` classifies **every menu** in QUILL Lite's command table
  (:data:`quill.core.lite.commands.COMMANDS`) by the groups and tools its
  commands need. A new menu fails ``test_lite_portable_needs.py`` until it is
  classified here.
* :data:`ALWAYS_NEEDS` is the same for what no single menu owns: opening a
  PDF, the sounds, check-as-you-type.
* :data:`EXCLUDED_GROUPS` and :data:`EXCLUDED_TOOLS` give the reason for every
  group and tool the shared runtime carries that QUILL Lite does not use. Every
  runtime group and tool is either needed or excluded with a reason, so a group
  added to the runtime fails the test until somebody decides.
* The test holds the ``quilllite`` product's ``dep_groups`` and
  ``runtime_tools`` equal to :func:`bundled_groups` and :func:`bundled_tools`:
  exactly these, nothing missing and nothing extra.

Wx-free and import-free: data only.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = [
    "ALWAYS_NEEDS",
    "BASE_GROUPS",
    "EXCLUDED_GROUPS",
    "EXCLUDED_TOOLS",
    "GROUP_IMPORTS",
    "MENU_NEEDS",
    "Need",
    "bundled_groups",
    "bundled_media_tools",
    "bundled_tools",
]


@dataclass(frozen=True)
class Need:
    """What one feature needs beyond the editor itself, and why."""

    groups: tuple[str, ...] = ()
    tools: tuple[str, ...] = ()
    why: str = ""
    #: Media tools (ffmpeg): not runtime tools, because each app stages its own
    #: copy (quill.apps.lite REQUIRED_COMPONENTS, quilllite.iss ToolFfmpeg).
    media: tuple[str, ...] = ()


#: Groups every copy carries whatever is switched on: the window, the screen
#: reader bridges and the Word stack QUILL Lite edits with.
BASE_GROUPS: tuple[str, ...] = ("ui", "docx")

_NOTHING = Need(why="QUILL's own code and its base dependencies only.")
_AI = Need(
    ("ai-copilot",),
    ("copilot", "codex"),
    "Choose Your AI offers My GitHub Copilot (the Copilot SDK and its runtime.node) "
    "and ChatGPT through Codex (codex-app-server.exe); the hosted free AI needs "
    "nothing more than requests.",
)

#: Every menu path in QUILL Lite's command table, and what its commands need.
MENU_NEEDS: dict[str, Need] = {
    "&Edit": _NOTHING,
    "&Edit|&Lines": _NOTHING,
    "&Edit|&Matches": _NOTHING,
    "&Edit|Agent Wor&k": Need(
        ("ai-copilot",), ("copilot", "codex"), "Agent work runs on the AI engines."
    ),
    "&Edit|Clip&board": _NOTHING,
    "&Edit|Replace &Jobs": _NOTHING,
    "&Edit|Selectio&n": _NOTHING,
    "&File": Need(
        ("office-text", "ocr-windows", "math"),
        why="Open reads PDF, Excel and scanned pages (pdfplumber, pypdf, pypdfium2, "
        "openpyxl, Windows OCR); Export as HTML writes equations as MathML "
        "(latex2mathml, lite guide chapter 3).",
    ),
    "&File|Scri&be for Documents": Need(
        ("live-dictation",),
        why="Scribe's progress channel is a websocket (websockets, which ships in live-dictation).",
    ),
    "&Help": _NOTHING,
    "&Insert": _NOTHING,
    "&Navigate": _NOTHING,
    "&Navigate|&Bookmarks": _NOTHING,
    "&Navigate|&Code": Need(
        tools=("nodejs", "language-servers"),
        why="Navigate > Code > Language Servers runs the bundled servers on the "
        "bundled Node.js (quill/core/lsp/servers.py).",
    ),
    "&Navigate|&Highlighted Passages": _NOTHING,
    "&Navigate|&Table": _NOTHING,
    "&Tools": Need(
        ("audio", "windows-media"),
        why="Sound Scheme and App Sounds: sound_lib mixes the sounds and sets their "
        "volume (winsound can do neither), and App Sounds Play On lists the sound "
        "cards through Windows Media (quill/ui/audio/output_routing.py).",
    ),
    "&Tools|&AI": _AI,
    "&Tools|&AI|Accounts and &Usage": _AI,
    # Describe the Screen and its siblings (#2282): the same AI routes.
    "&Tools|&AI|Des&cribe": _AI,
    "&Tools|&Change Case": _NOTHING,
    "&Tools|&Dictation": Need(
        ("live-dictation", "audio-files"),
        why="Moonshine and Whisper run in sherpa-onnx with numpy and sounddevice; "
        "Transcribe a Recording reads Ogg and Opus with soundfile, which Windows "
        "Media Foundation cannot (quill/core/windows_dictation/audio_file.py).",
    ),
    "&Tools|&Spelling": Need(
        ("spellcheck",),
        why="pyenchant with Hunspell; without it spell check falls back to a word "
        "list and offers no other languages (quill/core/spellcheck.py).",
    ),
    "&Tools|Dictionar&y": _NOTHING,
    "&Tools|Indentin&g": _NOTHING,
    "&Tools|Inline &Notes": _NOTHING,
    "&View": Need(
        ("windows-media",),
        why="Play Media Here plays through the modern Windows Media engine (winrt).",
    ),
    "&View|&Problems": _NOTHING,
    "&Window": _NOTHING,
    "F&ormat": _NOTHING,
    "F&ormat|&Headings": _NOTHING,
    "F&ormat|Line Spacin&g": _NOTHING,
    "F&ormat|Structur&e": _NOTHING,
}

#: What no single menu owns.
ALWAYS_NEEDS: dict[str, Need] = {
    "Opening a PDF, a spreadsheet or a scanned page (Ctrl+O, drag and drop)": Need(
        ("office-text", "ocr-windows"),
        why="quill/core/lite/open_prepare.py reads them on open.",
    ),
    "Check spelling as you type": Need(("spellcheck",), why="As Tools > Spelling."),
    "Sounds for what just happened": Need(
        ("audio", "windows-media"), why="As Tools > Sound Scheme."
    ),
}

#: Runtime groups QUILL Lite does not use, and why.
EXCLUDED_GROUPS: dict[str, str] = {
    "speech": "Its one package, sounddevice, already arrives with live-dictation.",
    "dictation": "SpeechRecognition: nothing in QUILL imports it any more.",
    "glow": "The GLOW structured-document engine: QUILL's Check Accessibility. QUILL "
    "Lite's Markdown checks use the built-in text audit, which needs no package.",
    "social-app": "Quill Social only.",
    "pdf-ocr": "MarkItDown cannot start in the installed copy either (its file "
    "sniffer needs onnxruntime, which the runtime leaves out), so QUILL's own "
    "readers do this work in both (quill/io/office_text.py).",
    "tts-phonon": "Read Aloud voices; QUILL Lite has no Read Aloud.",
    "youtube": "Quill Radio and Quill Converter only.",
    "fasterwhisper": "An Audio Studio transcription engine; Lite's dictation uses sherpa-onnx.",
    "vosk": "As fasterwhisper.",
    "kokoro": "Read Aloud and Audio Studio voices; QUILL Lite has no Read Aloud.",
    "github": "PyGithub: the GitHub Workbench left QUILL Lite (#3986).",
    "mp3": "Chapter markers for a listening version, which left with WordPress (#3986).",
    "ocr": "QUILL Scan's own engines (RapidOCR, ONNX Runtime, OpenCV, OpenVINO, "
    "barcodes, the camera tone). QUILL Lite reads scanned pages with Windows OCR, "
    "or a Tesseract already installed (quill/io/docconvert_windows.py), and takes "
    "only that half, ocr-windows (Jeff, 2026-12-15).",
    "player-plugins": "QUILL Player's VST3 plugin helper (pedalboard and PyAV); "
    "QUILL Lite plays no media.",
}

#: Runtime tools QUILL Lite does not use, and why.
EXCLUDED_TOOLS: dict[str, str] = {
    "wp-playground-cli": "The WordPress Practice Site left QUILL Lite (#3986).",
    "ripgrep": "Nothing calls rg.exe yet: the project name index still walks the "
    "folder in Python (docs/design/intellisense.md, open item).",
}

#: A module from each group the portable build imports to prove it works
#: (build_portable.py ``must_import``). A native piece is named where there is
#: one, so a missing DLL fails the build rather than the first person to need it.
GROUP_IMPORTS: dict[str, str] = {
    "live-dictation": "sherpa_onnx",
    "office-text": "pdfplumber",
    "ocr-windows": "winrt.windows.media.ocr",
    "docx": "docx",
    "spellcheck": "enchant",
    "audio": "sound_lib.output",
    "windows-media": "winrt.windows.media.playback",
    "math": "latex2mathml.converter",
    "audio-files": "soundfile",
    "ai-copilot": "copilot",
}


def _all_needs() -> list[Need]:
    return [*MENU_NEEDS.values(), *ALWAYS_NEEDS.values()]


def bundled_groups() -> tuple[str, ...]:
    """The optional-dependency groups QUILL Lite's portable must install."""
    found = {group for need in _all_needs() for group in need.groups}
    rest = sorted(found - set(BASE_GROUPS))
    return (*BASE_GROUPS, *rest)


def bundled_tools() -> tuple[str, ...]:
    """The runtime tools QUILL Lite's portable must carry in its tools folder."""
    return tuple(sorted({tool for need in _all_needs() for tool in need.tools}))


def bundled_media_tools() -> tuple[str, ...]:
    """The media tools both QUILL Lite downloads must carry (ffmpeg)."""
    return tuple(sorted({tool for need in _all_needs() for tool in need.media}))
