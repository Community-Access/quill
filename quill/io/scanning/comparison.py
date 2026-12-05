"""Run and summarize several local OCR engines on the same scanned page."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from difflib import unified_diff
from pathlib import Path
from threading import Event
from time import perf_counter

from quill.io.ocr import OcrCancelledError, OcrFailedError, OcrResult
from quill.io.scanning.document import ScanRecognition
from quill.io.scanning.models import model
from quill.io.scanning.recognition import Preferences, recognize

__all__ = [
    "compare_page",
    "comparison_report",
    "difference_sentence",
    "readable_unified_diff",
]

Runner = Callable[[Path, Preferences, Event], OcrResult]
Progress = Callable[[int, int, str], None]


def compare_page(
    image: Path,
    preferences: Preferences,
    model_ids: Sequence[str],
    cancel: Event,
    *,
    runner: Runner | None = None,
    progress: Progress | None = None,
) -> list[ScanRecognition]:
    """Return one result or explicit error for each distinct *model_id*."""
    chosen = list(dict.fromkeys(str(item) for item in model_ids))
    if len(chosen) < 2:
        raise ValueError("Choose at least two OCR models to compare.")
    if len(chosen) > 6 or any(model(item) is None for item in chosen):
        raise ValueError("Invalid OCR model selection.")
    run = runner or recognize
    found: list[ScanRecognition] = []
    for index, model_id in enumerate(chosen):
        spec = model(model_id)
        assert spec is not None
        if cancel.is_set():
            raise OcrCancelledError("OCR comparison stopped.")
        if progress is not None:
            progress(index, len(chosen), f"Recognizing with {spec.name}.")
        started = perf_counter()
        try:
            result = run(image, replace(preferences, engine=model_id), cancel)
        except OcrCancelledError:
            raise
        except OcrFailedError as exc:
            found.append(
                ScanRecognition(
                    model_id=model_id,
                    engine=spec.name,
                    elapsed_ms=round((perf_counter() - started) * 1000),
                    error=str(exc),
                )
            )
            continue
        found.append(
            ScanRecognition.from_result(
                model_id, result, elapsed_ms=round((perf_counter() - started) * 1000)
            )
        )
    if progress is not None:
        progress(len(chosen), len(chosen), "OCR comparison ready.")
    return found


def readable_unified_diff(before: str, after: str, *, from_name: str, to_name: str) -> str:
    rows = list(
        unified_diff(
            before.splitlines(),
            after.splitlines(),
            fromfile=from_name,
            tofile=to_name,
            lineterm="",
        )
    )
    return "\n".join(rows) if rows else "No line differences."


def difference_sentence(results: Sequence[ScanRecognition]) -> str:
    successful = [item for item in results if not item.error and item.text.strip()]
    if len(successful) < 2:
        return "There are not two successful OCR results to compare."
    texts = [item.text.strip() for item in successful]
    if len(set(texts)) == 1:
        return f"All {len(successful)} OCR results agree on every line."
    reference = successful[0]
    return (
        f"The OCR models disagree. {reference.engine} is the first comparison "
        f"baseline; the report shows {max(1, len(successful) - 1)} pairwise diff(s)."
    )


def comparison_report(results: Sequence[ScanRecognition], *, page_number: int = 0) -> str:
    """Accessible plain-text report; no color or layout is required to read it."""
    heading = f"OCR comparison for page {page_number}" if page_number else "OCR comparison"
    chunks = [heading, difference_sentence(results), ""]
    successful = [item for item in results if not item.error]
    baseline = successful[0] if successful else None
    for item in results:
        confidence = item.average_confidence
        bits = [item.engine or item.model_id]
        if item.elapsed_ms:
            bits.append(f"{item.elapsed_ms} milliseconds")
        if confidence is not None:
            bits.append(f"{confidence:.0f}% average confidence")
        if item.lines:
            bits.append(f"{item.low_confidence_count} line(s) below the review threshold")
        chunks.append(" | ".join(bits))
        if item.error:
            chunks.append(f"Not available: {item.error}")
        else:
            chunks.append(item.text.strip() or "(No text recognized.)")
            if baseline is not None and item is not baseline:
                chunks.append("")
                chunks.append(
                    readable_unified_diff(
                        baseline.text,
                        item.text,
                        from_name=baseline.engine,
                        to_name=item.engine,
                    )
                )
        chunks.append("")
    return "\n".join(chunks).rstrip() + "\n"
