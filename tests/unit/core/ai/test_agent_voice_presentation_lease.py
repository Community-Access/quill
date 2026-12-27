"""Actual owner presentation epoch with real readback and synthetic local transport."""

from queue import Queue
from threading import Event, Thread
from types import SimpleNamespace

import pytest

from quill.core.ai.agent_local_readback import AgentLocalReadback
from quill.core.ai.agent_presenting import Presenting
from quill.core.announce.message import Announcement, Channel
from quill.core.announce.service import AnnouncementService
from quill.core.announce.sinks import BaseSink
from quill.core.read_aloud import ReadAloudController, VoiceOption
from quill.core.settings import Settings
from quill.ui.agent_voice_privacy import VOICE_HELD, VoicePresentationLease

SECRET = "private voice reply phrase"


class Sink(BaseSink):
    channel = Channel.SPEECH

    def __init__(self):
        super().__init__()
        self.words = []

    def deliver(self, announcement: Announcement):
        self.words.append(announcement.text)


class Playback(ReadAloudController):
    def __init__(self, during_start=lambda: None):
        self.calls = []
        self.stops = 0
        self._thread = None
        self.during_start = during_start
        self.release = Event()

    def start(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        self.during_start()

    def stop(self):
        self.stops += 1

    def start_delayed_worker(self):
        self._thread = Thread(target=self.release.wait, daemon=True)
        self._thread.start()


def rig(*, during_catalog=False, during_start=False, fail_start=False):
    sink = Sink()
    service = AnnouncementService([sink])
    settings = Settings(agent_voice_output_enabled=True)
    owner = SimpleNamespace(settings=settings)
    window = SimpleNamespace()
    callbacks = Queue()
    factory_calls = []

    def transition():
        service.set_presentation_protection(Presenting(True))
        service.set_presentation_protection(None)

    def start_hook():
        if during_start:
            transition()
            # A native controller could create its worker after a reentrant
            # stop returned. The exact controller must be stopped again.
            playback.start_delayed_worker()
            if fail_start:
                raise RuntimeError("Synthetic start failed after transition")

    playback = Playback(start_hook)

    def catalog():
        if during_catalog:
            transition()
        return {"sapi5": [VoiceOption("local", "Local")]}

    def factory():
        factory_calls.append(True)
        return playback

    bridge = AgentLocalReadback(
        announcements=service,
        post=lambda fn, *args: callbacks.put((fn, args)),
        status=lambda _: None,
        catalog=catalog,
        factory=factory,
    )
    lease = VoicePresentationLease(
        service,
        window=window,
        owner=owner,
        current=lambda: owner.settings is settings,
        stop=bridge.stop,
    )
    bridge.output_allowed = lambda: not lease.hold_reply()
    return SimpleNamespace(
        service=service,
        sink=sink,
        owner=owner,
        window=window,
        settings=settings,
        bridge=bridge,
        lease=lease,
        playback=playback,
        callbacks=callbacks,
        factory_calls=factory_calls,
    )


def test_transition_during_voice_resolution_does_not_start_or_fall_back():
    state = rig(during_catalog=True)
    fallback = []
    try:
        assert not state.bridge.deliver(
            SECRET, state.settings, agent_engine="codex", fallback_announce=fallback.append
        )
        assert not state.factory_calls and not state.playback.calls and not fallback
        assert state.sink.words == [VOICE_HELD]
        assert state.lease.hold_reply()
        assert state.sink.words == [VOICE_HELD]  # no notification flood
    finally:
        state.lease.close()


def test_transition_inside_start_stops_exact_late_worker_and_rejects_completion():
    state = rig(during_start=True)
    complete, fallback = [], []
    try:
        assert not state.bridge.deliver(
            SECRET,
            state.settings,
            agent_engine="codex",
            conversation_mode=True,
            on_complete=complete.append,
            fallback_announce=fallback.append,
        )
        assert len(state.playback.calls) == 1
        assert state.playback.stops >= 2
        assert not state.bridge.ready_to_listen()
        # Actual readback callback cannot notify the old conversation.
        state.playback.calls[0][1]["on_state_change"]("idle")
    finally:
        state.playback.release.set()
        if state.playback._thread is not None:
            state.playback._thread.join(timeout=2)
    try:
        callback, args = state.callbacks.get(timeout=2)
        callback(*args)
        assert not complete and not fallback
        assert state.bridge.ready_to_listen()
        assert state.sink.words == [VOICE_HELD]
        assert not state.bridge.deliver(SECRET, state.settings, agent_engine="codex")
        assert len(state.playback.calls) == 1
    finally:
        state.lease.close()


def test_direct_window_policy_and_replaced_owner_never_replay_old_voice():
    state, other = rig(), rig()
    try:
        assert state.bridge.deliver("ordinary answer", state.settings, agent_engine="codex")
        state.window._presentation_policy = Presenting(True)
        assert not state.bridge.deliver(SECRET, state.settings, agent_engine="codex")
        state.window._presentation_policy = Presenting(False)
        assert not state.bridge.deliver(SECRET, state.settings, agent_engine="codex")
        assert len(state.playback.calls) == 1 and state.sink.words == [VOICE_HELD]
        assert other.bridge.deliver("other owner", other.settings, agent_engine="codex")
        other.owner.settings = Settings()
        assert not other.bridge.deliver(SECRET, other.settings, agent_engine="codex")
        assert len(other.playback.calls) == 1 and not other.sink.words
    finally:
        state.lease.close()
        other.lease.close()
        state.bridge.stop()
        other.bridge.stop()


def test_transition_then_start_error_stops_exact_controller_without_raw_fallback():
    state = rig(during_start=True, fail_start=True)
    fallback = []
    try:
        assert not state.bridge.deliver(
            SECRET, state.settings, agent_engine="codex", fallback_announce=fallback.append
        )
        assert state.playback.stops >= 2 and not state.bridge.ready_to_listen()
        assert not fallback and state.sink.words == [VOICE_HELD]
    finally:
        state.playback.release.set()
        if state.playback._thread is not None:
            state.playback._thread.join(timeout=2)
        state.lease.close()
    assert state.bridge.ready_to_listen()


def test_failed_stop_is_not_a_successful_owner_transition():
    service = AnnouncementService()

    def cannot_stop():
        raise RuntimeError("Synthetic controller stop failure")

    lease = VoicePresentationLease(
        service,
        window=SimpleNamespace(),
        owner=None,
        current=lambda: True,
        stop=cannot_stop,
    )
    try:
        with pytest.raises(RuntimeError, match="could not be invalidated"):
            service.set_presentation_protection(Presenting(True))
        assert service.presentation_active
        assert lease.hold_reply()
    finally:
        lease.close()
