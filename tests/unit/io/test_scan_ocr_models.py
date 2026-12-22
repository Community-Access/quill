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
    PPOCRV5_ENHANCED_ID,
    PPOCRV5_MOBILE_ARABIC_ID,
    PPOCRV5_MOBILE_ID,
    PPOCRV5_MOBILE_IDS,
    PPOCRV5_ONNX_ID,
    RAPIDOCR_V6_ID,
    RECOMMENDED_ID,
    ModelAsset,
    ModelSpec,
    legacy_engine_id,
)
from quill.io.scanning.recognition import Preferences, recognize


def test_catalogue_has_the_expected_choices() -> None:
    assert len(CATALOGUE) == 13
    assert {spec.id for spec in CATALOGUE} == {
        "windows-ocr",
        "tesseract",
        RAPIDOCR_V6_ID,
        *PPOCRV5_MOBILE_IDS,
        PPOCRV5_ENHANCED_ID,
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


def test_mobile_choice_persists(tmp_path: Path) -> None:
    path = tmp_path / "ocr.json"
    prefs = Preferences(engine=PPOCRV5_MOBILE_ID, language="deu")
    prefs.save(path)
    assert Preferences.load(path) == prefs
    assert legacy_engine_id("PP-OCRv5 Mobile English") == PPOCRV5_MOBILE_ID


def test_mobile_readiness_requires_both_models_and_runtime(monkeypatch, tmp_path: Path) -> None:
    from quill.io.scanning.models import model
    from quill.io.scanning.recognition import available_engines, engine_available

    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path))
    monkeypatch.setattr("quill.io.scanning.rapidocr_engine.rapidocr_available", lambda: True)
    prefs = Preferences(engine=PPOCRV5_MOBILE_ID)
    spec = model(PPOCRV5_MOBILE_ID)
    assert spec is not None
    assert not engine_available(prefs)
    folder = model_store.model_folder(spec)
    folder.mkdir(parents=True)
    for asset in spec.assets:
        with (folder / asset.name).open("wb") as stream:
            stream.truncate(asset.size)
    assert engine_available(prefs)
    assert PPOCRV5_MOBILE_ID in available_engines(prefs)
    monkeypatch.setattr("quill.io.scanning.rapidocr_engine.rapidocr_available", lambda: False)
    assert not engine_available(prefs)
    assert PPOCRV5_MOBILE_ID not in available_engines(prefs)


def test_mobile_dispatch_and_errors(monkeypatch, tmp_path: Path) -> None:
    import pytest

    from quill.io.ocr import OcrCancelledError, OcrFailedError
    from quill.io.scanning import rapidocr_engine

    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path))
    monkeypatch.setattr(rapidocr_engine, "rapidocr_available", lambda: True)
    prefs = Preferences(engine=PPOCRV5_MOBILE_ID)
    image = tmp_path / "page.png"
    with pytest.raises(OcrFailedError, match="Reading models and settings"):
        recognize(image, prefs, Event())

    folder = model_store.model_folder(PPOCRV5_MOBILE_ID)
    folder.mkdir(parents=True)
    (folder / "det.onnx").touch()
    (folder / "rec.onnx").touch()
    seen = []

    def build(det: str, rec: str, dictionary: str | None, right_to_left: bool = False):
        seen.append((det, rec, dictionary, right_to_left))
        return lambda _image: SimpleNamespace(txts=("hello",), scores=(0.9,), boxes=None)

    monkeypatch.setattr(rapidocr_engine, "_v5_engine", build)
    result = recognize(image, prefs, Event())
    assert result.text == "hello\n"
    assert result.executable == PPOCRV5_MOBILE_ID
    assert seen == [(str(folder / "det.onnx"), str(folder / "rec.onnx"), None, False)]

    cancel = Event()
    cancel.set()
    with pytest.raises(OcrCancelledError):
        recognize(image, prefs, cancel)

    def fail(_det: str, _rec: str, _dictionary: str | None, _rtl: bool = False):
        raise RuntimeError("model failed")

    monkeypatch.setattr(rapidocr_engine, "_v5_engine", fail)
    with pytest.raises(OcrFailedError, match="Mobile English could not read.*model failed"):
        recognize(image, prefs, Event())


