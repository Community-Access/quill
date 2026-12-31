"""Every way a QUILL app can make a screen reader say or braille a message.

The probe sends the same sentence through each one while the tester is reading
a text box, to learn which of them takes the braille display away and whether
the display comes back. Each sender returns a short string for the report and
never raises: a bridge that is missing is a result, not a crash.
"""

from __future__ import annotations

from typing import Any

_PRISM_READERS = ("JAWS", "NVDA", "SYSTEM_ACCESS", "ZDSR", "ZOOM_TEXT", "WINDOW_EYES")

_prism_state: tuple[Any, Any, str] | None = None
_ao2_state: tuple[Any, str] | None = None
_jaws_api: Any = None
_quill_engine: Any = None
_quill_service: Any = None
_lite_voice: Any = None


def _prism() -> tuple[Any, Any, str]:
    """(backend, context, name). The context must stay alive beside the backend."""
    global _prism_state
    if _prism_state is not None:
        return _prism_state
    module = None
    why = ""
    for name in ("prism", "prismatoid"):
        try:
            module = __import__(name)
            break
        except Exception as exc:  # noqa: BLE001
            why = why or repr(exc)
    if module is None:
        _prism_state = (None, None, f"Prism could not be loaded: {why}")
        return _prism_state
    try:
        context = module.Context()
    except Exception as exc:  # noqa: BLE001
        _prism_state = (None, None, f"Prism context failed: {exc!r}")
        return _prism_state
    for reader in _PRISM_READERS:
        member = getattr(module.BackendId, reader, None)
        if member is None:
            continue
        try:
            backend = context.acquire(member)
        except Exception:  # noqa: BLE001, S112
            continue
        if getattr(backend.features, "is_supported_at_runtime", False):
            _prism_state = (backend, context, f"Prism {reader}")
            return _prism_state
    _prism_state = (None, None, "Prism found no running screen reader")
    return _prism_state


def _ao2() -> tuple[Any, str]:
    global _ao2_state
    if _ao2_state is not None:
        return _ao2_state
    try:
        from accessible_output2.outputs.auto import Auto

        for output in Auto().outputs:
            if type(output).__name__.lower() == "sapi5":
                continue
            try:
                if output.is_active():
                    _ao2_state = (output, f"accessible_output2 {type(output).__name__}")
                    return _ao2_state
            except Exception:  # noqa: BLE001, S112
                continue
        _ao2_state = (None, "accessible_output2 found no running screen reader")
    except Exception as exc:  # noqa: BLE001
        _ao2_state = (None, f"accessible_output2 is not available: {exc!r}")
    return _ao2_state


def _jaws() -> Any:
    global _jaws_api
    if _jaws_api is None:
        import comtypes.client

        _jaws_api = comtypes.client.CreateObject("FreedomSci.JawsApi", dynamic=True)
    return _jaws_api


def _quote(text: str) -> str:
    return text.replace('"', "'")


def _quill() -> Any:
    """QUILL's own announcement engine, built the way the apps build it."""
    global _quill_engine
    if _quill_engine is None:
        from quill.platform.windows.prism_bridge import AnnouncementEngine

        _quill_engine = AnnouncementEngine("auto")
        configure = getattr(_quill_engine, "configure", None)
        if callable(configure):
            configure("auto")
    return _quill_engine


def _service() -> Any:
    """QUILL's announcement service, wired the way AppShell wires it for the apps:
    sound, speech, then braille through the burst coalescer."""
    global _quill_service
    if _quill_service is None:
        from quill.core.settings import load_settings
        from quill.platform.sr_announce import set_announce_handler
        from quill.platform.windows.prism_bridge import AnnouncementEngine
        from quill.ui.announce_shim import build_announcement
        from quill.ui.announce_wiring import build_announcement_service

        class Host:
            def __init__(self) -> None:
                self.settings = load_settings()
                backend = getattr(self.settings, "announcement_backend", "auto")
                self._announcement_engine = AnnouncementEngine(backend)
                self._announcement_engine.set_braille_enabled(
                    bool(getattr(self.settings, "announcement_braille", True))
                )

            def _set_status_quiet(self, _message: str) -> None:
                return None

        host = Host()
        service = build_announcement_service(host)
        _quill_service = (service, host, build_announcement)
        # dialog_contract's list type-ahead says "No match" through this hook.
        set_announce_handler(lambda message: service.announce(build_announcement(message)))
    return _quill_service


def _lite() -> Any:
    global _lite_voice
    if _lite_voice is None:
        from quill.apps.lite_voice import ScreenReaderVoice

        _lite_voice = ScreenReaderVoice()
    return _lite_voice


#: The last message sent and how, so Repeat Last Message can show it again.
LAST: tuple[str, str] | None = None
#: Called with (method, text, answer) after every send; the probe logs with it.
on_send: Any = None


def send(method: str, text: str) -> str:
    """Send *text* by *method*; return what happened, for the report."""
    global LAST
    try:
        answer = _SENDERS[method](text)
    except KeyError:
        answer = f"unknown method {method}"
    except Exception as exc:  # noqa: BLE001 - the answer goes in the report
        answer = f"FAILED {type(exc).__name__}: {exc}"
    if method != "repeat":
        LAST = (method, text)
    if on_send is not None:
        try:
            on_send(method, text, answer)
        except Exception:  # noqa: BLE001, S110 - logging must never break a send
            pass
    return answer


