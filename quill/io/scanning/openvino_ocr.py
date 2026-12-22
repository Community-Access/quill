"""Fixed-shape PP-OCRv5 recognition through OpenVINO.

This is a deliberately narrow, explicit path for the Intel OpenVINO models.
The upstream files have fixed 640x640 detection and 48x320 recognition inputs;
treating them as RapidOCR's dynamic-shape models produced distorted boxes and
wrong text.  This module keeps that preprocessing here, testable and visible.

wx-free and strict-typed.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from threading import Event
from typing import TYPE_CHECKING, Any

from quill.io.ocr import OcrCancelledError, OcrFailedError, OcrLine, OcrResult
from quill.io.scanning.layout_text import in_reading_order, merge_rows, reflow
from quill.io.scanning.models import OPENVINO_ID

if TYPE_CHECKING:
    import numpy as np
    from numpy.typing import NDArray


__all__ = [
    "openvino_available",
    "openvino_devices",
    "recognize_ppocrv5_openvino",
]

_DET_SIDE = 640
_REC_HEIGHT = 48
_REC_WIDTH = 320


def openvino_available() -> bool:
    from importlib.util import find_spec

    return find_spec("openvino") is not None


def openvino_devices() -> tuple[str, ...]:
    if not openvino_available():
        return ()
    try:
        from openvino import Core  # type: ignore[import-not-found, import-untyped]

        return tuple(str(device) for device in Core().available_devices)
    except (ImportError, OSError, RuntimeError):
        return ()


def _device() -> str:
    devices = openvino_devices()
    # The OpenVINO model is experimental, but when an Intel NPU is present it
    # is the reason somebody chose this path. CPU remains the safe default.
    return "NPU" if "NPU" in devices else "CPU"


@lru_cache(maxsize=8)
def _compiled(path: str, device: str, threads: int = 0) -> Any:
    from openvino import Core  # type: ignore[import-not-found, import-untyped]

    core = Core()
    if threads and device == "CPU":
        core.set_property(device, {"INFERENCE_NUM_THREADS": threads})
    return core.compile_model(path, device)


def _letterbox(
    image: NDArray[np.integer[Any] | np.floating[Any]],
) -> tuple[NDArray[np.float32], float, int, int]:
    import cv2
    import numpy as np

    height, width = image.shape[:2]
    scale = min(_DET_SIDE / float(width), _DET_SIDE / float(height))
    resized_width = max(1, round(width * scale))
    resized_height = max(1, round(height * scale))
    resized = cv2.resize(image, (resized_width, resized_height))
    canvas = np.full((_DET_SIDE, _DET_SIDE, 3), 128, dtype=np.uint8)
    left = (_DET_SIDE - resized_width) // 2
    top = (_DET_SIDE - resized_height) // 2
    canvas[top : top + resized_height, left : left + resized_width] = resized
    normalized = canvas.astype(np.float32).transpose((2, 0, 1)) / 255.0
    normalized = (normalized - 0.5) / 0.5
    return normalized[np.newaxis, :, :, :].astype(np.float32), scale, left, top


def _recognition_image(crop: NDArray[np.uint8]) -> NDArray[np.float32]:
    import cv2
    import numpy as np

    height, width = crop.shape[:2]
    if height <= 0 or width <= 0:
        return np.zeros((1, 3, _REC_HEIGHT, _REC_WIDTH), dtype=np.float32)
    ratio = width / float(height)
    resized_width = min(_REC_WIDTH, max(1, int(round(_REC_HEIGHT * ratio))))
    resized = cv2.resize(crop, (resized_width, _REC_HEIGHT)).astype(np.float32)
    normalized = resized.transpose((2, 0, 1)) / 255.0
    normalized = (normalized - 0.5) / 0.5
    padded = np.zeros((3, _REC_HEIGHT, _REC_WIDTH), dtype=np.float32)
    padded[:, :, :resized_width] = normalized
    return padded[np.newaxis, :, :, :]


def _infer(compiled: Any, tensor: NDArray[np.float32]) -> NDArray[np.float32]:
    import numpy as np

    output = compiled([tensor])
    value = output[compiled.output(0)] if hasattr(output, "__getitem__") else output
    return np.asarray(value)


def _original_boxes(
    boxes: NDArray[Any], *, scale: float, left: int, top: int, width: int, height: int
) -> NDArray[np.int32]:
    import numpy as np

    mapped = np.asarray(boxes, dtype=np.float32).copy()
    mapped[:, :, 0] = (mapped[:, :, 0] - left) / scale
    mapped[:, :, 1] = (mapped[:, :, 1] - top) / scale
    mapped[:, :, 0] = np.clip(mapped[:, :, 0], 0, width)
    mapped[:, :, 1] = np.clip(mapped[:, :, 1], 0, height)
    return mapped.astype(np.int32)


def recognize_ppocrv5_openvino(
    image: Path,
    *,
    det_model: Path,
    rec_model: Path,
    dictionary: Path,
    cancel: Event,
    threads: int = 0,
) -> OcrResult:
    """Recognize *image* with the fixed-shape PP-OCRv5 OpenVINO IR."""
    if not openvino_available():
        raise OcrFailedError("The OpenVINO runtime is missing. Repair or reinstall QUILL Scan.")
    for path in (det_model, rec_model, dictionary):
        if not path.is_file():
            raise OcrFailedError(
                "PP-OCRv5 OpenVINO is not complete. Download its optional model pack "
                "in Tools > Preferences > OCR Models."
            )
    if cancel.is_set():
        raise OcrCancelledError("OCR recognition stopped.")
    try:
        import cv2
        from rapidocr.ch_ppocr_det.main import (  # type: ignore[import-not-found]
            TextDetector,
        )
        from rapidocr.ch_ppocr_det.utils import (  # type: ignore[import-not-found]
            DBPostProcess,
        )
        from rapidocr.ch_ppocr_rec.utils import (  # type: ignore[import-not-found]
            CTCLabelDecode,
        )
        from rapidocr.utils.process_img import (  # type: ignore[import-not-found]
            get_rotate_crop_image,
        )

        raw = cv2.imread(str(image), cv2.IMREAD_COLOR)
        if raw is None:
            raise OcrFailedError("The scanned image could not be opened.")
        device = _device()
        detector = _compiled(str(det_model), device, threads)
        recognizer = _compiled(str(rec_model), device, threads)
        detector_input, scale, left, top = _letterbox(raw)
        prediction = _infer(detector, detector_input)
        boxes, _detection_scores = DBPostProcess(
            thresh=0.3,
            box_thresh=0.5,
            max_candidates=1000,
            unclip_ratio=1.6,
            use_dilation=True,
            score_mode="fast",
        )(prediction, (_DET_SIDE, _DET_SIDE))
        if len(boxes) == 0:
            return OcrResult(text="", engine=f"PP-OCRv5 OpenVINO ({device})")
        boxes = TextDetector.sorted_boxes(boxes)
        mapped = _original_boxes(
            boxes,
            scale=scale,
            left=left,
            top=top,
            width=raw.shape[1],
            height=raw.shape[0],
        )
        decoder = CTCLabelDecode(character_path=dictionary)
        lines: list[OcrLine] = []
        for box in mapped:
            if cancel.is_set():
                raise OcrCancelledError("OCR recognition stopped.")
            crop = get_rotate_crop_image(raw, box.astype("float32"))
            result = _infer(recognizer, _recognition_image(crop))
            decoded, _words = decoder(result)
            if not decoded:
                continue
            text, confidence = decoded[0]
            text = str(text).strip()
            if not text:
                continue
            xs = [int(point[0]) for point in box]
            ys = [int(point[1]) for point in box]
            lines.append(
                OcrLine(
                    text,
                    max(0.0, min(100.0, float(confidence) * 100.0)),
                    (min(xs), min(ys), max(xs), max(ys)),
                )
            )
    except OcrCancelledError:
        raise
    except OcrFailedError:
        raise
    except (ImportError, OSError, ValueError, RuntimeError) as exc:
        raise OcrFailedError(f"OpenVINO could not read the page on {_device()}: {exc}") from exc
    if cancel.is_set():
        raise OcrCancelledError("OCR recognition stopped.")
    # Boxes back into the page's rows, and rows into paragraphs (layout_text).
    lines = in_reading_order(merge_rows(lines, OcrLine))
    joined = reflow(lines)
    return OcrResult(
        text=(joined + "\n") if joined else "",
        engine=f"PP-OCRv5 OpenVINO ({device})",
        executable=OPENVINO_ID,
        language="multilingual",
        lines=lines,
    )
