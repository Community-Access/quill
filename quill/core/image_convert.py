"""Local image conversion without overwriting files or silently discarding frames.

The Pillow registry describes installed plugins, not a guarantee that every
plugin can encode every image. Conversion errors are reported to the caller.
Metadata is deliberately not copied; orientation is applied to the pixels.
Inspection identifies per-call approvals, and conversion repeats inspection.
Only GIF, PNG and WebP animations are attempted; cross-format animation
requires an infinite loop because finite loop counts have different meanings.
Frame count, dimensions, timing, looping and retained alpha are checked after
encoding. Other multi-frame images require approval to take the first frame.
Transparency is retained only for PNG, WebP, TIFF and HEIF; all other targets,
including GIF, require an approved RGB background. The engine rejects images
over 1,000 frames or 128 million aggregate pixels, and PostScript images.
"""

from __future__ import annotations

import io
import os
import tempfile
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

from quill.core.error_codes import CodedError


class ImageConversionError(CodedError):
    """The image could not be converted safely."""

    code = "QUILL-CONVERT-IMAGE-FAILED"


class ImageApprovalRequired(ImageConversionError):
    """The caller must obtain the indicated approval before retrying."""

    code = "QUILL-CONVERT-IMAGE-APPROVAL"

    def __init__(self, *, first_frame: bool, flatten: bool) -> None:
        self.first_frame = first_frame
        self.flatten = flatten
        super().__init__(
            "Approval is required for taking the first frame or flattening transparency."
        )


class ImageConversionCancelled(ImageConversionError):
    """Conversion was stopped before the output was published."""

    code = "QUILL-CONVERT-IMAGE-CANCELLED"


def _check_cancel(cancelled: Callable[[], bool] | None) -> None:
    if cancelled is not None and cancelled():
        raise ImageConversionCancelled("Image conversion stopped; no output was published.")


def _publish(stage: Path, output: Path) -> None:
    # Windows rename is no-replace; on POSIX rename replaces, so use link.
    if os.name == "nt":
        os.rename(stage, output)
    else:
        os.link(stage, output)


def source_version(source: Path) -> tuple[int, int, int, int]:
    """Return file identity and modification facts for checking a prior approval."""
    stat = source.stat()
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns


def _check_source(source: Path, expected: tuple[int, int, int, int] | None) -> None:
    if expected is not None and source_version(source) != expected:
        raise ImageConversionError("The source changed after inspection. Start again.")


@dataclass(frozen=True, slots=True)
class ImageFormat:
    """A registered Pillow format and the extensions known to Pillow."""

    name: str
    extensions: tuple[str, ...]
    readable: bool
    writable: bool
    multi_frame_writer: bool


@dataclass(frozen=True, slots=True)
class ImageInspection:
    source_format: str
    target_format: str
    frame_count: int
    has_transparency: bool
    first_frame_approval_required: bool
    flatten_approval_required: bool
    notices: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ImageConversionResult:
    output: Path
    frame_count: int
    notices: tuple[str, ...]


_heif_lock = threading.Lock()
_heif_status: str | None = None
_HEIF_EXTENSIONS = {".heic", ".heics", ".heif", ".heifs", ".hif"}


def _register_heif() -> None:
    import pillow_heif

    pillow_heif.register_heif_opener()


