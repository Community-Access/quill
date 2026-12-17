"""Shared F1 purposes for recording transcription surfaces, and the Progress window.

The Progress window (:mod:`quill.ui.work_progress_window`) is titled
"Progress - <app name>", so every app that opens it answers F1 for it through
:data:`PROGRESS_PREFIX_PURPOSES` rather than an exact title.
"""

from __future__ import annotations

#: What F1 says about the Progress window, in every app that opens it.
PROGRESS_PURPOSE = (
    "Every long job in the background, in every QuillVille app: recordings being "
    "transcribed and speech models downloading, running first, then waiting in "
    "turn, then the last fifty finished. Pause at the next safe break and resume "
    "without starting over. Stop, retry or reorder a job, open its "
    "result or folder, or hide this window and follow the work with Say Progress, "
    "Ctrl+Shift+PageDown."
)

#: "Progress - QUILL", "Progress - Quill Radio": the window's title carries the app.
PROGRESS_TITLE_PREFIX = "Progress - "

PROGRESS_PREFIX_PURPOSES: tuple[tuple[str, str], ...] = ((PROGRESS_TITLE_PREFIX, PROGRESS_PURPOSE),)

TRANSCRIPTION_PURPOSES: dict[str, str] = {
    "Transcribe a Recording": (
        "Choose a language with Alt+L and a speech model with Alt+M. Alt+D opens Get More "
        "Models. Download keeps your selection. Only Download and Transcribe starts the "
        "job after downloading. Alt+V opens cloud setup where available. Check the estimate "
        "and confirm each upload. Safe Mode blocks downloads and cloud use. Find speakers "
        "can separate the voices. Press Alt+U for Output and Sections where available. "
        "Use Progress or Notifications to open the result when you are ready."
    ),
    "Output and Sections": (
        "Choose where the transcript opens, how it looks and the first format offered "
        "when saving. Use existing chapters, find them locally from speech and pauses "
        "or omit them. Escape keeps your previous choices. Nothing changes in an "
        "editor until you open the result."
    ),
    "Progress": PROGRESS_PURPOSE,
    "Progress Settings": (
        "Choose this app's settings or set up your own cloud transcription account."
    ),
    "Set Up Cloud Transcription": (
        "Save, test or remove your own key for Google Gemini, OpenAI or Microsoft "
        "Azure transcription. Test asks before sending three seconds of generated "
        "silence. You must agree separately for every recording."
    ),
}


__all__ = [
    "PROGRESS_PREFIX_PURPOSES",
    "PROGRESS_PURPOSE",
    "PROGRESS_TITLE_PREFIX",
    "TRANSCRIPTION_PURPOSES",
]
