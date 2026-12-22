"""Disposable WPD child; generated installed COM type libraries, no shell paths.

Only GetDevices, Open(read-only), EnumObjects, GetValues and GetStream(STGM_READ)
are used. No mutation commands, WPD event registration or default device selection.
PROPERTYKEYs below are from the installed Windows SDK PortableDevice.h.
"""

from __future__ import annotations

import base64
import ctypes as c
import io
import json
import os
import sys
from collections import deque
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from typing import Any

from quill.io.scanning.portable_device import (
    HELPER_SWITCH,
    MAX_BYTES,
    MAX_DEVICES,
    MAX_OBJECTS,
    MAX_REQUEST,
    PortableDeviceError,
    _identifier,
)

OBJECT = "{EF6B490D-5CD8-437A-AFFC-DA8B60EE4A3C}"
CLIENT = "{204D9F0C-2292-4080-9F42-40664E70F859}"
RESOURCE = "{E81E79BE-34F0-41BF-B53F-F1A06AE87842}"
IMAGE = "{EF2107D5-A52A-4243-A26B-62D4176D7603}"
FOLDER = "{27E2E392-A111-48E0-AB0C-E17705A05F85}"
FUNCTIONAL = "{99ED0160-17FF-4C44-9D98-1D7A6F941921}"
SUFFIXES = (".jpg", ".jpeg", ".heic", ".heif", ".png", ".tif", ".tiff", ".bmp", ".webp")


def _bindings() -> tuple[Any, Any]:
    if sys.platform != "win32":
        raise PortableDeviceError("Windows WPD is unavailable on this platform.")
    import comtypes.client  # type: ignore[import-untyped]

    # The isolated process owns this setting. No persistent generated files,
    # executable cache or changes to the parent's COM apartment are needed.
    previous = comtypes.client.gen_dir
    try:
        comtypes.client.gen_dir = None
        root = os.environ["SystemRoot"]
        api = comtypes.client.GetModule(os.path.join(root, "System32", "PortableDeviceApi.dll"))
        types = comtypes.client.GetModule(os.path.join(root, "System32", "PortableDeviceTypes.dll"))
    finally:
        comtypes.client.gen_dir = previous
    return api, types


