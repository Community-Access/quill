"""Give a RichEdit window the UI Automation name its MSAA name already has.

A plain EDIT control, list or combo box reaches UI Automation through the MSAA
proxy, so the ``accName`` QUILL sets (``SetAccessibleName``, or a
``wx.Accessible``; see :mod:`quill.ui.spoken_name`) is the name Narrator and
any UIA client reads too. RichEdit (``RICHEDIT50W``: every ``wx.TE_RICH2``
field, which includes each ``reading_field(rich=True)``) is different: it has
a native UIA provider, which ignores ``accName`` and names itself "RichEdit
Control". The nightly UIA suite found it on the F1 help window's body, which
is ``Help text`` to NVDA and JAWS and "RichEdit Control" to Narrator.

Dynamic Annotation fixes it at the window: ``IAccPropServices`` sets the UIA
Name property on the HWND, and UI Automation answers with it ahead of the
native provider's own. Best effort and never raises: a name that does not
reach UIA must not stop a window from opening. Windows only; a no-op elsewhere.
"""

from __future__ import annotations

import logging
import sys
from typing import Any

_log = logging.getLogger(__name__)

#: UI Automation's Name property (``Name_Property_GUID``, UIAutomationClient.h).
_UIA_NAME_PROPERTY = "{C3A6921B-4A99-44F1-BCA6-61187052C431}"
#: OBJID_CLIENT (-4), as the unsigned DWORD the interface declares.
_OBJID_CLIENT = 0xFFFFFFFC
_CHILDID_SELF = 0

#: The ``IAccPropServices`` object once made; ``False`` once known unavailable.
_SERVICES: Any = None


def _services() -> Any:
    global _SERVICES
    if _SERVICES is None:
        try:
            import comtypes.client

            oleacc = comtypes.client.GetModule("oleacc.dll")
            _SERVICES = comtypes.client.CreateObject(
                oleacc.CAccPropServices, interface=oleacc.IAccPropServices
            )
        except Exception as exc:  # noqa: BLE001 - no annotation, no harm
            _log.debug("IAccPropServices unavailable: %s", exc)
            _SERVICES = False
    return _SERVICES or None


def set_uia_name(hwnd: int, name: str) -> bool:
    """Annotate *hwnd*'s UIA Name as *name*. True when the annotation took."""
    if sys.platform != "win32" or not hwnd or not name:
        return False
    services = _services()
    if services is None:
        return False
    try:
        from comtypes import GUID

        services.SetHwndPropStr(
            int(hwnd), _OBJID_CLIENT, _CHILDID_SELF, GUID(_UIA_NAME_PROPERTY), name
        )
    except Exception as exc:  # noqa: BLE001 - never block a window over a name
        _log.debug("UIA name annotation failed for hwnd %s: %s", hwnd, exc)
        return False
    return True


def clear_uia_name(hwnd: int) -> None:
    """Remove the annotation from *hwnd* (call as the window goes)."""
    services = _services() if sys.platform == "win32" and hwnd else None
    if services is None:
        return
    try:
        import ctypes

        from comtypes import GUID

        props = ctypes.pointer(GUID(_UIA_NAME_PROPERTY))
        services.ClearHwndProps(int(hwnd), _OBJID_CLIENT, _CHILDID_SELF, props, 1)
    except Exception:  # noqa: BLE001 - the window is going anyway
        pass


__all__ = ["clear_uia_name", "set_uia_name"]