def optional_format_notices() -> tuple[str, ...]:
    """Register optional HEIF support and report missing or broken plugins.

    Callers presenting format choices should show these notices alongside the
    discovered formats. A missing encoder can leave HEIF reading available.
    """
    global _heif_status
    Image.init()
    with _heif_lock:
        if _heif_status and "HEIF" in Image.OPEN and Image.EXTENSION.get(".heic") == "HEIF":
            _heif_status = (
                ""
                if "HEIF" in Image.SAVE
                else "HEIF reading is available, but a HEIF encoder is not installed."
            )
        if _heif_status is None:
            if "HEIF" in Image.OPEN and Image.EXTENSION.get(".heic") == "HEIF":
                _heif_status = ""
            else:
                # If registration fails halfway through, remove its partial
                # HEIF entries without disturbing the other Pillow plugins.
                tables: tuple[dict[str, Any], ...] = (
                    Image.OPEN,
                    Image.SAVE,
                    Image.SAVE_ALL,
                    Image.MIME,
                )
                previous = [table.get("HEIF") for table in tables]
                extensions = Image.EXTENSION.copy()
                had_id = "HEIF" in Image.ID
                try:
                    _register_heif()
                    if "HEIF" not in Image.OPEN or Image.EXTENSION.get(".heic") != "HEIF":
                        raise RuntimeError("The HEIF reader was not registered.")
                    _heif_status = ""
                except Exception as exc:
                    for table, entry in zip(tables, previous, strict=True):
                        if entry is None:
                            table.pop("HEIF", None)
                        else:
                            table["HEIF"] = entry
                    for ext, name in list(Image.EXTENSION.items()):
                        if name == "HEIF" and ext not in extensions:
                            Image.EXTENSION.pop(ext, None)
                    for ext, name in extensions.items():
                        if ext in _HEIF_EXTENSIONS or name == "HEIF":
                            Image.EXTENSION[ext] = name
                    if not had_id and "HEIF" in Image.ID:
                        Image.ID.remove("HEIF")
                    if isinstance(exc, ModuleNotFoundError) and exc.name == "pillow_heif":
                        _heif_status = "HEIF support is unavailable: pillow-heif is not installed."
                    else:
                        _heif_status = (
                            "HEIF support could not be initialized "
                            f"({type(exc).__name__}); other image formats still work."
                        )
            if not _heif_status and "HEIF" not in Image.SAVE:
                _heif_status = "HEIF reading is available, but a HEIF encoder is not installed."
        return (_heif_status,) if _heif_status else ()


def available_formats() -> tuple[ImageFormat, ...]:
    """Discover registered Pillow formats; individual files may still fail."""

    optional_format_notices()
    extensions = Image.registered_extensions()
    names = set(Image.OPEN) | set(Image.SAVE)
    return tuple(
        ImageFormat(
            name,
            tuple(sorted(ext for ext, fmt in extensions.items() if fmt == name)),
            name in Image.OPEN,
            name in Image.SAVE,
            name in Image.SAVE_ALL,
        )
        for name in sorted(names)
    )


def _target_format(target: str) -> str:
    notices = optional_format_notices()
    name = target.upper()
    if name not in Image.SAVE:
        if name == "HEIF" and notices:
            raise ImageConversionError(notices[0])
        raise ImageConversionError(f"Pillow has no registered writer for {target!r}.")
    return name


def _transparent(image: Image.Image) -> bool:
    if "A" in image.getbands() or "transparency" in image.info:
        alpha = image.convert("RGBA").getchannel("A")
        extrema = alpha.getextrema()
        return isinstance(extrema[0], (int, float)) and extrema[0] < 255
    return False


