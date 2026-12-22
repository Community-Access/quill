"""Read a page well without being asked (qs.md Part 4, item 3).

Scan reads a page with the person's chosen model. When that reading is poor (a
failure, or line confidence low enough that the text needs checking) and the
person has left "Try a second model when a page reads poorly" on, Scan may
read it once more with a compatible ready model and keep the higher-confidence
reading. One sentence says what happened, so nothing changes silently.

wx-free and engine-free: the caller passes a ``read(model_id)`` function that
returns an ``OcrResult`` or raises, which is how the tests drive it.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from functools import partial
from time import monotonic

from quill.io.ocr import OcrCancelledError, OcrFailedError, OcrResult
from quill.io.scanning.attempts import ScanRecognition
from quill.io.scanning.models import (
    PPOCRV5_ENHANCED_ID,
    PPOCRV5_MOBILE_ID,
    PPOCRV5_ONNX_ID,
    RAPIDOCR_V6_ID,
    TESSERACT_ID,
    engine_label,
    legacy_engine_id,
)

#: Below this average line confidence (0 to 100) a reading counts as poor.
POOR_AVERAGE = 75.0
#: ...or when at least this share of its lines are flagged for checking.
POOR_SHARE = 0.25

#: Which model to ask second, best first. Experimental and generative models
#: (OpenVINO, Docling) are never asked unbidden: they are slow or may invent text.
SECOND_CHOICES = (TESSERACT_ID, RAPIDOCR_V6_ID, PPOCRV5_ONNX_ID)
_ENGLISH_PRIMARY_MODELS = {
    PPOCRV5_MOBILE_ID,
    PPOCRV5_ENHANCED_ID,
    PPOCRV5_ONNX_ID,
}
_NO_COMPATIBLE_FALLBACK = (
    "No compatible automatic second reading is available; compare models manually."
)


@dataclass(frozen=True)
class ReadOutcome:
    """The reading kept, every reading made, and whether a second model was used."""

    kept: ScanRecognition
    tried: tuple[ScanRecognition, ...]
    fallback_unavailable: bool = False

    @property
    def switched(self) -> bool:
        return len(self.tried) > 1 and self.kept is not self.tried[0]


def reads_poorly(attempt: ScanRecognition) -> bool:
    """Whether a second model is worth asking. No text at all is not "poor": a
    blank sheet stays blank, and a sideways one is turned, not re-read."""
    if attempt.error:
        return True
    if not attempt.text.strip():
        return False
    average = attempt.average_confidence
    if average is None:  # this engine gives no confidence: nothing to judge by
        return False
    rated = [line for line in attempt.lines if 0 <= line.confidence <= 100]
    share = attempt.low_confidence_count / len(rated) if rated else 0.0
    return average < POOR_AVERAGE or share >= POOR_SHARE


def score(attempt: ScanRecognition) -> float:
    """Higher is better. A failure is worst; no confidence counts as middling."""
    if attempt.error or not attempt.text.strip():
        return -1.0
    average = attempt.average_confidence
    return 60.0 if average is None else average


def second_choice(primary: str, ready: Iterable[str], language: str = "") -> str | None:
    """Choose only where the chosen model and configured language establish English.

    The Windows engine chooses a system language and RapidOCR v6 can read more
    than English, so neither establishes the intended language as a primary.
    """
    ready_ids = {legacy_engine_id(model) for model in ready}
    first = legacy_engine_id(primary)
    english_tesseract = language.strip().lower() == "eng"
    if first != TESSERACT_ID and first not in _ENGLISH_PRIMARY_MODELS:
        return None
    if first == TESSERACT_ID and not english_tesseract:
        return None
    return next(
        (
            model
            for model in SECOND_CHOICES
            if model != first
            and model in ready_ids
            and (model != TESSERACT_ID or english_tesseract)
        ),
        None,
    )


def _attempt(read: Callable[[str], OcrResult], model_id: str) -> ScanRecognition:
    started = monotonic()
    try:
        result = read(model_id)
    except OcrCancelledError:
        raise
    except Exception as error:  # noqa: BLE001 - one model failing is an outcome, not a crash
        return ScanRecognition(
            model_id=model_id,
            engine=engine_label(model_id),
            error=str(error) or "Recognition failed.",
            elapsed_ms=int((monotonic() - started) * 1000),
        )
    return ScanRecognition.from_result(
        model_id, result, elapsed_ms=int((monotonic() - started) * 1000)
    )


def read_best(
    read: Callable[[str], OcrResult],
    primary: str,
    ready: Iterable[str],
    *,
    second_model: bool,
    language: str = "",
    cancelled: Callable[[], bool] = lambda: False,
) -> ReadOutcome:
    """Read with *primary* and a compatible ready model if the first reads poorly.

    Raises ``OcrCancelledError`` when stopped and ``OcrFailedError`` (with the first
    model's reason) when no model produced a reading, so the caller keeps its existing failure path.
    """
    first = _attempt(read, legacy_engine_id(primary))
    tried = [first]
    other = second_choice(primary, ready, language) if second_model else None
    fallback_unavailable = second_model and reads_poorly(first) and other is None
    if other is not None and reads_poorly(first) and not cancelled():
        tried.append(_attempt(read, other))
    if cancelled():
        raise OcrCancelledError("OCR recognition stopped.")
    kept = max(tried, key=score)  # max keeps the first on a tie: the person's choice
    if kept.error:
        raise OcrFailedError(
            f"{first.error} {_NO_COMPATIBLE_FALLBACK}" if fallback_unavailable else first.error
        )
    return ReadOutcome(kept=kept, tried=tuple(tried), fallback_unavailable=fallback_unavailable)


def lines_to_check(attempt: ScanRecognition) -> int:
    return attempt.low_confidence_count


def outcome_sentence(outcome: ReadOutcome) -> str:
    """What Scan says after the page text, for example "Read with Tesseract,
    which read it better than RapidOCR v6 Small. 3 lines worth checking." """
    parts = []
    if outcome.fallback_unavailable:
        parts.append(_NO_COMPATIBLE_FALLBACK)
    if outcome.switched:
        first = outcome.tried[0]
        why = "could not read it" if first.error else "read it less surely"
        parts.append(
            f"Read with {engine_label(outcome.kept.model_id)}, because "
            f"{engine_label(first.model_id)} {why}."
        )
    count = lines_to_check(outcome.kept)
    if count:
        parts.append(f"{count} line{'s' if count != 1 else ''} worth checking.")
    return " ".join(parts)


#: Quarter turns to try, most likely first: upside down, then each side.
TURNS_TO_TRY = (2, 1, 3)
#: How much more sure a turned reading must be before Scan turns the page.
TURN_MARGIN = 10.0
TURN_WORDS = {1: "a quarter turn right", 2: "upside down", 3: "a quarter turn left"}


def _turned(read_turned: Callable[[int], OcrResult], turns: int, _model: str) -> OcrResult:
    return read_turned(turns)


def find_upright(
    read_turned: Callable[[int], OcrResult],
    model_id: str,
    kept: ScanRecognition,
    *,
    cancelled: Callable[[], bool] = lambda: False,
) -> tuple[int, ScanRecognition] | None:
    """When *kept* reads poorly or finds nothing, try the page turned.

    Returns the quarter turns and the reading that are clearly better, or None
    to leave the page as it is. Only a sure reading wins: a page turned the
    wrong way reads as nonsense, and nonsense is never confident.
    """
    if kept.text.strip() and not reads_poorly(kept):
        return None
    for turns in TURNS_TO_TRY:
        if cancelled():
            raise OcrCancelledError("OCR recognition stopped.")
        attempt = _attempt(partial(_turned, read_turned, turns), model_id)
        sure = attempt.text.strip() and not reads_poorly(attempt)
        if sure and score(attempt) >= score(kept) + TURN_MARGIN:
            return turns, attempt
    return None


def turned_sentence(turns: int) -> str:
    return f"The page was {TURN_WORDS[turns]}, so Scan turned it." if turns in TURN_WORDS else ""
