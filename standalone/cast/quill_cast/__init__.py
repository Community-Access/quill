"""QUILL Cast standalone launcher.

The application itself lives in the ``quill`` package (``quill.apps.podcasts``)
and runs the exact same feature code QUILL uses -- same podcast manager,
same play queue, same download engine. This package is only the product
wrapper: it anchors QUILL_APP_ROOT for the frozen build (so the bundled
ffmpeg in ``tools\\ffmpeg`` next to the exe is found) and hands off to the app.
"""

import os
import sys
from pathlib import Path


def _export_app_root() -> None:
    """Anchor the frozen build's environment before quill imports run.

    Two jobs, mirroring QUILL's own launcher:

    - Portable mode: the portable zip ships a ``data`` folder next to
      QUILLCast.exe. When it's there, export QUILL_APP_ROOT and
      QUILL_PORTABLE so the whole shared data store (subscriptions,
      downloads, queue, notes, settings) lives on the stick, exactly like
      QUILL portable. The installed copy ships no ``data`` folder, so it
      keeps using %APPDATA%\\Quill.
    - ffmpeg: ``quill.core.speech.ffmpeg.ffmpeg_search_dirs`` checks
      ``{QUILL_APP_ROOT}/tools/ffmpeg`` first, which is exactly where both
      the installer and the portable zip place the bundled ffmpeg/ffprobe
      (auto-trim silence and normalize loudness use them).

    Never overrides an explicitly set environment.
    """
    if os.environ.get("QUILL_APP_ROOT") or os.environ.get("QUILL_PORTABLE"):
        return
    if not getattr(sys, "frozen", False):
        return
    anchor = Path(sys.executable).resolve().parent
    if (anchor / "data").is_dir():
        os.environ["QUILL_APP_ROOT"] = str(anchor)
        os.environ["QUILL_PORTABLE"] = "1"
    elif (anchor / "tools" / "ffmpeg").is_dir():
        os.environ["QUILL_APP_ROOT"] = str(anchor)


def main() -> int:
    _export_app_root()
    # A portable unzipped over an older copy: delete what the older build
    # shipped and this one does not, in the background, once per build.
    from quill.core.runtime_prune import prune_frozen_app_later

    prune_frozen_app_later()
    from quill.apps.podcasts import main as run

    return run()


__all__ = ["main"]