def _read(
    source: Path,
    target: str,
    *,
    first_frame_only: bool = False,
    cancelled: Callable[[], bool] | None = None,
) -> tuple[ImageInspection, list[Image.Image], list[float], int | None]:
    frames: list[Image.Image] = []
    durations: list[float] = []
    try:
        with Image.open(source) as opened:
            source_format = opened.format or "unknown"
            if source_format == "EPS":
                raise ImageConversionError(
                    "PostScript images are not supported by this local engine."
                )
            count = getattr(opened, "n_frames", 1)
            default_image = bool(opened.info.get("default_image", False))
            loop = opened.info.get("loop")
            loop = loop if isinstance(loop, int) else None
            if count > 1000 or count * opened.width * opened.height > 128_000_000:
                raise ImageConversionError(
                    "The image has too many frames or pixels to convert safely."
                )
            for index in range(count):
                _check_cancel(cancelled)
                opened.seek(index)
                opened.load()
                duration = opened.info.get("duration")
                durations.append(float(duration) if isinstance(duration, (int, float)) else -1)
                frame = ImageOps.exif_transpose(opened)
                frame.load()
                frames.append(frame)
    except ImageConversionError:
        raise
    except Exception as exc:
        if source.suffix.lower() in _HEIF_EXTENSIONS and "HEIF" not in Image.OPEN:
            plugin_notices = optional_format_notices()
            if plugin_notices:
                raise ImageConversionError(
                    f"Cannot read {source.name}. {plugin_notices[0]}"
                ) from exc
        raise ImageConversionError(f"Cannot read image {source.name}: {exc}") from exc

    # These are the animated encoders for which this engine verifies timing,
    # frame count and looping. Other multi-page formats require first-frame consent.
    animated = count > 1
    can_animate = (
        animated
        and source_format in {"GIF", "PNG", "WEBP"}
        and target in {"GIF", "PNG", "WEBP"}
        and target in Image.SAVE_ALL
        and not default_image
        and all(duration >= 0 for duration in durations)
        and (source_format == target or loop == 0)
    )
    first_frame = animated and (first_frame_only or not can_animate)
    if first_frame:
        can_animate = False
    relevant = frames[:1] if first_frame else frames
    transparent = any(_transparent(frame) for frame in relevant)
    # GIF's binary transparency cannot faithfully represent partial alpha.
    flatten = transparent and target not in {"PNG", "WEBP", "TIFF", "HEIF"}
    notices = [
        "Source metadata, including color profiles and EXIF, is not copied; "
        "orientation is applied.",
        "Color mode or precision can change; encoded pixels may differ from the original.",
    ]
    notices.extend(optional_format_notices())
    if can_animate:
        notices.append(
            "Animation frames, durations and loop count are checked; "
            "disposal and playback may differ between formats."
        )
    if first_frame:
        notices.append("Only the first frame will be saved if approved; other frames are lost.")
    if flatten:
        notices.append("Transparency will be flattened onto the selected background if approved.")
    inspection = ImageInspection(
        source_format,
        target,
        count,
        transparent,
        first_frame,
        flatten,
        tuple(notices),
    )
    return inspection, frames, durations, loop


def inspect_image(
    source: Path,
    target_format: str,
    *,
    first_frame_only: bool = False,
    cancelled: Callable[[], bool] | None = None,
) -> ImageInspection:
    """Inspect actual frames to tell the caller which approvals are needed."""

    return _read(
        source,
        _target_format(target_format),
        first_frame_only=first_frame_only,
        cancelled=cancelled,
    )[0]


