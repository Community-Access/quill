"""Local, sandboxed document conversion for Converter."""

from __future__ import annotations

import os
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path

from quill.core import convert_formats
from quill.core.error_codes import CodedError
from quill.io.pandoc import PandocCancelledError, convert_file_with_pandoc


class DocumentConversionError(CodedError):
    """A local document conversion could not safely be started or published."""

    code = "QUILL-CONVERT-DOCUMENT-FAILED"


@dataclass(frozen=True, slots=True)
class DocumentResult:
    output: Path
    diagnostics: tuple[str, ...]


def convert_document(
    source: Path,
    output: Path,
    writer: str,
    *,
    cancel: threading.Event | None = None,
) -> DocumentResult:
    """Convert to a new file without network resources or replacing an existing file.

    Pandoc cannot read PDF input, and its sandbox does not constrain external
    PDF engines, so PDF output is not offered here. Sandbox restrictions may
    also omit local or remote resources; Pandoc's diagnostics must be shown.
    """
    if cancel is not None and cancel.is_set():
        raise PandocCancelledError("Cancelled before the conversion started.")
    if not source.is_file():
        raise DocumentConversionError(f"Source file not found: {source}")
    if source.suffix.lower() == ".pdf":
        raise DocumentConversionError(
            "PDF input is not supported by Pandoc in this local conversion workflow."
        )
    writers = convert_formats.runtime_output_formats()
    if not writers:
        raise DocumentConversionError("Could not discover the installed Pandoc output formats.")
    if writer == "pdf" or writer not in writers:
        raise DocumentConversionError(f"Pandoc output format {writer!r} is not available.")
    if not output.parent.is_dir():
        raise DocumentConversionError(f"Output folder not found: {output.parent}")

    diagnostics: list[str] = []
    with tempfile.TemporaryDirectory(prefix=".quill-document-", dir=output.parent) as temp:
        staged = Path(temp) / ("result" + output.suffix)
        convert_file_with_pandoc(
            source.resolve(),
            staged,
            from_format=convert_formats.reader_for_path(str(source)),
            to_format=writer,
            extra_args=("--sandbox",),
            resolve_writer=False,
            diagnostics=diagnostics,
            cancel=cancel,
        )
        if cancel is not None and cancel.is_set():
            raise PandocCancelledError("Cancelled before the result was saved.")
        try:
            if os.name == "nt":
                os.rename(staged, output)
            else:
                os.link(staged, output)
        except OSError as error:
            raise DocumentConversionError(
                f"Could not save a new file as {output.name}; no existing file was replaced: "
                f"{error}"
            ) from error
    return DocumentResult(output, tuple(diagnostics))
