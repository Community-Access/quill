"""The low-level keyboard hook behind system-wide abbreviation expansion.

A ``WH_KEYBOARD_LL`` hook on a dedicated thread with its own message pump. The
hook procedure itself does almost nothing: it decodes the key to a character,
appends it to a bounded in-memory buffer, and -- when a word ends -- hands any
match to a worker thread. That discipline matters. Windows silently removes a
low-level hook whose procedure is slow (``LowLevelHooksTimeout``), so typing
the expansion must never happen inside the callback.

What is deliberately *not* here: any persistence, any logging of keys, and any
decision based on what was typed. See
:mod:`quill.core.expansion.ring_buffer` for the memory's limits and
:mod:`quill.core.expansion.targets` for where expansion refuses to run.

Windows-only, wx-free. The caller supplies the library and receives matches on a
worker thread; marshalling to the UI thread is the caller's job.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes
import logging
import queue
import threading
import time
from collections.abc import Callable, Mapping

from quill.core.abbreviations import AbbreviationLibrary
from quill.core.expansion.keystrokes import (
    READER_KEY_VKS,
    EchoFilter,
    KeyKind,
    ReaderKeyState,
    classify_key,
    is_mouse_click,
)
from quill.core.expansion.matcher import (
    GlobalMatch,
    match_abbreviation,
    match_buffer,
)
from quill.core.expansion.ring_buffer import RingBuffer
from quill.core.expansion.targets import is_denied_target
from quill.core.expansion.undo import UndoPlan, UndoTracker, still_in_place
from quill.platform.windows.expansion_keys import (
    _async_key_down,
    _focused_control,
    _is_altgr_char,
    _key_down,
    _key_to_char,
    packet_char,
)
from quill.platform.windows.foreground import foreground_window_info
from quill.platform.windows.password_focus import focus_is_password
from quill.platform.windows.text_injector import INJECTION_SIGNATURE

logger = logging.getLogger(__name__)

_user32 = ctypes.windll.user32
_kernel32 = ctypes.windll.kernel32

_WH_KEYBOARD_LL = 13
_WH_MOUSE_LL = 14
_WM_KEYDOWN = 0x0100
_WM_KEYUP = 0x0101
_WM_SYSKEYDOWN = 0x0104
_WM_SYSKEYUP = 0x0105
#: KBDLLHOOKSTRUCT.flags: the key came from SendInput, not the keyboard.
_LLKHF_INJECTED = 0x10
_WM_QUIT = 0x0012
#: Our own message, posted to the hook thread to ask it to re-install the hook.
_WM_REFRESH_HOOK = 0x0400 + 91  # WM_APP + 91
#: Ours too: watch the mouse while an undo is armed, and stop watching it.
_WM_WATCH_MOUSE = 0x0400 + 92
_WM_UNWATCH_MOUSE = 0x0400 + 93

#: How often the hook is re-installed. Windows removes a low-level hook whose
#: procedure exceeds ``LowLevelHooksTimeout`` and tells nobody -- there is no
#: API to ask whether a hook is still live. Re-installing on a slow timer means
#: the worst case is a few minutes of no expansion rather than the rest of the
#: session, and it costs one API call.
_REFRESH_SECONDS = 180.0

_VK_BACK = 0x08
_VK_SHIFT = 0x10
_VK_CONTROL = 0x11
_VK_MENU = 0x12
_VK_CAPITAL = 0x14


class _KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", ctypes.wintypes.DWORD),
        ("scanCode", ctypes.wintypes.DWORD),
        ("flags", ctypes.wintypes.DWORD),
        ("time", ctypes.wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_void_p),
    ]


_HOOKPROC = ctypes.WINFUNCTYPE(
    ctypes.c_long, ctypes.c_int, ctypes.wintypes.WPARAM, ctypes.wintypes.LPARAM
)


# ctypes assumes every foreign function returns a 32-bit ``int`` and takes
# ``int`` arguments unless told otherwise. ``GetModuleHandleW`` returns a
# 64-bit address, so untyped it was cut to its low 32 bits and
# ``SetWindowsHookExW`` refused it with error 126 (module not found) -- in the
# frozen pythonw.exe this left Inkwell with no expansion and a warning box on
# every launch (found by the 2026-11 startup check; the typed call succeeds).
_kernel32.GetModuleHandleW.restype = ctypes.wintypes.HMODULE
_kernel32.GetModuleHandleW.argtypes = [ctypes.wintypes.LPCWSTR]
_user32.SetWindowsHookExW.restype = ctypes.wintypes.HHOOK
_user32.SetWindowsHookExW.argtypes = [
    ctypes.c_int,
    _HOOKPROC,
    ctypes.wintypes.HINSTANCE,
    ctypes.wintypes.DWORD,
]
_user32.UnhookWindowsHookEx.argtypes = [ctypes.wintypes.HHOOK]
# The hook procedure forwards a 64-bit LPARAM (the address of the key struct);
# untyped, ctypes rejects it as 'int too long to convert'.
_user32.CallNextHookEx.restype = ctypes.c_ssize_t
_user32.CallNextHookEx.argtypes = [
    ctypes.wintypes.HHOOK,
    ctypes.c_int,
    ctypes.wintypes.WPARAM,
    ctypes.wintypes.LPARAM,
]


class ExpansionHook:
    """Watches typing system-wide and reports abbreviation matches.

    ``get_library`` is called for each candidate word, so edits in the manager
    take effect immediately. ``on_match`` runs on a worker thread and is
    expected to perform the injection. ``excluded_processes`` supplies the
    user's own additions to the built-in deny-list.
    """

    def __init__(
        self,
        on_match: Callable[[GlobalMatch], None],
        get_library: Callable[[], AbbreviationLibrary],
        *,
        get_clipboard_text: Callable[[], str] | None = None,
        excluded_processes: Callable[[], set[str]] | None = None,
        on_undo: Callable[[UndoPlan], bool | None] | None = None,
        on_unreachable_window: Callable[[], None] | None = None,
        get_snippet_library: Callable[[], object] | None = None,
        get_snippet_context: Callable[[], Mapping[str, str]] | None = None,
    ) -> None:
        self._on_match = on_match
        self._get_library = get_library
        self._get_clipboard_text = get_clipboard_text or (lambda: "")
        # Snippets are a second source of triggers, and both seams are optional
        # so the hook behaves exactly as before when they are not supplied.
        # ``get_snippet_context`` reads what is selected in the application in
        # front -- a cross-process round trip, which is why the matcher asks for
        # it only after a snippet has already matched rather than on every key.
        self._get_snippet_library = get_snippet_library
        self._get_snippet_context = get_snippet_context
        self._excluded_processes = excluded_processes or (lambda: set())
        self._on_undo = on_undo
        self._on_unreachable = on_unreachable_window
        self._undo = UndoTracker()
        # A screen reader's injected copy of a key, and its reading commands:
        # neither is the user typing (quill.core.expansion.keystrokes).
        self._echoes = EchoFilter()
        self._reader_key = ReaderKeyState()
        self._reported_windows: set[int] = set()
        # Asked at the end of each word: a password box empties the buffer, so
        # nothing typed there is held past the next space. The Win32 check is
        # one GetWindowLong; UI Automation is asked only when that says no.
        self._buffer = RingBuffer(sensitive_probe=focus_is_password)
        self._enabled = threading.Event()
        self._enabled.set()
        self._hook_handle: int | None = None
        self._hook_thread: threading.Thread | None = None
        self._hook_thread_id = 0
        self._callback: object = None  # kept alive while the hook is installed
        # The mouse is watched only while an undo is armed (a click in the same
        # field moves the caret, which no window or focus check can see), so a
        # low-level mouse hook costs nothing the rest of the time.
        self._mouse_handle: int | None = None
        self._mouse_callback: object = None
        self._work: queue.Queue[GlobalMatch | UndoPlan | None] = queue.Queue()
        self._worker: threading.Thread | None = None
        self._watchdog: threading.Thread | None = None
        self._stopping = threading.Event()
        self._last_hwnd = 0

    # -- lifecycle --------------------------------------------------------------

    def start(self) -> None:
        """Install the hook. Safe to call twice."""
        if self._hook_thread is not None:
            return
        self._worker = threading.Thread(
            target=self._run_worker, name="quill-expansion-worker", daemon=True
        )
        self._worker.start()
        self._hook_thread = threading.Thread(
            target=self._run_hook, name="quill-expansion-hook", daemon=True
        )
        self._hook_thread.start()
        self._watchdog = threading.Thread(
            target=self._run_watchdog, name="quill-expansion-watchdog", daemon=True
        )
        self._watchdog.start()

    def stop(self) -> None:
        """Uninstall the hook and stop every thread. Safe to call twice."""
        self._stopping.set()
        thread = self._hook_thread
        self._hook_thread = None
        if thread is not None and self._hook_thread_id:
            _user32.PostThreadMessageW(self._hook_thread_id, _WM_QUIT, 0, 0)
            thread.join(timeout=2.0)
        self._hook_thread_id = 0
        worker = self._worker
        self._worker = None
        if worker is not None:
            self._work.put(None)
            worker.join(timeout=2.0)
        watchdog = self._watchdog
        self._watchdog = None
        if watchdog is not None:
            watchdog.join(timeout=2.0)
        self._buffer.clear()

    def pause(self) -> None:
        """Stop expanding without uninstalling (Options > Pause expansion)."""
        self._enabled.clear()
        self._buffer.clear()

    def resume(self) -> None:
        self._buffer.clear()
        self._enabled.set()

    @property
    def active(self) -> bool:
        return self._enabled.is_set()

    @property
    def installed(self) -> bool:
        return self._hook_handle is not None

    # -- hook thread ------------------------------------------------------------

    def _run_hook(self) -> None:
        self._hook_thread_id = int(_kernel32.GetCurrentThreadId())
        callback = _HOOKPROC(self._hook_proc)
        self._callback = callback  # a dropped reference would crash the hook
        self._hook_handle = _user32.SetWindowsHookExW(
            _WH_KEYBOARD_LL, callback, _kernel32.GetModuleHandleW(None), 0
        )
        if not self._hook_handle:
            logger.error(
                "Could not install the expansion keyboard hook (error %d)",
                _kernel32.GetLastError(),
            )
            self._hook_handle = None
            return
        logger.info("System-wide expansion hook installed")
        msg = ctypes.wintypes.MSG()
        while _user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == _WM_REFRESH_HOOK:
                self._reinstall_hook()
                continue
            if msg.message == _WM_WATCH_MOUSE:
                self._watch_mouse()
                continue
            if msg.message == _WM_UNWATCH_MOUSE:
                if not self._undo.armed:
                    self._unwatch_mouse()
                continue
            _user32.TranslateMessage(ctypes.byref(msg))
            _user32.DispatchMessageW(ctypes.byref(msg))
        self._unwatch_mouse()
        if self._hook_handle:
            _user32.UnhookWindowsHookEx(self._hook_handle)
        self._hook_handle = None
        self._callback = None
        logger.info("System-wide expansion hook removed")

    def _reinstall_hook(self) -> None:
        """Replace the hook with a fresh one, on the hook thread.

        A low-level hook must be installed from a thread with a message loop,
        which is this one. The old handle is released first; if the new call
        fails the old handle is already gone, so the failure is logged loudly
        rather than leaving a half-state nobody can see.
        """
        previous = self._hook_handle
        handle = _user32.SetWindowsHookExW(
            _WH_KEYBOARD_LL, self._callback, _kernel32.GetModuleHandleW(None), 0
        )
        if not handle:
            logger.error(
                "Could not refresh the expansion keyboard hook (error %d); keeping the old one",
                _kernel32.GetLastError(),
            )
            return
        self._hook_handle = handle
        if previous:
            _user32.UnhookWindowsHookEx(previous)

    # -- the mouse, while an undo is armed -----------------------------------

    def _post(self, message: int) -> None:
        """Ask the hook thread to do something; hooks change only there."""
        if self._hook_thread_id:
            _user32.PostThreadMessageW(self._hook_thread_id, message, 0, 0)

    def _watch_mouse(self) -> None:
        """Install the mouse hook (hook thread). Nothing to do if it is in."""
        if self._mouse_handle is not None:
            return
        if self._mouse_callback is None:
            self._mouse_callback = _HOOKPROC(self._mouse_proc)
        handle = _user32.SetWindowsHookExW(
            _WH_MOUSE_LL, self._mouse_callback, _kernel32.GetModuleHandleW(None), 0
        )
        # Refused: the undo then ends only on a key, as it did before.
        self._mouse_handle = handle or None

    def _unwatch_mouse(self) -> None:
        """Remove the mouse hook (hook thread)."""
        handle = self._mouse_handle
        self._mouse_handle = None
        if handle:
            _user32.UnhookWindowsHookEx(handle)

    def _mouse_proc(self, n_code: int, w_param: int, l_param: int) -> int:
        try:
            if n_code >= 0:
                self._on_mouse(int(w_param))
        except Exception:  # noqa: BLE001 - a raising hook is removed by Windows
            logger.exception("Expansion mouse hook callback failed")
        return int(_user32.CallNextHookEx(self._mouse_handle or 0, n_code, w_param, l_param))

    def _on_mouse(self, message: int) -> None:
        """A mouse message. Never swallowed; a click ends the undo."""
        if not is_mouse_click(message):
            return
        # A click may put the caret anywhere, even in the same field: what was
        # half-typed is not under it, and Backspace is no longer an undo.
        self._buffer.clear()
        self._undo.interrupt()
        self._post(_WM_UNWATCH_MOUSE)

    def _run_watchdog(self) -> None:
        """Ask the hook thread to re-install the hook, forever, slowly."""
        while not self._stopping.wait(_REFRESH_SECONDS):
            if self._hook_thread_id and self._hook_handle:
                _user32.PostThreadMessageW(self._hook_thread_id, _WM_REFRESH_HOOK, 0, 0)

    def _hook_proc(self, n_code: int, w_param: int, l_param: int) -> int:
        try:
            if self._mouse_handle is not None and not self._undo.armed:
                self._post(_WM_UNWATCH_MOUSE)  # the undo ended on a key
            if n_code >= 0 and self._key_event(w_param, l_param):
                # Swallow the key: a trigger key, or the Backspace that undoes
                # an expansion. It has not reached the application yet, and
                # letting it through would race the keystrokes we are about to
                # send -- the classic way an expander corrupts the very word it
                # is replacing. The worker types its effect instead, so the
                # keystroke still lands exactly where the user put it.
                return 1
        except Exception:  # noqa: BLE001
            # A raising hook procedure would be removed by Windows, silently
            # ending expansion for the session. Losing one keystroke is better.
            logger.exception("Expansion hook callback failed")
        return int(_user32.CallNextHookEx(self._hook_handle or 0, n_code, w_param, l_param))

    def _key_event(self, w_param: int, l_param: int) -> bool:
        """One key event, as the hook received it. True to swallow it."""
        event = ctypes.cast(l_param, ctypes.POINTER(_KBDLLHOOKSTRUCT)).contents
        return self._on_key(
            w_param,
            int(event.vkCode),
            injected=bool(int(event.flags) & _LLKHF_INJECTED),
            ours=(event.dwExtraInfo or 0) == INJECTION_SIGNATURE,
            scan=int(event.scanCode),
        )

    _packet_scan = 0  # the scanCode: a Unicode keystroke's character

    def _on_key(self, w_param: int, vk: int, *, injected: bool, ours: bool, scan: int = 0) -> bool:
        """A decoded key event. True to swallow it."""
        self._packet_scan = scan
        if w_param in (_WM_KEYUP, _WM_SYSKEYUP):
            self._reader_key.key_up(vk)
            return False
        if w_param not in (_WM_KEYDOWN, _WM_SYSKEYDOWN):
            return False
        now = time.monotonic()
        # Tracked even while paused, so resuming mid-chord knows the truth.
        self._reader_key.key_down(vk, now=now)
        if not self._enabled.is_set() or ours:
            return False  # paused, or our own typing
        if self._echoes.is_echo(vk, injected=injected, now=now):
            # A screen reader's copy of the key just handled (JAWS re-sends
            # Backspace, Tab and Escape): the same keystroke, counted once.
            return False
        if self._handle_key(vk):
            self._echoes.forget(vk)  # swallowed: no reader saw it to copy it
            return True
        return False

    def _reader_key_held(self) -> bool:
        """Whether Insert or Caps Lock is held as the screen-reader key."""
        windows_says = any(_async_key_down(vk) for vk in READER_KEY_VKS)
        return self._reader_key.held(now=time.monotonic(), windows_says=windows_says)

    def _handle_key(self, vk: int) -> bool:
        """Feed one key to the buffer. True when the key was consumed."""
        kind = classify_key(vk, reader_key_held=self._reader_key_held())
        if kind is KeyKind.READING:
            # Insert+Up Arrow says the line; the caret did not move, so what was
            # typed and the undo both stay exactly as they were.
            return False
        if kind is KeyKind.CARET_MOVE:
            self._buffer.clear()
            self._undo.interrupt()
            return False
        if vk == _VK_BACK:
            return self._backspace()
        if vk in (_VK_SHIFT, _VK_CONTROL, _VK_MENU, _VK_CAPITAL):
            return False
        # A Ctrl or Alt combination is a command, not typing -- *unless* it is
        # AltGr, which Windows reports as Ctrl+Alt and which types real
        # characters on most European layouts (@ on Polish, € on German, ł, ą).
        # Treating that as a command wiped the buffer mid-word and made
        # expansion look broken for everyone outside a US layout.
        if (_key_down(_VK_CONTROL) or _key_down(_VK_MENU)) and not _is_altgr_char(vk):
            self._buffer.clear()
            self._undo.interrupt()
            return False

        window = foreground_window_info()
        if window.hwnd != self._last_hwnd:
            # Focus moved: whatever was half-typed is not under the caret now.
            self._last_hwnd = window.hwnd
            self._buffer.clear()
            self._undo.interrupt()
            self._note_window(window.hwnd)
        if is_denied_target(
            window.process_name,
            window.title,
            window.window_class,
            extra_processes=frozenset(self._excluded_processes()),
        ):
            self._buffer.clear()
            self._undo.interrupt()
            return False
        if self._window_expands_for_itself(window.hwnd):
            # QUILL's editor (and any other window that claims this) expands
            # from the document itself. Doing it here as well would fire twice
            # on one keystroke and mangle the text.
            self._buffer.clear()
            self._undo.interrupt()
            return False

        # Any real key the user types means an earlier expansion is no longer
        # the thing a Backspace would take back.
        self._undo.interrupt()
        char = packet_char(self._packet_scan) if vk == 0xE7 else _key_to_char(vk)  # VK_PACKET
        if char is None:
            self._buffer.clear()
            return False
        self._buffer.push(char)

        try:
            library = self._get_library()
        except Exception:  # noqa: BLE001
            return False
        # The foreground window is already in hand from the deny-list check
        # above, so scoping an entry to particular applications costs nothing
        # extra per keystroke.
        snippets = None
        if self._get_snippet_library is not None:
            try:
                snippets = self._get_snippet_library()
            except Exception:  # noqa: BLE001 - a snippet source must not break typing
                snippets = None
        match = match_buffer(
            self._buffer,
            library,
            # A provider, not the text: the clipboard is opened only if the
            # matched entry actually uses ${clipboard} (#2666).
            self._get_clipboard_text,
            process_name=window.process_name,
            snippet_library=snippets,  # type: ignore[arg-type]
            snippet_context_provider=self._get_snippet_context,
        )
        if match is None:
            return False
        self._buffer.clear()
        # The window the abbreviation was typed in: the expansion is typed
        # there or nowhere (FUX-07; InkwellTextRuntime's expected_window).
        match.target_window = window.hwnd
        return self._queue_match(match)

    def _queue_match(self, match: GlobalMatch) -> bool:
        """Hand a match to the worker, if this really is a place to type.

        The editable check happens here rather than on every keystroke: it is
        the one moment it matters, and asking UI Automation per key would put
        COM calls on the hot path of everything the user types. Returns whether
        the trigger key should be swallowed -- which is exactly when an
        expansion is going to happen.
        """
        if not self._is_editable():
            return False
        self._undo.expecting()
        self._work.put(match)
        return True

    def _window_expands_for_itself(self, hwnd: int) -> bool:
        try:
            from quill.platform.windows.text_target import window_handles_own_expansion

            return window_handles_own_expansion(hwnd)
        except Exception:  # noqa: BLE001
            return False

    def _is_editable(self) -> bool:
        try:
            from quill.platform.windows.text_target import is_editable_target

            return is_editable_target()
        except Exception:  # noqa: BLE001 - unknown means "go ahead"
            return True

    def _backspace(self) -> bool:
        """Backspace: undo the expansion just made, or just a Backspace.

        The undo's Backspace is swallowed and the worker erases the whole
        expansion, so no screen reader's copy of the key can race it; one
        pressed while the undo is typed is held and pressed after it.
        """
        self._buffer.backspace()
        if self._undo.hold_backspace():
            return True
        plan = self._undo.take_undo(
            window_handle=int(_user32.GetForegroundWindow() or 0),
            focus_handle=_focused_control(),
        )
        if plan is None:
            return False
        self._buffer.clear()
        self._work.put(plan)
        return True

    def _finish_undo(self, plan: UndoPlan, *, refused: bool = False) -> None:
        """Press any Backspaces held back while *plan* was typed -- in its place.

        *refused*: the undo was not typed, so the Backspace that asked for it
        (swallowed by the hook) is given back too, or the user's keystroke
        would simply vanish.
        """
        held = self._undo.finish_undo() + (1 if refused else 0)
        if held <= 0:
            return
        front = int(_user32.GetForegroundWindow() or 0)
        if not front or not still_in_place(
            plan, window_handle=front, focus_handle=_focused_control()
        ):
            return  # focus moved meanwhile: a Backspace there was never asked for
        try:
            from quill.platform.windows.text_injector import send_backspaces_checked

            send_backspaces_checked(held)
        except Exception:  # noqa: BLE001
            logger.exception("Could not press the held Backspaces")

    def _note_window(self, hwnd: int) -> None:
        """Tell the caller once when focus lands somewhere we cannot reach.

        A normal-privilege process never sees an elevated window's keys, so
        expansion there does nothing at all. Reporting it -- once per window --
        is the difference between "this app is unsupported" and "this feature
        is broken".
        """
        if self._on_unreachable is None or not hwnd or hwnd in self._reported_windows:
            return
        try:
            from quill.platform.windows.elevation import unreachable_because_elevated

            if not unreachable_because_elevated(hwnd):
                return
        except Exception:  # noqa: BLE001
            return
        self._reported_windows.add(hwnd)
        self._on_unreachable()

    # -- manual expansion --------------------------------------------------------

    def expand_now(self) -> bool:
        """Expand the word just typed, without waiting for a trigger character.

        The global counterpart of QUILL's "Expand Abbreviation" command: it
        works mid-word, at the end of a line, and for entries whose trigger mode
        is ``manual``. Returns False when the buffer's last word matches nothing.
        """
        # The whole buffer, not the word cut at punctuation: the matcher finds
        # the trigger at its end, so ":sig" and "e.g" expand here as typed.
        text = self._buffer.text()
        if not text.strip() or text[-1].isspace():
            return False
        try:
            library = self._get_library()
        except Exception:  # noqa: BLE001
            return False
        snippets = None
        if self._get_snippet_library is not None:
            try:
                snippets = self._get_snippet_library()
            except Exception:  # noqa: BLE001 - a snippet source must not break typing
                snippets = None
        # A typed trigger's matching (apps, typed case, fields), minus only the
        # trigger-character test, so entries set to "manual" still expand here.
        window = foreground_window_info()
        match = match_abbreviation(
            text,
            library,
            self._get_clipboard_text,
            process_name=window.process_name,
            trigger_char=None,
            snippet_library=snippets,  # type: ignore[arg-type]
        )
        if match is None:
            return False
        self._buffer.clear()
        match.target_window = int(window.hwnd or _user32.GetForegroundWindow() or 0)
        self._undo.expecting()
        self._work.put(match)
        return True

    def expect_expansion(self) -> None:
        """An expansion is about to be typed outside the hook's own queue (after
        a fill-in form): let :meth:`note_expansion` arm its undo."""
        self._undo.expecting()

    def note_expansion(
        self, *, abbreviation: str, expanded_text: str, trailing_space: bool
    ) -> None:
        """Arm the undo for an expansion the caller has just performed.

        Not armed if the user pressed a key while it was being typed. Once
        armed, the mouse is watched too, until the undo is taken or ends.
        """
        armed = self._undo.record(
            abbreviation=abbreviation,
            expanded_text=expanded_text,
            trailing_space=trailing_space,
            window_handle=int(_user32.GetForegroundWindow() or 0),
            focus_handle=_focused_control(),
        )
        if armed:
            self._post(_WM_WATCH_MOUSE)

    # -- worker thread ----------------------------------------------------------

    def _run_worker(self) -> None:
        while True:
            item = self._work.get()
            if item is None:
                return
            try:
                if isinstance(item, UndoPlan):
                    applied = True
                    try:
                        if self._on_undo is not None:
                            # None is "applied", for callers that return nothing.
                            applied = self._on_undo(item) is not False
                    finally:
                        self._finish_undo(item, refused=not applied)
                else:
                    self._on_match(item)
            except Exception:  # noqa: BLE001
                logger.exception("Expansion failed")
