"""Run several local OCR models on the same page and describe how they differ.

The report is plain text: no colour or layout is needed to read it.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from difflib import unified_diff
from threading import Event
from time import perf_counter

from quill.io.ocr import OcrCancelledError, OcrResult
from quill.io.scanning.attempts import MAX_ATTEMPTS, ScanRecognition
from quill.io.scanning.models import engine_label, model

__all__ = [
    "compare_page",
    "comparison_report",
    "difference_sentence",
    "readable_unified_diff",
]

Reader = Callable[[str], OcrResult]
Progress = Callable[[str], None]


def compare_page(
    read: Reader,
    model_ids: Sequence[str],
    cancel: Event,
    *,
    progress: Progress | None = None,
) -> list[ScanRecognition]:
    """One attempt per distinct model: its result, or the reason it has none.

    *read* recognizes the page with the named model. A model that fails does
    not stop the others; cancelling stops the whole comparison.
    """
    chosen = list(dict.fromkeys(model_ids))
    if len(chosen) < 2:
        raise ValueError("Choose at least two OCR models to compare.")
    if len(chosen) > MAX_ATTEMPTS or any(model(item) is None for item in chosen):
        raise ValueError("Invalid OCR model selection.")
    found: list[ScanRecognition] = []
    for model_id in chosen:
        spec = model(model_id)
        assert spec is not None
        if cancel.is_set():
            raise OcrCancelledError("OCR comparison stopped.")
        if progress is not None:
            progress(f"Recognizing with {spec.short_name}.")
        started = perf_counter()
        try:
            result = read(model_id)
        except OcrCancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - one model failing is a result, not a crash
            if cancel.is_set():
                raise OcrCancelledError("OCR comparison stopped.") from exc
            found.append(
                ScanRecognition(
                    model_id=model_id,
                    engine=spec.name,
                    elapsed_ms=round((perf_counter() - started) * 1000),
                    error=str(exc) or "Recognition failed.",
                )
            )
            continue
        elapsed = round((perf_counter() - started) * 1000)
        found.append(ScanRecognition.from_result(model_id, result, elapsed_ms=elapsed))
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
    if len({item.text.strip() for item in successful}) == 1:
        return f"All {len(successful)} OCR results agree on every line."
    return (
        f"The OCR models disagree. {engine_label(successful[0].engine)} is the baseline; "
        "each other result lists its differences from it."
    )


def comparison_report(results: Sequence[ScanRecognition], *, page_number: int = 0) -> str:
    heading = f"OCR comparison for page {page_number}" if page_number else "OCR comparison"
    chunks = [heading, difference_sentence(results), ""]
    baseline = next((item for item in results if not item.error), None)
    for item in results:
        bits = [engine_label(item.engine or item.model_id)]
        if item.elapsed_ms:
            bits.append(f"{item.elapsed_ms} milliseconds")
        confidence = item.average_confidence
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
                chunks.extend([
                    "",
                    readable_unified_diff(
                        baseline.text,
                        item.text,
                        from_name=engine_label(baseline.engine),
                        to_name=engine_label(item.engine),
                    ),
                ])
        chunks.append("")
    return "\n".join(chunks).rstrip() + "\n"


def differing_lines(mine: str, theirs: str) -> list[tuple[int, str, str]]:
    """(line number in *mine*, my line, their line) for each line that differs.

    Lines are paired where the two texts replace one run of lines with another
    of the same length; a run of different length is paired as one joined line,
    so every choice still replaces whole lines. Lines only one side has are left
    out: there is nothing of mine to replace, or nothing of theirs to take.
    """
    from difflib import SequenceMatcher

    left, right = mine.splitlines(), theirs.splitlines()
    pairs: list[tuple[int, str, str]] = []
    matcher = SequenceMatcher(a=left, b=right, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag != "replace":
            continue
        if i2 - i1 == j2 - j1:
            pairs.extend((i1 + k + 1, left[i1 + k], right[j1 + k]) for k in range(i2 - i1))
        else:
            pairs.append((i1 + 1, "\n".join(left[i1:i2]), " ".join(right[j1:j2])))
    return pairs


def take_line(mine: str, number: int, old: str, new: str) -> str:
    """*mine* with line *number* (1-based, possibly a joined run) replaced by *new*."""
    lines = mine.splitlines()
    span = old.count("\n") + 1
    start = number - 1
    if lines[start : start + span] != old.split("\n"):
        raise ValueError("The page text changed; compare again.")
    lines[start : start + span] = [new]
    ending = "\n" if mine.endswith("\n") else ""
    return "\n".join(lines) + ending
