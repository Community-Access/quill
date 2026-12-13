"""Granite Docling 258M through a separately installed, offline CLI.

wx-free and strict-typed.
"""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import monotonic
from typing import BinaryIO

from quill.io.ocr import OcrCancelledError, OcrFailedError, OcrResult
from quill.io.scanning.models import DOCLING_ID
from quill.stability.safe_subprocess import spawn_subprocess_safely

__all__ = ["discover_docling", "recognize_granite_docling"]

_MAX_OUTPUT = 16 * 1024 * 1024


def discover_docling(override: str = "") -> Path | None:
    """Find a trusted local ``docling`` command; never install or download it.

    The person's own choices come first: the executable set in Scan's settings,
    then ``QUILL_DOCLING_PATH``. Only then QUILL's managed installation, and
    last whatever ``docling`` is on PATH.
    """
    candidate = Path(override.strip().strip('"')).expanduser() if override.strip() else None
    if candidate is not None:
        return candidate if candidate.is_file() else None
    configured = os.environ.get("QUILL_DOCLING_PATH", "").strip().strip('"')
    if configured:
        path = Path(configured).expanduser()
        return path if path.is_file() else None
    from quill.io.scanning import docling_setup

    if docling_setup.installed():
        return docling_setup.executable()
    name = shutil.which("docling")
    return Path(name) if name else None


def _offline() -> dict[str, str]:
    environment = os.environ.copy()
    environment.update({
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "HF_HUB_DISABLE_TELEMETRY": "1",
    })
    return environment


def managed_environment() -> dict[str, str]:
    from quill.io.scanning.docling_setup import folder

    env = _offline()
    env.update({
        "HF_HOME": str(folder()),
        "HF_HUB_CACHE": str(folder() / "hub"),
        "USE_HUB_KERNELS": "0",
        "PYTHONUTF8": "1",
        "PYTHONNOUSERSITE": "1",
    })
    return env


def recognize_granite_docling(
    image: Path, *, executable: str = "", cancel: Event, timeout: float = 600.0
) -> OcrResult:
    """Run cached Granite Docling in forced offline mode and return Markdown."""
    from quill.io.scanning import docling_setup

    program = discover_docling(executable)
    if program is None:
        raise OcrFailedError(
            "Granite Docling is not set up. Install the Docling CLI and cache "
            "granite_docling explicitly, then set QUILL_DOCLING_PATH if it is not on PATH."
        )
    if cancel.is_set():
        raise OcrCancelledError("OCR recognition stopped.")
    environment = managed_environment() if program == docling_setup.executable() else _offline()
    with TemporaryDirectory(prefix="quill-scan-docling-") as scratch_name:
        scratch = Path(scratch_name)
        # Docling may parse an absolute Windows drive path as a URI.
        # Supply a relative filename in the private conversion directory.
        local_image = Path(scratch) / ("page" + image.suffix)
        shutil.copyfile(image, local_image)
        args = [
            str(program),
            "convert",
            "--to",
            "md",
            "--output",
            str(scratch),
            "--vlm-model",
            "granite_docling",
            local_image.name,
        ]
        try:
            process = spawn_subprocess_safely(args, cwd=str(scratch), env=environment)
        except OSError as exc:
            raise OcrFailedError(
                "Granite Docling was found but could not start. Check its environment."
            ) from exc
        stdout, stderr = bytearray(), bytearray()
        overflow = Event()

        def drain(pipe: BinaryIO, output: bytearray) -> None:
            with pipe:
                while chunk := pipe.read(65536):
                    if len(output) + len(chunk) > _MAX_OUTPUT:
                        overflow.set()
                        return
                    output.extend(chunk)

        with process:
            if process.stdin is None or process.stdout is None or process.stderr is None:
                process.kill()
                raise OcrFailedError("Could not open the Docling process streams.")
            process.stdin.close()
            readers = [
                Thread(target=drain, args=(process.stdout, stdout)),
                Thread(target=drain, args=(process.stderr, stderr)),
            ]
            for reader in readers:
                reader.start()
            deadline = monotonic() + timeout
            timed_out = False
            try:
                while process.poll() is None:
                    if cancel.is_set() or overflow.is_set() or monotonic() >= deadline:
                        timed_out = monotonic() >= deadline
                        process.kill()
                        break
                    # Wait on the cancel event rather than spinning a core while a
                    # page that can take minutes is converted.
                    cancel.wait(0.1)
            finally:
                process.wait()
                for reader in readers:
                    reader.join()
        if cancel.is_set():
            raise OcrCancelledError("Granite Docling recognition stopped.")
        if overflow.is_set():
            raise OcrFailedError("Granite Docling output exceeded the page limit.")
        if timed_out:
            raise OcrFailedError("Granite Docling timed out. Try a smaller page or another OCR.")
        if process.returncode:
            raise OcrFailedError(
                "Granite Docling could not read the page. Confirm that the "
                "granite_docling model is cached; QUILL will not download it silently."
            )
        candidates = sorted(scratch.rglob("*.md"))
        if not candidates:
            raise OcrFailedError("Granite Docling completed without returning Markdown.")
        try:
            text = candidates[0].read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            raise OcrFailedError("Granite Docling's result could not be read.") from exc
    # Embedded image bytes are unreadable in plain text and can bury the
    # rest of a page behind thousands of characters in screen readers.
    text = re.sub(
        r"!\[([^\]\n]*)\]\(data:image/[^;,\s]+;base64,[A-Za-z0-9+/=\s]+\)",
        lambda match: "[" + (match[1] or "Image") + "]",
        text,
    )
    return OcrResult(
        text=text,
        engine="Granite Docling 258M",
        executable=DOCLING_ID,
        language="en",
    )
