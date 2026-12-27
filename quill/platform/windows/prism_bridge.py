from __future__ import annotations

import logging
import queue as _queue
import sys
import threading
import time as _time
from dataclasses import dataclass, replace
from importlib import import_module
from typing import Any

from quill.core.speakable import speakable_controls
from quill.platform.macos.sr_detect import (
    cached_screen_reader_active as _macos_screen_reader_active,
)
from quill.platform.windows import self_voice, speech_route
from quill.platform.windows.braille_output import (
    braille_via_accessible_output2,
    braille_via_prism,
    prism_supports_braille,
)
from quill.platform.windows.prism_context import shared_prism_context

logger = logging.getLogger(__name__)


def _sapi_available() -> bool:
    """True when Windows SAPI 5 speech can be reached (the self-voicing fallback)."""
    try:
        from quill.platform.windows import sapi5

        return sapi5.available()
    except Exception:  # noqa: BLE001
        return False


_VALID_BACKENDS = {"auto", "prism", "status_only"}


def _screen_reader_active() -> bool:
    """Cached check for a running screen reader (so 'auto' TTS doesn't double-talk)."""
    from quill.platform.windows.sr_detect import cached_screen_reader_active

    return cached_screen_reader_active()


def normalize_backend_name(value: str | None) -> str:
    raw = (value or "").strip().lower()
    if raw in _VALID_BACKENDS:
        return raw
    return "auto"


# SAPI/COM voice construction is expensive on the first call (hundreds of ms
# for voice enumeration), so the self-voicing engine is a process-wide singleton
# built once on the TTS worker thread and reused for every announcement. A SAPI
# SpVoice is an apartment-threaded COM object: it must be created and spoken to
# on the same thread, which is why it lives on the worker thread instead of
# being shared across callers.
_tts_voice: Any | None = None
_tts_engine_failed: bool = False

# TTS-FALLBACK-ANNOUNCE: callers can check this after startup.
# True means SAPI 5 could not be initialised and the screen-reader fallback is active.
_tts_init_failed: bool = False


def tts_init_failed() -> bool:
    """Return True when SAPI 5 failed to initialise for self-voicing.

    The UI uses this to show a one-shot status-bar prompt:
    "Screen reader fallback active. Press F8 to retry TTS."
    """
    return _tts_init_failed


def _build_tts_voice() -> Any | None:
    """Create the SAPI ``SpVoice`` on the calling (worker) thread, or None.

    A failure flips self-voicing off until :func:`retry_tts_init` clears it.
    """
    global _tts_engine_failed, _tts_init_failed
    if _tts_engine_failed:
        return None
    try:
        from quill.platform.windows import sapi5

        if not sapi5.available():
            raise RuntimeError("SAPI 5 is not available")
        return sapi5.create_voice()
    except Exception:  # noqa: BLE001 - any failure flips us off until retried
        _tts_engine_failed = True
        _tts_init_failed = True
        return None


def retry_tts_init() -> bool:
    """Clear the failure flag so the worker rebuilds the SAPI voice on next use.

    Returns True when SAPI 5 looks usable again. Called from the UI when the user
    presses the F8 retry shortcut shown by the TTS-FALLBACK-ANNOUNCE prompt.
    """
    global _tts_voice, _tts_engine_failed, _tts_init_failed
    _tts_voice = None
    _tts_engine_failed = False
    _tts_init_failed = False
    if not _sapi_available():
        _tts_init_failed = True
        return False
    _ensure_tts_worker()
    return True


def reset_tts_engine_for_tests() -> None:
    """Discard the cached voice and SR cache. Test-only helper."""
    global _tts_voice, _tts_engine_failed, _tts_init_failed
    global _sr_active_cache, _sr_cache_timestamp
    _tts_voice = None
    _tts_engine_failed = False
    _tts_init_failed = False
    _sr_active_cache = None
    _sr_cache_timestamp = 0.0


