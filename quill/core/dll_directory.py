"""Start a child process without handing it the shared runtime's DLL folder.

**Found installing Quill Weather from QuillVille (2026-12-24).** The shared
runtime's PyInstaller bootloader calls ``SetDllDirectoryW`` on its
``_internal`` folder, and Windows hands that folder to every child process.
Windows PowerShell, started by an app on the runtime, then loaded the
runtime's own ``VCRUNTIME140.dll``, ``VCRUNTIME140_1.dll`` and
``MSVCP140.dll`` ahead of System32's. So when an installer replaced the
runtime, Restart Manager listed that PowerShell -- the very process waiting
for the installer to say how it went -- among the programs using its files,
and closed it. The install finished; nobody was left to hear it.

:func:`no_inherited_dll_directory` clears the setting around the one
``CreateProcess`` that starts such a helper and puts it back at once. The app's
own later imports are unaffected: Python loads its extension modules with
their own search flags, and the old value is restored before this returns.

wx-free and strict-typed; a no-op off Windows.
"""

from __future__ import annotations

import os
import threading
from collections.abc import Iterator
from contextlib import contextmanager

__all__ = ["no_inherited_dll_directory"]

_LOCK = threading.Lock()


@contextmanager
def no_inherited_dll_directory() -> Iterator[None]:
    """Within the block, a new child process inherits no DLL directory."""
    if os.name != "nt":
        yield
        return
    import ctypes

    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    with _LOCK:
        buffer = ctypes.create_unicode_buffer(32768)
        length = kernel32.GetDllDirectoryW(len(buffer), buffer)
        saved = buffer.value if length else None
        kernel32.SetDllDirectoryW(None)
        try:
            yield
        finally:
            kernel32.SetDllDirectoryW(saved)
