"""Hey QUILL: a command heard before always-listening was switched off does not run
(#3835 row 7).

The command window records for four seconds and is then transcribed in the
background. If the listener switched always-listening off in between, the
transcript still reached the dispatcher and the command ran.
"""

from __future__ import annotations

from types import SimpleNamespace

from quill.ui.main_frame_speech_voice import VoiceInteractionMixin


def _host(state: str) -> SimpleNamespace:
    host = SimpleNamespace(_wake=SimpleNamespace(state=state), dispatched=[])
    host._wake_dispatch_inline = host.dispatched.append
    return host


def test_a_command_transcribed_after_listening_stopped_is_dropped() -> None:
    host = _host("off")
    VoiceInteractionMixin._wake_on_command(host, "save")  # type: ignore[arg-type]
    assert host.dispatched == []


def test_a_command_while_listening_still_runs() -> None:
    host = _host("command")
    VoiceInteractionMixin._wake_on_command(host, "save")  # type: ignore[arg-type]
    assert host.dispatched == ["save"]
