"""QUILL Scan OCR preferences and one interruptible recognition dispatcher."""

import json
import re
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from threading import Event, Thread
from time import monotonic
from typing import BinaryIO, Self

from quill.core.atomic_io import atomic_output
from quill.io.ocr import OcrCancelledError, OcrFailedError, OcrResult, WindowsOcrBackend
from quill.io.scanning.models import (
    DOCLING_ID,
    OPENVINO_ID,
    PPOCRV5_ENHANCED_ID,
    PPOCRV5_MOBILE_ARABIC_ID,
    PPOCRV5_MOBILE_IDS,
    PPOCRV5_ONNX_ID,
    RAPIDOCR_V6_ID,
    TESSERACT_ID,
    WINDOWS_ID,
    legacy_engine_id,
)
from quill.io.tesseract_ocr import ENGINE_TESSERACT, discover_tesseract_executable
from quill.stability.safe_subprocess import spawn_subprocess_safely

RecognitionError = OcrFailedError


@dataclass(frozen=True)
class Preferences:
    engine: str = WINDOWS_ID
    executable: str = ""
    language: str = "eng"
    tessdata: str = ""
    docling_executable: str = ""
    threads: int = 0

    @classmethod
    def load(cls, path: Path) -> Self:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return cls()
            prefs = cls(
                engine=raw.get("engine", WINDOWS_ID)
                if isinstance(raw.get("engine", WINDOWS_ID), str)
                else WINDOWS_ID,
                executable=raw.get("executable", "")
                if isinstance(raw.get("executable", ""), str)
                else "",
                language=raw.get("language", "eng")
                if isinstance(raw.get("language", "eng"), str)
                else "eng",
                tessdata=raw.get("tessdata", "")
                if isinstance(raw.get("tessdata", ""), str)
                else "",
                docling_executable=raw.get("docling_executable", "")
                if isinstance(raw.get("docling_executable", ""), str)
                else "",
            )
            threads = raw.get("threads", 0)
            if type(threads) is int and 0 <= threads <= 64:
                prefs = replace(prefs, threads=threads)
            engine = legacy_engine_id(prefs.engine)
            if engine not in (
                WINDOWS_ID,
                TESSERACT_ID,
                RAPIDOCR_V6_ID,
                *PPOCRV5_MOBILE_IDS,
                PPOCRV5_ENHANCED_ID,
                PPOCRV5_ONNX_ID,
                OPENVINO_ID,
                DOCLING_ID,
            ):
                engine = WINDOWS_ID
            return cls(
                engine=engine,
                executable=prefs.executable,
                language=prefs.language,
                tessdata=prefs.tessdata,
                docling_executable=prefs.docling_executable,
                threads=prefs.threads,
            )
        except (ValueError, TypeError, OSError):
            pass
        return cls()

    def save(self, path: Path) -> None:
        with atomic_output(path) as dest:
            dest.write_text(json.dumps(asdict(self)), encoding="utf-8")


def installed_engine(override: str) -> Path | None:
    return discover_tesseract_executable(override)


def engine_available(prefs: Preferences, model_id: str | None = None) -> bool:
    """Whether *model_id* can recognize now, with no downloads or installs."""
    chosen = legacy_engine_id(model_id or prefs.engine)
    if chosen == WINDOWS_ID:
        return WindowsOcrBackend().is_available()
    if chosen == TESSERACT_ID:
        path = installed_engine(prefs.executable)
        return bool(path and path.is_absolute() and path.is_file())
    if chosen == RAPIDOCR_V6_ID:
        from quill.io.scanning.rapidocr_engine import rapidocr_available

        return rapidocr_available()
    if chosen in (PPOCRV5_ONNX_ID, PPOCRV5_ENHANCED_ID, *PPOCRV5_MOBILE_IDS):
        from quill.io.scanning import model_store
        from quill.io.scanning.rapidocr_engine import rapidocr_available, rtl_available

        return (
            rapidocr_available()
            and (chosen != PPOCRV5_MOBILE_ARABIC_ID or rtl_available())
            and model_store.installed(chosen)
        )
    if chosen == OPENVINO_ID:
        from quill.io.scanning import model_store
        from quill.io.scanning.openvino_ocr import openvino_available
        from quill.io.scanning.rapidocr_engine import rapidocr_available

        return openvino_available() and rapidocr_available() and model_store.installed(OPENVINO_ID)
    if chosen == DOCLING_ID:
        from quill.io.scanning.docling_engine import discover_docling

        return discover_docling(prefs.docling_executable) is not None
    return False


