"""The subclass trampoline outlives every message that can still be inside it.

:mod:`quill.ui.richedit_line_fix` puts a ``comctl32`` window subclass in the
editor's message loop so a screen reader's cross-process ``SendMessage`` gets
the corrected caret line. That is the point of it -- and it is also what makes
the callback's lifetime load-bearing in a way a pure-Python object's never is.
Free the trampoline while the window still points at it and the next message
lands in released memory: the process dies, mid-edit, with an access violation
inside ``DefSubclassProc``.

Which is what happened. QUILL crashed repeatedly in the nightly UIA run --
``access violation reading 0xFFFFFFFFFFFFFFFF``, then writing ``0x0`` -- and it
surfaced as two UI-automation tests failing to find the main window, so it read
as a flaky robot rather than as a crash.

Two defects, both here:

* ``remove_final_line_fix`` popped the callback out of the registry **before**
  calling ``RemoveWindowSubclass``, so a failure or an exception there left the
  window pointing at a trampoline nothing referenced.
* Removal was driven by ``EVT_WINDOW_DESTROY``, which wx sends while the HWND
  is still alive and still receiving messages. ``WM_NCDESTROY`` is the
  documented moment, and the only one after which nothing further can arrive.

These tests are pure bookkeeping -- a stub stands in for ``comctl32`` -- because
the bookkeeping is the bug. They run everywhere, including the Linux and macOS
runners where the real subclass never installs at all.
"""

from __future__ import annotations

import subprocess
import sys

import pytest

from quill.ui import richedit_line_fix as fix


class _StubComctl:
    """Enough of comctl32 to watch the registry, and to fail on demand."""

    def __init__(self, *, remove_raises: bool = False, remove_returns: bool = True) -> None:
        self.removed: list[tuple[int, int]] = []
        self._remove_raises = remove_raises
        self._remove_returns = remove_returns

    def SetWindowSubclass(self, hwnd, callback, subclass_id, ref):  # noqa: N802,ANN001
        return True

    def RemoveWindowSubclass(self, hwnd, callback, subclass_id):  # noqa: N802,ANN001
        if self._remove_raises:
            raise OSError("exception: access violation reading 0xFFFFFFFFFFFFFFFF")
        self.removed.append((hwnd.value if hasattr(hwnd, "value") else hwnd, subclass_id))
        return self._remove_returns

    def DefSubclassProc(self, hwnd, msg, wparam, lparam):  # noqa: N802,ANN001
        return 0


@pytest.fixture
def registry(monkeypatch):
    """A clean registry and a stub comctl32, restored afterwards."""

    def _install(**kwargs):
        stub = _StubComctl(**kwargs)
        monkeypatch.setattr(fix, "_comctl32", stub)
        monkeypatch.setattr(fix, "_AVAILABLE", True)
        monkeypatch.setattr(fix, "_INSTALLED", {})
        monkeypatch.setattr(fix, "_RETIRED", [])
        return stub

    return _install


def test_a_removed_callback_is_retired_not_released(registry) -> None:
    """The trampoline must still exist after the subclass comes off."""
    stub = registry()
    sentinel = object()
    fix._INSTALLED[4242] = sentinel

    assert fix.remove_final_line_fix(4242) is True
    assert stub.removed == [(4242, fix._SUBCLASS_ID)]
    assert 4242 not in fix._INSTALLED, "the hwnd is no longer installed"
    assert sentinel in fix._RETIRED, (
        "the callback was dropped instead of retired; a cross-process "
        "SendMessage still inside it would land in freed memory"
    )


def test_a_failed_removal_still_keeps_the_callback_alive(registry) -> None:
    """The case the old order got exactly backwards.

    It popped first and removed second, so a raising ``RemoveWindowSubclass``
    left the window pointing at a trampoline with no reference anywhere.

    Note what this asserts about the registry, because an earlier version of
    this test asserted the opposite and was wrong: a removal that *raised* has
    not detached anything, so the window still carries our subclass and must
    stay recorded. Forgetting it would let the next install add a second entry
    under the same id with a different procedure pointer.
    """
    registry(remove_raises=True)
    sentinel = object()
    fix._INSTALLED[99] = sentinel

    assert fix.remove_final_line_fix(99) is False
    assert fix._INSTALLED.get(99) is sentinel, "a raising removal must not forget the window"
    assert sentinel in fix._RETIRED, "a failed removal must never release the callback"


