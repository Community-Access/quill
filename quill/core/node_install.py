"""Optional in-app Node.js LTS runtime download for Node Quillins (#669 follow-up).

QUILL does not bundle a Node.js runtime. For users who want to run Node Quillins
but don't have Node.js on their PATH, this downloads the **official Node.js LTS
build** on an explicit action and extracts ``node.exe`` into the QUILL-managed
tools folder (``<app data>/tools/node``).

The binary comes straight from nodejs.org; QUILL never redistributes it.

Safety mirrors the ffmpeg download path: HTTPS-only with a verified TLS context,
blocked in Safe Mode, on an explicit user action only. Windows-only — on macOS
and Linux the system package manager (Homebrew / apt) is the right tool. wx-free.

Probe order in :func:`node_executable_path`:
1. QUILL-managed path (``<app data>/tools/node/node.exe``)
2. System PATH (``shutil.which("node")``)

Existing installs with Node on PATH are unaffected; the managed path is a
fallback for users who never needed Node before installing a Node Quillin.
"""

from __future__ import annotations

import os
import re
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from collections.abc import Callable
from pathlib import Path

from quill.core.error_codes import CodedError
from quill.core.net import verified_ssl_context
from quill.core.net_read import read_capped
from quill.core.paths import app_data_dir

ProgressCallback = Callable[[float, str], None]

#: LTS major stream. Bump this constant when moving to a new Node.js LTS stream.
#: The download always fetches the latest patch in this stream, verified against
#: that stream's SHASUMS256.txt. Node 20 reached end of life on 2026-04-30; 24 is
#: the Active LTS line (supported to 2028-04-30) (#4704 Row 12).
NODE_LTS_MAJOR = 24

_SHASUMS_URL = f"https://nodejs.org/dist/latest-v{NODE_LTS_MAJOR}.x/SHASUMS256.txt"
_DOWNLOAD_TIMEOUT_S = 1800.0


class NodeInstallError(CodedError):
    """Raised when the optional Node.js runtime download or extraction fails."""

    code = "QUILL-QUILLIN-NODE-INSTALL"


def node_install_supported() -> bool:
    """True where QUILL can download a managed Node.js runtime (Windows only)."""
    return sys.platform == "win32"


def managed_node_dir() -> Path:
    """The folder a managed node.exe is extracted into (resolver-searched)."""
    return app_data_dir() / "tools" / "node"


def bundled_node_dir() -> Path | None:
    """The Offline Edition's bundled Node under ``{app}/tools/nodejs``, or None.

    None when no ``QUILL_APP_ROOT`` is set (a source/dev run, or a slim install
    that fetches Node on demand). The Offline Edition stages the official Node
    build here so the resolver finds it without internet or a managed download.
    """
    app_root = os.environ.get("QUILL_APP_ROOT", "").strip()
    if not app_root:
        return None
    return Path(app_root) / "tools" / "nodejs"


def node_executable_path() -> Path | None:
    """Return the node executable to use, or None if Node is not available.

    Probe order:
    1. QUILL-managed path (``<app data>/tools/node/node.exe``)
    2. Bundled Offline Edition copy (``{app}/tools/nodejs/node.exe``)
    3. System PATH (``shutil.which("node")``)
    """
    managed = managed_node_dir() / "node.exe"
    if managed.is_file():
        return managed
    bundled = bundled_node_dir()
    if bundled is not None and (bundled / "node.exe").is_file():
        return bundled / "node.exe"
    found = shutil.which("node")
    return Path(found) if found else None


def is_node_available() -> bool:
    """True when a usable Node.js executable can be found (managed or system)."""
    return node_executable_path() is not None


