"""Compatibility adapter for Scan's explicit picture removal.

The shared native Trash service supports both Windows and macOS; its failure
never authorizes permanent deletion.
"""

from pathlib import Path

from quill.core.native_trash import move_to_trash

__all__ = ["send_to_recycle_bin"]


def send_to_recycle_bin(path: Path) -> bool:
    """Return true only when the file was moved to native Trash."""
    try:
        move_to_trash(path)
    except OSError:
        return False
    return True