def test_a_refused_removal_still_keeps_the_callback_alive(registry) -> None:
    """``RemoveWindowSubclass`` returning FALSE is the same hazard, quietly."""
    registry(remove_returns=False)
    sentinel = object()
    fix._INSTALLED[7] = sentinel

    fix.remove_final_line_fix(7)
    assert sentinel in fix._RETIRED


def test_removing_twice_is_harmless(registry) -> None:
    stub = registry()
    fix._INSTALLED[5] = object()

    assert fix.remove_final_line_fix(5) is True
    assert fix.remove_final_line_fix(5) is False
    assert len(stub.removed) == 1, "the second call must not touch the window again"


def test_an_unknown_hwnd_is_not_an_error(registry) -> None:
    registry()
    assert fix.remove_final_line_fix(0) is False
    assert fix.remove_final_line_fix(12345) is False


def test_is_installed_tracks_the_registry(registry) -> None:
    registry()
    fix._INSTALLED[31] = object()
    assert fix.is_installed(31) is True
    fix.remove_final_line_fix(31)
    assert fix.is_installed(31) is False


def test_the_procedure_detaches_on_wm_ncdestroy() -> None:
    """The message the subclass must come off at, and the one it must not.

    ``WM_NCDESTROY`` is 0x0082. If this constant ever drifts, removal stops
    happening at the documented moment and the crash comes back.
    """
    assert fix._WM_NCDESTROY == 0x0082
    assert fix._WM_NCDESTROY not in fix._WATCHED, (
        "WM_NCDESTROY must pass through to DefSubclassProc after detaching, "
        "not be answered as one of the four questions"
    )


class _FaultingComctl(_StubComctl):
    """A chain that faults the way comctl32 did, once, then behaves."""

    def __init__(self) -> None:
        super().__init__()
        self.def_calls = 0

    def DefSubclassProc(self, hwnd, msg, wparam, lparam):  # noqa: N802,ANN001
        self.def_calls += 1
        raise OSError("exception: access violation reading 0x0000000000000077")


def test_a_faulting_chain_detaches_instead_of_crashing(registry, monkeypatch, caplog) -> None:
    """The guard that actually stops the editor dying.

    The lifetime rules made the fault rarer -- four in a run became one -- and
    rarer is not fixed: one crash loses the document just as thoroughly. A
    fault now costs the correction on that control and nothing else.
    """
    stub = registry()
    monkeypatch.setattr(fix, "_comctl32", _FaultingComctl())
    monkeypatch.setattr(fix, "_FAULTED", set())
    fix._INSTALLED[808] = object()

    with caplog.at_level("WARNING"):
        fix._fault_detach(808)

    assert 808 in fix._FAULTED, "a window that faulted must be remembered"
    assert 808 not in fix._INSTALLED or fix._INSTALLED.get(808) is None
    assert stub is not None


def test_a_faulted_window_is_never_reinstalled(registry, monkeypatch) -> None:
    """Putting ourselves back into a chain that misbehaved invites it again."""
    registry()
    monkeypatch.setattr(fix, "_FAULTED", {4242})

    class _Surface:
        def GetHandle(self):  # noqa: N802
            return 4242

    assert fix.install_final_line_fix(_Surface()) is False


def test_the_entry_survives_a_removal_that_did_not_take(registry) -> None:
    """A window still carrying our subclass must stay recorded.

    Otherwise the next install adds a *second* entry under the same id with a
    different procedure pointer -- two links in one chain, one of them retired.
    """
    registry(remove_returns=False)
    sentinel = object()
    fix._INSTALLED[55] = sentinel

    assert fix.remove_final_line_fix(55) is False
    assert fix._INSTALLED.get(55) is sentinel, "a failed removal must not forget the window"
    assert sentinel in fix._RETIRED


