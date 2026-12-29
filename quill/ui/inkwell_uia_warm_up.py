"""Make the first system-wide expansion as quick as the rest.

Moved out of :mod:`quill.ui.inkwell_expansion` under GATE-11 when the
expansion service gained its outcome sounds; re-exported from there.
"""

from __future__ import annotations

import logging

logger = logging.getLogger("quill.ui.inkwell_expansion")


def warm_up_ui_automation() -> None:
    """Make the first expansion as quick as the rest. Any thread but the UI's.

    The first expansion after start used to pay about two seconds while
    comtypes generated its UI Automation wrappers on the expansion worker
    ("Generating comtypes.gen.UIAutomationClient"). Doing it once in the
    background, the same way :func:`quill.platform.windows.text_target.
    uia_focus_is_editable` creates its client, leaves the wrappers generated
    and imported for every later caller. Never raises: a machine without UI
    Automation simply expands without it, as before.
    """
    try:
        import comtypes
        import comtypes.client
    except Exception:  # noqa: BLE001 - optional Windows dependency
        logger.info("UI Automation warm-up skipped: comtypes is not available")
        return
    initialized = False
    try:
        comtypes.CoInitializeEx(comtypes.COINIT_MULTITHREADED)
        initialized = True
    except Exception:  # noqa: BLE001 - already initialised differently is fine
        pass
    try:
        uia = comtypes.client.GetModule("UIAutomationCore.dll")
        comtypes.client.CreateObject(
            "{ff48dba4-60ef-4201-aa87-54103eef594e}",  # CUIAutomation
            interface=uia.IUIAutomation,
        )
        logger.info("UI Automation warmed up for expansion")
    except Exception:  # noqa: BLE001 - warm-up is an optimisation, never a failure
        logger.info("UI Automation warm-up failed", exc_info=True)
    finally:
        if initialized:
            try:
                comtypes.CoUninitialize()
            except Exception:  # noqa: BLE001
                pass