def flush_tts_for_tests(timeout: float = 2.0) -> None:
    """Block until the TTS worker has processed all queued messages. Test-only.

    Honors *timeout*: :meth:`queue.Queue.join` has no timeout of its own, so if
    the worker never drains the queue this returns after *timeout* seconds
    instead of hanging the test run.
    """
    deadline = _time.monotonic() + timeout
    with _tts_queue.all_tasks_done:
        while _tts_queue.unfinished_tasks:
            remaining = deadline - _time.monotonic()
            if remaining <= 0:
                return
            _tts_queue.all_tasks_done.wait(remaining)


# ------------------------------------------------------------------
# Non-blocking TTS worker (fix #52: speech must not block the UI thread)
# ------------------------------------------------------------------

# SAPI SpVoice.Speak flag: treat the text as plain, not XML markup (#doc-content).
_SVSF_IS_NOT_XML = 16
_SVSF_PURGE_BEFORE_SPEAK = 2  # cut off whatever this voice is still saying first
# Routine messages older than this many are dropped when a newer one arrives:
# speech that lags far behind the keystrokes that caused it is worse than none.
_TTS_STALE_ROUTINE_CAP = 3

# Bound the queue so a wedged/slow SAPI worker cannot let announcements pile up
# without limit (each is a live document-derived string). When full we drop the
# oldest queued announcement rather than block the UI thread — the newest status
# is the one worth speaking.
_TTS_QUEUE_MAXSIZE = 128
_tts_queue: _queue.Queue[str | tuple[str, bool] | None] = _queue.Queue(maxsize=_TTS_QUEUE_MAXSIZE)
_tts_worker_started = False
_tts_worker_lock = threading.Lock()


def _drain_tts(keep: int) -> None:
    """Drop the oldest pending messages until at most *keep* are left."""
    while _tts_queue.qsize() > keep:
        try:
            dropped = _tts_queue.get_nowait()
        except _queue.Empty:
            return
        if dropped is None:  # the stop sentinel is never discarded
            _tts_queue.put_nowait(None)
            return
        _tts_queue.task_done()


def _enqueue_tts(message: str, interrupt: bool = False, always: bool = False) -> None:
    """Queue *message* for the worker, dropping the oldest item when full.

    An *interrupt* message (``force_speech``) replaces everything still waiting
    and purges the voice before it speaks; a routine one leaves only a few stale
    neighbours, so a burst of status messages never plays out minutes late.
    """
    item: Any = (message, interrupt, always) if interrupt or always else message
    if interrupt:
        _drain_tts(0)
        self_voice.cut_off()  # the sentence still playing stops too
    else:
        _drain_tts(_TTS_STALE_ROUTINE_CAP - 1)
    message = item  # type: ignore[assignment]
    while True:
        try:
            _tts_queue.put_nowait(message)
            return
        except _queue.Full:
            try:
                _tts_queue.get_nowait()
                _tts_queue.task_done()
            except _queue.Empty:
                # Drained concurrently between the Full and here; retry the put.
                continue


def _ensure_tts_worker() -> None:
    global _tts_worker_started
    with _tts_worker_lock:
        if _tts_worker_started:
            return
        _tts_worker_started = True
        t = threading.Thread(target=_tts_worker_loop, daemon=True, name="quill-tts-worker")
        t.start()


def prewarm_tts_engine() -> None:
    """Start the TTS worker thread now so SAPI init cost is paid ahead of time.

    SAPI/COM voice construction is the expensive part of the first announcement
    of the session (hundreds of ms). Doing it at startup keeps that cost out of
    the quill_key_timeout window where it could otherwise expire the key prefix
    before the user's next keystroke arrived. The SpVoice is an apartment COM
    object, so it is built on the worker thread that later speaks with it.
    """
    if not _sapi_available():
        return
    _ensure_tts_worker()


