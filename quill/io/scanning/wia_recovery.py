"""Second opinion on PageScan's WIA list: no scanner hidden as somebody else's twin.

PageScan 0.1.0 and 0.1.1 lists a network scanner once when Windows installs it
twice, through the eSCL class driver and through WSD or a vendor WIA driver. To
pair the two it reads each WIA device's container ID from the registry, taking
the number at the end of the WIA device ID (``{6BDD1FC6-...}\\0000``) as the
device's driver key. Windows does not number the two the same way, so on a
machine with a USB scanner beside a network one the containers can be swapped
(issue #4423): the USB scanner is hidden as "the same scanner as" the eSCL
device, and the network scanner's WSD entry is listed beside its eSCL entry.

The cure here asks Windows itself, through WIA Automation, which scanners exist,
and reconciles that answer with PageScan's, by rules that do not depend on the
broken mapping:

* A WIA scanner PageScan left out comes back, unless its name says it is the
  twin of one already listed: the same model name, or a ``[hex]`` network
  address that ends the ID of a listed eSCL device. Hiding a scanner is worse
  than listing one twice: a duplicate row costs a keypress, a missing one costs
  the scanner.
* A listed non-eSCL entry whose ``[hex]`` network address ends a listed eSCL
  device's ID, under the same model name, is that network scanner's second
  entry, and is dropped -- which is what PageScan meant to do.

Scanning is unaffected: PageScan scans by device ID and source, and the restored
row asks for the ``flatbed`` source by name, which PageScan accepts.

Every failure here is silent and changes nothing: this is a correction laid on
an answer that already exists, never a reason for that answer to fail.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Iterable, Sequence

#: WIA's ScannerDeviceType (WiaDeviceType in wiaaut.dll).
_SCANNER = 1
#: A WSD or vendor network entry ends its name with the device's address.
_ADDRESS = re.compile(r"\s*\[([0-9a-f]{12})\]\s*$", re.IGNORECASE)
#: The source PageScan answers to by name (``pagescan.start_scan`` docstring).
FLATBED_SOURCE = "flatbed"

Device = tuple[str, str]  # (device ID, name)


def _address(name: str) -> str:
    match = _ADDRESS.search(name)
    return match.group(1).casefold() if match else ""


def _model(name: str) -> str:
    return _ADDRESS.sub("", name).strip().casefold()


def _is_escl(device_id: str) -> bool:
    return device_id.casefold().startswith("swd\\escl\\")


def _escl_twin(device: Device, escl: Sequence[Device]) -> bool:
    """True when *device*'s address ends a listed eSCL ID under the same model."""
    address = _address(device[1])
    if not address:
        return False
    model = _model(device[1])
    return any(
        other[0].casefold().replace("-", "").endswith(address) and _model(other[1]) == model
        for other in escl
    )


def reconcile(listed: Sequence[Device], present: Iterable[Device]) -> tuple[set[str], list[Device]]:
    """What to drop from PageScan's list, and which scanners to add back.

    *listed* is PageScan's answer; *present* is every WIA scanner Windows knows.
    Returns ``(drop, restore)``: device IDs (casefolded) to leave out, and
    ``(device ID, name)`` pairs PageScan hid that are not anybody's twin.
    """
    escl = [device for device in listed if _is_escl(device[0])]
    drop = {
        device[0].casefold()
        for device in listed
        if not _is_escl(device[0]) and _escl_twin(device, escl)
    }
    known = {device[0].casefold() for device in listed}
    models = {_model(device[1]) for device in listed}
    restore: list[Device] = []
    for device_id, name in present:
        key = device_id.casefold()
        if not device_id or key in known:
            continue
        known.add(key)
        if _escl_twin((device_id, name), escl) or _model(name) in models:
            continue  # PageScan was right: the same scanner, seen twice
        restore.append((device_id, name.strip() or "Scanner"))
    return drop, restore


def wia_scanners() -> list[Device]:
    """Every scanner WIA Automation lists, as ``(device ID, name)``. Never raises.

    Run on a worker thread: COM is initialised here for this thread and released
    again, so the caller's apartment is never changed.
    """
    if sys.platform != "win32":
        return []
    import ctypes

    ole32 = ctypes.WinDLL("ole32")
    ole32.CoInitializeEx.restype = ctypes.c_long
    initialised = ole32.CoInitializeEx(None, 2) in (0, 1)  # S_OK or S_FALSE: ours to release
    try:
        # Every COM reference lives and dies inside _enumerate, so none is
        # released after this thread's apartment has been closed below.
        return _enumerate()
    except Exception:  # noqa: BLE001 - no WIA Automation: PageScan's answer stands
        return []
    finally:
        if initialised:
            ole32.CoUninitialize()


def _enumerate() -> list[Device]:
    from quill.platform.windows.comtypes_setup import ensure_comtypes_gen_dir_redirected

    ensure_comtypes_gen_dir_redirected()
    import comtypes.client  # type: ignore[import-untyped]

    manager = comtypes.client.CreateObject("WIA.DeviceManager", dynamic=True)
    infos = manager.DeviceInfos
    found: list[Device] = []
    for index in range(1, int(infos.Count) + 1):
        try:
            info = infos.Item(index)
            if int(info.Type) != _SCANNER:
                continue
            found.append((str(info.DeviceID), str(info.Properties.Item("Name").Value)))
        except Exception:  # noqa: BLE001 - one unreadable device never hides the rest
            continue
    return found