def convert_image(
    source: Path,
    output: Path,
    target_format: str,
    *,
    allow_first_frame: bool = False,
    first_frame_only: bool = False,
    allow_flatten: bool = False,
    background: tuple[int, int, int] | None = None,
    cancelled: Callable[[], bool] | None = None,
    expected_source: tuple[int, int, int, int] | None = None,
) -> ImageConversionResult:
    """Convert locally; write only to a new path, never replace an existing file.

    Approvals apply to this call only. A flattening approval also requires an
    explicitly selected RGB background. ``first_frame_only`` selects a fallback
    even when animation is normally supported; it still requires approval.
    Inspection is repeated at conversion.
    """

    target = _target_format(target_format)
    _check_source(source, expected_source)
    if Image.registered_extensions().get(output.suffix.lower()) != target:
        raise ImageConversionError(
            "The output filename extension does not match the selected format."
        )
    inspection, frames, durations, loop = _read(
        source, target, first_frame_only=first_frame_only, cancelled=cancelled
    )
    _check_source(source, expected_source)
    first_needed = inspection.first_frame_approval_required and not allow_first_frame
    flatten_needed = inspection.flatten_approval_required and not allow_flatten
    if first_needed or flatten_needed:
        raise ImageApprovalRequired(first_frame=first_needed, flatten=flatten_needed)
    if inspection.flatten_approval_required and (
        background is None
        or len(background) != 3
        or any(type(value) is not int or not 0 <= value <= 255 for value in background)
    ):
        raise ImageConversionError("Select an RGB background before flattening transparency.")

    if inspection.first_frame_approval_required:
        frames = frames[:1]
    prepared: list[Image.Image] = []
    for frame in frames:
        _check_cancel(cancelled)
        if inspection.flatten_approval_required:
            rgba = frame.convert("RGBA")
            canvas = Image.new("RGB", rgba.size, background)
            canvas.paste(rgba, mask=rgba.getchannel("A"))
            frame = canvas
        elif inspection.has_transparency:
            frame = frame.convert("RGBA")
        else:
            frame = frame.convert("RGB")
        frame.info.clear()
        prepared.append(frame)

    options: dict[str, object] = {}
    if target == "HEIF" and inspection.has_transparency:
        # Lossy HEIF also compresses alpha; use lossless and still verify it.
        options["quality"] = -1
    if len(prepared) > 1:
        options = {
            "save_all": True,
            "append_images": prepared[1:],
            "duration": durations,
        }
        if loop is not None:
            options["loop"] = loop
    try:
        _check_cancel(cancelled)
        data = io.BytesIO()
        prepared[0].save(data, format=target, **options)
        data.seek(0)
        with Image.open(data) as check:
            if getattr(check, "n_frames", 1) != len(prepared):
                raise ImageConversionError("The encoder did not preserve the number of frames.")
            if len(prepared) > 1:
                if check.info.get("loop") != loop:
                    raise ImageConversionError("The encoder did not preserve the animation.")
            for index, frame in enumerate(prepared):
                _check_cancel(cancelled)
                if len(prepared) > 1:
                    check.seek(index)
                check.load()
                if check.size != frame.size:
                    raise ImageConversionError("The encoder changed the image dimensions.")
                if len(prepared) > 1:
                    actual = check.info.get("duration")
                    if (
                        not isinstance(actual, (int, float))
                        or abs(actual - durations[index]) > 0.01
                    ):
                        raise ImageConversionError("The encoder did not preserve frame timing.")
                if inspection.has_transparency and not inspection.flatten_approval_required:
                    actual_alpha = check.convert("RGBA").getchannel("A")
                    expected_alpha = frame.getchannel("A")
                    if (
                        actual_alpha.size != expected_alpha.size
                        or actual_alpha.tobytes() != expected_alpha.tobytes()
                    ):
                        raise ImageConversionError("The encoder did not preserve transparency.")
        payload = data.getvalue()
    except ImageConversionError:
        raise
    except Exception as exc:
        raise ImageConversionError(f"Cannot encode this image as {target}: {exc}") from exc

    stage: Path | None = None
    try:
        _check_cancel(cancelled)
        with tempfile.NamedTemporaryFile(
            mode="wb", prefix=".quill-image-", suffix=".stage", dir=output.parent, delete=False
        ) as staged:
            stage = Path(staged.name)
            staged.write(payload)
            staged.flush()
            os.fsync(staged.fileno())
        _check_cancel(cancelled)
        _check_source(source, expected_source)
        _publish(stage, output)
    except OSError as exc:
        raise ImageConversionError(
            f"Cannot publish new output {output.name}: {exc}. Existing files were not replaced."
        ) from exc
    finally:
        if stage is not None:
            try:
                stage.unlink(missing_ok=True)
            except OSError:
                pass
    notices = inspection.notices
    if inspection.flatten_approval_required and background is not None:
        notices += (f"Background RGB: {background[0]}, {background[1]}, {background[2]}.",)
    return ImageConversionResult(output, len(prepared), notices)
