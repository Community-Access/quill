"""Private Windows child. TWAIN 1.9 application ABI with the installed TWAINDSM.

See TWAIN Working Group twain.h (2-byte packing). Legacy applications use
Windows movable global memory for capability containers and native transfers.
Only the child loads the DSM and vendor code. One source, one page, no UI.
"""

from __future__ import annotations

import ctypes as c
import hashlib
import io
import json
import re
import sys
from collections import Counter
from ctypes import wintypes
from typing import Any

from quill.core.error_codes import CodedError
from quill.io.scanning.twain import SWITCH

Word, Dword, Handle, Text = c.c_uint16, c.c_uint32, c.c_void_p, c.c_char * 34
CONTROL, IMAGE = 1, 2
CAPABILITY, EVENT, IDENTITY, PARENT, PENDING, STATUS, UI, NATIVE = 1, 2, 3, 4, 5, 8, 9, 260
GET, CURRENT, FIRST, NEXT, SET, RESET = 1, 2, 4, 5, 6, 7
OPEN_DSM, CLOSE_DSM, OPEN_DS, CLOSE_DS = 769, 770, 1025, 1026
ENABLE, DISABLE, PROCESS_EVENT, END_TRANSFER = 1282, 1281, 1537, 1793
READY, CLOSE_REQUEST, CLOSE_OK = 257, 258, 259
SUCCESS, FAILURE, CANCEL, DS_EVENT, OTHER_EVENT, DONE, END_LIST = 0, 1, 3, 4, 5, 6, 7
ONE_VALUE, BOOL, FIX32, UINT16, INT16 = 5, 6, 7, 4, 1
FEEDER, UNSUPPORTED = 4098, 13


class Packed(c.Structure):
    _pack_ = 2
    _layout_ = "ms"


class Version(Packed):
    _fields_ = [
        ("major", Word),
        ("minor", Word),
        ("language", Word),
        ("country", Word),
        ("info", Text),
    ]


class Identity(Packed):
    _fields_ = [
        ("id", Dword),
        ("version", Version),
        ("major", Word),
        ("minor", Word),
        ("groups", Dword),
        ("manufacturer", Text),
        ("family", Text),
        ("product", Text),
    ]

    def key(self) -> str:
        # DSM numeric identifiers are session-specific. Never store them or a list index.
        parts = [self.manufacturer, self.family, self.product, bytes(self.version)]
        return hashlib.sha256(b"\0".join(parts)).hexdigest()


class Capability(Packed):
    _fields_ = [("cap", Word), ("kind", Word), ("memory", Handle)]


class Value(Packed):
    _fields_ = [("kind", Word), ("value", Dword)]


class Interface(Packed):
    _fields_ = [("visible", Word), ("modal", Word), ("parent", Handle)]


class Event(Packed):
    _fields_ = [("event", Handle), ("message", Word)]


class Transfers(Packed):
    _fields_ = [("count", Word), ("reserved", Dword)]


class DriverError(CodedError):
    code = "QUILL-IO-SCAN-TWAIN-DRIVER"


class Stopped(DriverError):
    pass


def check(code: int) -> None:
    if code == CANCEL:
        raise Stopped
    if code != SUCCESS:
        raise DriverError


def bind(function: Any, result: type, *arguments: type) -> Any:
    function.argtypes = arguments
    function.restype = result
    return function


def image_png(data: bytes) -> bytes:
    from PIL import Image

    with Image.open(io.BytesIO(data), formats=["DIB"]) as image:
        if not 0 < image.width * image.height <= 40_000_000:
            raise DriverError
        output = io.BytesIO()
        image.convert("L").save(output, "PNG")
        return output.getvalue()