# --- a COM refusal is not a fault -------------------------------------------
#
# 0x8001010D (RPC_E_CANTCALLOUT_ININPUTSYNCCALL) was traced to a hook another
# product injects into every GUI process: it detours CoCreateInstance and calls
# out from inside a screen reader's cross-process WM_GETOBJECT, and COM refuses.
# The refusal is about that moment, not about the chain, so it must never cost
# the user the final-empty-line correction for the rest of the session.

_RPC_E_CANTCALLOUT_ININPUTSYNCCALL = 0x8001010D
_RPC_E_WRONG_THREAD = 0x8001010E
_WM_GETOBJECT = 0x003D
_UIA_ROOT_OBJECT_ID = -25


def _seh(code: int) -> OSError:
    """The ``OSError`` ctypes raises for an unknown structured exception.

    ctypes passes the code through ``PyErr_SetFromWindowsErr``, so ``winerror``
    is the code as a *signed* 32-bit value. Built by hand so the shape holds on
    the Linux and macOS runners too, where ``OSError`` has no ``winerror``.
    """
    signed = code - (1 << 32) if code & 0x80000000 else code
    exc = OSError(22, f"[WinError {signed}] structured exception")
    exc.winerror = signed  # type: ignore[attr-defined]
    return exc


class _RefusingComctl(_StubComctl):
    """A chain whose next link raises ``exc`` from ``DefSubclassProc``."""

    def __init__(self, exc: BaseException) -> None:
        super().__init__()
        self._exc = exc
        self.def_calls = 0

    def DefSubclassProc(self, hwnd, msg, wparam, lparam):  # noqa: N802,ANN001
        self.def_calls += 1
        raise self._exc


def _installed_proc(monkeypatch, stub, hwnd: int):
    """Install against ``stub`` and hand back the Python window procedure."""
    monkeypatch.setattr(fix, "_comctl32", stub)
    monkeypatch.setattr(fix, "_AVAILABLE", True)
    monkeypatch.setattr(fix, "_INSTALLED", {})
    monkeypatch.setattr(fix, "_RETIRED", [])
    monkeypatch.setattr(fix, "_FAULTED", set())
    monkeypatch.setattr(fix, "_user32", None)
    monkeypatch.setattr(fix, "_SUBCLASSPROC", lambda proc: proc)  # keep the Python callable

    class _Surface:
        def GetHandle(self):  # noqa: N802
            return hwnd

    assert fix.install_final_line_fix(_Surface()) is True
    return fix._INSTALLED[hwnd]


def test_an_input_sync_com_refusal_keeps_the_correction(monkeypatch, caplog) -> None:
    """The regression: a transient refusal used to detach for good."""
    stub = _RefusingComctl(_seh(_RPC_E_CANTCALLOUT_ININPUTSYNCCALL))
    proc = _installed_proc(monkeypatch, stub, 9001)

    with caplog.at_level("WARNING", logger=fix.__name__):
        answer = proc(9001, _WM_GETOBJECT, 0, _UIA_ROOT_OBJECT_ID, fix._SUBCLASS_ID, 0)

    assert answer == 0, "an unanswered WM_GETOBJECT is 0: use the default object"
    assert stub.def_calls == 1
    assert fix.is_installed(9001), "a COM refusal must not take the correction off"
    assert 9001 not in fix._FAULTED, "nor bar it from coming back"
    assert stub.removed == []
    assert not [r for r in caplog.records if "faulted" in r.getMessage()], (
        "a refusal is not a fault and must not be reported as one"
    )


def test_a_genuine_fault_still_detaches(monkeypatch, caplog) -> None:
    """An access violation arrives with no ``winerror`` and still costs the control."""
    stub = _RefusingComctl(OSError("exception: access violation reading 0x0000000000000077"))
    proc = _installed_proc(monkeypatch, stub, 9002)

    with caplog.at_level("WARNING", logger=fix.__name__):
        assert proc(9002, _WM_GETOBJECT, 0, _UIA_ROOT_OBJECT_ID, fix._SUBCLASS_ID, 0) == 0

    assert 9002 in fix._FAULTED
    assert not fix.is_installed(9002)
    assert any("faulted" in r.getMessage() for r in caplog.records)