class Wpd:
    def __init__(self, api: Any, types: Any, create: Any = None, free: Any = None) -> None:
        from comtypes import GUID  # type: ignore[import-untyped]
        from comtypes.client import CreateObject  # type: ignore[import-untyped]

        self.api, self.types = api, types
        self.create = create if create is not None else CreateObject
        self.guid = GUID
        if free is None:
            ole = c.WinDLL("ole32", winmode=0x800)
            ole.CoTaskMemFree.argtypes = [c.c_void_p]
            ole.CoTaskMemFree.restype = None
            free = ole.CoTaskMemFree
        self.free = free

    def key(self, group: str, pid: int) -> Any:
        return self.api._tagpropertykey(self.guid(group), pid)

    @staticmethod
    def raw(obj: Any, interface: str, method: str, *args: Any) -> Any:
        return getattr(obj, f"_{interface}__com_{method}")(*args)

    def string(self, values: Any, key: Any) -> str:
        pointer = c.c_wchar_p()
        try:
            self.raw(
                values, "IPortableDeviceValues", "GetStringValue", c.byref(key), c.byref(pointer)
            )
            return _identifier(pointer.value)
        finally:
            self.free(c.cast(pointer, c.c_void_p))

    def devices(self) -> list[dict[str, str]]:
        manager = self.create(
            self.api.PortableDeviceManager, interface=self.api.IPortableDeviceManager
        )
        count = c.c_ulong()
        self.raw(manager, "IPortableDeviceManager", "GetDevices", None, c.byref(count))
        if count.value > MAX_DEVICES:
            raise PortableDeviceError("Windows exposes too many portable devices.")
        if not count.value:
            return []
        ids = (c.c_wchar_p * count.value)()
        capacity = count.value
        try:
            self.raw(manager, "IPortableDeviceManager", "GetDevices", ids, c.byref(count))
            if count.value > capacity:
                raise PortableDeviceError("The portable-device list changed; refresh explicitly.")
            rows = []
            for index in range(count.value):
                device_id = _identifier(ids[index])
                length = c.c_ulong(512)
                name = c.create_unicode_buffer(512)
                self.raw(
                    manager,
                    "IPortableDeviceManager",
                    "GetDeviceFriendlyName",
                    device_id,
                    name,
                    c.byref(length),
                )
                rows.append({"id": device_id, "name": name.value or "Portable device"})
            return rows
        finally:
            pointers = c.cast(ids, c.POINTER(c.c_void_p))
            for index in range(capacity):
                self.free(pointers[index])

    @contextmanager
    def opened(self, device_id: str) -> Any:
        values = self.create(
            self.types.PortableDeviceValues, interface=self.api.IPortableDeviceValues
        )
        values.SetStringValue(c.byref(self.key(CLIENT, 2)), "QUILL Scan")
        # GENERIC_READ, not the WPD default read/write access.
        values.SetUnsignedIntegerValue(c.byref(self.key(CLIENT, 9)), 0x80000000)
        device = self.create(self.api.PortableDevice, interface=self.api.IPortableDevice)
        device.Open(_identifier(device_id), values)
        try:
            yield device.Content()
        finally:
            device.Close()

    def children(self, content: Any, parent: str) -> Any:
        enumerator = content.EnumObjects(0, parent, None)
        for _ in range(MAX_OBJECTS + 1):
            pointer = c.c_wchar_p()
            fetched = c.c_ulong()
            try:
                self.raw(
                    enumerator,
                    "IEnumPortableDeviceObjectIDs",
                    "Next",
                    1,
                    c.byref(pointer),
                    c.byref(fetched),
                )
                if not fetched.value:
                    return
                if fetched.value != 1:
                    raise PortableDeviceError("Invalid Windows WPD enumeration.")
                yield _identifier(pointer.value)
            finally:
                self.free(c.cast(pointer, c.c_void_p))
        raise PortableDeviceError("DCIM enumeration exceeded the object limit.")

    def photos(self, content: Any) -> list[dict[str, Any]]:
        properties = content.Properties()
        keys = self.create(
            self.types.PortableDeviceKeyCollection,
            interface=self.api.IPortableDeviceKeyCollection,
        )
        for pid in (3, 4, 7, 11, 12):
            keys.Add(c.byref(self.key(OBJECT, pid)))
        pending = deque([("DEVICE", False, 0)])
        seen: set[str] = {"DEVICE"}
        dcim_found = False
        rows = []
        while pending:
            parent, in_dcim, depth = pending.popleft()
            for object_id in self.children(content, parent):
                if object_id in seen:
                    raise PortableDeviceError("Windows WPD returned a repeated object identifier.")
                seen.add(object_id)
                if len(seen) > MAX_OBJECTS:
                    raise PortableDeviceError("DCIM enumeration exceeded the object limit.")
                values = properties.GetValues(object_id, keys)
                if self.string(values, self.key(OBJECT, 3)) != parent:
                    raise PortableDeviceError("Windows WPD returned inconsistent folder metadata.")
                name = self.string(values, self.key(OBJECT, 4))
                kind = str(values.GetGuidValue(c.byref(self.key(OBJECT, 7)))).upper()
                if kind in (FOLDER, FUNCTIONAL):
                    dcim_found = dcim_found or name.upper() == "DCIM"
                    if depth >= 16:
                        raise PortableDeviceError(
                            "DCIM enumeration exceeded the folder-depth limit."
                        )
                    pending.append((object_id, in_dcim or name.upper() == "DCIM", depth + 1))
                elif in_dcim and kind == IMAGE:
                    filename = self.string(values, self.key(OBJECT, 12))
                    if not filename.lower().endswith(SUFFIXES):
                        continue
                    size = int(values.GetUnsignedLargeIntegerValue(c.byref(self.key(OBJECT, 11))))
                    if not 0 < size <= MAX_BYTES:
                        raise PortableDeviceError("A DCIM photo exceeds the intake size limit.")
                    rows.append({"id": object_id, "name": filename, "size": size})
        if not dcim_found:
            raise PortableDeviceError(
                "Windows exposes no DCIM folder for this device. Unlock and trust the phone, "
                "or import selected photos with Windows Photos/File Explorer to a local folder."
            )
        return rows

    def copy(self, content: Any, object_id: str, expected: int) -> str:
        if not any(
            row["id"] == object_id and row["size"] == expected for row in self.photos(content)
        ):
            raise PortableDeviceError("Selected photo is unavailable or changed; refresh the list.")
        resources = content.Transfer()
        optimal = c.c_ulong()
        stream = c.POINTER(self.api.IStream)()
        self.raw(
            resources,
            "IPortableDeviceResources",
            "GetStream",
            object_id,
            c.byref(self.key(RESOURCE, 0)),
            0,  # STGM_READ
            c.byref(optimal),
            c.byref(stream),
        )
        reader = stream.QueryInterface(self.api.ISequentialStream)
        data = bytearray()
        while True:
            amount = min(65536, expected - len(data) + 1)
            buffer = (c.c_ubyte * amount)()
            fetched = c.c_ulong()
            self.raw(
                reader,
                "ISequentialStream",
                "RemoteRead",
                buffer,
                amount,
                c.byref(fetched),
            )
            if fetched.value > amount or len(data) + fetched.value > expected:
                raise PortableDeviceError("Photo data exceeds the selected size limit.")
            if not fetched.value:
                break
            data.extend(bytes(buffer[: fetched.value]))
        if len(data) != expected:
            raise PortableDeviceError("The photo changed or disconnected during intake.")
        return base64.b64encode(data).decode("ascii")


def execute(request: dict[str, Any], backend: Any) -> object:
    operation = request.get("operation")
    if operation == "devices":
        return backend.devices()
    device_id = _identifier(request.get("device_id"))
    if operation not in ("photos", "copy"):
        raise PortableDeviceError("Unsupported WPD intake operation.")
    with backend.opened(device_id) as content:
        if operation == "photos":
            return backend.photos(content)
        size = request.get("size")
        if type(size) is not int or not 0 < size <= MAX_BYTES:
            raise PortableDeviceError("Photo exceeds the intake size limit.")
        return backend.copy(content, _identifier(request.get("object_id")), size)


