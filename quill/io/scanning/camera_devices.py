"""Which cameras this PC has, by name, and how to open each at its best picture size.

Windows gives an app two ways into a camera, and OpenCV numbers the cameras
separately for each:

- **Media Foundation**, the modern route, and the only one that sees some
  virtual cameras (Phone Link's "Windows Virtual Camera" among them);
- **DirectShow**, the older route, which practically every webcam still
  supports. On a Dell laptop's Integrated Webcam (2026-12-08), Media Foundation
  would not open the camera at all, from Scan or a bare script, while
  DirectShow opened it and read frames.

So each camera is listed once, by the name Windows gives it, with every way
it can be opened: its Media Foundation number and its DirectShow number,
matched by name (two identical webcams are matched in order). Scan tries the
way that last worked first, then the others, and remembers which one did. The
person picks "Integrated Webcam", never a route.

Asked for nothing, DirectShow hands over 640 by 480, a small picture that
reads poorly. :func:`open_camera` asks every camera for 1920 by 1080; the
driver gives the nearest size it has, and a camera that cannot manage the
request is opened again as it was.

The names come straight from Windows through ctypes (no comtypes or WinRT
package, neither of which is in the Scan build). Anything that goes wrong
gives an empty list, and the window falls back to "Camera 1", "Camera 2",
"Camera 3", opened both ways.

Moved here from ``quill/apps/scan_camera_devices.py`` (2026-12-09) when
Describe from Camera came to QuillBeacon and QUILL Studio (issue #2285), so the
family has one camera stack, not one per app. :class:`OpenCvCamera` is the
part they use: one opened camera handing over still pictures, for
:mod:`quill.core.camera_snapshot` to take one of with its timeouts.
"""

from __future__ import annotations

import ctypes
import logging
import sys
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

_log = logging.getLogger(__name__)

#: The size every camera is asked for; the driver gives the nearest it has.
WANT_SIZE = (1920, 1080)
#: The routes, as remembered in camera.json and as said in Check this PC.
ROUTE_NAMES = {"msmf": "Media Foundation", "dshow": "DirectShow", "any": "the default route"}
#: Shown when Windows names no camera.
GENERIC = ("Camera 1, usually the built-in or front camera", "Camera 2", "Camera 3")


@dataclass(frozen=True)
class Camera:
    """One camera: what the list says, Windows' name, and the ways to open it."""

    label: str
    ways: tuple[tuple[str, int], ...]
    name: str = ""

    @property
    def key(self) -> str:
        """How camera.json remembers it: by name, or by place for a generic row."""
        return self.name or f"#{self.ways[0][1] if self.ways else 0}"


# -- naming the cameras --------------------------------------------------------------------


def list_cameras() -> list[Camera]:
    """Every camera Windows names, Media Foundation's order first; generic rows if none."""
    if not sys.platform.startswith("win"):
        return [Camera(label, (("any", i),)) for i, label in enumerate(GENERIC)]
    mf = _safely(media_foundation_names)
    ds = _safely(directshow_names)
    return cameras_from(mf, ds)


def cameras_from(mf: list[str], ds: list[str]) -> list[Camera]:
    """Join the two routes' lists by name. Pure, so the tests can hold every case."""
    if not mf and not ds:
        return [Camera(label, (("msmf", i), ("dshow", i))) for i, label in enumerate(GENERIC)]
    cameras: list[Camera] = []
    used_ds: set[int] = set()

    def take_ds(name: str) -> int | None:
        for j, other in enumerate(ds):
            if other == name and j not in used_ds:
                used_ds.add(j)
                return j
        return None

    for i, name in enumerate(mf):
        j = take_ds(name)
        ways = (("msmf", i),) + ((("dshow", j),) if j is not None else ())
        cameras.append(Camera(name, ways, name))
    for j, name in enumerate(ds):
        if j not in used_ds:
            used_ds.add(j)
            cameras.append(Camera(name, (("dshow", j),), name))
    # Two cameras with one name: "Integrated Webcam" and "Integrated Webcam 2".
    seen: dict[str, int] = {}
    named = []
    for camera in _without_private_pearl(cameras):
        base = camera.name or "Camera"
        seen[base] = seen.get(base, 0) + 1
        label = base if seen[base] == 1 else f"{base} {seen[base]}"
        if _is_private_pearl(base):
            named.append(Camera(PEARL_NEEDS_BRIDGE, camera.ways, label))
        else:
            named.append(Camera(label, camera.ways, label))
    return named


