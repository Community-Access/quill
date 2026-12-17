"""QUILL Capture's one-line answer to "what am I recording?".

The main window keeps a single read-only line above Record, such as
"Display 1, Zoom and NVDA, with microphone". It is the short version of
Recording details: enough to know the take is right before pressing Record,
in the words a person would use. wx-free, so it is tested on its own.
"""

from __future__ import annotations

from typing import Any

__all__ = ["summarize"]


def _join(names: list[str]) -> str:
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


def summarize(request: Any) -> str:
    """One line for a QuickCaptureRequest: picture, sounds, then the microphone."""
    mode = getattr(request, "mode", "both")
    parts: list[str] = []
    if mode != "audio":
        if getattr(request, "pair_requested", False):
            parts.append("two windows side by side")
        elif getattr(request, "target", None) is not None:
            parts.append(str(request.target.label))
        elif getattr(request, "camera_device", ""):
            parts.append(f"camera {request.camera_device}")
    sounds: list[str] = []
    if mode != "video":
        if getattr(request, "system_audio", False):
            sounds.append("all system audio")
        else:
            sounds.extend(str(app.label) for app in getattr(request, "application_audio", ()))
            reader = getattr(request, "reader_audio", None)
            if reader is not None:
                sounds.append(str(reader.label))
    names = parts + sounds
    microphone = mode != "video" and bool(getattr(request, "microphone", False))
    if not names and not microphone:
        return "Nothing chosen yet. Choose a screen, an app or the microphone."
    line = _join(names)
    if microphone:
        line = f"{line}, with microphone" if line else "Microphone only"
    return line[:1].upper() + line[1:]