def test_each_mobile_language_persists_and_dispatches(monkeypatch, tmp_path: Path) -> None:
    from quill.io.scanning import rapidocr_engine
    from quill.io.scanning.recognition import engine_available

    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path))
    monkeypatch.setattr(rapidocr_engine, "rapidocr_available", lambda: True)
    monkeypatch.setattr(rapidocr_engine, "rtl_available", lambda: True)
    calls = []

    def build(det, rec, dictionary, right_to_left=False):
        calls.append((det, rec, dictionary, right_to_left))
        return lambda _image: SimpleNamespace(txts=("text",), scores=(0.9,), boxes=None)

    monkeypatch.setattr(rapidocr_engine, "_v5_engine", build)
    for model_id in (*PPOCRV5_MOBILE_IDS, PPOCRV5_ENHANCED_ID):
        prefs = Preferences(engine=model_id)
        path = tmp_path / "prefs.json"
        prefs.save(path)
        assert Preferences.load(path) == prefs
        folder = model_store.model_folder(model_id)
        folder.mkdir(parents=True)
        spec = next(spec for spec in CATALOGUE if spec.id == model_id)
        for asset in spec.assets:
            with (folder / asset.name).open("wb") as stream:
                stream.truncate(asset.size)
        assert engine_available(prefs)
        result = recognize(tmp_path / "page.png", prefs, Event())
        assert result.executable == model_id
        english = model_id in (PPOCRV5_MOBILE_ID, PPOCRV5_ENHANCED_ID)
        assert result.language == ("en" if english else "multilingual")
        assert calls[-1] == (
            str(folder / "det.onnx"),
            str(folder / "rec.onnx"),
            None,
            model_id == PPOCRV5_MOBILE_ARABIC_ID,
        )
    monkeypatch.setattr(rapidocr_engine, "rtl_available", lambda: False)
    assert not engine_available(Preferences(engine=PPOCRV5_MOBILE_ARABIC_ID))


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


def test_preferences_persist_ocr_thread_count(tmp_path) -> None:
    prefs = Preferences(engine=RAPIDOCR_V6_ID, threads=3)
    target = tmp_path / "ocr.json"
    prefs.save(target)
    assert Preferences.load(target).threads == 3


def test_dispatch_passes_configured_threads(monkeypatch) -> None:
    seen = []

    def fake(image, cancel, *, threads=0):
        seen.append(threads)
        return OcrResult(text="paper", engine="RapidOCR")

    monkeypatch.setattr("quill.io.scanning.rapidocr_engine.recognize_rapidocr_v6", fake)
    recognize(Path("page.png"), Preferences(engine=RAPIDOCR_V6_ID, threads=4), Event())
    assert seen == [4]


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
    # Two rows that both run to the edge read as one paragraph (layout_text).
    assert result.text == "A clear line A shaky line\n"
    assert [line.text for line in result.lines] == ["A clear line", "A shaky line"]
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


def test_missing_rapidocr_runtime_gives_an_actionable_message(monkeypatch) -> None:
    import pytest

    from quill.io.ocr import OcrFailedError

    monkeypatch.setattr("quill.io.scanning.rapidocr_engine.rapidocr_available", lambda: False)
    with pytest.raises(OcrFailedError, match="Repair or reinstall"):
        recognize(Path("page.png"), Preferences(engine=RAPIDOCR_V6_ID), Event())


def test_undownloaded_models_are_unavailable_and_say_where_to_get_them(
    monkeypatch, tmp_path: Path
) -> None:
    import pytest

    from quill.io.ocr import OcrFailedError
    from quill.io.scanning.recognition import available_engines, engine_available

    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path))
    monkeypatch.setattr("quill.io.scanning.rapidocr_engine.rapidocr_available", lambda: True)
    prefs = Preferences(engine=PPOCRV5_ONNX_ID)
    assert not engine_available(prefs)
    assert PPOCRV5_ONNX_ID not in available_engines(prefs)
    assert OPENVINO_ID not in available_engines(prefs)
    with pytest.raises(OcrFailedError, match="OCR Models"):
        recognize(Path("page.png"), prefs, Event())


