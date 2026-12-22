"""Explicit, read-only Windows WPD photo intake; device IDs are never paths.

Native calls run in disposable children, with a deadline and cancellation.
No discovery, COM activation, device access or network activity occurs on import.
``monitor`` polls only the explicitly chosen device and never copies automatically.
Imported bytes can subsequently be passed to ``inbox.import_image``.
"""

from __future__ import annotations

import base64
import ctypes
import json
import os
import subprocess
import sys
import threading
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import IO

from quill.core.error_codes import CodedError

MAX_BYTES = 48_000_000
MAX_OBJECTS = 2000
MAX_DEVICES = 64
MAX_REPLY = (MAX_BYTES + 2) // 3 * 4 + 1_000_000
MAX_REQUEST = 20000
HELPER_SWITCH = "--quill-scan-wpd-helper"
HELPER_ENV = "QUILL_SCAN_WPD_CHILD"


class PortableDeviceError(CodedError, RuntimeError):
    """A permission, disconnect, unsupported runtime, limit or cancellation failure."""

    code = "QUILL-IO-SCAN-WPD-FAILED"


@dataclass(frozen=True)
class Device:
    id: str
    name: str


@dataclass(frozen=True)
class Photo:
    device_id: str
    object_id: str
    name: str
    size: int


def _identifier(value: object) -> str:
    if not isinstance(value, str) or not value or len(value) > 4096 or "\0" in value:
        raise PortableDeviceError("Invalid portable-device identifier.")
    return value


def dispatch_helper_mode(argv: Sequence[str] | None = None) -> bool:
    """Call before wx initialization in the executable's entry point.

    ``if dispatch_helper_mode(): return`` consumes only the fixed WPD helper
    mode. Normal launches do nothing. A consumed mode must exit the app,
    including malformed requests or unavailable COM/runtime dependencies.
    """
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] != HELPER_SWITCH:
        return False
    from quill.io.scanning.portable_device_native import dispatch_helper_mode as dispatch

    return dispatch(args)


class _BoundedOutput:
    """Limit Windows communicate's single reader-thread allocation, even for a bad helper."""

    def __init__(self, stream: IO[bytes]) -> None:
        self.stream = stream

    def read(self) -> bytes:
        return self.stream.read(MAX_REPLY + 1)

    def close(self) -> None:
        self.stream.close()


def _run(request: dict[str, object], stop: threading.Event, timeout: float) -> object:
    if stop.is_set():
        raise PortableDeviceError("Photo intake cancelled.")
    if sys.platform != "win32":
        raise PortableDeviceError(
            "WPD intake requires Windows. "
            "Use Windows Photos Import or copy selected DCIM photos in File Explorer to a local "
            "folder, without deleting originals, then add those files to Scan."
        )
    if os.environ.get(HELPER_ENV) == "1":
        raise PortableDeviceError(
            "The WPD helper cannot start another helper. "
            "Dispatch its mode before app initialization."
        )
    encoded = json.dumps(request, allow_nan=False).encode("utf-8")
    if len(encoded) > MAX_REQUEST:
        raise PortableDeviceError("WPD intake request exceeds the size limit.")
    payload: bytes | None = encoded
    frozen = bool(getattr(sys, "frozen", False))
    args = [sys.executable]
    if not frozen:
        args.extend(["-m", "quill.io.scanning.portable_device_native"])
    args.append(HELPER_SWITCH)
    try:
        process = subprocess.Popen(  # noqa: S603 - fixed local Python module, no shell
            args,
            cwd=None if frozen else Path(__file__).resolve().parents[3],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
            env={**os.environ, HELPER_ENV: "1"},
        )
    except OSError as error:
        raise PortableDeviceError("The Windows WPD helper could not start.") from error
    import time

    output_stream = getattr(process, "stdout", None)
    if output_stream is not None:
        process.stdout = _BoundedOutput(output_stream)  # type: ignore[assignment]
    deadline = time.monotonic() + timeout
    try:
        while True:
            if stop.is_set():
                raise PortableDeviceError("Photo intake cancelled.")
            if time.monotonic() >= deadline:
                raise PortableDeviceError(
                    "Windows WPD timed out. Unlock and trust the phone, or reconnect it."
                )
            try:
                output, _ = process.communicate(input=payload, timeout=0.1)
                break
            except subprocess.TimeoutExpired:
                payload = None
        if not isinstance(output, bytes) or len(output) > MAX_REPLY or process.returncode:
            raise PortableDeviceError("The Windows WPD helper returned an invalid response.")
        reply = json.loads(output)
        if not isinstance(reply, dict):
            raise ValueError
        if "error" in reply:
            message = reply["error"]
            if not isinstance(message, str) or len(message) > 1000:
                raise ValueError
            raise PortableDeviceError(message)
        return reply["result"]
    except (ValueError, KeyError, UnicodeError) as error:
        raise PortableDeviceError("The Windows WPD helper returned an invalid response.") from error
    finally:
        if process.poll() is None:
            process.kill()
        process.communicate()


Runner = Callable[[dict[str, object], threading.Event, float], object]


