"""Is Inkwell running? One sentence for the key that asks (IW-TXT-3).

When the screen reader is quiet after a trigger, the first question is
whether Inkwell is there at all. The answer comes from the same facts as the
window's status line, so the two never disagree: Safe Mode, the person's own
pause, and whether the keyboard hook is installed yet.

Pure and wx-free.
"""

from __future__ import annotations

__all__ = ["expansion_state", "running_sentence"]


def expansion_state(*, safe_mode: bool, enabled: bool, hook_installed: bool) -> str:
    """``off (Safe Mode)``, ``paused``, ``on`` or ``starting``: the status line's word."""
    if safe_mode:
        return "off (Safe Mode)"
    if not enabled:
        return "paused"
    return "on" if hook_installed else "starting"


def running_sentence(*, safe_mode: bool, enabled: bool, hook_installed: bool) -> str:
    """ "Quill Inkwell is running, expansion on." and its three other forms."""
    state = expansion_state(safe_mode=safe_mode, enabled=enabled, hook_installed=hook_installed)
    if state == "off (Safe Mode)":
        return "Quill Inkwell is running in Safe Mode, expansion off."
    if state == "starting":
        return "Quill Inkwell is running, expansion starting."
    return f"Quill Inkwell is running, expansion {state}."
