"""One Windows TWAIN operation per disposable child. Never open a default source."""

import io
import json
import re
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from quill.core.error_codes import CodedError
from quill.io.scanning import Flatbed

SOURCE = "twain:flatbed"
SWITCH = "--quill-scan-twain"
MAX_IMAGE = 48_000_000
MISSING = "No matching TWAIN manager is installed."
STOPPED = "Scanning stopped."
FAILED = "TWAIN could not use that source. Check the scanner and press F4."
AMBIGUOUS = "TWAIN could not distinguish identical sources. Choose another scanner."


class TwainError(CodedError):
    """Only local, user-safe messages are delivered to the UI.

    ``str()`` carries the triage code; the UI takes :attr:`message`, the bare
    sentence it was raised with.
    """

    code = "QUILL-IO-SCAN-TWAIN-FAILED"

    @property
    def message(self) -> str:
        return str(self.args[0]) if self.args else FAILED


@dataclass(frozen=True)
class Page:
    width: int
    height: int
    data: bytes

    def to_png(self) -> bytes:
        return self.data


def is_twain(device: str, source: str) -> bool:
    return source == SOURCE and device.startswith("twain:")


def _run(key: str, stop: threading.Event, timeout: float) -> bytes:
    if stop.is_set():
        raise TwainError(STOPPED)
    if sys.platform != "win32":
        raise TwainError(MISSING)
    if key != "list" and not re.fullmatch("[a-f0-9]{64}", key):
        raise TwainError(FAILED)
    args = [sys.executable]
    directory = None
    if not getattr(sys, "frozen", False):
        directory = Path(__file__).resolve().parents[3]
        args.extend(["-m", "quill.io.scanning.twain_helper"])
    # One anonymous, caller-owned output handle. No paths accepted from the driver,
    # no shell, no inherited user input, no pipe that can block on a large page.
    with tempfile.TemporaryFile() as output:
        deadline = time.monotonic() + timeout
        process = subprocess.Popen(  # noqa: S603 - fixed executable and validated identifier
            [*args, SWITCH, key],
            cwd=directory,
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        try:
            while process.poll() is None:
                if stop.wait(0.05):
                    raise TwainError(STOPPED)
                if time.monotonic() >= deadline:
                    raise TwainError("TWAIN timed out. Check the scanner and press F4.")
            if process.returncode:
                raise TwainError(
                    {2: MISSING, 3: AMBIGUOUS, 4: STOPPED}.get(process.returncode, FAILED)
                )
            limit = 65536 if key == "list" else MAX_IMAGE
            if not 0 < output.tell() <= limit:
                raise TwainError(FAILED)
            output.seek(0)
            return output.read(limit + 1)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=2)


def discover(stop: threading.Event) -> tuple[list[Flatbed], str]:
    try:
        payload = json.loads(_run("list", stop, 6))
        rows = []
        for name, key in payload["sources"]:
            if not isinstance(name, str) or not name or not re.fullmatch("[a-f0-9]{64}", key):
                raise ValueError
            rows.append((name, "twain:" + key, SOURCE))
        return rows, AMBIGUOUS if payload["ambiguous"] else ""
    except TwainError as error:
        return [], error.message
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        return [], FAILED


def _page(data: bytes) -> Page:
    from PIL import Image

    with Image.open(io.BytesIO(data), formats=["PNG"]) as image:
        if (
            image.mode != "L"
            or not 0 < image.width * image.height <= 40_000_000
            or getattr(image, "n_frames", None) != 1
        ):
            raise TwainError(FAILED)
        image.load()
        return Page(image.width, image.height, data)


class Acquisition:
    def __init__(self, device: str, finished: Callable[[Page | None, str], None]) -> None:
        self.stop = threading.Event()

        def scan() -> None:
            try:
                page = _page(_run(device.removeprefix("twain:"), self.stop, 90))
            except TwainError as error:
                finished(None, error.message)
            except Exception:  # noqa: BLE001 - driver, child or decoder failure
                finished(None, FAILED)
            else:
                if self.stop.is_set():
                    finished(None, STOPPED)
                else:
                    finished(page, "")

        threading.Thread(target=scan, name="TWAIN acquisition", daemon=False).start()

    def cancel(self) -> None:
        self.stop.set()