def available_engines(prefs: Preferences) -> tuple[str, ...]:
    choices = (
        WINDOWS_ID,
        TESSERACT_ID,
        RAPIDOCR_V6_ID,
        *PPOCRV5_MOBILE_IDS,
        PPOCRV5_ENHANCED_ID,
        PPOCRV5_ONNX_ID,
        OPENVINO_ID,
        DOCLING_ID,
    )
    return tuple(chosen for chosen in choices if engine_available(prefs, chosen))


def recognize(image: Path, prefs: Preferences, cancel: Event, timeout: float = 90) -> OcrResult:
    """Recognize *image* with the selected stable model id."""
    if cancel.is_set():
        raise OcrCancelledError("OCR recognition stopped.")
    model_id = legacy_engine_id(prefs.engine)
    if model_id == TESSERACT_ID:
        return _recognize_tesseract(image, prefs, cancel, timeout)
    if model_id == WINDOWS_ID:
        from quill.io.ocr import ocr_image

        result = ocr_image(image, cancel_requested=cancel.is_set)
        result.engine = "Windows OCR"
        result.executable = WINDOWS_ID
        return result
    if model_id == RAPIDOCR_V6_ID:
        from quill.io.scanning.rapidocr_engine import recognize_rapidocr_v6

        if prefs.threads:
            return recognize_rapidocr_v6(image, cancel, threads=prefs.threads)
        return recognize_rapidocr_v6(image, cancel)
    if model_id in (*PPOCRV5_MOBILE_IDS, PPOCRV5_ENHANCED_ID):
        from quill.io.scanning.model_store import model_file
        from quill.io.scanning.rapidocr_engine import recognize_ppocrv5_pack

        if prefs.threads:
            return recognize_ppocrv5_pack(
                image,
                det=model_file(model_id, "det.onnx"),
                rec=model_file(model_id, "rec.onnx"),
                cancel=cancel,
                model_id=model_id,
                threads=prefs.threads,
            )
        return recognize_ppocrv5_pack(
            image,
            det=model_file(model_id, "det.onnx"),
            rec=model_file(model_id, "rec.onnx"),
            cancel=cancel,
            model_id=model_id,
            threads=prefs.threads,
        )
    if model_id == PPOCRV5_ONNX_ID:
        from quill.io.scanning.model_store import model_file
        from quill.io.scanning.rapidocr_engine import recognize_ppocrv5_onnx

        if prefs.threads:
            return recognize_ppocrv5_onnx(
                image,
                det=model_file(PPOCRV5_ONNX_ID, "det.onnx"),
                rec=model_file(PPOCRV5_ONNX_ID, "rec.onnx"),
                dictionary=model_file(PPOCRV5_ONNX_ID, "dict.txt"),
                cancel=cancel,
                threads=prefs.threads,
            )
        return recognize_ppocrv5_onnx(
            image,
            det=model_file(PPOCRV5_ONNX_ID, "det.onnx"),
            rec=model_file(PPOCRV5_ONNX_ID, "rec.onnx"),
            dictionary=model_file(PPOCRV5_ONNX_ID, "dict.txt"),
            cancel=cancel,
        )
    if model_id == OPENVINO_ID:
        from quill.io.scanning.model_store import model_file
        from quill.io.scanning.openvino_ocr import recognize_ppocrv5_openvino

        return recognize_ppocrv5_openvino(
            image,
            det_model=model_file(OPENVINO_ID, "det.xml"),
            rec_model=model_file(OPENVINO_ID, "rec.xml"),
            dictionary=model_file(OPENVINO_ID, "ppocrv5_dict.txt"),
            cancel=cancel,
            threads=prefs.threads,
        )
    if model_id == DOCLING_ID:
        from quill.io.scanning.docling_engine import recognize_granite_docling

        return recognize_granite_docling(
            image,
            executable=prefs.docling_executable,
            cancel=cancel,
            timeout=max(timeout, 600.0),
        )
    raise RecognitionError(f"Unknown OCR engine: {prefs.engine}")