def _tts_worker_loop() -> None:
    global _tts_voice
    _tts_voice = _build_tts_voice()
    while True:
        msg = _tts_queue.get()
        if msg is None:
            _tts_queue.task_done()
            break
        interrupt = always = False
        if isinstance(msg, tuple):
            msg, interrupt, always = msg
        if not self_voice.may_speak(_screen_reader_active(), always=always):
            # A reader started while this message waited: never speak over it,
            # and drop what is still queued (it is stale by now).
            _tts_queue.task_done()
            continue
        if _tts_voice is None:
            _tts_voice = _build_tts_voice()
        voice = _tts_voice
        if voice is not None:
            self_voice.apply_to(voice)  # the chosen voice and rate, once per change
            try:
                # Synchronous Speak on this dedicated worker thread; the queue
                # already keeps announcements off the UI thread.
                # SVSFIsNotXML (16): announcements are derived from document
                # content and may begin with '<'. The default (0) makes SAPI
                # parse them as XML markup, so a line like "<tag>" would be
                # swallowed or mis-spoken; this flag forces plain-text speaking.
                # Starting the voice may take long enough for a reader to
                # arrive. Check again before sending even an urgent message.
                if self_voice.may_speak(_screen_reader_active(), always=always):
                    flags = _SVSF_IS_NOT_XML | (_SVSF_PURGE_BEFORE_SPEAK if interrupt else 0)
                    self_voice.speak(voice, msg, flags)  # until done, or cut off
                    # Count a reader that started
                    # during delivery, never an utterance we suppressed.
                    speech_route.note_self_voice(_screen_reader_active())
            except Exception:  # noqa: BLE001
                pass
        _tts_queue.task_done()


@dataclass(frozen=True, slots=True)
class AnnouncementBackendState:
    requested_backend: str
    active_backend: str
    prism_available: bool
    prism_runtime_ready: bool
    backend_name: str
    last_error: str = ""


