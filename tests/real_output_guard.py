"""Keep the test suite's voice, message boxes and sound inside the test process.

**Why this exists (Jeff, 2026-10-17).** Agents ran the suite on a machine with
JAWS running, and JAWS read the tests out loud: "Radio settings could not be
saved", "the mpv playback engine is missing ... playing through Windows Media",
and more. Nothing stopped it. A test that builds a real window builds a real
``AnnouncementEngine``, which asks Prism and accessible_output2 for the live
screen reader -- and on a developer's machine there is one. Every
``self._announce(...)`` a test provoked was then spoken to whoever was sitting
at the computer, and CI, which has no screen reader, could never notice.

**Two layers.**

*Recorders* sit where the app's own code chooses an output, so the app keeps
working exactly as it does on CI (no reader, nothing live) and what it would
have said is kept in :data:`SPOKEN` / :data:`SOUNDS` for a test to read:

- Prism and accessible_output2 report no live reader (``prism_bridge``'s
  ``import_module`` refuses ``prism``/``prismatoid``; the accessible_output2
  speaker is absent), and ``_screen_reader_active`` answers False -- the
  answer CI gets.
- The SAPI self-voice is a recording voice, so the announcement worker still
  runs and still drains, and nothing reaches the sound card.
- The Narrator UIA notification finds no window to raise from.
- ``winsound`` records instead of playing; waveOut has no device.
- Inkwell's system-wide keyboard hook reports itself installed and hooks
  nothing.
- The modern Windows Media engine is unavailable, and the classic one is an
  inert stand-in (``wx.media.MediaCtrl`` hosts the real Windows Media Player
  control, which also access-violates deep into a long run -- the reason
  ``tests/unit/ui`` already stubbed it).
- A source checkout's staged libmpv (``build/deps/mpv``) is not there, so a
  test behaves the same in the main checkout as in a worktree or on CI.

*Tripwires* sit on the real thing behind them: creating a SAPI voice, loading
a libmpv DLL that exists on disk, ``wx.MessageBox`` (a real one blocks the
run and is read aloud), and the Windows clipboard (2026-12-13: two unmarked
files wrote and cleared it while a machine_global test was reading it back, and
nothing said so -- ``closed_machine_doors`` already claimed this guard caught
the clipboard, and it did not). Reaching one fails the test that did it, by name, at
its teardown -- a teardown failure rather than only an exception, because the
code under test usually swallows exceptions from exactly these calls.

**machine_global tests are left alone**: they exist to drive the real
devices, and each gets the originals back for its own duration.

Installed once per process from ``tests/conftest.py``.
"""

from __future__ import annotations

import importlib
import importlib.abc
import importlib.machinery
import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

#: Everything the app would have said aloud since the process started (SAPI
#: self-voice path). Tests read it through :func:`spoken_during`.
SPOKEN: list[str] = []
#: Every sound the app asked ``winsound`` to play.
SOUNDS: list[str] = []
#: Real outputs reached by the running test; drained at its teardown.
VIOLATIONS: list[str] = []

#: ``(module, attribute, original, replacement)`` for everything installed.
_INSTALLED: list[tuple[Any, str, Any, Any]] = []


class RecordingVoice:
    """A SAPI ``SpVoice`` stand-in: what it is asked to say goes to SPOKEN."""

    def Speak(self, message: str, flags: int = 0) -> int:  # noqa: N802 - SAPI's name
        _ = flags
        SPOKEN.append(str(message))
        return 0


class FakeClipboard:
    """A process-local ``wx.TheClipboard``, for ``monkeypatch.setattr(wx, "TheClipboard", ...)``.

    Holds text only, which is all the tests that need contents ask of it.
    """

    def __init__(self, text: str = "") -> None:
        self.text = text
        self.opened = False

    def Open(self) -> bool:
        self.opened = True
        return True

    def Close(self) -> None:
        self.opened = False

    def IsOpened(self) -> bool:
        return self.opened

    def Clear(self) -> None:
        self.text = ""

    def Flush(self) -> bool:
        return True

    def UsePrimarySelection(self, _primary: bool = False) -> None:
        pass

    def IsSupported(self, data_format: Any) -> bool:
        import wx

        return bool(self.text) and data_format in (
            wx.DataFormat(wx.DF_UNICODETEXT),
            wx.DataFormat(wx.DF_TEXT),
        )

    def SetData(self, data: Any) -> bool:
        getter = getattr(data, "GetText", None)
        if getter is None:
            return False
        self.text = str(getter())
        return True

    AddData = SetData

    def GetData(self, data: Any) -> bool:
        setter = getattr(data, "SetText", None)
        if setter is None or not self.text:
            return False
        setter(self.text)
        return True