def _local_target(target: Path) -> Path:
    target = target.absolute()
    if sys.platform == "win32":
        if len(target.drive) != 2 or target.drive[1] != ":":
            raise PortableDeviceError(
                "Choose a local destination, not a Windows device/network path."
            )
        kernel = ctypes.WinDLL("kernel32", winmode=0x800)
        kernel.GetDriveTypeW.argtypes = [ctypes.c_wchar_p]
        kernel.GetDriveTypeW.restype = ctypes.c_uint
        if kernel.GetDriveTypeW(target.anchor) not in (2, 3, 6):
            raise PortableDeviceError("Choose a local destination, not a network drive.")
    # Check ancestors from the root down before traversing a reparse point.
    for parent in reversed(target.parents):
        info = parent.lstat()
        if parent.is_symlink() or getattr(info, "st_file_attributes", 0) & 0x400:
            raise PortableDeviceError("Choose a destination without symbolic links/reparse points.")
    return target


class PhotoIntake:
    """Synchronous worker-thread API, with an injectable runner for offline tests.

    Each call has a hard native deadline (30 seconds for discovery/enumeration,
    60 for a single copy). At most 2000 objects, 16 levels, 64 devices and
    48 MB per photo are accepted. An exceeded scan is an error, not a partial list.
    Polling is bounded to 100 checks; callers explicitly restart longer monitoring.
    """

    def __init__(self, *, runner: Runner = _run, stop: threading.Event | None = None) -> None:
        self._runner = runner
        self.stop = stop if stop is not None else threading.Event()

    def _call(self, request: dict[str, object], timeout: float) -> object:
        if self.stop.is_set():
            raise PortableDeviceError("Photo intake cancelled.")
        result = self._runner(request, self.stop, timeout)
        if self.stop.is_set():
            raise PortableDeviceError("Photo intake cancelled.")
        return result

    def list_devices(self) -> tuple[Device, ...]:
        """List WPD devices without opening any of them. Never choose a default."""
        rows = self._call({"operation": "devices"}, 30)
        try:
            if not isinstance(rows, list) or len(rows) > MAX_DEVICES:
                raise ValueError
            return tuple(Device(_identifier(row["id"]), _identifier(row["name"])) for row in rows)
        except (KeyError, TypeError, ValueError) as error:
            raise PortableDeviceError("Invalid WPD device list.") from error

    def list_photos(self, device_id: str) -> tuple[Photo, ...]:
        """Existing image objects underneath a genuine WPD folder named DCIM."""
        device_id = _identifier(device_id)
        rows = self._call({"operation": "photos", "device_id": device_id}, 30)
        try:
            if not isinstance(rows, list) or len(rows) > MAX_OBJECTS:
                raise ValueError
            photos = []
            for row in rows:
                size = row["size"]
                if type(size) is not int or not 0 < size <= MAX_BYTES:
                    raise ValueError
                photos.append(
                    Photo(device_id, _identifier(row["id"]), _identifier(row["name"]), size)
                )
            if len({photo.object_id for photo in photos}) != len(photos):
                raise ValueError
            return tuple(photos)
        except (KeyError, TypeError, ValueError) as error:
            raise PortableDeviceError("Invalid WPD photo list.") from error

    def copy_photo(self, photo: Photo, target: Path) -> Path:
        """Copy one explicitly selected photo, never overwrite, delete or rename originals.

        ``target`` must be an explicit, new local filename, not a device namespace.
        Native code revalidates DCIM membership and metadata before reading.
        Failure removes only the newly created incomplete destination.
        """
        target = _local_target(target)
        if type(photo.size) is not int or not 0 < photo.size <= MAX_BYTES:
            raise PortableDeviceError("Photo exceeds the intake size limit.")
        payload = self._call(
            {
                "operation": "copy",
                "device_id": _identifier(photo.device_id),
                "object_id": _identifier(photo.object_id),
                "size": photo.size,
            },
            60,
        )
        if not isinstance(payload, str) or len(payload) > (photo.size + 2) // 3 * 4:
            raise PortableDeviceError("Invalid WPD photo data.")
        try:
            data = base64.b64decode(payload, validate=True)
        except ValueError as error:
            raise PortableDeviceError("Invalid WPD photo data.") from error
        if len(data) != photo.size:
            raise PortableDeviceError("The photo changed or disconnected during intake.")
        created = False
        try:
            with target.open("xb") as output:
                created = True
                for offset in range(0, len(data), 65536):
                    if self.stop.is_set():
                        raise PortableDeviceError("Photo intake cancelled.")
                    output.write(data[offset : offset + 65536])
                output.flush()
                os.fsync(output.fileno())
            return target
        except BaseException:
            if created:
                target.unlink(missing_ok=True)
            raise

    def monitor(
        self, device_id: str, *, checks: int = 10, interval: float = 2
    ) -> Iterator[tuple[Photo, ...]]:
        """Baseline existing photos, then yield only new objects per finite poll.

        No background thread, automatic import or native subscription is created.
        Disconnects and permission failures terminate with an explicit error.
        Reconnecting/restarting creates a new baseline; IDs are session-scoped.
        """
        import math

        if type(checks) is not int or not 1 <= checks <= 100:
            raise ValueError("Choose between 1 and 100 monitoring checks.")
        if not math.isfinite(interval) or not 1 <= interval <= 60:
            raise ValueError("Choose a polling interval between 1 and 60 seconds.")
        seen = {photo.object_id for photo in self.list_photos(device_id)}
        for _ in range(checks):
            if self.stop.wait(interval):
                raise PortableDeviceError("Photo intake cancelled.")
            photos = self.list_photos(device_id)
            new = tuple(photo for photo in photos if photo.object_id not in seen)
            seen.update(photo.object_id for photo in new)
            if len(seen) > MAX_OBJECTS:
                raise PortableDeviceError(
                    "Monitoring exceeded the object limit; restart explicitly."
                )
            yield new
