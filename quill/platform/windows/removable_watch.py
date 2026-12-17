"""Removable card-reader volumes only. MTP devices have no drive letter."""

from __future__ import annotations

import ctypes
import sys
from dataclasses import replace
from pathlib import Path

from quill.core.devices.vr_stream import CardInfo, StreamError, recognise
from quill.core.volume_info import probe_volume


def serial(root: Path) -> int:
    kernel = ctypes.windll.kernel32
    value = ctypes.c_uint32()
    if kernel.GetDriveTypeW(str(root)) != 2 or not kernel.GetVolumeInformationW(
        str(root), None, 0, ctypes.byref(value), None, None, None, 0
    ):
        raise OSError("The removable card is unavailable.")
    return value.value


def verify(card: CardInfo) -> None:
    if serial(card.root) != card.serial:
        raise StreamError("The card changed. Select the card again.")


def cards() -> list[CardInfo]:
    if sys.platform != "win32":
        return []
    kernel = ctypes.windll.kernel32
    mask = kernel.GetLogicalDrives()
    result = []
    for i in range(26):
        if not mask & (1 << i):
            continue
        root = Path(chr(65 + i) + ":\\")
        try:
            ident = serial(root)
            card = recognise(root)
            if card is None:
                continue
            info = probe_volume(root)
            if ident == serial(root):
                result.append(
                    replace(
                        card,
                        serial=ident,
                        label=card.label or info.label,
                        free=info.free,
                        filesystem=info.file_system,
                    )
                )
        except OSError:
            continue
    return result


def arrivals(previous: list[CardInfo], current: list[CardInfo]) -> list[CardInfo]:
    seen = {(c.root, c.serial) for c in previous}
    return [c for c in current if (c.root, c.serial) not in seen]


def eject(card: CardInfo) -> str:
    """The Shell verb is asynchronous. Only Windows can confirm safe removal."""
    import pythoncom
    import win32com.client

    pythoncom.CoInitialize()
    try:
        drive = (
            win32com.client.Dispatch("Shell.Application").NameSpace(17).ParseName(card.root.drive)
        )
        verify(card)
        drive.InvokeVerb("Eject")
    finally:
        pythoncom.CoUninitialize()
    return (
        "Eject requested. Wait for Windows to confirm safe removal. "
        "If it does not, use Safely Remove Hardware."
    )
