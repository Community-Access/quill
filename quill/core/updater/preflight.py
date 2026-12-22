"""Checks made before staging an update or closing the app.

:func:`edition_problem` is the last guard on the edition (#3964): whatever the
update check chose, a portable copy is never handed to Setup -- which would
turn it into an installed copy somewhere else -- and an installed copy is
never "installed" from a zip. It asks the folder the update will replace, not
the shared runtime, because a legacy portable launcher can run on a runtime
whose own folder says "installer".
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from quill.core.updater.channels import ChannelState

#: Said when a portable copy has no portable download to take (#3964).
NO_PORTABLE_UPDATE = (
    "This is the portable copy, and {which} has no portable download yet, "
    "only the installer. The installer would set up a separate installed copy, so "
    "nothing was changed. Keep using this copy, and check again later for the "
    "portable download."
)


def is_setup_asset(name: str) -> bool:
    """Whether *name* (a file name or download URL) is an installer."""
    return name.split("?", 1)[0].lower().endswith((".exe", ".msi"))


def no_portable_update_text(version: str) -> str:
    return NO_PORTABLE_UPDATE.format(which=f"version {version}" if version else "this update")


def portable_gap_text(installed: str, setup_only: Sequence[Any], state: ChannelState) -> str:
    """What a portable copy is told when the only newer build is Setup, or "".

    *setup_only* holds the builds the check skipped for having no portable
    download. The channel still decides which of them counts, so a Beta-only
    installer is not reported to a Stable listener.
    """
    from quill.core.updater.policy import choose_offer

    target = choose_offer(installed, list(setup_only), state).target if setup_only else None
    return no_portable_update_text(target.version) if target is not None else ""


def edition_problem(install_dir: Path, download: Path, *, portable: bool, version: str) -> str:
    """Why *download* must not be applied to the copy in *install_dir*, or ""."""
    from quill.core.install_edition import PORTABLE, detect

    is_zip = download.suffix.lower() == ".zip"
    if portable or detect(install_dir) == PORTABLE:
        return "" if is_zip else no_portable_update_text(version)
    if is_zip:
        return (
            "The file downloaded is a portable zip, which cannot be installed over this "
            "copy. Nothing was changed. Choose Check for Updates again to get the installer."
        )
    return ""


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


__all__ = [
    "NO_PORTABLE_UPDATE",
    "edition_problem",
    "is_setup_asset",
    "no_portable_update_text",
    "probe_writable",
    "recovery_problem",
]