def _open_pipe(std_handle: int, mode: str) -> Any:
    """Own a duplicate of an inherited pipe when pythonw has no Python std streams."""
    if sys.platform != "win32":
        raise PortableDeviceError("Windows WPD helper pipes are unavailable.")
    import msvcrt

    kernel = c.WinDLL("kernel32", winmode=0x800)
    kernel.GetStdHandle.argtypes = [c.c_ulong]
    kernel.GetStdHandle.restype = c.c_void_p
    kernel.GetFileType.argtypes = [c.c_void_p]
    kernel.GetFileType.restype = c.c_ulong
    kernel.GetCurrentProcess.restype = c.c_void_p
    kernel.DuplicateHandle.argtypes = [
        c.c_void_p,
        c.c_void_p,
        c.c_void_p,
        c.POINTER(c.c_void_p),
        c.c_ulong,
        c.c_int,
        c.c_ulong,
    ]
    kernel.DuplicateHandle.restype = c.c_int
    kernel.CloseHandle.argtypes = [c.c_void_p]
    kernel.CloseHandle.restype = c.c_int
    handle = kernel.GetStdHandle(std_handle)
    if handle in (None, 0, c.c_void_p(-1).value) or kernel.GetFileType(handle) != 3:
        raise PortableDeviceError("WPD helper requires explicit inherited stdin/stdout pipes.")
    process = kernel.GetCurrentProcess()
    duplicate = c.c_void_p()
    if not kernel.DuplicateHandle(process, handle, process, c.byref(duplicate), 0, False, 2):
        raise PortableDeviceError("WPD helper could not duplicate its inherited pipe.")
    duplicate_handle = duplicate.value
    if not duplicate_handle:
        raise PortableDeviceError("WPD helper received an invalid duplicate pipe.")
    try:
        fd = msvcrt.open_osfhandle(
            duplicate_handle, os.O_BINARY | (os.O_RDONLY if mode == "rb" else os.O_WRONLY)
        )
    except BaseException:
        kernel.CloseHandle(duplicate)
        raise
    try:
        return os.fdopen(fd, mode)
    except BaseException:
        os.close(fd)
        raise


@contextmanager
def _helper_stdio() -> Iterator[tuple[Any, Any]]:
    if sys.stdin is not None and sys.stdout is not None:
        yield sys.stdin.buffer, sys.stdout
        return
    with _open_pipe(-10, "rb") as source, _open_pipe(-11, "wb") as destination:
        with io.TextIOWrapper(destination, encoding="utf-8", newline="\n") as text:
            yield source, text


def dispatch_helper_mode(argv: Sequence[str] | None = None) -> bool:
    """Consume only the dedicated mode; caller must then exit without initializing wx."""
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] != HELPER_SWITCH:
        return False
    try:
        with _helper_stdio() as (source, destination):
            if len(args) != 1:
                destination.write(json.dumps({"error": "Invalid WPD helper arguments."}))
            elif sys.platform != "win32":
                destination.write(
                    json.dumps({"error": "Windows WPD is unavailable on this platform."})
                )
            else:
                main(source, destination)
            destination.flush()
    except (OSError, ValueError, AttributeError, PortableDeviceError):
        # No valid response pipe: exit the consumed mode, never start the GUI.
        pass
    return True


def main(source: Any = None, destination: Any = None) -> None:
    source = sys.stdin.buffer if source is None else source
    destination = sys.stdout if destination is None else destination
    try:
        payload = source.read(MAX_REQUEST + 1)
        if len(payload) > MAX_REQUEST:
            raise PortableDeviceError("WPD intake request exceeds the size limit.")
        request = json.loads(payload)
        if not isinstance(request, dict):
            raise PortableDeviceError("Invalid WPD intake request.")
        api, types = _bindings()
        reply = {"result": execute(request, Wpd(api, types))}
    except PortableDeviceError as error:
        reply = {"error": str(error)}
    except ImportError:
        reply = {"error": "Windows WPD requires the installed comtypes dependency."}
    except Exception as error:  # noqa: BLE001 - never expose driver paths or raw COM diagnostics
        result = getattr(error, "hresult", 0)
        code = result & 0xFFFFFFFF if isinstance(result, int) else 0
        if code == 0x80070005:
            message = "Windows denied photo access. Unlock the phone and allow Trust/access."
        elif code in (0x8007048F, 0x8007001F, 0x800706BA, 0x80070490):
            message = "The portable device disconnected or is unavailable. Reconnect and refresh."
        else:
            message = (
                "Windows WPD could not read this device. Unlock and trust it, then refresh. "
                "If Windows exposes no DCIM images, use Windows Photos Import or copy selected "
                "photos in File Explorer to a local folder without deleting originals."
            )
        reply = {"error": message}
    destination.write(json.dumps(reply))


if __name__ == "__main__":
    if not dispatch_helper_mode():
        raise SystemExit(2)