class InertMediaEngine:
    """Protocol-complete stand-in for the classic Windows Media engine.

    Accepts every call and plays nothing, so a window that builds a player
    gets one and no test reaches the Windows Media Player control.
    """

    def __init__(self, *args: object, **kwargs: object) -> None:
        self.loads: list[str] = []
        self.closed = False

    def load(self, source: str) -> bool:
        self.loads.append(source)
        return True

    def play(self) -> None:
        pass

    def pause(self) -> None:
        pass

    def stop(self) -> None:
        pass

    def close(self) -> None:
        self.closed = True

    def seek(self, ms: int, *, resume: bool | None = None) -> None:
        pass

    def seek_ms(self, position: int) -> None:
        pass

    def position_ms(self) -> int:
        return 0

    def length_ms(self) -> int:
        return 0

    def is_playing(self) -> bool:
        return False

    def set_volume(self, percent: int) -> None:
        pass

    def set_rate(self, rate: float) -> None:
        pass

    def set_audio_device(self, name: str) -> None:
        pass


def _culprit() -> str:
    return os.environ.get("PYTEST_CURRENT_TEST", "a test")


def _trip(what: str) -> None:
    VIOLATIONS.append(f"{_culprit()} reached {what}")


def _patch(module: Any, name: str, replacement: Any) -> None:
    original = getattr(module, name)
    setattr(module, name, replacement)
    _INSTALLED.append((module, name, original, replacement))


def _optional(module_name: str) -> Any | None:
    try:
        return importlib.import_module(module_name)
    except Exception:  # noqa: BLE001 - not this platform, or not installed
        return None


def install() -> None:
    """Put the recorders and tripwires in place for this process. Idempotent."""
    if _INSTALLED:
        return
    _install_speech()
    _install_message_box()
    _install_audio()
    _install_keyboard_hook()
    _install_update_check_network()
    _install_quiet_launch_checks()
    _install_clipboard()


def _install_speech() -> None:
    prism_bridge = _optional("quill.platform.windows.prism_bridge")
    if prism_bridge is not None:
        real_import = prism_bridge.import_module

        def import_without_live_readers(name: str, *args: Any, **kwargs: Any) -> Any:
            if name in ("prism", "prismatoid"):
                raise ImportError(f"{name} is never loaded by the test suite")
            return real_import(name, *args, **kwargs)

        _patch(prism_bridge, "import_module", import_without_live_readers)
        _patch(prism_bridge, "_ao2_speaker_singleton", lambda: None)
        _patch(prism_bridge, "_screen_reader_active", lambda: False)
        _patch(prism_bridge, "_build_tts_voice", RecordingVoice)
        drop_real_voice()
    self_voice = _optional("quill.platform.windows.self_voice")
    if self_voice is not None:
        # Windows' "screen reader in use" flag is the machine's, like the reader
        # itself: the suite sees none unless a test says otherwise.
        _patch(self_voice, "screen_reader_flag", lambda: False)
    narrator = _optional("quill.platform.windows.narrator_announce")
    if narrator is not None:
        _patch(narrator, "_own_top_level_hwnd", lambda: 0)
    sapi5 = _optional("quill.platform.windows.sapi5")
    if sapi5 is not None:

        def create_voice_refused() -> Any:
            _trip("a real SAPI voice (quill.platform.windows.sapi5.create_voice)")
            raise RuntimeError("the test suite never creates a real SAPI voice")

        _patch(sapi5, "create_voice", create_voice_refused)


