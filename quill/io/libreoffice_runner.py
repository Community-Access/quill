"""Shared headless conversion for legacy Office and Pages imports."""

from __future__ import annotations

from pathlib import Path


def convert_in_temporary_directory(
    soffice: str, source: Path, target: str, out_dir: Path, *, timeout_seconds: float
) -> None:
    """Use a new profile under the caller's per-import temporary directory.

    A shared profile can forward the request to a running desktop session.
    Keep the conversion in the process tree owned by the timeout guard.
    """
    from quill.stability.safe_subprocess import run_subprocess_safely

    profile = out_dir / "profile"
    profile.mkdir()
    result = run_subprocess_safely(
        [
            soffice,
            f"-env:UserInstallation={profile.resolve().as_uri()}",
            "--headless",
            "--convert-to",
            target,
            "--outdir",
            str(out_dir),
            str(source),
        ],
        timeout_seconds=timeout_seconds,
    )
    result.check_returncode()