def test_wrong_thread_is_treated_as_a_fault(monkeypatch) -> None:
    """RPC_E_WRONG_THREAD fails the same way on every retry, so it is not transient."""
    stub = _RefusingComctl(_seh(_RPC_E_WRONG_THREAD))
    proc = _installed_proc(monkeypatch, stub, 9003)

    proc(9003, _WM_GETOBJECT, 0, _UIA_ROOT_OBJECT_ID, fix._SUBCLASS_ID, 0)

    assert 9003 in fix._FAULTED
    assert not fix.is_installed(9003)


def test_the_transient_set_is_exactly_the_cant_call_out_family() -> None:
    """A new code here is a deliberate decision, not a widening by accident."""
    assert fix._TRANSIENT_COM_REFUSALS == frozenset({0x80010004, 0x80010005, 0x8001010D})
    assert _RPC_E_WRONG_THREAD not in fix._TRANSIENT_COM_REFUSALS


@pytest.mark.skipif(sys.platform != "win32", reason="ctypes turns SEH into OSError only on Windows")
def test_the_classifier_matches_what_ctypes_really_raises() -> None:
    """Raise the real structured exceptions through ctypes and classify the result.

    In a child process with faulthandler off, so the deliberate exceptions do not
    print "Windows fatal exception" into this run's output.
    """
    probe = (
        "import ctypes\n"
        "for code in (0x8001010D, 0x8001010E, 0xC0000005):\n"
        "    try:\n"
        "        if code == 0xC0000005:\n"
        "            ctypes.string_at(0x77, 1)\n"
        "        else:\n"
        "            ctypes.windll.kernel32.RaiseException(code, 0, 0, None)\n"
        "    except OSError as exc:\n"
        "        print(exc.winerror)\n"
    )
    done = subprocess.run(
        [sys.executable, "-I", "-X", "faulthandler=0", "-c", probe],
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    values = done.stdout.split()
    assert len(values) == 3, done.stdout + done.stderr

    def classify(raw: str) -> bool:
        exc = OSError("from ctypes")
        exc.winerror = None if raw == "None" else int(raw)  # type: ignore[attr-defined]
        return fix._is_transient_refusal(exc)

    assert classify(values[0]) is True, "RPC_E_CANTCALLOUT_ININPUTSYNCCALL is a refusal"
    assert classify(values[1]) is False, "RPC_E_WRONG_THREAD is not"
    assert classify(values[2]) is False, "an access violation is a fault"


# --- EM_POSFROMCHAR in the EDIT control's form ------------------------------


class _PositionComctl(_StubComctl):
    """Records what reaches the control, and answers the Rich Edit form."""

    def __init__(self) -> None:
        super().__init__()
        self.calls: list[tuple[int, int, int]] = []

    def DefSubclassProc(self, hwnd, msg, wparam, lparam):  # noqa: N802,ANN001
        self.calls.append((msg, wparam, lparam))
        if msg == 0x00D6 and wparam >= 0x10000:
            import ctypes

            point = (ctypes.c_long * 2).from_address(wparam)
            point[0], point[1] = 91, -30  # scrolled: y is negative
        return 0


def test_edit_form_posfromchar_is_asked_the_rich_edit_way(monkeypatch) -> None:
    """The control never sees an index where it expects a pointer."""
    stub = _PositionComctl()
    proc = _installed_proc(monkeypatch, stub, 9100)

    answer = proc(9100, 0x00D6, 35, 0, fix._SUBCLASS_ID, 0)

    assert answer == ((-30 & 0xFFFF) << 16) | 91, "packed as the EDIT control packs it"
    [(msg, wparam, lparam)] = stub.calls
    assert msg == 0x00D6, "the control is still asked the same question"
    assert lparam == 35 and wparam >= 0x10000, "pointer in wParam, index in lParam"


def test_rich_form_posfromchar_goes_straight_through(monkeypatch) -> None:
    stub = _PositionComctl()
    proc = _installed_proc(monkeypatch, stub, 9101)
    import ctypes

    point = (ctypes.c_long * 2)()
    proc(9101, 0x00D6, ctypes.addressof(point), 7, fix._SUBCLASS_ID, 0)

    assert stub.calls == [(0x00D6, ctypes.addressof(point), 7)]
    assert (point[0], point[1]) == (91, -30)