def recognize_card(image: Path, prefs: Preferences, cancel: Event) -> OcrResult:
    """Private card OCR needs measured line confidence, not guessed orientation."""
    engine = legacy_engine_id(prefs.engine)
    if engine == DOCLING_ID:
        raise RecognitionError(
            "Choose a text reading model other than Granite Docling for business cards."
        )
    if engine != TESSERACT_ID:
        return recognize(image, prefs, cancel)
    from quill.io.tesseract_ocr import _parse_tsv

    args = _page_arguments(image, prefs)
    stdout = _run_page([*args, "--psm", "6", "tsv"], cancel, 90, 4 * 1024 * 1024)
    parsed = _parse_tsv(stdout.decode("utf-8", "replace"))
    return OcrResult(
        text=parsed.text,
        engine=ENGINE_TESSERACT,
        executable=args[0],
        language=prefs.language,
        lines=parsed.lines,
    )


def _recognize_tesseract(
    image: Path, prefs: Preferences, cancel: Event, timeout: float
) -> OcrResult:
    args = _page_arguments(image, prefs)
    stdout = _run_page(args, cancel, timeout, 4 * 1024 * 1024)
    return OcrResult(
        text=stdout.decode("utf-8", "replace"),
        engine=ENGINE_TESSERACT,
        executable=args[0],
        language=prefs.language,
    )


def searchable_page(image: Path, prefs: Preferences, cancel: Event, timeout: float = 90) -> bytes:
    """Render aligned image and Unicode OCR layers from the same oriented pixels."""
    args = _page_arguments(image, prefs)
    result = _run_page([*args, "--dpi", "300", "pdf"], cancel, timeout, 32 * 1024 * 1024)
    if not result.startswith(b"%PDF-") or not result.rstrip().endswith(b"%%EOF"):
        raise RecognitionError("Tesseract did not return a complete PDF page.")
    return result


def _page_arguments(image: Path, prefs: Preferences) -> list[str]:
    exe = installed_engine(prefs.executable)
    if not exe or not exe.is_absolute() or not exe.is_file():
        raise RecognitionError(
            "Tesseract was not found. Choose Read, Get Tesseract, or install it and try again."
        )
    if not re.fullmatch(r"[a-zA-Z0-9_]+(?:\+[a-zA-Z0-9_]+)*", prefs.language):
        raise RecognitionError(
            "Enter an installed language code such as eng in Read, Reading models and settings."
        )
    args = [str(exe), str(image), "stdout", "-l", prefs.language]
    if prefs.tessdata:
        folder = Path(prefs.tessdata)
        if not all(
            (folder / (lang + ".traineddata")).is_file() for lang in prefs.language.split("+")
        ):
            raise RecognitionError(
                "The selected language data is missing. Check the tessdata folder."
            )
        args.extend(["--tessdata-dir", str(folder)])
    return args


def _run_page(args: list[str], cancel: Event, timeout: float, limit: int) -> bytes:
    if cancel.is_set():
        raise RecognitionError("Tesseract recognition stopped.")
    try:
        process = spawn_subprocess_safely(args)
    except OSError as exc:
        raise RecognitionError(
            "Tesseract was found but could not start. "
            "Check its installation or choose Read, Get Tesseract."
        ) from exc
    stdout, stderr = bytearray(), bytearray()
    overflow = Event()

    def drain(pipe: BinaryIO, output: bytearray, limit: int) -> None:
        with pipe:
            while chunk := pipe.read(65536):
                if len(output) + len(chunk) > limit:
                    overflow.set()
                    return
                output.extend(chunk)

    with process:
        if process.stdin is None or process.stdout is None or process.stderr is None:
            process.kill()
            raise RecognitionError("Could not open Tesseract process streams.")
        process.stdin.close()
        readers = [
            Thread(target=drain, args=(process.stdout, stdout, limit)),
            Thread(target=drain, args=(process.stderr, stderr, 65536)),
        ]
        for thread in readers:
            thread.start()
        deadline = monotonic() + timeout
        try:
            while process.poll() is None:
                if cancel.wait(0.05) or overflow.is_set() or monotonic() >= deadline:
                    process.kill()
                    break
        finally:
            process.wait()
            for thread in readers:
                thread.join()
    if cancel.is_set():
        raise RecognitionError("Tesseract recognition stopped.")
    if overflow.is_set():
        raise RecognitionError("Tesseract output exceeded the page limit.")
    if monotonic() >= deadline:
        raise RecognitionError("Tesseract timed out.")
    if process.returncode:
        raise RecognitionError(
            "Tesseract could not read the page. Check language data in Read, Reading "
            "models and settings."
        )
    return bytes(stdout)
