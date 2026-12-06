"""Local Scan OCR preferences and interruptible recognition with installed Tesseract."""

import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from threading import Event, Thread
from time import monotonic
from typing import BinaryIO, Self

from quill.core.atomic_io import atomic_output
from quill.io.ocr import OcrFailedError, OcrResult
from quill.io.tesseract_ocr import ENGINE_TESSERACT, discover_tesseract_executable
from quill.stability.safe_subprocess import spawn_subprocess_safely

RecognitionError = OcrFailedError


@dataclass(frozen=True)
class Preferences:
    engine: str = "Windows OCR"
    executable: str = ""
    language: str = "eng"
    tessdata: str = ""

    @classmethod
    def load(cls, path: Path) -> Self:
        try:
            prefs = cls(**json.loads(path.read_text(encoding="utf-8")))
            if prefs.engine in ("Windows OCR", "Tesseract") and all(
                isinstance(value, str) for value in asdict(prefs).values()
            ):
                return prefs
        except (ValueError, TypeError, OSError):
            pass
        return cls()

    def save(self, path: Path) -> None:
        with atomic_output(path) as dest:
            dest.write_text(json.dumps(asdict(self)), encoding="utf-8")


def installed_engine(override: str) -> Path | None:
    if override:
        return Path(override)
    found = discover_tesseract_executable()
    if found or sys.platform != "win32":
        return found
    import winreg

    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(hive, r"SOFTWARE\Tesseract-OCR") as key:
                directory, _ = winreg.QueryValueEx(key, "Path")
            if isinstance(directory, str):
                executable = Path(directory) / "tesseract.exe"
                if executable.is_absolute() and executable.is_file():
                    return executable
        except OSError:
            continue
    return None


def recognize(image: Path, prefs: Preferences, cancel: Event, timeout: float = 90) -> OcrResult:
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
        raise RecognitionError("Choose an installed Tesseract executable in OCR settings.")
    if not re.fullmatch(r"[a-zA-Z0-9_]+(?:\+[a-zA-Z0-9_]+)*", prefs.language):
        raise RecognitionError("Enter an installed language code such as eng in OCR settings.")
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
            "Could not start Tesseract. Check the executable in OCR settings."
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
            "Tesseract could not read the page. Check language data and OCR settings."
        )
    return bytes(stdout)