def _install_clipboard() -> None:
    """The clipboard belongs to the machine: opening it is refused, as if busy.

    Every clipboard read and write goes through ``Open()`` first (wx) or
    ``OpenClipboard`` (pywin32), so refusing there keeps a test off the
    machine's clipboard while the code under test takes its "the clipboard is
    in use" path. A test that needs contents fakes ``wx.TheClipboard``; one
    whose point is the real clipboard is ``machine_global``.
    """
    wx = _optional("wx")
    clipboard_class = getattr(wx, "Clipboard", None) if wx is not None else None
    if clipboard_class is not None and callable(getattr(clipboard_class, "Open", None)):

        def open_refused(self: Any) -> bool:
            _trip("the real Windows clipboard (wx.Clipboard.Open)")
            return False

        # Not _patch: getattr on a sip class hands back an unbound function,
        # and putting that back for a machine_global test breaks Open()
        # ("first argument of unbound method must have type 'Clipboard'").
        # The class's own descriptor is what restores cleanly.
        original = vars(clipboard_class)["Open"]
        clipboard_class.Open = open_refused
        _INSTALLED.append((clipboard_class, "Open", original, open_refused))
    win32clipboard = _optional("win32clipboard")
    if win32clipboard is not None and callable(getattr(win32clipboard, "OpenClipboard", None)):

        def open_clipboard_refused(*_args: Any) -> None:
            _trip("the real Windows clipboard (win32clipboard.OpenClipboard)")
            raise OSError(5, "the test suite never opens the real clipboard")

        _patch(win32clipboard, "OpenClipboard", open_clipboard_refused)


def _install_message_box() -> None:
    wx = _optional("wx")
    if wx is None or not callable(getattr(wx, "MessageBox", None)):
        return

    def message_box_refused(message: str = "", caption: str = "", *args: Any, **kwargs: Any) -> int:
        _trip(f"a real wx.MessageBox ({caption!r}: {str(message)[:80]!r})")
        return int(getattr(wx, "CANCEL", 16))

    _patch(wx, "MessageBox", message_box_refused)


def _install_audio() -> None:
    winsound = _optional("winsound")
    if winsound is not None:

        def play_sound(sound: Any, flags: int = 0) -> None:
            SOUNDS.append("" if sound is None else str(sound)[:120])

        _patch(winsound, "PlaySound", play_sound)
        _patch(winsound, "Beep", lambda _frequency, _duration: SOUNDS.append("beep"))
        _patch(winsound, "MessageBeep", lambda _kind=0: SOUNDS.append("message beep"))
    wave_out = _optional("quill.platform.windows.wave_out")
    if wave_out is not None:
        _patch(wave_out, "_winmm", lambda: None)
    dial_hiss = _optional("quill.ui.radio.dial_hiss_player")
    if dial_hiss is not None:
        # The dial hiss loops through MCI, not winsound: no winmm device either,
        # so it falls back to the recording winsound above.
        real_mci = dial_hiss.mci_backend
        _patch(dial_hiss, "mci_backend", lambda send=None: None if send is None else real_mci(send))
    winrt_engine = _optional("quill.ui.audio.winrt_engine")
    if winrt_engine is not None:
        _patch(winrt_engine, "winrt_media_available", lambda: False)
    audio_engine = _optional("quill.ui.audio.audio_engine")
    if audio_engine is not None:
        _patch(audio_engine, "WxMediaEngine", InertMediaEngine)
    source_tools = _optional("quill.core.source_tools")
    if source_tools is not None:
        _patch(source_tools, "staged_tool_dir", lambda _name: None)
    mpv_engine = _optional("quill.ui.audio.mpv_engine")
    if mpv_engine is not None:
        client = mpv_engine._MpvClient
        real_init = client.__init__

        def guarded_init(self: Any, dll_path: Path) -> None:
            if Path(dll_path).is_file():
                _trip(f"the real libmpv ({dll_path})")
                raise OSError("the test suite never loads a real libmpv")
            real_init(self, dll_path)

        _patch(client, "__init__", guarded_init)


def _install_keyboard_hook() -> None:
    """Inkwell's system-wide keyboard hook is never installed by a test.

    Building an Inkwell window starts ``ExpansionHook``, a low-level keyboard
    hook on every key the developer types -- in any program -- for as long as
    the worker lives. Where Windows refuses it, a real "Expansion unavailable"
    message box follows 500 ms later, in whichever test is running by then.
    ``start`` reports the hook as installed and starts no threads; ``stop``
    then has nothing to join.
    """
    expansion_hook = _optional("quill.platform.windows.expansion_hook")
    if expansion_hook is None:
        return

    def start_without_hooking(self: Any) -> None:
        self._hook_handle = "test-suite hook (not installed)"

    _patch(expansion_hook.ExpansionHook, "start", start_without_hooking)


