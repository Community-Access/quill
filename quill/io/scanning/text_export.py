"""Publish corrected page text atomically, in document order, to a new UTF-8 file."""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from quill.io.picture_clean_copy import publish_new_file


def write_document_text(target: Path, texts: tuple[str, ...], *, overwrite: bool = False) -> None:
    """Write *texts* to *target*; *overwrite* replaces a file the person agreed to replace."""
    if not texts or target.suffix.casefold() != ".txt":
        raise ValueError("Choose pages and a file name ending in .txt.")
    if target.exists() and not overwrite:
        raise FileExistsError("Choose a new filename. That file already exists.")
    with NamedTemporaryFile(dir=target.parent, delete=False) as stream:
        staged = Path(stream.name)
    try:
        with staged.open("w", encoding="utf-8", newline="") as output:
            for index, text in enumerate(texts):
                if index:
                    output.write("\n\f\n")
                output.write(text)
        if overwrite:
            os.replace(staged, target)
        else:
            publish_new_file(staged, target)
    finally:
        staged.unlink(missing_ok=True)
