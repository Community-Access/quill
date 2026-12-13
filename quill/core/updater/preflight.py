"""Filesystem checks before staging a portable update or closing the app."""

from __future__ import annotations

from pathlib import Path


def probe_writable(folder: Path) -> bool:
    """True when a file can be created and removed in ``folder``."""
    import tempfile

    try:
        with tempfile.NamedTemporaryFile(dir=folder, prefix=".quill-write-test-"):
            pass
    except OSError:
        return False
    return True


def recovery_problem(install_dir: Path) -> str:
    """Report interrupted swaps without ever retiring a possible user profile."""
    for suffix in (".previous", ".failed", ".new"):
        recovery = Path(f"{install_dir}{suffix}") / "data"
        try:
            recovery.lstat()
        except FileNotFoundError:
            continue
        except OSError:
            return f"Cannot check the recovery folder {recovery}."
        return (
            f"Update paused. The recovery folder {recovery} may hold saved settings. "
            "Back it up and move it outside the app folders before trying again."
        )
    return ""