def _install_update_check_network() -> None:
    """Every app's update check fetches GitHub through ``quill.core.updates``.

    A test that let a real check run passed wherever the network was quick. On
    CI the GitHub read sometimes timed out seconds later, and the failure box
    the app then posted -- "Could not check for updates: The read operation
    timed out" -- landed in the teardown of an unrelated test (2026-11-06). So
    the fetch is refused for the whole process, background threads included:
    it trips at once, naming the running test, and fails the way an offline
    machine does, so the app's own failure path is what runs. Tests of the
    fetch patch ``updates.urlopen`` themselves.
    """
    from urllib.error import URLError

    updates = _optional("quill.core.updates")
    if updates is None:
        return

    def urlopen_refused(request: Any, *args: Any, **kwargs: Any) -> Any:
        url = getattr(request, "full_url", request)
        _trip(f"a real update-check download ({str(url)[:80]!r})")
        raise URLError("the test suite never reaches the network")

    _patch(updates, "urlopen", urlopen_refused)

    # The signed release feed is read first. ``tests/conftest.py`` fakes it per
    # test; this covers a check whose thread outlives the test that began it.
    feed_fetch = _optional("quill.core.updater.feed_fetch")
    if feed_fetch is None:
        return

    def feed_refused(url: str, timeout: int = 15) -> bytes:
        _trip(f"a real release-feed download ({str(url)[:80]!r})")
        raise feed_fetch.FeedMissing(url)

    _patch(feed_fetch, "http_get", feed_refused)


#: The app frames that run a quiet update check at launch, through a CallAfter.
_LAUNCH_CHECKS = (
    ("quill.apps.studio", "StudioAppFrame"),
    ("quill.apps.radio", "RadioAppFrame"),
    ("quill.apps.podcasts", "PodcastsAppFrame"),
)
_LAUNCH_CHECK = "_maybe_check_updates_on_startup"
_REAL_LAUNCH_CHECKS: dict[type, Any] = {}


def _quiet_launch_check(module: Any, class_name: str) -> None:
    """Make *class_name*'s launch check a no-op for the rest of the session."""
    frame_class = getattr(module, class_name, None)
    if frame_class is None or _LAUNCH_CHECK not in vars(frame_class):
        return
    _REAL_LAUNCH_CHECKS.setdefault(frame_class, vars(frame_class)[_LAUNCH_CHECK])
    setattr(frame_class, _LAUNCH_CHECK, lambda self: None)


class _QuietLaunchFinder(importlib.abc.MetaPathFinder):
    """Quiets an app frame's launch check the moment its module is imported.

    The check is scheduled with ``wx.CallAfter`` as a *bound* method while the
    frame is built, so patching the class afterwards is too late: a test that
    imported Studio inside its own body built a frame whose real check then
    fired during teardown (CI run 47549905059, once eight shards moved which
    test is the first on a worker to import Studio). Patching at import time
    closes that gap without this module importing any app itself.
    """

    def find_spec(self, name: str, path: Any, target: Any = None) -> Any:
        class_name = dict(_LAUNCH_CHECKS).get(name)
        if class_name is None:
            return None
        spec = importlib.machinery.PathFinder.find_spec(name, path)
        loader = getattr(spec, "loader", None)
        if loader is None or not hasattr(loader, "exec_module"):
            return None
        real_exec = loader.exec_module

        def exec_module(module: Any) -> None:
            real_exec(module)
            _quiet_launch_check(module, class_name)

        loader.exec_module = exec_module
        return spec


def _install_quiet_launch_checks() -> None:
    import sys

    for module_name, class_name in _LAUNCH_CHECKS:
        module = sys.modules.get(module_name)
        if module is not None:
            _quiet_launch_check(module, class_name)
    if not any(isinstance(finder, _QuietLaunchFinder) for finder in sys.meta_path):
        sys.meta_path.insert(0, _QuietLaunchFinder())


