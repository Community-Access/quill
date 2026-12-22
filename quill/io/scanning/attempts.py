"""Saved OCR attempts: what one local model read from a page, or why it could not."""

from __future__ import annotations

from dataclasses import dataclass

from quill.io.ocr import LOW_CONFIDENCE_THRESHOLD, OcrResult
from quill.io.scanning.geometry import ImageGeometry

__all__ = ["MAX_ATTEMPTS", "ScanRecognition", "ScanRecognitionLine", "attempts_from_json"]

#: Most attempts one page keeps; one per catalogue model with room to spare.
MAX_ATTEMPTS = 8


@dataclass(frozen=True, slots=True)
class ScanRecognitionLine:
    """Line text, confidence (0 to 100, or -1 when the engine gave none) and bounds."""

    text: str
    confidence: float = -1.0
    bounds: tuple[int, int, int, int] | None = None

    def to_json(self) -> dict[str, object]:
        return {
            "text": self.text,
            "confidence": self.confidence,
            "bounds": list(self.bounds) if self.bounds is not None else None,
        }

    @classmethod
    def from_json(cls, raw: object) -> ScanRecognitionLine:
        if not isinstance(raw, dict) or not isinstance(raw.get("text"), str):
            raise ValueError("Invalid OCR line")
        confidence = raw.get("confidence", -1.0)
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
            raise ValueError("Invalid OCR confidence")
        bounds = raw.get("bounds")
        if bounds is None:
            return cls(raw["text"], float(confidence))
        if (
            not isinstance(bounds, list)
            or len(bounds) != 4
            or not all(type(value) is int and value >= 0 for value in bounds)
        ):
            raise ValueError("Invalid OCR bounds")
        return cls(raw["text"], float(confidence), (bounds[0], bounds[1], bounds[2], bounds[3]))


@dataclass(frozen=True, slots=True)
class ScanRecognition:
    """One model's attempt at a page. *error* is set when it produced no result."""

    model_id: str
    engine: str
    text: str = ""
    language: str = ""
    elapsed_ms: int = 0
    lines: tuple[ScanRecognitionLine, ...] = ()
    error: str = ""
    geometry: ImageGeometry | None = None

    @property
    def low_confidence_count(self) -> int:
        return sum(1 for line in self.lines if 0 <= line.confidence < LOW_CONFIDENCE_THRESHOLD)

    @property
    def average_confidence(self) -> float | None:
        values = [line.confidence for line in self.lines if 0 <= line.confidence <= 100]
        return (sum(values) / len(values)) if values else None

    @classmethod
    def from_result(cls, model_id: str, result: OcrResult, *, elapsed_ms: int) -> ScanRecognition:
        return cls(
            model_id=model_id,
            engine=result.engine,
            text=result.text,
            language=result.language,
            elapsed_ms=max(0, int(elapsed_ms)),
            lines=tuple(
                ScanRecognitionLine(line.text, line.confidence, line.bounds)
                for line in result.lines
            ),
        )

    def to_json(self) -> dict[str, object]:
        row = {
            "model_id": self.model_id,
            "engine": self.engine,
            "text": self.text,
            "language": self.language,
            "elapsed_ms": self.elapsed_ms,
            "lines": [line.to_json() for line in self.lines],
            "error": self.error,
        }
        if self.geometry is not None:
            row["geometry"] = self.geometry.to_json()
        return row

    @classmethod
    def from_json(cls, raw: object) -> ScanRecognition:
        if not isinstance(raw, dict):
            raise ValueError("Invalid OCR attempt")
        strings = ("model_id", "engine", "text", "language", "error")
        if not all(isinstance(raw.get(name, ""), str) for name in strings):
            raise ValueError("Invalid OCR attempt text")
        elapsed = raw.get("elapsed_ms", 0)
        lines = raw.get("lines", [])
        if type(elapsed) is not int or elapsed < 0 or not isinstance(lines, list):
            raise ValueError("Invalid OCR attempt metadata")
        return cls(
            model_id=raw.get("model_id", ""),
            engine=raw.get("engine", ""),
            text=raw.get("text", ""),
            language=raw.get("language", ""),
            elapsed_ms=elapsed,
            lines=tuple(ScanRecognitionLine.from_json(line) for line in lines),
            error=raw.get("error", ""),
            geometry=(
                ImageGeometry.from_json(raw["geometry"])
                if raw.get("geometry") is not None
                else None
            ),
        )


def attempts_from_json(raw: object) -> list[ScanRecognition]:
    """Validate a saved comparison. Anything malformed or oversized is refused."""
    if not isinstance(raw, list) or len(raw) > MAX_ATTEMPTS:
        raise ValueError("Invalid OCR attempts")
    return [ScanRecognition.from_json(item) for item in raw]