class Manager:
    def __init__(self, library: c.WinDLL) -> None:
        self.entry = bind(library.DSM_Entry, Word, Handle, Handle, Dword, Word, Word, Handle)
        self.origin = Identity(
            0,
            Version(1, 0, 13, 1, b"QUILL Scan"),
            1,
            9,
            CONTROL | IMAGE,
            b"Community Access",
            b"QUILL",
            b"QUILL Scan",
        )
        kernel = c.WinDLL("kernel32")
        self.alloc = bind(kernel.GlobalAlloc, Handle, c.c_uint, c.c_size_t)
        self.lock = bind(kernel.GlobalLock, Handle, Handle)
        self.unlock = bind(kernel.GlobalUnlock, c.c_int, Handle)
        self.free = bind(kernel.GlobalFree, Handle, Handle)
        self.size = bind(kernel.GlobalSize, c.c_size_t, Handle)
        self.user = c.WinDLL("user32")

    def call(
        self,
        source: Identity | None,
        data_type: int,
        message: int,
        data: Packed | c.c_void_p | c.Array[c.c_uint16],
        group: int = CONTROL,
    ) -> int:
        return int(
            self.entry(
                c.byref(self.origin),
                c.byref(source) if source is not None else None,
                group,
                data_type,
                message,
                c.byref(data),
            )
        )

    def run(self, key: str) -> bytes:
        create = bind(
            self.user.CreateWindowExW,
            Handle,
            Dword,
            c.c_wchar_p,
            c.c_wchar_p,
            Dword,
            c.c_int,
            c.c_int,
            c.c_int,
            c.c_int,
            Handle,
            Handle,
            Handle,
            Handle,
        )
        parent = Handle(create(0, "STATIC", "QUILL Scan", 0, 0, 0, 0, 0, None, None, None, None))
        if not parent:
            raise DriverError
        try:
            check(self.call(None, PARENT, OPEN_DSM, parent))
            try:
                return self.operation(parent, key)
            finally:
                self.call(None, PARENT, CLOSE_DSM, parent)
        finally:
            bind(self.user.DestroyWindow, c.c_int, Handle)(parent)

    def sources(self) -> list[Identity]:
        rows: list[Identity] = []
        for index in range(129):
            source = Identity()
            code = self.call(None, IDENTITY, FIRST if index == 0 else NEXT, source)
            if code == END_LIST:
                return rows
            check(code)
            if source.groups & IMAGE and source.product:
                rows.append(source)
        raise DriverError

    def operation(self, parent: c.c_void_p, key: str) -> bytes:
        sources = self.sources()
        counts = Counter(source.key() for source in sources)
        if key == "list":
            rows = [
                (
                    " ".join(
                        source.product.decode(
                            "mbcs" if sys.platform == "win32" else "ascii", "replace"
                        ).split()
                    ),
                    source.key(),
                )
                for source in sources
                if counts[source.key()] == 1
            ]
            return json.dumps({"sources": rows, "ambiguous": len(rows) != len(sources)}).encode()
        if counts[key] != 1:
            raise DriverError
        source = next(s for s in sources if s.key() == key)
        check(self.call(None, IDENTITY, OPEN_DS, source))
        try:
            if source.key() != key:
                raise DriverError
            self.configure(source)
            return self.acquire(parent, source)
        finally:
            self.call(None, IDENTITY, CLOSE_DS, source)

    def read_memory(
        self, memory: c.c_void_p | int | None, maximum: int, *, length: int | None = None
    ) -> bytes:
        if not memory:
            raise DriverError
        try:
            size = self.size(memory)
            if not 0 < size <= maximum or (length and size < length):
                raise DriverError
            pointer = self.lock(memory)
            if not pointer:
                raise DriverError
            try:
                return c.string_at(pointer, length or size)
            finally:
                self.unlock(memory)
        finally:
            self.free(memory)

    def setting(self, source: Identity, cap: int, kind: int, number: int) -> None:
        data = Value(kind, number)
        memory = self.alloc(0x42, c.sizeof(data))
        if not memory:
            raise DriverError
        try:
            pointer = self.lock(memory)
            if not pointer:
                raise DriverError
            try:
                c.memmove(pointer, c.byref(data), c.sizeof(data))
            finally:
                self.unlock(memory)
            check(self.call(source, CAPABILITY, SET, Capability(cap, ONE_VALUE, memory)))
        finally:
            self.free(memory)

    def feeder(self, source: Identity) -> bool:
        value = Capability(FEEDER, 0xFFFF, None)
        code = self.call(source, CAPABILITY, CURRENT, value)
        if code == FAILURE:
            status = (Word * 2)()
            check(self.call(source, STATUS, GET, status))
            if status[0] == UNSUPPORTED:
                return False  # source does not offer feeder selection
        check(code)
        raw = self.read_memory(value.memory, 4096, length=c.sizeof(Value))
        current = Value.from_buffer_copy(raw)
        if value.kind != ONE_VALUE or current.kind != BOOL:
            raise DriverError
        return bool(current.value & 0xFFFF)

    def configure(self, source: Identity) -> None:
        if self.feeder(source):
            self.setting(source, FEEDER, BOOL, 0)
        self.setting(source, 1, INT16, 1)  # CAP_XFERCOUNT
        self.setting(source, 259, UINT16, 0)  # ICAP_XFERMECH native
        self.setting(source, 257, UINT16, 1)  # ICAP_PIXELTYPE gray
        self.setting(source, 258, UINT16, 0)  # ICAP_UNITS inches
        for resolution in (4376, 4377):  # ICAP_XRESOLUTION, ICAP_YRESOLUTION
            self.setting(source, resolution, FIX32, 300)
        if self.feeder(source):
            raise DriverError

    def acquire(self, parent: c.c_void_p, source: Identity) -> bytes:
        ui = Interface(0, 0, parent)
        check(self.call(source, UI, ENABLE, ui))
        try:
            self.wait_ready(source)
            pending = Transfers()
            try:
                dib = Handle()
                code = self.call(source, NATIVE, GET, dib, IMAGE)
                if code != DONE:
                    if dib:
                        self.free(dib)
                    if code == CANCEL:
                        raise Stopped
                    raise DriverError
                raw = self.read_memory(dib, 160_000_000)
                check(self.call(source, PENDING, END_TRANSFER, pending))
                if pending.count:
                    raise DriverError
            except Exception:
                self.call(source, PENDING, RESET, pending)
                raise
        finally:
            self.call(source, UI, DISABLE, ui)
        return image_png(raw)

    def wait_ready(self, source: Identity) -> None:
        message = wintypes.MSG()
        while self.user.GetMessageW(c.byref(message), None, 0, 0) > 0:
            event = Event(c.addressof(message), 0)
            code = self.call(source, EVENT, PROCESS_EVENT, event)
            if code == OTHER_EVENT:
                self.user.TranslateMessage(c.byref(message))
                self.user.DispatchMessageW(c.byref(message))
            elif code != DS_EVENT:
                raise DriverError
            if event.message == READY:
                return
            if event.message in (CLOSE_REQUEST, CLOSE_OK):
                raise Stopped
        raise Stopped


def main() -> int:
    if sys.platform != "win32" or len(sys.argv) != 3 or sys.argv[1] != SWITCH:
        return 1
    key = sys.argv[2]
    if key != "list" and not re.fullmatch("[0-9a-f]{64}", key):
        return 1
    try:
        library = c.WinDLL("TWAINDSM.dll", winmode=0x800)  # LOAD_LIBRARY_SEARCH_SYSTEM32
    except OSError:
        return 2
    try:
        result = Manager(library).run(key)
        # PyInstaller's windowed bootloader has no sys.stdout. Use the handle
        # redirected by the parent; do not interpret a user-supplied output path.
        kernel = c.WinDLL("kernel32")
        handle = bind(kernel.GetStdHandle, Handle, Dword)(0xFFFFFFF5)
        write = bind(kernel.WriteFile, c.c_int, Handle, c.c_char_p, Dword, Handle, Handle)
        written = Dword()
        if not write(handle, result, len(result), c.byref(written), None) or written.value != len(
            result
        ):
            return 1
        return 0
    except Stopped:
        return 4
    except Exception:  # noqa: BLE001 - suppress driver details
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