#: Freedom Scientific's own PEARL device, which only OpenBook and JAWS may open.
#: Other programs reach the PEARL through FS's free Document Camera Driver
#: (FSCamDSBridge), which lists it as "PEARL Proxy". pagescan leaves the private
#: device out the same way (PneumaSolutions/pagescan#36).
PRIVATE_PEARL = "pearl"
PEARL_NEEDS_BRIDGE = (
    "PEARL (install Freedom Scientific's Document Camera Driver, 64-bit, to use it)"
)


def _is_private_pearl(name: str) -> bool:
    return name.strip().casefold() == PRIVATE_PEARL


def _without_private_pearl(cameras: list[Camera]) -> list[Camera]:
    """Drop the private PEARL when the bridge's PEARL is listed; otherwise keep it.

    With the bridge installed both appear, and only "PEARL Proxy" gives pictures.
    Without it the private device is the only sign of the camera, so it stays,
    labelled with what to install, rather than vanishing from the list.
    """
    bridged = any(
        "pearl" in camera.name.casefold() and not _is_private_pearl(camera.name)
        for camera in cameras
    )
    if not bridged:
        return cameras
    return [camera for camera in cameras if not _is_private_pearl(camera.name)]


def _safely(lister) -> list[str]:  # type: ignore[no-untyped-def]
    try:
        return [name or "Camera" for name in lister()]
    except Exception:  # noqa: BLE001 - no names is not a failure; the generic rows remain
        _log.debug("Could not list cameras with %s", lister.__name__, exc_info=True)
        return []


class _GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", ctypes.c_ulong),
        ("Data2", ctypes.c_ushort),
        ("Data3", ctypes.c_ushort),
        ("Data4", ctypes.c_ubyte * 8),
    ]


class _VARIANT(ctypes.Structure):
    _fields_ = [
        ("vt", ctypes.c_ushort),
        ("r1", ctypes.c_ushort),
        ("r2", ctypes.c_ushort),
        ("r3", ctypes.c_ushort),
        ("value", ctypes.c_void_p),
        ("pad", ctypes.c_void_p),
    ]


def _guid(text: str) -> _GUID:
    guid = _GUID()
    ole32 = ctypes.WinDLL("ole32")
    if ole32.CLSIDFromString(ctypes.c_wchar_p(text), ctypes.byref(guid)) != 0:
        raise OSError(f"Bad GUID {text}")
    return guid


def _method(obj: ctypes.c_void_p, index: int, *argtypes):  # type: ignore[no-untyped-def]
    """A COM method by its place in the interface's table, bound to *obj*."""
    table = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    prototype = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *argtypes)
    function = prototype(table[index])
    return lambda *args: function(obj, *args)


def _release(obj: ctypes.c_void_p) -> None:
    if obj:
        _method(obj, 2)()


class _Com:
    """COM for this thread, balanced on exit; a thread already in COM keeps its mode."""

    def __enter__(self):  # type: ignore[no-untyped-def]
        self.ole32 = ctypes.WinDLL("ole32")
        self.ole32.CoInitializeEx.restype = ctypes.c_long
        self.result = self.ole32.CoInitializeEx(None, 2)  # apartment-threaded
        return self.ole32

    def __exit__(self, *_exc) -> None:  # type: ignore[no-untyped-def]
        if self.result in (0, 1):
            self.ole32.CoUninitialize()


