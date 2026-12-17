"""Tests for windows_ocr.py importability without the winrt OCR packages.

H-3-platform: the winrt-* packages are a Windows-runtime-only optional
dependency.  On CI and non-Windows dev boxes they are not installed.  The module
must be importable regardless and must raise OcrUnavailableError at call time,
not at import time.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

# The winrt sub-modules windows_ocr.py imports. Patching these to None in
# sys.modules simulates the packages being absent so the import falls into the
# graceful try/except path.
_WINRT_MODS = [
    "winrt",
    "winrt.windows",
    "winrt.windows.globalization",
    "winrt.windows.graphics",
    "winrt.windows.graphics.imaging",
    "winrt.windows.media",
    "winrt.windows.media.ocr",
    "winrt.windows.storage",
]


def _without_winrt():
    # An import updates the parent package as well as sys.modules. Restore
    # both so the next OCR call and its availability probe see the same module.
    import importlib

    from quill.platform import windows

    mod_name = "quill.platform.windows.windows_ocr"
    with (
        patch.object(windows, "windows_ocr", create=True),
        patch.dict(sys.modules, dict.fromkeys(_WINRT_MODS)),
    ):
        sys.modules.pop(mod_name, None)
        return importlib.import_module(mod_name)


def test_module_imports_without_winrt() -> None:
    """H-3-platform: windows_ocr imports cleanly when the winrt packages are absent."""
    mod = _without_winrt()
    assert hasattr(mod, "recognize_with_windows_ocr")
    assert mod._WINRT_AVAILABLE is False


def test_recognize_raises_ocr_unavailable_when_winrt_missing() -> None:
    import pytest

    from quill.io.ocr import OcrUnavailableError

    mod = _without_winrt()
    with pytest.raises(OcrUnavailableError, match="winrt"):
        mod.recognize_with_windows_ocr(Path("dummy.png"), None)
