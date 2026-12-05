"""QUILL Scan's model catalogue, dispatch and verified model store."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from threading import Event
from types import SimpleNamespace

from quill.io.ocr import OcrResult
from quill.io.scanning import model_store
from quill.io.scanning.models import (
    CATALOGUE,
    DOCLING_ID,
    OPENVINO_ID,
    PPOCRV5_ONNX_ID,
    RAPIDOCR_V6_ID,
    RECOMMENDED_ID,
    ModelAsset,
    ModelSpec,
    legacy_engine_id,
)
from quill.io.scanning.recognition import Preferences, recognize


def test_catalogue_has_the_six_honest_choices() -> None:
    assert len(CATALOGUE) == 6
    assert {spec.id for spec in CATALOGUE} == {
        "windows-ocr",
        "tesseract",
        RAPIDOCR_V6_ID,
        PPOCRV5_ONNX_ID,
        OPENVINO_ID,
        DOCLING_ID,
    }
    assert RECOMMENDED_ID == RAPIDOCR_V6_ID
    assert [spec.id for spec in CATALOGUE if spec.recommended] == [RAPIDOCR_V6_ID]
    assert {OPENVINO_ID, DOCLING_ID} <= {spec.id for spec in CATALOGUE if spec.experimental}
    assert all(
        len(asset.sha256) == 64 and asset.size > 0 for spec in CATALOGUE for asset in spec.assets
    )
    assert legacy_engine_id("Windows OCR") == "windows-ocr"
    assert legacy_engine_id("Tesseract") == "tesseract"


def test_preferences_migrate_display_names_without_losing_paths(tmp_path: Path) -> None:
    path = tmp_path / "ocr.json"
    path.write_text(
        json.dumps({
            "engine": "Tesseract",
            "executable": r"C:\OCR\tesseract.exe",
            "language": "deu",
            "tessdata": r"C:\OCR\tessdata",
        }),
        encoding="utf-8",
    )
    prefs = Preferences.load(path)
    assert prefs.engine == "tesseract"
    assert prefs.language == "deu"
    assert prefs.docling_executable == ""


def test_dispatch_reaches_rapidocr_with_a_cancellable_event(monkeypatch) -> None:
    seen: list[tuple[Path, Event]] = []

    def fake(image: Path, cancel: Event) -> OcrResult:
        seen.append((image, cancel))
        return OcrResult(text="paper\n", engine="RapidOCR", lines=[])

    monkeypatch.setattr("quill.io.scanning.rapidocr_engine.recognize_rapidocr_v6", fake)
    cancel = Event()
    image = Path("page.png")
    result = recognize(image, Preferences(engine=RAPIDOCR_V6_ID), cancel)
    assert result.text == "paper\n"
    assert seen == [(image, cancel)]


def test_rapidocr_output_keeps_confidence_and_bounding_boxes() -> None:
    from quill.io.scanning.rapidocr_engine import result_from_rapidocr

    output = SimpleNamespace(
        txts=("A clear line", "A shaky line"),
        scores=(0.95, 0.44),
        boxes=(
            [[4, 5], [40, 5], [40, 20], [4, 20]],
            [[2, 30], [55, 30], [55, 42], [2, 42]],
        ),
    )
    result = result_from_rapidocr(output, model_id=RAPIDOCR_V6_ID, engine_name="RapidOCR test")
    assert result.text == "A clear line\nA shaky line\n"
    assert result.lines[0].bounds == (4, 5, 40, 20)
    assert result.lines[1].confidence == 44.0
    assert result.lines[1].is_low_confidence


def test_model_download_is_pinned_atomic_and_removable(monkeypatch, tmp_path: Path) -> None:
    data = b"verified model bytes"
    spec = ModelSpec(
        id="test-model",
        name="Test model",
        short_name="Test model",
        tagline="test",
        description="test",
        good_for="tests",
        cautions="none",
        languages="test",
        privacy="local",
        licence="test",
        licence_url="https://example.invalid/license",
        source_url="https://example.invalid/model",
        availability="test",
        assets=(
            ModelAsset(
                "model.bin",
                "https://example.invalid/model.bin",
                hashlib.sha256(data).hexdigest(),
                len(data),
            ),
        ),
        download_bytes=len(data),
        disk_bytes=len(data),
    )
    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path))
    calls: list[tuple[str, Path]] = []

    def fetch(url: str, dest: Path, **kwargs: object) -> Path:
        calls.append((url, dest))
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        assert kwargs["sha256"] == spec.assets[0].sha256
        return dest

    folder = model_store.download(spec, fetch=fetch)
    assert calls == [(spec.assets[0].url, folder / "model.bin")]
    assert model_store.installed(spec)
    assert (folder / "model.bin").read_bytes() == data
    model_store.remove(spec)
    assert not folder.exists()