def install_node_runtime(
    progress: ProgressCallback | None = None,
    *,
    dest_dir: Path | None = None,
    timeout_seconds: float = _DOWNLOAD_TIMEOUT_S,
) -> Path:
    """Download and extract the Node.js LTS runtime, returning the node.exe path.

    Raises :class:`NodeInstallError` on Safe Mode, unsupported platform, network
    error, or a bad archive. After this returns, :func:`node_executable_path`
    finds the managed binary immediately.
    """
    if os.environ.get("QUILL_SAFE_MODE") == "1":
        raise NodeInstallError("Downloading the Node.js runtime is disabled in Safe Mode.")
    if not node_install_supported():
        raise NodeInstallError(
            "Automatic Node.js download is Windows-only. On macOS install it with "
            "Homebrew (brew install node); on Linux use your package manager."
        )
    dest = Path(dest_dir) if dest_dir is not None else managed_node_dir()
    dest.mkdir(parents=True, exist_ok=True)

    if progress is not None:
        progress(0.02, "Checking for the latest Node.js LTS release...")
    zip_url, zip_sha = _fetch_node_zip_url(timeout_seconds)

    from quill.core import release_assets

    fd, raw = tempfile.mkstemp(prefix="quill_node_", suffix=".zip")
    os.close(fd)
    tmp_zip = Path(raw)
    try:
        if progress is not None:
            progress(0.1, "Downloading Node.js runtime (this may take a minute)...")
        try:
            # SHASUMS256.txt gives the per-file digest; verifying it closes the
            # gap where the runtime was previously downloaded unchecked.
            release_assets.download_verified(
                zip_url,
                tmp_zip,
                sha256=zip_sha,
                progress=progress,
                timeout=timeout_seconds,
                label="Downloading Node.js runtime...",
            )
        except release_assets.ReleaseAssetError as exc:
            raise NodeInstallError(str(exc)) from exc
        if progress is not None:
            progress(0.92, "Extracting node.exe...")
        node_path = _extract_node_from_zip(tmp_zip, dest)
    finally:
        tmp_zip.unlink(missing_ok=True)

    if progress is not None:
        progress(1.0, "Done.")
    return node_path


def _fetch_node_zip_url(timeout_seconds: float) -> tuple[str, str]:
    """Fetch SHASUMS256.txt from nodejs.org; return the win-x64 (zip URL, SHA-256).

    GATE-9 / network-egress: fetches a small text file (~5 KB) over verified
    HTTPS. Runs only on an explicit user "download Node" action; no user data sent.
    """
    context = verified_ssl_context()
    req = urllib.request.Request(_SHASUMS_URL, headers={"User-Agent": "QUILL"})
    try:
        with urllib.request.urlopen(  # noqa: S310 - HTTPS: _SHASUMS_URL is a hardcoded constant
            req, timeout=timeout_seconds, context=context
        ) as response:
            shasums_text = read_capped(response).decode("utf-8", errors="replace")
    except Exception as exc:  # noqa: BLE001
        raise NodeInstallError(f"Could not fetch the Node.js release index: {exc}") from exc
    return _resolve_zip_url_from_shasums(shasums_text)


def _resolve_zip_url_from_shasums(shasums_text: str) -> tuple[str, str]:
    """Parse SHASUMS256.txt and return the win-x64 (zip download URL, SHA-256)."""
    base = _SHASUMS_URL.rsplit("/", 1)[0]
    for line in shasums_text.splitlines():
        parts = line.split()
        if (
            len(parts) == 2
            and parts[1].endswith("-win-x64.zip")
            # Only the stream we chose: an index that points elsewhere is refused.
            and parts[1].startswith(f"node-v{NODE_LTS_MAJOR}.")
            and re.fullmatch(r"[0-9a-f]{64}", parts[0].lower())
        ):
            return f"{base}/{parts[1]}", parts[0]
    raise NodeInstallError(
        f"Could not find a win-x64 zip in the Node.js v{NODE_LTS_MAJOR} release index. "
        "The index may have an unexpected format."
    )


def _extract_node_from_zip(zip_path: Path, dest_dir: Path) -> Path:
    """Extract node.exe from an official Node.js Windows zip, returning its path.

    Official Windows zips nest the binary under ``node-vX.Y.Z-win-x64/``; we
    match on the basename and write it flat into ``dest_dir``.
    """
    try:
        with zipfile.ZipFile(zip_path) as zf:
            for member in zf.namelist():
                base = member.rsplit("/", 1)[-1].lower()
                if base == "node.exe":
                    out_path = dest_dir / "node.exe"
                    # Extract beside the target, then swap it in whole: a crash
                    # or a full disk part way through leaves the previous,
                    # working node.exe in place rather than a truncated one
                    # that is_file() accepts and nothing retries (#4704 Row 12/13).
                    partial = dest_dir / "node.exe.tmp"
                    try:
                        with zf.open(member) as src, partial.open("wb") as dst:
                            shutil.copyfileobj(src, dst)
                        os.replace(partial, out_path)
                    finally:
                        partial.unlink(missing_ok=True)
                    return out_path
    except zipfile.BadZipFile as exc:
        raise NodeInstallError("The downloaded Node.js archive was not a valid zip.") from exc
    raise NodeInstallError("node.exe was not found in the downloaded archive.")
