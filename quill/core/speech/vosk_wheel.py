"""QUILL's own pinned, SHA-256-verified Vosk wheel (source resilience, PRD 5.25f).

Split out of :mod:`quill.core.speech.engine_install` (GATE-11); that module
re-exports both names, and :func:`~quill.core.speech.engine_install.install_vosk`
is the only caller.
"""

from __future__ import annotations

import logging
import sys
from collections.abc import Callable
from pathlib import Path

_LOG = logging.getLogger("quill.core.speech.engine_install")

ProgressCallback = Callable[[float, str], None]


def _vosk_download_dir() -> Path:
    """Where the verified Vosk wheel is staged before ``pip install --no-index``."""
    from quill.core.speech.engine_install import engine_packs_dir

    return engine_packs_dir() / "_vosk-download"


def _maybe_fetch_vosk_wheel(progress: ProgressCallback | None) -> Path | None:
    """Return a locally-downloaded, SHA-verified Vosk wheel, or ``None`` for PyPI.

    Only the Windows wheel is self-hosted on the assets-v1 release, so non-Windows
    always returns ``None`` (use PyPI). When the asset is not yet pinned (no uploaded
    wheel + SHA) or any fetch step fails, this also returns ``None`` so
    :func:`install_vosk` degrades cleanly to the PyPI path — PyPI is always the backstop.
    """
    if sys.platform != "win32":
        return None
    try:
        from quill.core.release_assets import ASSETS, fetch_file, is_pinned
    except Exception:
        _LOG.warning("Could not import release_assets for the Vosk wheel fetch.", exc_info=True)
        return None
    asset = ASSETS.get("vosk")
    if asset is None or not is_pinned(asset):
        return None
    try:
        return fetch_file(
            "vosk", _vosk_download_dir(), progress=progress, label="Downloading Vosk..."
        )
    except Exception:
        _LOG.warning("Vosk wheel fetch from assets-v1 failed; falling back to PyPI.", exc_info=True)
        return None
