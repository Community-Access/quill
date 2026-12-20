"""The copy of the document in front that QUILL makes only so Scribe can take it.

A Markdown, HTML or other text document is sent as Word (through Pandoc) or as
plain text, written to a folder of its own in the system temporary folder. That
copy is working data, not the person's file: it is removed once Scribe has it
(the runner, after the upload), when the job leaves the list before that, and
at once when the Convert dialog is cancelled (#4709 row 7). Only a folder this
module made -- named with :data:`PREFIX`, directly in the temporary folder --
is ever removed, so a file the person chose is never touched.

wx-free.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

PREFIX = "quill-scribe-"


def make_folder() -> Path:
    """A new, private folder for one copy."""
    return Path(tempfile.mkdtemp(prefix=PREFIX))


def is_send_copy(path: str | Path) -> bool:
    """Whether *path* is a copy :func:`make_folder` made a home for."""
    if not path:
        return False
    folder = Path(path).parent
    if not folder.name.startswith(PREFIX):
        return False
    here = os.path.normcase(os.path.abspath(folder.parent))
    return here == os.path.normcase(os.path.abspath(tempfile.gettempdir()))


def discard(path: str | Path) -> bool:
    """Remove *path*'s folder when it is a send copy; whether it was one."""
    if not is_send_copy(path):
        return False
    shutil.rmtree(Path(path).parent, ignore_errors=True)
    return True


__all__ = ["PREFIX", "discard", "is_send_copy", "make_folder"]
