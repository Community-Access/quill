"""Per-page images, text and saved OCR comparisons for a live scan document."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from quill.io.ocr import OcrResult


@dataclass(frozen=True, slots=True)
class ScanRecognitionLine:
    """Persisted line text, confidence and optional image bounds."""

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
        if not isinstance(confidence, (int, float)):
            raise ValueError("Invalid OCR confidence")
        bounds = raw.get("bounds")
        if bounds is None:
            image_bounds = None
        else:
            if (
                not isinstance(bounds, list)
                or len(bounds) != 4
                or not all(type(value) is int and value >= 0 for value in bounds)
            ):
                raise ValueError("Invalid OCR bounds")
            image_bounds = (bounds[0], bounds[1], bounds[2], bounds[3])
        return cls(raw["text"], float(confidence), image_bounds)


@dataclass(frozen=True, slots=True)
class ScanRecognition:
    """One saved OCR attempt, including errors from a comparison."""

    model_id: str
    engine: str
    text: str = ""
    language: str = ""
    elapsed_ms: int = 0
    lines: tuple[ScanRecognitionLine, ...] = ()
    error: str = ""

    @property
    def low_confidence_count(self) -> int:
        return sum(1 for line in self.lines if 0 <= line.confidence < 60.0)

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
        return {
            "model_id": self.model_id,
            "engine": self.engine,
            "text": self.text,
            "language": self.language,
            "elapsed_ms": self.elapsed_ms,
            "lines": [line.to_json() for line in self.lines],
            "error": self.error,
        }

    @classmethod
    def from_json(cls, raw: Any) -> ScanRecognition:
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
        )


@dataclass
class ScanPage:
    image: Path
    original: str = ""
    corrected: str = ""
    selection: tuple[int, int] = (0, 0)
    edited: bool = False
    recognitions: list[ScanRecognition] = field(default_factory=list)
    comparison: list[ScanRecognition] = field(default_factory=list)
    last_model: str = ""

    def recognize(self, text: str) -> None:
        self.original = text
        if not self.edited:
            self.corrected = text

    def remember(self, recognition: ScanRecognition, *, apply: bool = True) -> None:
        """Keep one latest attempt per model and optionally make it the OCR original."""
        self.recognitions = [
            existing for existing in self.recognitions if existing.model_id != recognition.model_id
        ]
        self.recognitions.append(recognition)
        self.last_model = recognition.model_id
        if apply:
            self.recognize(recognition.text)

    def use_comparison_result(self, recognition: ScanRecognition) -> None:
        """Apply a model result by explicit choice, including corrected text."""
        self.remember(recognition, apply=False)
        self.original = recognition.text
        self.corrected = recognition.text
        self.edited = False
        self.selection = (0, 0)
