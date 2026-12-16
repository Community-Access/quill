"""Shared F1 purposes for recording transcription surfaces."""

from __future__ import annotations

TRANSCRIPTION_PURPOSES: dict[str, str] = {
    "Transcribe a Recording": (
        "Choose a recording and model; transcription runs in the background and "
        "the finished text stays in Notifications."
    ),
    "Progress": (
        "Every long job in the background, in every QuillVille app: recordings being "
        "transcribed and speech models downloading, running first, then waiting in "
        "turn, then the last fifty finished. Stop, retry or reorder a job, open its "
        "result or folder, or Minimize to Status Bar and follow it there."
    ),
}


__all__ = ["TRANSCRIPTION_PURPOSES"]