class AnnouncementEngine:
    def __init__(self, requested_backend: str = "auto") -> None:
        self._runtime_backend: Any | None = None
        # Hold the Prism Context for as long as we hold its backend: the backend
        # borrows from the context and dangles (segfault on speak) if it is GC'd.
        self._prism_context: Any | None = None
        # accessible_output2 Auto speaker, used as the fallback when Prism cannot
        # acquire a live screen-reader backend (more reliable per-reader detection)
        # before we resort to the SAPI self-voice (#700).
        self._ao2_speaker: Any | None = None
        #: The concrete accessible_output2 output for the live reader (#1283).
        #: Braille goes here, never through the Auto wrapper -- Auto.output()
        #: speaks twice and never brailles in the shipped version.
        self._ao2_output: Any | None = None
        #: Mirror announcements to a braille display as well as speech.
        #: Set from Settings.announcement_braille; on by default, because a
        #: braille user was simply not receiving these messages at all (#1283).
        self._braille_enabled = True
        self._state = AnnouncementBackendState(
            requested_backend="auto",
            active_backend="status_only",
            prism_available=False,
            prism_runtime_ready=False,
            backend_name="Status Bar",
            last_error="",
        )
        self.configure(requested_backend)

    def configure(self, requested_backend: str) -> AnnouncementBackendState:
        requested = normalize_backend_name(requested_backend)
        backend, context, probe = _probe_prism_backend()
        prism_available = probe != "missing"
        prism_runtime_ready = backend is not None
        active_backend = "status_only"
        backend_name = "Status Bar"
        last_error = ""
        ao2_speaker: Any | None = None
        ao2_output: Any | None = None

        if requested in {"prism", "auto"}:
            if backend is not None:
                active_backend = "prism"
                backend_name = _backend_name(backend)
            else:
                # Prism could not acquire a live screen-reader backend. Try the
                # accessible_output2 bridge (per-reader is_active() detection is
                # more reliable) before giving up to the SAPI self-voice (#700).
                ao2_speaker, ao2_name, ao2_output = _ao2_live_screen_reader()
                if ao2_speaker is not None:
                    active_backend = "accessible_output2"
                    backend_name = ao2_name or "Screen reader"
                elif requested == "prism":
                    last_error = _probe_to_message(probe)
                elif probe not in {"missing", "runtime_unavailable"}:
                    last_error = _probe_to_message(probe)

        self._runtime_backend = backend if active_backend == "prism" else None
        # Keep the context only while we hold its backend; release it otherwise so
        # a discarded Prism runtime can be collected.
        self._prism_context = context if active_backend == "prism" else None
        self._ao2_speaker = ao2_speaker if active_backend == "accessible_output2" else None
        self._ao2_output = ao2_output if active_backend == "accessible_output2" else None
        self._state = AnnouncementBackendState(
            requested_backend=requested,
            active_backend=active_backend,
            prism_available=prism_available,
            prism_runtime_ready=prism_runtime_ready,
            backend_name=backend_name,
            last_error=last_error,
        )
        return self._state

    def state(self) -> AnnouncementBackendState:
        return self._state

    def can_speak(self) -> bool:
        """Whether announce() can reach a voice now; SAPI/UIA never set state first (#2664)."""
        if self._runtime_backend is not None or self._ao2_speaker is not None:
            return True
        if sys.platform == "darwin" or (sys.platform == "win32" and _screen_reader_active()):
            return True  # VoiceOver / NSSpeech, or the live reader's UIA channel
        return self._state.requested_backend in {"auto", "prism"} and not _tts_engine_failed

    def announce(self, message: str, *, force_speech: bool = False) -> str | None:
        message = speakable_controls(message)  # never "form feed" mid-sentence (2026-10-17)
        if self_voice.current().mode == self_voice.ALWAYS and not _tts_engine_failed:
            # Always: the Windows voice instead of the reader; braille via the service.
            _ensure_tts_worker()
            _enqueue_tts(message, interrupt=force_speech, always=True)
            speech_route.record("sapi_self_voice", "the app chose Always")
            return None
        if self._runtime_backend is None and self._ao2_speaker is not None:
            # accessible_output2 fallback: route to the live screen reader. Like
            # the Prism path, force_speech interrupts so internal-state narration
            # (Tab-indent, QUILL-key chord) is actually voiced; routine status
            # does not interrupt the reader's current utterance.
            try:
                self._ao2_speaker.speak(message, interrupt=force_speech)
            except Exception as exc:  # noqa: BLE001
                error = f"accessible_output2 announcement failed: {exc}"
                self._state = replace(self._state, last_error=error)
                return error
            # #1283: the same message to the braille display. After speech,
            # and never in a way that can prevent it.
            self._braille(message, self._ao2_output, kind="ao2")
            speech_route.record("accessible_output2", "live reader bridge")
            return None
        if self._runtime_backend is None:
            # macOS: when VoiceOver is running, hand the announcement to it via
            # the accessibility API (the system voice the user already hears) and
            # never self-voice over it. When VoiceOver is OFF, self-voice via the
            # native macOS TTS backend (NSSpeechSynthesizer) so a low-vision Mac
            # user without VoiceOver still hears announcements instead of every
            # self._announce(...) being silently swallowed (#2). Mirrors the
            # Windows SAPI self-voice fallback below.
            if sys.platform == "darwin":
                if _macos_screen_reader_active():
                    try:
                        from quill.platform.macos.announce import announce as voiceover_announce

                        voiceover_announce(message)
                    except Exception as exc:  # noqa: BLE001
                        logger.warning("macOS VoiceOver announce failed: %s", exc)
                    return None
                try:
                    from quill.platform.macos import tts as macos_tts

                    if macos_tts.available():
                        macos_tts.speak_announcement(message)
                        self._state = replace(
                            self._state,
                            active_backend="speech",
                            backend_name="System Speech",
                            last_error="",
                        )
                except Exception as exc:  # noqa: BLE001
                    logger.warning("macOS self-voice announce failed: %s", exc)
                return None
            # Windows/Linux: only speak via system TTS when NO screen reader is
            # running — otherwise it talks over Narrator/NVDA/JAWS (the screen
            # reader already reads the UI through the accessibility API).
            # This branch is only reachable when no speech bridge could be
            # acquired: with NVDA/JAWS live, Prism/accessible_output2 handle
            # announcements above (including force_speech interrupts), so a
            # detected-but-unbridged reader here is Narrator (#966) — and the
            # earlier force_speech bypass made the SAPI self-voice talk right
            # over it (One Core reading the control while QUILL's SAPI voice
            # repeated the announcement). A live reader now always wins:
            # first QUILL asks the reader itself to speak the message (a UIA
            # notification event — Narrator's own announcement channel, in the
            # user's own One Core voice), and failing that the message lands
            # in the status bar. Never the SAPI self-voice over a live reader.
            if sys.platform == "win32" and _screen_reader_active():
                try:
                    from quill.platform.windows import narrator_announce

                    if narrator_announce.announce(message, important=force_speech):
                        speech_route.record("uia_notification", "reader detected, no bridge")
                        self._state = replace(
                            self._state,
                            active_backend="uia_notification",
                            backend_name="Screen reader (UIA notification)",
                            last_error="",
                        )
                        return None
                except Exception as exc:  # noqa: BLE001 - fall through to status bar
                    logger.debug("UIA notification announce failed: %s", exc)
                speech_route.record("status_bar_only", "reader detected, UIA failed")
                return None  # status bar only; no double talk (#966)
            if (
                self._state.requested_backend in {"auto", "prism"}
                and not _tts_engine_failed
                and self_voice.may_speak(_screen_reader_active())
            ):
                # Queue speech to the worker thread without resolving the voice
                # here: building the SAPI SpVoice costs hundreds of ms the first
                # time and the worker builds the singleton itself, so resolving
                # it on the caller (the UI thread) would block for that long on
                # the first announcement of the session.
                _ensure_tts_worker()
                _enqueue_tts(message, interrupt=force_speech)
                speech_route.record("sapi_self_voice", "no screen reader detected")
                self._state = replace(
                    self._state,
                    active_backend="speech",
                    backend_name="System Speech",
                    last_error="",
                )
            return None
        speak = getattr(self._runtime_backend, "speak", None)
        if not callable(speak):
            error = "Active Prism backend does not expose speak()."
            self._state = replace(self._state, last_error=error)
            return error
        # force_speech callers (Tab-indent, QUILL-key chord prefix, ...) narrate internal
        # state the screen reader has no focus/control change to read on its own. Queued
        # behind the reader's utterance (interrupt=False) they are routinely dropped ("the
        # indentation announcement is gone"), so they interrupt; routine status does not.
        try:
            speak(message, interrupt=force_speech)
        except TypeError:
            speak(message)
        except Exception as exc:  # noqa: BLE001
            error = f"Prism announcement failed: {exc}"
            self._state = replace(self._state, last_error=error)
            return error
        # #1283: mirror to the braille display when the backend supports it.
        self._braille(message, self._runtime_backend, kind="prism")
        speech_route.record(f"prism:{self._state.backend_name}", "live reader bridge")
        return None

    def braille(self, message: str) -> str:
        """Write *message* to the braille display only; "" or an error string.

        The public entry point the announcement service's BrailleSink uses
        (#1293). The engine still owns the bridge and its capability checks; the
        decision about *whether* to write is the policy's now -- which buys dedupe,
        sticky errors and the compact style. ``announce()`` keeps its own inline
        braille for hosts that have not adopted the service yet.
        """
        message = speakable_controls(message)
        if self._runtime_backend is not None:
            return braille_via_prism(self._runtime_backend, message)
        if self._ao2_output is not None:
            return braille_via_accessible_output2(self._ao2_output, message)
        return ""

    def set_braille_enabled(self, enabled: bool) -> None:
        """Turn braille mirroring on or off (Settings.announcement_braille)."""
        self._braille_enabled = bool(enabled)

    def braille_supported(self) -> bool:
        """True when the active backend can write to a braille display."""
        if self._runtime_backend is not None:
            return prism_supports_braille(self._runtime_backend)
        return self._ao2_output is not None and callable(getattr(self._ao2_output, "braille", None))

    def _braille(self, message: str, target: Any | None, *, kind: str) -> None:
        """Mirror *message* to the braille display; never raises (#1283).

        A braille failure is recorded, not propagated: the user has already
        heard the announcement, and losing speech because a display was
        unplugged would be a far worse bug than a blank display."""
        if not self._braille_enabled or target is None:
            return
        if kind == "prism":
            error = braille_via_prism(target, message)
        else:
            error = braille_via_accessible_output2(target, message)
        if error:
            self._state = replace(self._state, last_error=error)

    def diagnostics_environment(self) -> dict[str, object]:
        return {
            "announcement_backend_requested": self._state.requested_backend,
            "announcement_backend_active": self._state.active_backend,
            "announcement_backend_name": self._state.backend_name,
            "announcement_prism_available": self._state.prism_available,
            "announcement_prism_runtime_ready": self._state.prism_runtime_ready,
            "announcement_backend_error": self._state.last_error,
            "announcement_braille_enabled": self._braille_enabled,
            "announcement_braille_supported": self.braille_supported(),
            "announcement_braille_active": self._braille_enabled and self.braille_supported(),
            **speech_route.diagnostics_block(),
        }