def directshow_names() -> list[str]:
    """DirectShow's video inputs, in the order OpenCV's CAP_DSHOW numbers them."""
    with _Com() as ole32:
        clsid_enum = _guid("{62BE5D10-60EB-11d0-BD3B-00A0C911CE86}")
        iid_enum = _guid("{29840822-5B84-11D0-BD3B-00A0C911CE86}")
        video = _guid("{860BB310-5D01-11d0-BD3B-00A0C911CE86}")
        iid_bag = _guid("{55272A00-42CB-11CE-8135-00AA004BB851}")
        devenum = ctypes.c_void_p()
        if ole32.CoCreateInstance(
            ctypes.byref(clsid_enum), None, 1, ctypes.byref(iid_enum), ctypes.byref(devenum)
        ):
            return []
        names: list[str] = []
        try:
            monikers = ctypes.c_void_p()
            create = _method(
                devenum, 3, ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p), ctypes.c_ulong
            )
            if create(ctypes.byref(video), ctypes.byref(monikers), 0) != 0 or not monikers:
                return []  # S_FALSE: no video inputs at all
            try:
                step = _method(
                    monikers,
                    3,
                    ctypes.c_ulong,
                    ctypes.POINTER(ctypes.c_void_p),
                    ctypes.POINTER(ctypes.c_ulong),
                )
                while True:
                    moniker, fetched = ctypes.c_void_p(), ctypes.c_ulong()
                    if step(1, ctypes.byref(moniker), ctypes.byref(fetched)) != 0:
                        break
                    if not fetched.value:
                        break
                    try:
                        names.append(_directshow_name(moniker, iid_bag))
                    finally:
                        _release(moniker)
            finally:
                _release(monikers)
        finally:
            _release(devenum)
        return names


def _directshow_name(moniker: ctypes.c_void_p, iid_bag: _GUID) -> str:
    bag = ctypes.c_void_p()
    bind = _method(
        moniker,
        9,  # IMoniker::BindToStorage
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.POINTER(_GUID),
        ctypes.POINTER(ctypes.c_void_p),
    )
    if bind(None, None, ctypes.byref(iid_bag), ctypes.byref(bag)) != 0 or not bag:
        return ""
    try:
        value = _VARIANT()
        read = _method(bag, 3, ctypes.c_wchar_p, ctypes.POINTER(_VARIANT), ctypes.c_void_p)
        name = ""
        if read("FriendlyName", ctypes.byref(value), None) == 0 and value.vt == 8:  # VT_BSTR
            name = ctypes.wstring_at(value.value) if value.value else ""
        ctypes.WinDLL("oleaut32").VariantClear(ctypes.byref(value))
        return name
    finally:
        _release(bag)


def media_foundation_names() -> list[str]:
    """Media Foundation's video capture devices, in the order CAP_MSMF numbers them."""
    with _Com() as ole32:
        mfplat, mf = ctypes.WinDLL("mfplat"), ctypes.WinDLL("mf")
        if mfplat.MFStartup(0x00020070, 1) != 0:  # MF_VERSION, MFSTARTUP_LITE
            return []
        try:
            source_type = _guid("{c60ac5fe-252a-478f-a0ef-bc8fa5f7cad3}")
            video = _guid("{8ac3587a-4ae7-42d8-99e0-0a6013eef90f}")
            friendly = _guid("{60d0e559-52f8-4fa2-bbce-acdb34a8ec01}")
            attributes = ctypes.c_void_p()
            if mfplat.MFCreateAttributes(ctypes.byref(attributes), 1) != 0:
                return []
            try:
                set_guid = _method(attributes, 24, ctypes.POINTER(_GUID), ctypes.POINTER(_GUID))
                if set_guid(ctypes.byref(source_type), ctypes.byref(video)) != 0:
                    return []
                devices, count = ctypes.c_void_p(), ctypes.c_uint32()
                if mf.MFEnumDeviceSources(attributes, ctypes.byref(devices), ctypes.byref(count)):
                    return []
                names: list[str] = []
                try:
                    table = ctypes.cast(devices, ctypes.POINTER(ctypes.c_void_p))
                    for i in range(count.value):
                        device = ctypes.c_void_p(table[i])
                        try:
                            names.append(_media_foundation_name(device, friendly, ole32))
                        finally:
                            _release(device)
                finally:
                    ole32.CoTaskMemFree(devices)
                return names
            finally:
                _release(attributes)
        finally:
            mfplat.MFShutdown()


def _media_foundation_name(device: ctypes.c_void_p, friendly: _GUID, ole32) -> str:  # type: ignore[no-untyped-def]
    text, length = ctypes.c_void_p(), ctypes.c_uint32()
    get = _method(
        device,
        13,  # IMFAttributes::GetAllocatedString
        ctypes.POINTER(_GUID),
        ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(ctypes.c_uint32),
    )
    if get(ctypes.byref(friendly), ctypes.byref(text), ctypes.byref(length)) != 0:
        return ""
    try:
        return ctypes.wstring_at(text.value, length.value) if text.value else ""
    finally:
        ole32.CoTaskMemFree(text)


