"""QuillVille standalone launcher.

The application itself lives in the ``quill`` package (``quill.apps.quillville``,
with its wx-free half in ``quill.core.quillville``). This package is only the
product wrapper: it anchors QUILL_APP_ROOT for the frozen build and hands off to
the app.

A portable QuillVille matters more than most: it installs the *portable* copy of
every other app, unpacked beside its own folder, so the whole family can live
on one stick and share the one ``data`` folder this anchors.
"""

import os
import sys
from pathlib import Path


def _export_app_root() -> None:
    """Anchor the frozen build's environment before quill imports run.

    Portable mode: a portable zip ships a ``data`` folder next to
    QuillVille.exe. When present, export QUILL_APP_ROOT and QUILL_PORTABLE so its
    settings and its cached app list live on the stick. The installed copy ships
    no ``data`` folder, so it keeps using the family's data folder.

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


def main() -> int:
    _export_app_root()
    from quill.apps.quillville import main as run

    return run()


__all__ = ["main"]
