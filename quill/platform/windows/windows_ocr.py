"""Native Windows OCR recognition via ``Windows.Media.Ocr`` (OCR-1).

H-3-platform: the winrt imports are now wrapped in a try/except so this
module can be imported on machines without the winrt packages installed.  The
public entry point ``recognize_with_windows_ocr`` raises
:class:`OcrUnavailableError` at *call* time rather than failing at *import*
time.  The caller (:func:`quill.io.ocr._import_windows_ocr`) already handles
``Exception`` during import, but making the module itself importable means
``import``-time failures in CI or on non-Windows dev boxes no longer cascade
into unrelated test failures. No ``wx`` imports.

The backend is the Microsoft pywinrt ``winrt-*`` namespace packages, which
ship wheels for current CPython (including 3.13). They replace the legacy
``winsdk`` monolith, whose wheels stopped at cp312. PyWinRT 4 retains the OCR
types and async methods used below, while unifying generated overload aliases
for overloaded APIs; Windows Media device enumeration was updated for that
change.
"""

from __future__ import annotations

from contextlib import ExitStack
from pathlib import Path

try:
    import winrt.windows.storage.streams  # noqa: F401 - registers WinRT stream projections
    from winrt.windows.globalization import Language  # type: ignore[import-not-found]
    from winrt.windows.graphics.imaging import (  # type: ignore[import-not-found]
        BitmapDecoder,
    )
    from winrt.windows.media.ocr import OcrEngine  # type: ignore[import-not-found]
    from winrt.windows.storage import (  # type: ignore[import-not-found]
        FileAccessMode,
        StorageFile,
    )

    _WINRT_AVAILABLE = True
except ImportError:
    _WINRT_AVAILABLE = False
    Language = BitmapDecoder = OcrEngine = FileAccessMode = StorageFile = None  # type: ignore[assignment,misc]

from quill.io.ocr import OcrLine, OcrUnavailableError


def winrt_ocr_importable() -> bool:
    """Whether the ``winrt`` OCR packages imported, so recognition can be tried.

    This module always imports now (the packages are imported inside a
    ``try``), so "the module imported" stopped meaning "OCR is here". Callers
    that decide whether to offer OCR ask this instead.
    """
    return _WINRT_AVAILABLE


def recognize_with_windows_ocr(
    path: Path, language: str | None
) -> tuple[str, list[OcrLine]]:  # pragma: no cover - requires Windows + winrt
    """Recognize text in ``path`` with the native Windows OCR engine.

    Returns the joined text and per-line :class:`OcrLine` records.  Raises
    :class:`~quill.io.ocr.OcrUnavailableError` when the ``winrt`` OCR packages
    are not installed so callers degrade gracefully instead of hitting an
    ``AttributeError`` on a ``None`` name.
    """
    if not _WINRT_AVAILABLE:
        raise OcrUnavailableError(
            "The Windows OCR (winrt) packages are not installed. Install them with: "
            "pip install winrt-Windows.Media.Ocr winrt-Windows.Graphics.Imaging "
            "winrt-Windows.Globalization winrt-Windows.Storage winrt-Windows.Storage.Streams"
        )

    import asyncio

    async def _run() -> tuple[str, list[OcrLine]]:
        storage_file = await StorageFile.get_file_from_path_async(str(path))
        with ExitStack() as resources:
            stream = await storage_file.open_async(FileAccessMode.READ)
            resources.callback(stream.close)
            decoder = await BitmapDecoder.create_async(stream)
            bitmap = await decoder.get_software_bitmap_async()
            resources.callback(bitmap.close)
            if language:
                try:
                    requested = Language(language)
                except (OSError, ValueError, RuntimeError) as error:
                    raise OcrUnavailableError(
                        f"Windows OCR could not use the language tag {language!r}."
                    ) from error
                engine = OcrEngine.try_create_from_language(requested)
            else:
                engine = OcrEngine.try_create_from_user_profile_languages()
            if engine is None:
                raise OcrUnavailableError(
                    "No Windows OCR language pack is installed for the requested language."
                )
            ocr_result = await engine.recognize_async(bitmap)
        lines = []
        for line in ocr_result.lines:
            rectangles = [word.bounding_rect for word in line.words]
            bounds = None
            if rectangles:
                bounds = (
                    int(min(rect.x for rect in rectangles)),
                    int(min(rect.y for rect in rectangles)),
                    int(max(rect.x + rect.width for rect in rectangles) + 0.999),
                    int(max(rect.y + rect.height for rect in rectangles) + 0.999),
                )
            lines.append(OcrLine(text=line.text, confidence=-1.0, bounds=bounds))
        joined = "\n".join(line.text for line in lines)
        return joined, lines

    return asyncio.run(_run())


__all__ = ["recognize_with_windows_ocr", "winrt_ocr_importable"]
