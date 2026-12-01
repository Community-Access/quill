"""The slow half of Convert File for a braille source, for a worker thread (#2679).

Reading the file, detecting the braille code (up to 30 s), back-translating
(up to 60 s) and the optional Pandoc hop all wait on the disk, a subprocess or
both, so none of it may run in the command handler. ``brf_convert_work`` returns
a function for the background-task runner that does all of it and hands back
``(message, ok)``; the UI thread only shows the outcome. The target is written
beside itself and moved into place, so a failure never leaves a half-written
file where the old one was.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Callable
from pathlib import Path

__all__ = ["brf_convert_work"]

_TEXT_TOKENS = ("gfm", "markdown", "commonmark", "plain")


def brf_convert_work(
    source_path: Path, token: str, target: Path
) -> Callable[[object], tuple[str, bool]]:
    def work(_progress: object) -> tuple[str, bool]:
        from quill.core import braille_worker_client as worker
        from quill.core.braille_detect import detect_braille_table
        from quill.io.pandoc import (
            PandocConversionError,
            PandocUnavailableError,
            convert_file_with_pandoc,
        )

        try:
            text = source_path.read_text(encoding="utf-8", errors="replace")
        except OSError as error:
            return f"Could not read {source_path.name}: {error}", False
        if not text.strip():
            return "Nothing to translate.", False
        try:
            detection = detect_braille_table(text)
        except worker.WorkerError as exc:
            return f"Could not detect the braille code: {exc}", False
        try:
            draft = worker.back_translate(text, table=detection.table, timeout=60.0)
        except worker.WorkerError as exc:
            return f"Back-translation failed: {exc}", False
        partial = target.with_name(f".{target.stem}.quill-tmp{target.suffix}")
        try:
            if token in _TEXT_TOKENS:
                partial.write_text(draft, encoding="utf-8", newline="\n")
            else:
                with tempfile.TemporaryDirectory() as tmp:
                    intermediate = Path(tmp) / (source_path.stem + ".md")
                    intermediate.write_text(draft, encoding="utf-8", newline="\n")
                    convert_file_with_pandoc(
                        intermediate, partial, from_format="markdown", to_format=token
                    )
            os.replace(partial, target)
        except (PandocConversionError, PandocUnavailableError, OSError) as error:
            partial.unlink(missing_ok=True)
            return f"Conversion failed: {error}", False
        return (
            f"Converted {source_path.name}. Detected {detection.label}. Saved {target.name}.",
            True,
        )

    return work
