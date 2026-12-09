"""RapidOCR-backed PP-OCRv6 and optional PP-OCRv5 recognition.

The package is imported lazily so QUILL Scan's Windows OCR and Tesseract paths
remain available in a source environment without the neural runtime.  Packaged
builds include RapidOCR, ONNX Runtime, OpenCV and the verified PP-OCRv6-small
models; PP-OCRv5 files come only from the explicit model-store flow.

wx-free and strict-typed.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from threading import Event, Lock
from typing import Any

from quill.io.ocr import OcrCancelledError, OcrFailedError, OcrLine, OcrResult
from quill.io.scanning.layout_text import in_reading_order, merge_rows, reflow
from quill.io.scanning.models import PPOCRV5_ONNX_ID, RAPIDOCR_V6_ID

_LOAD_LOCK = Lock()

__all__ = [
    "rapidocr_available",
    "recognize_ppocrv5_onnx",
    "recognize_rapidocr_v6",
    "result_from_rapidocr",
]


def rapidocr_available() -> bool:
    """Whether this Python installation contains the RapidOCR runtime."""
    from importlib.util import find_spec

    return find_spec("rapidocr") is not None and find_spec("onnxruntime") is not None


@lru_cache(maxsize=1)
def _v6_engine() -> Any:
    from rapidocr import RapidOCR  # type: ignore[import-not-found]

    with _LOAD_LOCK:
        return RapidOCR(
            params={
                "Global.log_level": "error",
                "EngineConfig.onnxruntime.intra_op_num_threads": -1,
            }
        )


@lru_cache(maxsize=16)
def _v5_engine(det: str, rec: str, dictionary: str) -> Any:
    from rapidocr import RapidOCR  # type: ignore[import-not-found]
    from rapidocr.utils.typings import (  # type: ignore[import-not-found]
        EngineType,
        OCRVersion,
    )

    with _LOAD_LOCK:
        return RapidOCR(
            params={
                "Global.log_level": "error",
                "Det.engine_type": EngineType.ONNXRUNTIME,
                "Det.ocr_version": OCRVersion.PPOCRV5,
                "Det.model_path": det,
                "Rec.engine_type": EngineType.ONNXRUNTIME,
                "Rec.ocr_version": OCRVersion.PPOCRV5,
                "Rec.model_path": rec,
                "Rec.rec_keys_path": dictionary,
            }
        )


def recognize_rapidocr_v6(image: Path, cancel: Event) -> OcrResult:
    return _run(
        image,
        cancel,
        model_id=RAPIDOCR_V6_ID,
        engine_name="RapidOCR PP-OCRv6 Small",
        build=_v6_engine,
    )


def recognize_ppocrv5_onnx(
    image: Path, *, det: Path, rec: Path, dictionary: Path, cancel: Event
) -> OcrResult:
    for path in (det, rec, dictionary):
        if not path.is_file():
            raise OcrFailedError(
                "PP-OCRv5 ONNX is not complete. Download its optional model pack in "
                "Tools > Preferences > OCR Models."
            )
    return _run(
        image,
        cancel,
        model_id=PPOCRV5_ONNX_ID,
        engine_name="PP-OCRv5 ONNX",
        build=lambda: _v5_engine(str(det), str(rec), str(dictionary)),
    )


def _run(
    image: Path,
    cancel: Event,
    *,
    model_id: str,
    engine_name: str,
    build: Any,
) -> OcrResult:
    if cancel.is_set():
        raise OcrCancelledError("OCR recognition stopped.")
    if not rapidocr_available():
        raise OcrFailedError(
            f"{engine_name} is missing from this QUILL Scan environment. Repair or reinstall "
            "the packaged application, then try again."
        )
    try:
        engine = build()
        if cancel.is_set():
            raise OcrCancelledError("OCR recognition stopped.")
        output = engine(str(image))
    except OcrCancelledError:
        raise
    except (ImportError, OSError, ValueError, RuntimeError) as exc:
        raise OcrFailedError(f"{engine_name} could not read the page: {exc}") from exc
    if cancel.is_set():
        raise OcrCancelledError("OCR recognition stopped.")
    return result_from_rapidocr(output, model_id=model_id, engine_name=engine_name)


def result_from_rapidocr(output: Any, *, model_id: str, engine_name: str) -> OcrResult:
    """Convert RapidOCR's ndarray result into QUILL's line/bounds contract."""
    boxes = getattr(output, "boxes", None)
    texts = getattr(output, "txts", None)
    scores = getattr(output, "scores", None)
    if texts is None:
        return OcrResult(text="", engine=engine_name, language="en", executable=model_id)
    rows = list(texts)
    confidence = list(scores) if scores is not None else [1.0] * len(rows)
    boxes_list = list(boxes) if boxes is not None else [None] * len(rows)
    lines: list[OcrLine] = []
    for index, raw in enumerate(rows):
        text = str(raw or "").strip()
        if not text:
            continue
        box = boxes_list[index] if index < len(boxes_list) else None
        bounds: tuple[int, int, int, int] | None = None
        if box is not None:
            try:
                xs = [int(point[0]) for point in box]
                ys = [int(point[1]) for point in box]
                bounds = (min(xs), min(ys), max(xs), max(ys))
            except (IndexError, TypeError, ValueError):
                bounds = None
        score = float(confidence[index]) if index < len(confidence) else -1.0
        lines.append(OcrLine(text, score * 100.0, bounds))
    # Boxes back into the page's rows, and rows into paragraphs (layout_text).
    lines = in_reading_order(merge_rows(lines, OcrLine))
    text = reflow(lines)
    return OcrResult(
        text=(text + "\n") if text else "",
        engine=engine_name,
        executable=model_id,
        language="en",
        lines=lines,
    )
