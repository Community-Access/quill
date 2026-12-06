"""Publish corrected page text atomically, in document order, to a new UTF-8 file."""

from pathlib import Path
from tempfile import NamedTemporaryFile

from quill.io.picture_clean_copy import publish_new_file


def write_document_text(target: Path, texts: tuple[str, ...]) -> None:
    if not texts or target.suffix.casefold() != ".txt":
        raise ValueError("Choose pages and a new .txt filename.")
    if target.exists():
        raise FileExistsError("Choose a new filename. That file already exists.")
    with NamedTemporaryFile(dir=target.parent, delete=False) as stream:
        staged = Path(stream.name)
    try:
        with staged.open("w", encoding="utf-8", newline="") as output:
            for index, text in enumerate(texts):
                if index:
                    output.write("\n\f\n")
                output.write(text)
        publish_new_file(staged, target)
    finally:
        staged.unlink(missing_ok=True)
