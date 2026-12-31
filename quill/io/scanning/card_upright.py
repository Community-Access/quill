"""Read four candidate orientations of an isolated business card locally.

A card's shape is not evidence of text direction, and a model that gives no
line confidence cannot prove direction. Ambiguity preserves the original
rectified crop and is announced for review. The only QR fallback is a decoded
contact QR's observed rotation; QR text is never opened or sent anywhere.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from time import monotonic

from PIL import Image

from quill.io.ocr import OcrCancelledError, OcrResult
from quill.io.scanning.attempts import ScanRecognition
from quill.io.scanning.models import engine_label
from quill.io.scanning.smart_read import TURN_MARGIN, TURN_WORDS, reads_poorly, score

_MAX_CONTACT_QR = 32_768
_MAX_CODES = 8


@dataclass(frozen=True, slots=True)
class CardReading:
    image: Image.Image
    recognition: ScanRecognition
    turns: int = 0
    orientation_unsure: bool = False
    contact_codes: tuple[str, ...] = ()
    message: str = ""


def _check_cancel(cancelled: Callable[[], bool]) -> None:
    if cancelled():
        raise OcrCancelledError("Business card reading stopped.")


def turn_card(image: Image.Image, turns: int) -> Image.Image:
    """Rotate a new image clockwise by a count of quarter turns."""
    return {
        0: image.copy,
        1: lambda: image.transpose(Image.Transpose.ROTATE_270),
        2: lambda: image.transpose(Image.Transpose.ROTATE_180),
        3: lambda: image.transpose(Image.Transpose.ROTATE_90),
    }[turns % 4]()


def _read(
    image: Image.Image,
    read: Callable[[Image.Image], OcrResult],
    model_id: str,
    cancelled: Callable[[], bool],
) -> ScanRecognition:
    _check_cancel(cancelled)
    start = monotonic()
    try:
        result = read(image)
    except OcrCancelledError:
        raise
    except Exception as error:  # noqa: BLE001 - one failed OCR orientation is not a crash
        _check_cancel(cancelled)
        return ScanRecognition(
            model_id=model_id,
            engine=engine_label(model_id),
            error=str(error) or "Business card OCR failed.",
            elapsed_ms=int((monotonic() - start) * 1000),
        )
    _check_cancel(cancelled)
    return ScanRecognition.from_result(
        model_id, result, elapsed_ms=int((monotonic() - start) * 1000)
    )


def _contact_qrs(image: Image.Image) -> tuple[tuple[str, int | None], ...]:
    """Reuse the existing barcodes decoder, retaining structured contact payload.

    barcodes.read_codes() normalizes every newline to a space for announcements;
    a vCard's newlines are required for field parsing. Keep the QR raw text only
    here, bounded and local. Its rotation is the observed clockwise angle.
    """
    try:
        import zxingcpp
    except ImportError:
        return ()
    try:
        found = zxingcpp.read_barcodes(
            image.convert("L"), formats=zxingcpp.BarcodeFormats(zxingcpp.BarcodeFormat.QRCode)
        )
    except Exception:  # noqa: BLE001 - a decoder unavailable for this card cannot stop OCR review
        return ()
    codes: list[tuple[str, int | None]] = []
    for result in found:
        raw = result.text
        if (
            not raw
            or len(raw) > _MAX_CONTACT_QR
            or result.content_type.name == "Binary"
            or not raw.strip().lower().startswith(("begin:vcard", "mecard:"))
            or any(ord(char) < 32 and char not in "\t\r\n" for char in raw)
        ):
            continue
        rotation = result.rotation
        quarter = round(rotation / 90)
        turns = (-quarter) % 4 if abs(rotation - 90 * quarter) <= 10 else None
        item = (raw, turns)
        if item not in codes:
            codes.append(item)
        if len(codes) == _MAX_CODES:
            break
    return tuple(codes)


def _payloads(codes: tuple[tuple[str, int | None], ...]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(raw for raw, _turns in codes))


def _characters(attempt: ScanRecognition) -> int:
    return sum(char.isalnum() for char in attempt.text)


def _quality(attempt: ScanRecognition) -> float:
    # Tie-break toward the main block of text rather than a confident logo or
    # a single vertical word. Bounded so length cannot make weak OCR look sure.
    return score(attempt) + min(200, _characters(attempt)) * 0.1


def _sure(attempt: ScanRecognition) -> bool:
    return (
        not attempt.error
        and attempt.average_confidence is not None
        and not reads_poorly(attempt)
        and _characters(attempt) >= 12
        and len(attempt.text.split()) >= 3
        and sum(
            1
            for line in attempt.lines
            if 75 <= line.confidence <= 100 and len(line.text.strip()) >= 3
        )
        >= 2
    )


def _qr_turn(codes: tuple[tuple[str, int | None], ...]) -> int | None:
    observed = {turns for _raw, turns in codes}
    if len(observed) == 1 and None not in observed:
        return next(iter(observed))
    return None


def read_card_as_is(
    image: Image.Image,
    read: Callable[[Image.Image], OcrResult],
    model_id: str,
    *,
    cancelled: Callable[[], bool] = lambda: False,
) -> CardReading:
    """Manual orientation: read the user's chosen crop, without guessing direction."""
    crop = image.copy()
    attempt = _read(crop, read, model_id, cancelled)
    codes = _contact_qrs(crop)
    _check_cancel(cancelled)
    return CardReading(crop, attempt, contact_codes=_payloads(codes))


def orient_card(
    image: Image.Image,
    read: Callable[[Image.Image], OcrResult],
    model_id: str,
    *,
    cancelled: Callable[[], bool] = lambda: False,
) -> CardReading:
    """Try all four quarter turns, choosing only a clear winner.

    Retain only one crop plus the four small recognition results, not four
    full raster copies. The callback must use the configured local nongenerative
    OCR engine; it may raise OcrCancelledError to stop the batch.
    """
    attempts = []
    for turns in range(4):
        crop = turn_card(image, turns)
        attempts.append(_read(crop, read, model_id, cancelled))
    ranked = sorted(range(4), key=lambda turns: _quality(attempts[turns]), reverse=True)
    winner, runner_up = ranked[:2]
    if (
        _sure(attempts[winner])
        and _quality(attempts[winner]) >= _quality(attempts[runner_up]) + TURN_MARGIN
    ):
        selected = winner
        crop = turn_card(image, selected)
        codes = _contact_qrs(crop)
        unsure = False
    else:
        crop = turn_card(image, 0)
        codes = _contact_qrs(crop)
        # If two strong but conflicting text readings exist, leave it for the
        # listener. A printed QR might deliberately be sideways relative to
        # text, so use it only when no OCR orientation is sure.
        qr_turn = _qr_turn(codes) if not any(map(_sure, attempts)) else None
        if qr_turn is not None:
            selected = qr_turn
            crop = turn_card(image, selected)
            # Do not discard the contact if the final read fails unexpectedly;
            # all candidate images came from exactly this crop.
            codes = _contact_qrs(crop) or codes
            unsure = False
        else:
            selected = 0
            unsure = True
    _check_cancel(cancelled)
    message = "Orientation unsure. Check the card or turn it manually." if unsure else ""
    if selected:
        message = f"This card was {TURN_WORDS[selected]}, so Scan turned it."
    return CardReading(
        crop,
        attempts[selected],
        selected,
        unsure,
        _payloads(codes),
        message,
    )
