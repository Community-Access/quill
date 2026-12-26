"""When the family's own Windows voice may speak, and in which voice.

The shared announcement engine (:mod:`quill.platform.windows.prism_bridge`)
has always fallen back to Windows' SAPI 5 voice, offline, when no screen
reader is running. This module is the choice over that fallback, kept beside
it so every app reaches the same one (QUILL Player is the first to offer it;
QUILL and the other apps, which never call :func:`configure`, keep the old
behaviour exactly, including not reading Windows' screen-reader flag):

* ``auto`` -- **Automatic**, the default: speak only when no screen reader is
  running. "Running" is a known reader's process (NVDA, JAWS, Narrator,
  :mod:`quill.platform.windows.sr_detect`) **or** Windows' own "a screen reader
  is in use" flag (``SPI_GETSCREENREADER``), which ZoomText, Fusion, Dolphin,
  System Access and most others set (read only once an app has chosen, see
  above). The flag only ever *silences* the Windows voice; it never claims a
  bridge to a reader, because a crashed reader can leave it set.
* ``always`` -- speak the app's messages in the Windows voice even with a
  screen reader running, instead of asking the reader to say them (they are
  never heard twice). The reader still brailles them, except Narrator, whose
  only route speaks too.
* ``never`` -- the Windows voice never speaks; with no reader, the status bar.

The voice and the rate are applied by the speaking thread itself: a SAPI
``SpVoice`` is apartment-threaded, so the UI thread only records the choice
and a version number, and the worker applies it before its next sentence.
For the same reason a key press cannot purge the voice itself: it sets
:data:`_cut`, and the worker, which speaks asynchronously and waits in short
steps (:func:`speak`), purges its own voice when it sees it.
"""

from __future__ import annotations

import sys
import threading
from dataclasses import dataclass
from typing import Any, Final

__all__ = [
    "ALWAYS",
    "AUTO",
    "MODES",
    "MODE_LABELS",
    "NEVER",
    "RATE_CHOICES",
    "VoiceChoice",
    "apply_to",
    "configure",
    "current",
    "may_speak",
    "normalize_mode",
    "rate_label",
    "screen_reader_flag",
    "speak_sample",
    "stop_speaking",
]

AUTO: Final = "auto"
ALWAYS: Final = "always"
NEVER: Final = "never"
MODES: Final[tuple[str, ...]] = (AUTO, ALWAYS, NEVER)
#: The choices as a listener reads them, in :data:`MODES` order.
MODE_LABELS: Final[tuple[str, ...]] = (
    "Only when no screen reader is running",
    "Always, instead of the screen reader's voice",
    "Never",
)

#: SAPI's own rate scale, -10 to 10, 0 its normal: it has no words per minute,
#: and its steps differ from voice to voice, so the numbers are shown as they are.
RATE_CHOICES: Final[tuple[int, ...]] = (-6, -4, -2, 0, 2, 4, 6, 8, 10)

_SPI_GETSCREENREADER: Final = 0x0046
_SVSF_ASYNC: Final = 1
_SVSF_PURGE: Final = 2
#: Set from any thread to stop the sentence the worker is speaking (see above).
_cut = threading.Event()


def normalize_mode(value: object) -> str:
    text = str(value or "").strip().lower()
    return text if text in MODES else AUTO


def rate_label(rate: int) -> str:
    if rate == 0:
        return "0, normal"
    return f"{rate:+d}, {'faster' if rate > 0 else 'slower'}"


@dataclass(frozen=True)
class VoiceChoice:
    mode: str = AUTO
    voice_id: str = ""  # a SAPI token id; "" is the Windows default voice
    rate: int = 0  # SAPI's -10..10
    version: int = 0  # bumped on every change, so the worker knows to re-apply


_lock = threading.Lock()
_choice = VoiceChoice()
#: (the voice object's id, the choice version) last applied, so it is set once.
_applied: tuple[int, int] = (0, -1)
#: id(voice) -> the token it was built with: "the Windows default voice" again.
_default_tokens: dict[int, object] = {}