# -- opening one -------------------------------------------------------------------------------


def ordered_ways(camera: Camera, remembered: str | None) -> tuple[tuple[str, int], ...]:
    """The camera's ways, the one that last worked first."""
    first = tuple(way for way in camera.ways if way[0] == remembered)
    return first + tuple(way for way in camera.ways if way[0] != remembered)


def open_camera(ways):  # type: ignore[no-untyped-def]
    """Open through the first of *ways* that works, at the best size it gives.

    Returns ``(capture, route)``; when nothing opens, the last attempt (unopened)
    and None, so the caller says why. A failed attempt is released before the
    next, so it never holds the camera.
    """
    import cv2

    flags = {"msmf": cv2.CAP_MSMF, "dshow": cv2.CAP_DSHOW, "any": cv2.CAP_ANY}
    capture = None
    for route, index in ways:
        if capture is not None:
            capture.release()
        capture = cv2.VideoCapture(index, flags[route])
        if not capture.isOpened():
            continue
        if _ask_for_size(capture, route, cv2):
            return capture, route
        # The camera would not give a picture at the size asked: open it as it was.
        capture.release()
        capture = cv2.VideoCapture(index, flags[route])
        if capture.isOpened():
            return capture, route
    return capture, None


def _ask_for_size(capture, route: str, cv2) -> bool:  # type: ignore[no-untyped-def]
    """Ask for WANT_SIZE (as MJPG through DirectShow, which keeps it smooth); False
    when the camera then gives no picture."""
    if route == "dshow":
        capture.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    capture.set(cv2.CAP_PROP_FRAME_WIDTH, WANT_SIZE[0])
    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, WANT_SIZE[1])
    ok, frame = capture.read()
    return bool(ok) and frame is not None


def frame_size(capture) -> tuple[int, int]:  # type: ignore[no-untyped-def]
    import cv2

    return int(capture.get(cv2.CAP_PROP_FRAME_WIDTH)), int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))


# -- when a camera will not start --------------------------------------------------------------


def camera_access() -> str:
    """Windows' camera privacy switch for desktop apps: "on", "off" or ""."""
    if not sys.platform.startswith("win"):
        return ""
    try:
        import winreg

        path = (
            r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\webcam"
        )
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
            value, _kind = winreg.QueryValueEx(key, "Value")
    except OSError:
        return ""
    return "on" if str(value).lower() == "allow" else "off"


def camera_problem(name: str, access: str) -> str:
    """The sentence for a camera that would not start."""
    if access == "off":
        return (
            "Windows is not letting desktop apps use the camera. Turn on camera access in "
            "Windows Settings, Privacy and security, Camera, under Let desktop apps access "
            "your camera."
        )
    return (
        f"{name} could not be started. It may be in use by another program, "
        "or not connected. Choose another camera, or close the other program."
    )


# -- one still picture (Describe from Camera) ----------------------------------------------------

#: JPEG quality for a still: plenty for print on mail and packaging.
STILL_QUALITY = 92


class OpenCvCamera:
    """One opened camera handing over still pictures as JPEG bytes.

    The shape :class:`quill.core.camera_snapshot.CameraHandle` asks for. The
    frame is encoded in memory and dropped; nothing is written to disk.
    """

    def __init__(self, capture: Any) -> None:
        self._capture = capture

    def still(self) -> bytes | None:
        """The camera's next picture as JPEG, or None when it gave none."""
        import cv2

        ok, frame = self._capture.read()
        if not ok or frame is None:
            return None
        done, data = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, STILL_QUALITY])
        return bytes(data.tobytes()) if done else None

    def close(self) -> None:
        self._capture.release()


def opener_for(camera: Camera, remembered: str | None = None) -> Callable[[], OpenCvCamera | None]:
    """A function that opens *camera* the way that works, or returns None."""

    def open_it() -> OpenCvCamera | None:
        capture, route = open_camera(ordered_ways(camera, remembered))
        if route is None:
            if capture is not None:
                capture.release()
            return None
        return OpenCvCamera(capture)

    return open_it
