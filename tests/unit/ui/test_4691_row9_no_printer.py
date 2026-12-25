"""#4691 row 9: Print and Print Studio on a machine with no printer.

No real printer and no ``wx.App``: the mixin only reaches wx through
``self._wx``, so a stand-in namespace plays a Windows that has no printer (a
``PrinterDC`` that is not ``IsOk`` and asserts when measured) and one that has.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.ui.main_frame_print import PrintMixin

CANCELLED, NO_ERROR, ERROR = 1, 0, 2


class _DeadDC:
    """What wx hands back with no printer: an object that cannot measure."""

    def IsOk(self) -> bool:  # noqa: N802
        return False

    def SetFont(self, _font: object) -> None:  # noqa: N802
        raise AssertionError("invalid DC")

    def GetSize(self) -> tuple[int, int]:  # noqa: N802
        raise AssertionError("invalid DC")


class _LiveDC:
    def IsOk(self) -> bool:  # noqa: N802
        return True


class _Printer:
    def __init__(self, last_error: int) -> None:
        self._last_error = last_error

    def Print(self, _parent: object, _printout: object, _prompt: bool) -> bool:  # noqa: N802
        return False

    def GetLastError(self) -> int:  # noqa: N802
        return self._last_error


class _Printout:
    destroyed = 0

    def Destroy(self) -> None:  # noqa: N802
        self.destroyed += 1


class _Host(PrintMixin):
    def __init__(self, *, dc: object, last_error: int = CANCELLED) -> None:
        def printer_dc(_data: object) -> object:
            if isinstance(dc, Exception):
                raise dc
            return dc

        self._wx = SimpleNamespace(
            PrinterDC=printer_dc,
            Printer=lambda _data: _Printer(last_error),
            PrintDialogData=lambda data: data,
            PRINTER_CANCELLED=CANCELLED,
            PRINTER_NO_ERROR=NO_ERROR,
            ICON_INFORMATION=16,
            ICON_ERROR=32,
            OK=4,
        )
        self._print_data = object()
        self.frame = object()
        self.status: list[str] = []
        self.boxes: list[tuple[str, str]] = []
        self.cues: list[bool] = []
        self.document = SimpleNamespace(name="note.md", path=None)
        self.editor = SimpleNamespace(GetValue=lambda: "one\ntwo")

    def _set_status(self, message: str) -> None:
        self.status.append(message)

    def _show_message_box(self, message: str, title: str, _style: int) -> None:
        self.boxes.append((title, message))

    def _announce(self, _message: str) -> None:
        raise AssertionError("the outcome goes through _set_status or a message box")

    def cue_printing(self, *, finished: bool) -> None:
        self.cues.append(finished)


@pytest.mark.parametrize("dc", [_DeadDC(), RuntimeError("spooler stopped")])
def test_print_studio_with_no_printer_says_so_and_opens_nothing(monkeypatch, dc) -> None:
    def no_dialog(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("Print Studio must not open without a printer")

    monkeypatch.setattr("quill.ui.print_studio_dialog.PrintStudioDialog", no_dialog)
    host = _Host(dc=dc)
    host._run_print_job = lambda _printout: pytest.fail("nothing to print")
    host.print_studio()
    [(title, message)] = host.boxes
    assert title == "Print Studio"
    assert message == PrintMixin._NO_PRINTER_MESSAGE
    assert "No printer is available" in message and "Windows Settings" in message
    assert host.status == ["No printer is available"]


def test_print_with_no_printer_is_not_reported_as_cancelled() -> None:
    # wx reports a native print dialog that could not open as CANCELLED.
    host = _Host(dc=_DeadDC(), last_error=CANCELLED)
    printout = _Printout()
    host._run_print_job(printout)
    assert host.status == [PrintMixin._NO_PRINTER_MESSAGE]
    assert host.boxes == []  # Windows has shown its own box; not a second one
    assert printout.destroyed == 1
    assert True not in host.cues  # never the "printed" cue


def test_print_cancelled_with_a_printer_still_says_cancelled() -> None:
    host = _Host(dc=_LiveDC(), last_error=CANCELLED)
    printout = _Printout()
    host._run_print_job(printout)
    assert host.status == ["Printing cancelled"]
    assert host.boxes == [] and printout.destroyed == 1


def test_print_failure_with_a_printer_still_reports_failure() -> None:
    host = _Host(dc=_LiveDC(), last_error=ERROR)
    printout = _Printout()
    host._run_print_job(printout)
    assert host.boxes == [("Print", "Printing failed.")]
    assert host.status == [] and printout.destroyed == 1