# Prism screen-reader backends in preference order. acquire_best() can return a
# backend for a reader that is NOT actually running (observed: NVDA returned while
# JAWS is the live reader). Its runtime check then fails and QUILL silently drops
# to the SAPI self-voice in a foreign voice. We instead pick the first SR backend
# that reports it is live at runtime, preferring the reader QUILL detected. SAPI /
# OneCore are deliberately excluded here — self-voicing is the separate fallback,
# so we never talk over the screen reader with a different voice. (#700)
_PRISM_SR_BACKEND_NAMES: tuple[str, ...] = (
    "JAWS",
    "NVDA",
    "SYSTEM_ACCESS",
    "WINDOW_EYES",
    "ZDSR",
    "ZOOM_TEXT",
    "SENSE_READER",
    "PC_TALKER",
    "BOY_PC_READER",
    "ORCA",
    "SPEECH_DISPATCHER",
)

# QUILL's screen-reader detector names -> Prism BackendId member names.
_SR_NAME_TO_PRISM_BACKEND: dict[str, str] = {
    "jaws": "JAWS",
    "nvda": "NVDA",
}


def _probe_prism_backend() -> tuple[Any | None, Any | None, str]:
    """Return ``(backend, context, probe)``.

    The ``context`` is returned alongside the backend because a Prism ``Backend``
    borrows from its ``Context``: if the context is garbage-collected the backend
    dangles and ``speak()`` segfaults. The caller must keep the context alive for
    as long as it uses the backend (#700). It was never observed before because
    on machines where acquire_best() picked an inactive reader we always fell back
    to status-only and never spoke through Prism.
    """
    prism_module = _import_prism_module()
    if prism_module is None:
        return None, None, "missing"
    try:
        context = shared_prism_context(prism_module)  # never freed: see prism_context
    except Exception:  # noqa: BLE001
        return None, None, "context_error"
    # Prefer the SR backend that is live at runtime (matching the running reader)
    # over acquire_best(), which does not runtime-check its pick (#700).
    runtime_backend = _acquire_live_screen_reader(prism_module, context)
    if runtime_backend is not None:
        return runtime_backend, context, "ok"
    try:
        backend = context.acquire_best()
    except Exception:  # noqa: BLE001
        return None, None, "acquire_error"
    features = getattr(backend, "features", None)
    runtime_flag = getattr(features, "is_supported_at_runtime", True)
    if not runtime_flag:
        return None, None, "runtime_unavailable"
    return backend, context, "ok"


