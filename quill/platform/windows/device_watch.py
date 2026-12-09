"""Hear from Windows the moment an imaging device arrives or leaves (Jeff, 2026-12-08).

QUILL Scan once looked for a scanner on a timer while none was found. Windows
already knows when a device appears: ``CM_Register_Notification`` (cfgmgr32,
Windows 8 and later) calls back when an interface of a given class arrives or
is removed. Watching the still-image interface class, which every WIA scanner
driver exposes -- USB, and network scanners once Windows has installed them --
Scan does nothing at all until something changes, then searches once.

No window and no message loop: Windows calls back on one of its own thread-pool
threads, so *on_change* must hand off to the UI thread (``wx.CallAfter``) and
return. ``stop`` must never be called from inside the callback (Windows
deadlocks); the owner calls it when its window goes.

Off Windows, or when registration fails, :meth:`DeviceWatch.start` returns False
and nothing is watched; the caller keeps its other ways to look (F4, coming
back to the window).
"""

from __future__ import annotations

import ctypes
import logging
import sys
import uuid
from collections.abc import Callable
from typing import Any

__all__ = ["IMAGE_INTERFACE", "DeviceWatch"]

_log = logging.getLogger(__name__)

#: GUID_DEVINTERFACE_IMAGE: still-image devices (scanners, some cameras).
IMAGE_INTERFACE = "6bdd1fc6-810f-11d0-bec7-08002be2092f"

_FILTER_DEVICEINTERFACE = 0  # CM_NOTIFY_FILTER_TYPE_DEVICEINTERFACE
_ARRIVAL, _REMOVAL = 0, 1  # CM_NOTIFY_ACTION_DEVICEINTERFACE{ARRIVAL,REMOVAL}
_CR_SUCCESS = 0


class _Guid(ctypes.Structure):
    _fields_ = [
        ("data1", ctypes.c_ulong),
        ("data2", ctypes.c_ushort),
        ("data3", ctypes.c_ushort),
        ("data4", ctypes.c_ubyte * 8),
    ]


class _Filter(ctypes.Structure):
    """CM_NOTIFY_FILTER: four DWORDs, then a 400-byte union (WCHAR[200] is largest)."""

    _fields_ = [
        ("cbSize", ctypes.c_ulong),
        ("Flags", ctypes.c_ulong),
        ("FilterType", ctypes.c_int),
        ("Reserved", ctypes.c_ulong),
        ("ClassGuid", _Guid),
        ("_rest", ctypes.c_byte * (400 - ctypes.sizeof(_Guid))),
    ]


class DeviceWatch:
    """Call *on_change(arrived)* whenever an interface of *interface* comes or goes."""

    def __init__(self, on_change: Callable[[bool], None], interface: str = IMAGE_INTERFACE) -> None:
        self._on_change = on_change
        self._interface = interface
        self._handle: Any = None
        self._callback: Any = None  # kept alive for as long as Windows may call it

    @property
    def watching(self) -> bool:
        return self._handle is not None

    def start(self) -> bool:
        """Register; False off Windows or when Windows refuses (nothing is watched)."""
        if self._handle is not None:
            return True
        if not sys.platform.startswith("win"):
            return False
        try:
            cfgmgr = ctypes.WinDLL("cfgmgr32")
            prototype = ctypes.WINFUNCTYPE(
                ctypes.c_ulong,  # DWORD result
                ctypes.c_void_p,  # HCMNOTIFICATION
                ctypes.c_void_p,  # context
                ctypes.c_int,  # CM_NOTIFY_ACTION
                ctypes.c_void_p,  # event data
                ctypes.c_ulong,  # event data size
            )

            def called(_handle: Any, _context: Any, action: int, _data: Any, _size: int) -> int:
                if action in (_ARRIVAL, _REMOVAL):
                    try:
                        self._on_change(action == _ARRIVAL)
                    except Exception:  # noqa: BLE001 - never raise into Windows
                        _log.exception("A device change could not be handed on.")
                return 0  # ERROR_SUCCESS

            self._callback = prototype(called)
            filt = _Filter()
            filt.cbSize = ctypes.sizeof(_Filter)
            filt.FilterType = _FILTER_DEVICEINTERFACE
            filt.ClassGuid = _Guid.from_buffer_copy(uuid.UUID(self._interface).bytes_le)
            handle = ctypes.c_void_p()
            register = cfgmgr.CM_Register_Notification
            register.restype = ctypes.c_ulong
            result = register(ctypes.byref(filt), None, self._callback, ctypes.byref(handle))
        except (OSError, AttributeError, ValueError):
            _log.info("Device notifications are unavailable here.", exc_info=True)
            self._callback = None
            return False
        if result != _CR_SUCCESS or not handle.value:
            _log.info("CM_Register_Notification refused (CONFIGRET %s).", result)
            self._callback = None
            return False
        self._handle = handle
        return True

    def stop(self) -> None:
        """Unregister. Never from inside the callback."""
        handle, self._handle = self._handle, None
        if handle is None:
            return
        try:
            ctypes.WinDLL("cfgmgr32").CM_Unregister_Notification(handle)
        except (OSError, AttributeError):
            _log.info("Could not unregister device notifications.", exc_info=True)
        self._callback = None
