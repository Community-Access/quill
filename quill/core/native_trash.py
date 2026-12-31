"""User-invoked recoverable local-file removal, never permanent cleanup.

The Windows shell's old FOF_ALLOWUNDO means "if possible", not "recycle".
Use the Windows 8+ IFileOperation recycle flag instead, and refuse
remote/removable volumes and reparse points. On macOS, NSFileManager has an
explicit Trash API. Unsupported systems fail closed. No fallback to unlink.
"""

from __future__ import annotations

import os
import stat
import sys
from pathlib import Path
from typing import Any


def trash_name() -> str:
    return "Trash" if sys.platform == "darwin" else "Recycle Bin"


def _checked_file(path: Path) -> Path:
    # Do not resolve symlinks: that would silently retarget the requested file.
    path = Path(os.path.abspath(path))
    for component in (path, *path.parents):
        info = component.lstat()
        if stat.S_ISLNK(info.st_mode) or (
            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise OSError("Links and reparse points cannot be moved to Trash here")
    if not stat.S_ISREG(path.lstat().st_mode):
        raise OSError("Only ordinary local files can be moved to Trash here")
    return path


def _windows_fixed_drive(path: Path) -> bool:
    import win32file  # type: ignore[import-untyped]

    return bool(path.drive and win32file.GetDriveType(path.anchor) == 3)  # DRIVE_FIXED


def _trash_windows(path: Path) -> None:
    # pywin32 is already in the Windows UI runtime.
    import pythoncom  # type: ignore[import-untyped]
    import winerror  # type: ignore[import-untyped]
    from win32com.server.exception import COMException  # type: ignore[import-untyped]
    from win32com.server.policy import DesignatedWrapPolicy  # type: ignore[import-untyped]
    from win32com.shell import shell, shellcon  # type: ignore[import-untyped]

    class RecycleOnly(DesignatedWrapPolicy):
        """Abort before a Shell delete that will not be recycled."""

        _com_interfaces_ = [shell.IID_IFileOperationProgressSink]
        _public_methods_ = [
            "PreDeleteItem",
            "PostDeleteItem",
            "StartOperations",
            "FinishOperations",
            "UpdateProgress",
            "ResetTimer",
            "PauseTimer",
            "ResumeTimer",
        ]

        def __init__(self) -> None:
            DesignatedWrapPolicy._wrap_(self, self)
            self.recycled = False

        def StartOperations(self) -> None:
            pass

        def FinishOperations(self, result: int) -> None:
            pass

        def UpdateProgress(self, total: int, done: int) -> None:
            pass

        def ResetTimer(self) -> None:
            pass

        def PauseTimer(self) -> None:
            pass

        def ResumeTimer(self) -> None:
            pass

        def PreDeleteItem(self, flags: int, item: Any) -> None:
            try:
                selected = _checked_file(Path(item.GetDisplayName(0x80058000)))
                same_file = selected == path and os.path.samestat(identity, selected.lstat())
            except (OSError, ValueError):
                same_file = False
            if not same_file or not flags & shellcon.TSF_DELETE_RECYCLE_IF_POSSIBLE:
                # pywin32 ignores a returned HRESULT; raising stops the action.
                raise COMException(hresult=winerror.E_ABORT)

        def PostDeleteItem(
            self, flags: int, item: object, result: int, recycled_item: object
        ) -> None:
            self.recycled = result >= 0 and not result & 0x80000000 and recycled_item is not None

    if not _windows_fixed_drive(path):
        raise OSError("The Recycle Bin is unavailable for this drive")
    identity = path.lstat()
    pythoncom.CoInitialize()
    try:
        operation = pythoncom.CoCreateInstance(
            shell.CLSID_FileOperation,
            None,
            pythoncom.CLSCTX_ALL,
            shell.IID_IFileOperation,
        )
        # FOFX_RECYCLEONDELETE, FOFX_ADDUNDORECORD, FOFX_EARLYFAILURE,
        # FOF_NOERRORUI, FOF_SILENT. Do not use FOF_NOCONFIRMATION (which
        # answers Yes to All) or any legacy shell fallback.
        operation.SetOperationFlags(0x00080000 | 0x20000000 | 0x00100000 | 0x0400 | 0x0004 | 0x2000)
        item = shell.SHCreateItemFromParsingName(str(path), None, shell.IID_IShellItem)
        guard = RecycleOnly()
        sink = pythoncom.WrapObject(guard, shell.IID_IFileOperationProgressSink)
        operation.DeleteItem(item, sink)
        result = operation.PerformOperations()
        if result or operation.GetAnyOperationsAborted() or not guard.recycled:
            raise OSError("The Recycle Bin operation was cancelled")
    finally:
        pythoncom.CoUninitialize()


def _trash_mac(path: Path) -> None:
    from Foundation import NSURL, NSFileManager  # type: ignore[import-not-found]

    url = NSURL.fileURLWithPath_(str(path))
    ok, _resulting_url, _error = (
        NSFileManager.defaultManager().trashItemAtURL_resultingItemURL_error_(url, None, None)
    )
    if not ok:
        raise OSError("The Trash operation was refused by macOS")


def move_to_trash(path: Path) -> None:
    """Move a confirmed ordinary file into native Trash, or raise OSError.

    Callers must confirm user intent and update references only on success.
    Existing internal retention/cache cleanup should not use this function.
    """
    path = _checked_file(path)
    try:
        if sys.platform == "win32":
            _trash_windows(path)
        elif sys.platform == "darwin":
            _trash_mac(path)
        else:
            raise OSError("Native Trash is not supported on this platform")
    except Exception as error:  # noqa: BLE001 - native COM and Cocoa exception boundary
        # Native bridge errors are not uniformly OSError (COM, Objective-C).
        raise OSError(f"Could not move file to {trash_name()}: {error}") from error
    if os.path.lexists(path):
        raise OSError(f"The file is still in place; {trash_name()} did not move it")