def test_docling_not_set_up_is_reported_without_installing(monkeypatch) -> None:
    import pytest

    from quill.io.ocr import OcrFailedError

    monkeypatch.setattr("quill.io.scanning.docling_engine.discover_docling", lambda _o="": None)
    with pytest.raises(OcrFailedError, match="not set up"):
        recognize(Path("page.png"), Preferences(engine=DOCLING_ID), Event())


def test_cancelled_recognition_is_still_an_ocr_failure_subclass() -> None:
    import pytest

    from quill.io.ocr import OcrCancelledError, OcrFailedError

    cancel = Event()
    cancel.set()
    with pytest.raises(OcrCancelledError):
        recognize(Path("page.png"), Preferences(engine=RAPIDOCR_V6_ID), cancel)
    assert issubclass(OcrCancelledError, OcrFailedError)


def test_model_download_is_refused_in_safe_mode_before_any_network(
    monkeypatch, tmp_path: Path
) -> None:
    """The real shared download helper, with Safe Mode on: no socket is opened."""
    import socket

    import pytest

    def no_network(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("Safe Mode must refuse before any connection")

    monkeypatch.setattr(socket, "create_connection", no_network)
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path))
    with pytest.raises(model_store.ModelDownloadError, match="Safe Mode"):
        model_store.download(PPOCRV5_ONNX_ID)
    assert not model_store.installed(PPOCRV5_ONNX_ID)


def test_checksum_failure_is_reported_plainly(monkeypatch, tmp_path: Path) -> None:
    import pytest

    from quill.core.release_assets import ReleaseAssetError

    def bad_fetch(url: str, dest: Path, **_kwargs: object) -> Path:
        raise ReleaseAssetError(f"Checksum mismatch for {dest.name}")

    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path))
    with pytest.raises(model_store.ModelDownloadError, match="pinned checksum"):
        model_store.download(PPOCRV5_ONNX_ID, fetch=bad_fetch)


def test_every_downloadable_asset_is_pinned_to_an_immutable_revision() -> None:
    for spec in CATALOGUE:
        for asset in spec.assets:
            assert asset.url.startswith((
                "https://huggingface.co/",
                "https://www.modelscope.cn/models/RapidAI/RapidOCR/",
            ))
            revision = asset.url.split("/resolve/", 1)[1].split("/", 1)[0]
            assert len(revision) == 40 and all(c in "0123456789abcdef" for c in revision)


def test_windows_and_tesseract_need_no_model_store(monkeypatch, tmp_path: Path) -> None:
    from quill.io.scanning.models import TESSERACT_ID, WINDOWS_ID, model

    for engine in (WINDOWS_ID, TESSERACT_ID):
        spec = model(engine)
        assert spec is not None
        assert not spec.is_downloadable
        assert spec.download_bytes == 0


def test_docling_reads_private_relative_input(tmp_path, monkeypatch) -> None:
    import sys

    from quill.io.scanning import docling_engine

    source = tmp_path / "page with spaces.png"
    source.write_bytes(b"example")
    spawn = docling_engine.spawn_subprocess_safely

    def convert(args, *, cwd, env):
        assert args[-1] == "page.png"
        assert (Path(cwd) / args[-1]).read_bytes() == source.read_bytes()
        assert env["HF_HUB_OFFLINE"] == env["TRANSFORMERS_OFFLINE"] == "1"
        return spawn(
            [
                sys.executable,
                "-c",
                "from pathlib import Path; "
                "Path('page.md').write_text('![Diagram](data:image/png;base64,YWJj) ok')",
            ],
            cwd=cwd,
            env=env,
        )

    monkeypatch.setattr(docling_engine, "spawn_subprocess_safely", convert)
    result = docling_engine.recognize_granite_docling(
        source, executable=sys.executable, cancel=Event()
    )
    assert result.text == "[Diagram] ok"
    assert source.read_bytes() == b"example"