def _acquire_live_screen_reader(prism_module: Any, context: Any) -> Any | None:
    """Return the first screen-reader backend that is live at runtime, or None.

    Tries the screen reader QUILL detected first, then a fixed preference list.
    Returns None on any older/stub Prism that lacks ``acquire``/``BackendId`` so
    the caller falls back to ``acquire_best()`` (keeps fakes and tests working).
    """
    acquire = getattr(context, "acquire", None)
    backend_id_enum = getattr(prism_module, "BackendId", None)
    if not callable(acquire) or backend_id_enum is None:
        return None
    ordered: list[str] = []
    try:
        from quill.platform.windows.sr_detect import detect_screen_reader

        detection = detect_screen_reader()
        if detection.detected:
            mapped = _SR_NAME_TO_PRISM_BACKEND.get(detection.name.strip().lower())
            if mapped:
                ordered.append(mapped)
    except Exception:  # noqa: BLE001 - detection must never break announcement setup
        pass
    for name in _PRISM_SR_BACKEND_NAMES:
        if name not in ordered:
            ordered.append(name)
    for name in ordered:
        member = getattr(backend_id_enum, name, None)
        if member is None:
            continue
        try:
            backend = acquire(member)
        except Exception:  # noqa: BLE001 - try the next candidate
            continue
        features = getattr(backend, "features", None)
        if getattr(features, "is_supported_at_runtime", False):
            return backend
    return None