def quiet_launch_update_checks(monkeypatch: pytest.MonkeyPatch) -> None:
    """A frame built in a test skips its launch-time update check, for this test.

    The check is deferred onto the event loop, so the first test to pump it
    -- often not the one that built the frame -- fetched GitHub for real (120
    Studio hits on 2026-11-07, once the network tripwire above could see them).
    Only frames whose module is already imported are patched, so this never
    imports an app; one imported later still meets the tripwire. A test of the
    launch check itself puts it back with :func:`real_launch_update_check`.
    """
    import sys

    for module_name, class_name in _LAUNCH_CHECKS:
        module = sys.modules.get(module_name)
        frame_class = getattr(module, class_name, None) if module is not None else None
        if frame_class is None or _LAUNCH_CHECK not in vars(frame_class):
            continue
        _REAL_LAUNCH_CHECKS.setdefault(frame_class, vars(frame_class)[_LAUNCH_CHECK])
        monkeypatch.setattr(frame_class, _LAUNCH_CHECK, lambda self: None)


def real_launch_update_check(frame_class: type) -> Any:
    """The unpatched launch check of *frame_class*, for a test that exercises it."""
    return _REAL_LAUNCH_CHECKS.get(frame_class, getattr(frame_class, _LAUNCH_CHECK))


def drop_real_voice() -> None:
    """Forget a SAPI voice a machine_global test left cached on the worker."""
    prism_bridge = _optional("quill.platform.windows.prism_bridge")
    if prism_bridge is not None and not isinstance(prism_bridge._tts_voice, RecordingVoice):
        prism_bridge._tts_voice = None


def speech_worker_started() -> bool:
    prism_bridge = _optional("quill.platform.windows.prism_bridge")
    return bool(getattr(prism_bridge, "_tts_worker_started", False))


def settle_speech_worker(started_before: bool, timeout: float = 15.0) -> None:
    """Wait for a self-voice worker that is still starting up to finish doing so.

    The worker builds its SAPI voice on its own thread, and building one takes
    seconds on a cold machine. A machine_global test that started the worker
    hands the real ``_build_tts_voice`` back when it ends; if the worker is
    still inside it, its ``create_voice`` lookup lands after the patches are
    back and is charged to whichever test is running by then. Waiting here, with
    the real outputs still in place, keeps the work with the test that asked
    for it.
    """
    import time

    del started_before  # no longer decides anything; see below
    prism_bridge = _optional("quill.platform.windows.prism_bridge")
    if prism_bridge is None or not speech_worker_started():
        return
    # Wait whoever started the worker (#3917). Checking only "did this test
    # start it" missed the common case: an earlier machine_global test started
    # it, a plain test in between dropped the cached voice, and this test's
    # speech made the worker build a new one -- still running when the patches
    # went back, so the real SAPI lookup was charged to the next test.
    # Draining the queue covers both the build and the speech behind it.
    deadline = time.monotonic() + timeout
    prism_bridge.flush_tts_for_tests(timeout)
    while time.monotonic() < deadline:
        if prism_bridge._tts_voice is not None or prism_bridge._tts_engine_failed:
            return
        if not prism_bridge._tts_queue.unfinished_tasks:
            return  # nothing queued, so nothing will build a voice
        time.sleep(0.05)


def restore_originals(monkeypatch: pytest.MonkeyPatch) -> None:
    """Give a machine_global test the real outputs for its own duration."""
    for module, name, original, _replacement in _INSTALLED:
        monkeypatch.setattr(module, name, original)


def take_violations() -> list[str]:
    found = list(VIOLATIONS)
    VIOLATIONS.clear()
    return found


@contextmanager
def spoken_during() -> Iterator[list[str]]:
    """``with spoken_during() as said:`` -- what the app said inside the block."""
    start = len(SPOKEN)
    said: list[str] = []
    try:
        yield said
    finally:
        said.extend(SPOKEN[start:])


def flush_speech() -> None:
    """Let the announcement worker finish what it was handed."""
    prism_bridge = _optional("quill.platform.windows.prism_bridge")
    if prism_bridge is not None:
        prism_bridge.flush_tts_for_tests()


__all__ = [
    "SOUNDS",
    "SPOKEN",
    "VIOLATIONS",
    "FakeClipboard",
    "InertMediaEngine",
    "RecordingVoice",
    "drop_real_voice",
    "flush_speech",
    "install",
    "quiet_launch_update_checks",
    "real_launch_update_check",
    "restore_originals",
    "settle_speech_worker",
    "speech_worker_started",
    "spoken_during",
    "take_violations",
]
