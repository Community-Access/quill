"""The offline Scan benchmark must compare the same attributed input honestly."""

import json

import pytest

from quill.io.ocr import OcrFailedError, OcrLine, OcrResult
from scripts import benchmark_scan_ocr as benchmark


def corpus(tmp_path):
    (tmp_path / "page.png").write_bytes(b"image")
    (tmp_path / "truth.txt").write_text("Hello world", encoding="utf-8")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps({
            "version": 1,
            "id": "test-corpus-v1",
            "samples": [
                {
                    "id": "page-1",
                    "image": "page.png",
                    "truth": "truth.txt",
                    "language": "eng",
                    "condition": "clean",
                    "source": "synthetic",
                    "license": "test fixture",
                }
            ],
        }),
        encoding="utf-8",
    )
    return manifest


def test_comparison_scores_same_image_per_model_and_repeat(tmp_path, monkeypatch):
    calls = []

    def recognize(path, prefs):
        calls.append((path.read_bytes(), prefs.engine, prefs.language))
        return OcrResult(
            "Hello there", prefs.engine, lines=[OcrLine("Hello", 30), OcrLine("there", -1)]
        )

    monkeypatch.setattr(benchmark, "_recognize", recognize)
    report = benchmark.run_benchmark(corpus(tmp_path), ["tesseract", "windows-ocr"], 2)
    assert len(calls) == 4 and all(image == b"image" and lang == "eng" for image, _, lang in calls)
    assert len(report["results"]) == 4 and all(row["status"] == "ok" for row in report["results"])
    assert all(row["wer"] == 0.5 and row["low_confidence_lines"] == 1 for row in report["results"])
    assert all("recognized_text" not in row for row in report["results"])
    assert all(summary["low_confidence_page_rate"] == 1 for summary in report["summaries"])
    assert "Not a raw-engine" in report["comparison_limitations"]


def test_blank_ground_truth_and_unicode_normalization():
    score = benchmark.metrics("", "hello")
    assert score["cer"] is None and score["wer"] is None
    assert score["character_errors"] == 5 and score["word_errors"] == 1
    assert benchmark.metrics("café\nhere", "cafe\u0301  here")["cer"] == 0


def test_errors_are_reported_and_do_not_look_like_success(tmp_path, monkeypatch):
    def fail(_path, _preferences):
        raise OcrFailedError("model unavailable")

    monkeypatch.setattr(benchmark, "_recognize", fail)
    report = benchmark.run_benchmark(corpus(tmp_path), ["tesseract"], 1)
    assert report["results"][0]["status"] == "error"
    assert "model unavailable" in report["results"][0]["error"]
    assert report["summaries"][0]["failed"] == 1
    assert report["summaries"][0]["wer"] is None


def test_unattributed_missing_or_escaping_inputs_are_refused(tmp_path):
    manifest = corpus(tmp_path)
    payload = json.loads(manifest.read_text())
    del payload["samples"][0]["license"]
    manifest.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="license"):
        benchmark.load_manifest(manifest)
    payload["samples"][0]["license"] = "test"
    payload["samples"][0]["image"] = "../outside.png"
    manifest.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="outside"):
        benchmark.load_manifest(manifest)


def test_changed_input_and_existing_output_are_not_overwritten(tmp_path, monkeypatch):
    manifest = corpus(tmp_path)

    def changed(path, prefs):
        path.write_bytes(b"changed")
        return OcrResult("Hello world", prefs.engine)

    monkeypatch.setattr(benchmark, "_recognize", changed)
    report = benchmark.run_benchmark(manifest, ["tesseract"], 1)
    assert report["results"][0]["status"] == "error"
    assert "changed" in report["results"][0]["error"]
    output = tmp_path / "existing.json"
    output.write_text("keep")
    assert benchmark.main([str(manifest), "--model", "tesseract", "--output", str(output)]) == 2
    assert output.read_text() == "keep"