def configure(mode: object = AUTO, voice_id: str = "", rate: object = 0) -> VoiceChoice:
    """Record the app's choice; the speaking thread applies voice and rate."""
    global _choice
    try:
        rate_number = max(-10, min(10, int(rate)))  # type: ignore[call-overload]
    except (TypeError, ValueError):
        rate_number = 0
    with _lock:
        _choice = VoiceChoice(
            normalize_mode(mode), str(voice_id or ""), rate_number, _choice.version + 1
        )
        return _choice


def current() -> VoiceChoice:
    return _choice


def apply_to(voice: object) -> int:
    """Set *voice* (a SAPI ``SpVoice``) to the chosen voice and rate; the version.

    Called only on the thread that built the voice, before each sentence;
    it does the work only when the choice or the voice object changed. A saved voice that has
    gone missing falls back to the Windows default without an error.
    """
    global _applied
    choice = _choice
    if _applied == (id(voice), choice.version):
        return choice.version
    _applied = (id(voice), choice.version)
    try:
        from quill.platform.windows import sapi5

        if id(voice) not in _default_tokens:
            _default_tokens[id(voice)] = getattr(voice, "Voice", None)
        default = _default_tokens[id(voice)]
        if default is not None:
            # The default first, so choosing it again (or a voice since removed,
            # which _select_voice leaves alone) really goes back to it.
            voice.Voice = default  # type: ignore[attr-defined]
        sapi5.apply_settings(voice, voice_id=choice.voice_id)
        voice.Rate = choice.rate  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001 - a voice that cannot be set keeps its own
        pass
    return choice.version


def cut_off() -> None:
    """Stop the sentence being spoken now (any thread); the worker purges it."""
    _cut.set()


def speak(voice: Any, text: str, flags: int) -> None:
    """Speak *text* on the worker until it ends or :func:`cut_off` is called.

    Asynchronous, waiting in 50 ms steps, so a key press reaches a long
    sentence while it plays. A voice without ``WaitUntilDone`` speaks as
    before, in one synchronous call.
    """
    _cut.clear()
    wait = getattr(voice, "WaitUntilDone", None)
    if wait is None:
        voice.Speak(text, flags)
        return
    voice.Speak(text, flags | _SVSF_ASYNC)
    while not wait(50):
        if _cut.is_set():
            voice.Speak("", _SVSF_PURGE | _SVSF_ASYNC)
            return


def stop_speaking() -> None:
    """A key was pressed under Always: the Windows voice stops, its queue emptied.

    An empty utterance with the purge flag; nothing is said, so nothing to braille.
    """
    from quill.platform.windows import prism_bridge as bridge

    bridge._drain_tts(0)
    cut_off()
    if bridge._tts_worker_started:
        bridge._enqueue_tts("", interrupt=True, always=True)


def speak_sample(text: str) -> None:
    """Preferences' Play a Sample: the Windows voice, even with a reader running."""
    from quill.platform.windows import prism_bridge as bridge

    bridge._ensure_tts_worker()
    bridge._enqueue_tts(text, interrupt=True, always=True)


def screen_reader_flag() -> bool:
    """Windows' "a screen reader is in use" flag; False off Windows or on error."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        value = ctypes.c_int(0)
        ok = ctypes.windll.user32.SystemParametersInfoW(  # type: ignore[attr-defined]
            _SPI_GETSCREENREADER, 0, ctypes.byref(value), 0
        )
        return bool(ok) and bool(value.value)
    except Exception:  # noqa: BLE001 - a probe must never raise
        return False


def may_speak(reader_running: bool, *, always: bool = False) -> bool:
    """Whether the Windows voice may speak a message now.

    *reader_running* is the process check; the flag is read here. *always* is
    a message queued under Always (or a sample the listener asked to hear).
    """
    mode = _choice.mode
    if mode == NEVER and not always:
        return False
    if always or mode == ALWAYS:
        return True
    if reader_running:
        return False
    # The flag only once an app has chosen (QUILL Player); every other app
    # keeps the old process-only check, so nothing changes for it.
    return not (_choice.version and screen_reader_flag())
