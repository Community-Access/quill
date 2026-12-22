"""Compare Scan OCR dispatchers against an attributed local corpus.

This runs the same supplied image through each selected Scan model. It does not
download models or perform external image preprocessing. Engine-internal
preprocessing and thread settings can differ; this is not a raw-engine or
Dotted Page pipeline comparison.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import sys
import time
import unicodedata
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from threading import Event

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quill.core.windows_dictation.word_errors import word_errors  # noqa: E402
from quill.io.ocr import OcrFailedError, OcrResult, OcrUnavailableError  # noqa: E402
from quill.io.scanning.models import MODEL_BY_ID  # noqa: E402
from quill.io.scanning.recognition import Preferences, recognize  # noqa: E402


@dataclass(frozen=True)
class Sample:
    identifier: str
    image: Path
    truth: Path
    language: str
    condition: str
    source: str
    license: str


def _file(root: Path, value: object) -> Path:
    if not isinstance(value, str) or not value:
        raise ValueError("Each image and truth must be a nonempty relative path")
    candidate = Path(value)
    if candidate.is_absolute():
        raise ValueError("Corpus paths must be relative to the manifest")
    path = (root / candidate).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f"Corpus file is missing or outside the corpus: {value}")
    return path


def load_manifest(path: Path) -> tuple[str, list[Sample]]:
    root = path.resolve().parent
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError("Expected corpus manifest version 1")
    corpus_id, rows = data.get("id"), data.get("samples")
    if not isinstance(corpus_id, str) or not corpus_id.strip():
        raise ValueError("The corpus needs an id")
    if not isinstance(rows, list) or not rows:
        raise ValueError("The corpus needs at least one sample")
    samples = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Each sample must be an object")
        keys = ("id", "language", "condition", "source", "license")
        if any(not isinstance(row.get(key), str) or not row[key].strip() for key in keys):
            raise ValueError("Each sample needs id, language, condition, source and license")
        if row["id"] in seen:
            raise ValueError(f"Duplicate sample id: {row['id']}")
        seen.add(row["id"])
        samples.append(
            Sample(
                row["id"],
                _file(root, row.get("image")),
                _file(root, row.get("truth")),
                row["language"],
                row["condition"],
                row["source"],
                row["license"],
            )
        )
    return corpus_id, samples


def normalize(text: str) -> str:
    """NFC, case-sensitive, with whitespace runs collapsed; punctuation remains."""
    return " ".join(unicodedata.normalize("NFC", text).split())


def edit_distance(reference: list[str], actual: list[str]) -> int:
    """Use the shared scorer with memory proportional to the shorter sequence."""
    return (
        word_errors(reference, actual)
        if len(actual) <= len(reference)
        else word_errors(actual, reference)
    )


def metrics(truth: str, actual: str) -> dict:
    expected, observed = normalize(truth), normalize(actual)
    words, found = expected.split(), observed.split()
    if len(expected) * len(observed) > 25_000_000:
        raise ValueError("Text pair is too large to score with the available benchmark scorer")
    char_errors = edit_distance(list(expected), list(observed))
    word_error_count = edit_distance(words, found)
    return {
        "reference_characters": len(expected),
        "character_errors": char_errors,
        "cer": char_errors / len(expected) if expected else None,
        "reference_words": len(words),
        "word_errors": word_error_count,
        "wer": word_error_count / len(words) if words else None,
    }


def digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def _recognize(image: Path, preferences: Preferences) -> OcrResult:
    return recognize(image, preferences, Event())


def summarize(results: list[dict]) -> list[dict]:
    groups: dict[tuple[str, str, str], list[dict]] = {}
    for row in results:
        groups.setdefault((row["model"], row["language"], row["condition"]), []).append(row)
    summaries = []
    for (model, language, condition), rows in groups.items():
        successful = [row for row in rows if row["status"] == "ok"]
        characters = sum(row["reference_characters"] for row in successful)
        words = sum(row["reference_words"] for row in successful)
        reported = [row for row in successful if row["confidence_available_lines"]]
        summaries.append({
            "model": model,
            "language": language,
            "condition": condition,
            "attempts": len(rows),
            "successful": len(successful),
            "failed": len(rows) - len(successful),
            "cer": sum(row["character_errors"] for row in successful) / characters
            if characters
            else None,
            "wer": sum(row["word_errors"] for row in successful) / words if words else None,
            "mean_seconds": sum(row["elapsed_seconds"] for row in successful) / len(successful)
            if successful
            else None,
            "pages_with_confidence": len(reported),
            "low_confidence_page_rate": sum(row["low_confidence_lines"] > 0 for row in reported)
            / len(reported)
            if reported
            else None,
        })
    return summaries


def _package_versions() -> dict[str, str | None]:
    versions = {}
    for name in ("rapidocr", "onnxruntime", "Pillow", "python-bidi"):
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def run_benchmark(
    manifest: Path,
    engines: list[str],
    repeats: int,
    *,
    executable: str = "",
    tessdata: str = "",
    include_text: bool = False,
) -> dict:
    if not engines or len(set(engines)) != len(engines):
        raise ValueError("Choose one or more distinct Scan model ids")
    if any(engine not in MODEL_BY_ID for engine in engines):
        raise ValueError("Unknown Scan model id")
    if not 1 <= repeats <= 20:
        raise ValueError("Repeats must be between 1 and 20")
    manifest_hash = digest(manifest)
    corpus_id, samples = load_manifest(manifest)
    results = []
    for sample in samples:
        truth = sample.truth.read_text(encoding="utf-8")
        image_hash, truth_hash = digest(sample.image), digest(sample.truth)
        for engine in engines:
            preferences = Preferences(
                engine=engine,
                executable=executable,
                tessdata=tessdata,
                language=sample.language,
            )
            for repetition in range(1, repeats + 1):
                row = {
                    "sample": sample.identifier,
                    "language": sample.language,
                    "condition": sample.condition,
                    "source": sample.source,
                    "license": sample.license,
                    "image_sha256": image_hash,
                    "truth_sha256": truth_hash,
                    "model": engine,
                    "repeat": repetition,
                }
                try:
                    if digest(sample.image) != image_hash or digest(sample.truth) != truth_hash:
                        raise ValueError("Corpus changed during the benchmark")
                    start = time.perf_counter()
                    result = _recognize(sample.image, preferences)
                    row["elapsed_seconds"] = time.perf_counter() - start
                    if digest(sample.image) != image_hash or digest(sample.truth) != truth_hash:
                        raise ValueError("Corpus changed during recognition")
                    row.update(metrics(truth, result.text))
                    row["reported_engine"] = result.engine
                    row["reported_language"] = result.language
                    row["lines"] = len(result.lines)
                    row["low_confidence_lines"] = len(result.low_confidence_lines)
                    row["confidence_available_lines"] = sum(
                        0 <= line.confidence <= 100 for line in result.lines
                    )
                    row["status"] = "ok"
                    if include_text:
                        row["recognized_text"] = result.text
                except (OcrFailedError, OcrUnavailableError, OSError, ValueError) as error:
                    row["status"] = "error"
                    row["error"] = f"{type(error).__name__}: {error}"
                results.append(row)
    if digest(manifest) != manifest_hash:
        raise ValueError("Corpus manifest changed during the benchmark")
    return {
        "schema_version": 1,
        "corpus": corpus_id,
        "manifest_sha256": manifest_hash,
        "completed_utc": datetime.now(UTC).isoformat(),
        "scope": "Scan recognition dispatcher; engine-internal processing may differ",
        "normalization": "Unicode NFC, case-sensitive, collapsed whitespace; punctuation retained",
        "comparison_limitations": (
            "Not a raw-engine or Dotted Page pipeline comparison. Models may use different "
            "preprocessing, language behavior and thread counts. Confidence scales may differ."
        ),
        "environment": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "processor": platform.processor(),
            "logical_cpus": os.cpu_count(),
            "package_versions": _package_versions(),
            "thread_environment": {
                name: os.environ.get(name)
                for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")
            },
        },
        "summaries": summarize(results),
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--model", action="append", required=True, help="Scan model id; repeatable")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--tesseract", default="")
    parser.add_argument("--tessdata", default="")
    parser.add_argument(
        "--include-text", action="store_true", help="Include recognized private text"
    )
    parser.add_argument(
        "--output", type=Path, required=True, help="New JSON file; never overwritten"
    )
    args = parser.parse_args(argv)
    try:
        if args.output.exists():
            raise FileExistsError(f"Output already exists: {args.output}")
        report = run_benchmark(
            args.manifest,
            args.model,
            args.repeats,
            executable=args.tesseract,
            tessdata=args.tessdata,
            include_text=args.include_text,
        )
        with args.output.open("x", encoding="utf-8") as destination:
            json.dump(report, destination, indent=2, ensure_ascii=False)
            destination.write("\n")
    except (OSError, ValueError, UnicodeError) as error:
        print(f"Benchmark failed: {error}", file=sys.stderr)
        return 2
    failures = sum(row["status"] != "ok" for row in report["results"])
    print(f"Saved {len(report['results'])} attempts to {args.output}; {failures} failed.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