def reader() -> str:
    """JAWS, NVDA or neither, from what Prism found running."""
    name = _prism()[2]
    for wanted in ("JAWS", "NVDA"):
        if wanted in name:
            return wanted
    return ""


def repeat_last() -> str:
    """Show the last message again: spoken, and as a flash on the display."""
    if LAST is None:
        return "no message has been sent yet"
    return send("repeat", LAST[1])


def _repeat(text: str) -> str:
    return _flash(text) + "; " + _speak_only(text)


def _flash(text: str) -> str:
    """A braille message that leaves by itself, by the best route for the reader.

    JAWS: one call to its public COM function BrailleMessage (not a script).
    NVDA and others: Prism's braille call, which NVDA shows as a flash.
    """
    if reader() == "JAWS":
        return _jaws_braille_message(text)
    return _prism_braille_only(text)


def _speak_only(text: str) -> str:
    if reader() == "JAWS":
        return _jaws_say_string(text)
    return _prism_speak_only(text)


def _short_form(text: str) -> str:
    """Speech and braille carry different text: "long form|short form"."""
    spoken, _, short = text.partition("|")
    return _speak_only(spoken) + "; " + _flash(short or spoken)


def _service_warning(text: str) -> str:
    service, host, build = _service()
    from quill.core.announce.message import Severity

    report = service.announce(build(text, severity=Severity.WARNING))
    name = getattr(host._announcement_engine.state(), "backend_name", "?")
    return (
        f"sent by QUILL AnnouncementService as a warning ({name}): "
        f"spoke={getattr(report, 'spoke', '?')}, brailled={getattr(report, 'brailled', '?')}"
    )


def _quill_announce(text: str) -> str:
    engine = _quill()
    error = engine.announce(text)
    state = engine.state()
    return f"sent by QUILL engine ({getattr(state, 'backend_name', '?')}); error={error!r}"


def _quill_service_announce(text: str) -> str:
    service, host, build = _service()
    report = service.announce(build(text, force=False))
    name = getattr(host._announcement_engine.state(), "backend_name", "?")
    return (
        f"sent by QUILL AnnouncementService ({name}): spoke={getattr(report, 'spoke', '?')}, "
        f"brailled={getattr(report, 'brailled', '?')}, failed={getattr(report, 'failed', '?')}"
    )


def _lite_voice_speak(text: str) -> str:
    voice = _lite()
    voice.speak(text, interrupt=False)
    return f"sent by QUILL Lite ScreenReaderVoice ({voice.backend_name()})"


def _prism_speak_braille(text: str) -> str:
    backend, _context, name = _prism()
    if backend is None:
        return name
    backend.speak(text, interrupt=False)
    backend.braille(text)
    return f"sent: speak() then braille() by {name}"


def _prism_braille_only(text: str) -> str:
    backend, _context, name = _prism()
    if backend is None:
        return name
    backend.braille(text)
    return f"sent: braille() only by {name}"


def _prism_speak_only(text: str) -> str:
    backend, _context, name = _prism()
    if backend is None:
        return name
    backend.speak(text, interrupt=False)
    return f"sent: speak() only by {name}"


def _ao2_speak_braille(text: str) -> str:
    output, name = _ao2()
    if output is None:
        return name
    output.speak(text, interrupt=False)
    output.braille(text)
    return f"sent: speak() then braille() by {name}"


def _jaws_braille_string(text: str) -> str:
    answer = _jaws().RunFunction(f'BrailleString("{_quote(text)}")')
    return f"sent: JAWS RunFunction BrailleString; returned {answer!r}"


def _jaws_braille_message(text: str) -> str:
    answer = _jaws().RunFunction(f'BrailleMessage("{_quote(text)}")')
    return f"sent: JAWS RunFunction BrailleMessage; returned {answer!r}"


def _jaws_say_string(text: str) -> str:
    answer = _jaws().SayString(text, False)
    return f"sent: JAWS SayString, no braille; returned {answer!r}"


def _uia_notification(text: str) -> str:
    from quill.platform.windows import narrator_announce

    return f"sent: UIA notification; returned {narrator_announce.announce(text)!r}"


_SENDERS = {
    "quill": _quill_announce,
    "quill_service": _quill_service_announce,
    "lite_voice": _lite_voice_speak,
    "prism_speak_braille": _prism_speak_braille,
    "prism_braille_only": _prism_braille_only,
    "prism_speak_only": _prism_speak_only,
    "ao2_speak_braille": _ao2_speak_braille,
    "jaws_braille_string": _jaws_braille_string,
    "jaws_braille_message": _jaws_braille_message,
    "jaws_say_string": _jaws_say_string,
    "uia_notification": _uia_notification,
    "flash": _flash,
    "speak_only": _speak_only,
    "short_form": _short_form,
    "service_warning": _service_warning,
    "repeat": _repeat,
}


def describe() -> dict[str, str]:
    """Which bridges this machine has, for the report's first page."""
    found: dict[str, str] = {}
    try:
        found["prism"] = _prism()[2]
    except Exception as exc:  # noqa: BLE001
        found["prism"] = f"error {exc!r}"
    try:
        found["accessible_output2"] = _ao2()[1]
    except Exception as exc:  # noqa: BLE001
        found["accessible_output2"] = f"error {exc!r}"
    return found