# accessible_output2 fallback. Its Auto speaker exposes a per-output is_active()
# that reliably reports the *running* screen reader, which is why it is a better
# fallback than Prism's "best" guess when Prism cannot acquire a live backend.
_ao2_auto: Any | None = None
_ao2_load_failed: bool = False


def _ao2_speaker_singleton() -> Any | None:
    """Return a cached accessible_output2 Auto instance, or None if unavailable."""
    global _ao2_auto, _ao2_load_failed
    if _ao2_load_failed:
        return None
    if _ao2_auto is None:
        try:
            from accessible_output2.outputs.auto import Auto

            _ao2_auto = Auto()
        except Exception:  # noqa: BLE001 - optional dependency / load failure
            _ao2_load_failed = True
            return None
    return _ao2_auto


def _ao2_live_screen_reader() -> tuple[Any | None, str | None, Any | None]:
    """Return ``(speaker, reader_name, output)`` for a live screen reader.

    ``(None, None, None)`` when no reader is live. The third value is the
    *concrete* output (JAWS, NVDA, ...) rather than the ``Auto`` wrapper,
    because braille must be sent to the concrete one (#1283).

    SAPI5 is skipped: accessible_output2 always reports it active and it is our
    own self-voice fallback, not a screen reader — using it here would talk over
    the reader with a foreign voice.
    """
    speaker = _ao2_speaker_singleton()
    if speaker is None:
        return None, None, None
    try:
        outputs = list(getattr(speaker, "outputs", []))
    except Exception:  # noqa: BLE001
        return None, None, None
    for output in outputs:
        if type(output).__name__.lower() == "sapi5":
            continue
        try:
            if output.is_active():
                name = getattr(output, "name", "") or type(output).__name__
                return speaker, str(name), output
        except Exception:  # noqa: BLE001 - probe the next output
            continue
    return None, None, None


def _reset_ao2_for_tests() -> None:
    """Discard the cached accessible_output2 speaker. Test-only helper."""
    global _ao2_auto, _ao2_load_failed
    _ao2_auto = None
    _ao2_load_failed = False


def _import_prism_module() -> Any | None:
    for module_name in ("prism", "prismatoid"):
        try:
            return import_module(module_name)
        except Exception:  # noqa: BLE001
            continue
    return None


def _backend_name(backend: Any) -> str:
    raw = getattr(backend, "name", None)
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    return "Prism"


def _probe_to_message(probe: str) -> str:
    messages = {
        "missing": "Prism is not installed.",
        "context_error": "Prism failed to initialize context.",
        "acquire_error": "Prism could not acquire a backend.",
        "runtime_unavailable": "Prism backend is not active at runtime.",
    }
    return messages.get(probe, "Unknown Prism backend error.")
