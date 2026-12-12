"""Tests for :mod:`quill.platform.sound_player`.

Uses an injected ``_RecordingBackend`` so no audio hardware is touched and
no async behaviour needs to be waited on -- ``play_wav`` records synchronously.
"""

from __future__ import annotations

import time

from quill.core.sound_pack import SoundPack
from quill.platform.sound_player import (
    _COOLDOWN_S,
    SoundPlayer,
    _NSSoundBackend,
    _NullBackend,
    _WavBackend,
    _WinsoundBackend,
)

_WAV_A = b"WAV-A"
_WAV_B = b"WAV-B"


# ---------------------------------------------------------------------------
# Test backend
# ---------------------------------------------------------------------------


class _RecordingBackend:
    """Synchronous backend that records played bytes."""

    def __init__(self) -> None:
        self.played: list[bytes] = []
        self.shutdown_called: bool = False

    def play_wav(self, wav: bytes) -> None:
        self.played.append(wav)

    def set_volume(self, volume: float) -> None:
        # Plain recording backend models "no volume control" — silently ignored.
        pass

    def shutdown(self, timeout: float = 2.0) -> None:
        self.shutdown_called = True


def _player(*event_ids: str, wav: bytes = _WAV_A) -> tuple[SoundPlayer, _RecordingBackend]:
    backend = _RecordingBackend()
    pack = SoundPack(
        name="Test",
        author="",
        description="",
        license="",
        events={eid: wav for eid in event_ids},
    )
    player = SoundPlayer(backend=backend)
    player.load_pack(pack)
    return player, backend


# ---------------------------------------------------------------------------
# _WavBackend protocol
# ---------------------------------------------------------------------------


def test_recording_backend_satisfies_protocol() -> None:
    assert isinstance(_RecordingBackend(), _WavBackend)


def test_null_backend_satisfies_protocol() -> None:
    assert isinstance(_NullBackend(), _WavBackend)


def test_nssound_backend_satisfies_protocol() -> None:
    # __new__ bypasses __init__ (which imports AppKit, unavailable off macOS);
    # the protocol check only inspects methods, not construction.
    assert isinstance(_NSSoundBackend.__new__(_NSSoundBackend), _WavBackend)


def test_the_blocking_protocol_is_the_optional_half() -> None:
    """Three shipped backends do not implement it, and that is allowed.

    ``play_wav_blocking`` was briefly a fourth method on ``_WavBackend``, which
    made ``isinstance`` say no to ``_NullBackend``, ``_RecordingBackend`` and
    ``_NSSoundBackend`` -- a protocol describing something other than the code.
    ``play_and_wait`` checks for the method before calling it, so the two
    protocols are the honest shape.
    """
    from quill.platform.sound_backends import BlockingWavBackend

    assert not isinstance(_NullBackend(), BlockingWavBackend)
    assert not isinstance(_RecordingBackend(), BlockingWavBackend)


# ---------------------------------------------------------------------------
# Basic playback
# ---------------------------------------------------------------------------


def test_play_known_event() -> None:
    player, backend = _player("abbreviation_expanded", wav=_WAV_A)
    player.play("abbreviation_expanded")
    assert backend.played == [_WAV_A]


def test_play_unknown_event_is_silent() -> None:
    player, backend = _player("abbreviation_expanded")
    player.play("no_such_event")
    assert backend.played == []


def test_play_multiple_distinct_events() -> None:
    backend = _RecordingBackend()
    pack = SoundPack(
        name="T",
        author="",
        description="",
        license="",
        events={"abbreviation_expanded": _WAV_A, "document_saved": _WAV_B},
    )
    player = SoundPlayer(backend=backend)
    player.load_pack(pack)
    player.play("abbreviation_expanded")
    player.play("document_saved")
    assert set(backend.played) == {_WAV_A, _WAV_B}


def test_empty_pack_is_silent() -> None:
    backend = _RecordingBackend()
    player = SoundPlayer(backend=backend)
    player.load_pack(SoundPack(name="Empty", author="", description="", license=""))
    player.play("abbreviation_expanded")
    assert backend.played == []


# ---------------------------------------------------------------------------
# Mute
# ---------------------------------------------------------------------------


def test_muted_player_is_silent() -> None:
    player, backend = _player("abbreviation_expanded")
    player.set_muted(True)
    player.play("abbreviation_expanded")
    assert backend.played == []


def test_toggle_mute_flips_state() -> None:
    backend = _RecordingBackend()
    player = SoundPlayer(backend=backend)
    assert player.muted is False
    assert player.toggle_mute() is True
    assert player.muted is True
    assert player.toggle_mute() is False


def test_unmuting_restores_playback() -> None:
    player, backend = _player("abbreviation_expanded")
    player.set_muted(True)
    player.play("abbreviation_expanded")
    player.set_muted(False)
    player.play("abbreviation_expanded")
    assert len(backend.played) == 1


# ---------------------------------------------------------------------------
# Disabled events
# ---------------------------------------------------------------------------


def test_disabled_event_is_silent() -> None:
    backend = _RecordingBackend()
    pack = SoundPack(
        name="T",
        author="",
        description="",
        license="",
        events={"abbreviation_expanded": _WAV_A, "document_saved": _WAV_B},
    )
    player = SoundPlayer(backend=backend)
    player.load_pack(pack, disabled=frozenset({"abbreviation_expanded"}))
    player.play("abbreviation_expanded")
    player.play("document_saved")
    assert backend.played == [_WAV_B]


def test_set_disabled_updates_filter() -> None:
    backend = _RecordingBackend()
    pack = SoundPack(
        name="T",
        author="",
        description="",
        license="",
        events={"abbreviation_expanded": _WAV_A, "document_saved": _WAV_B},
    )
    player = SoundPlayer(backend=backend)
    player.load_pack(pack)
    player.set_disabled(frozenset({"document_saved"}))
    player.play("abbreviation_expanded")
    player.play("document_saved")
    assert backend.played == [_WAV_A]


# ---------------------------------------------------------------------------
# Cooldown
# ---------------------------------------------------------------------------


def test_rapid_duplicate_events_are_deduplicated() -> None:
    player, backend = _player("abbreviation_expanded")
    player.play("abbreviation_expanded")
    player.play("abbreviation_expanded")
    assert len(backend.played) == 1


def test_same_event_allowed_after_cooldown() -> None:
    player, backend = _player("abbreviation_expanded")
    player.play("abbreviation_expanded")
    time.sleep(_COOLDOWN_S + 0.02)
    player.play("abbreviation_expanded")
    assert len(backend.played) == 2


def test_cooldown_is_per_event_id() -> None:
    backend = _RecordingBackend()
    pack = SoundPack(
        name="T",
        author="",
        description="",
        license="",
        events={"abbreviation_expanded": _WAV_A, "document_saved": _WAV_B},
    )
    player = SoundPlayer(backend=backend)
    player.load_pack(pack)
    player.play("abbreviation_expanded")
    player.play("document_saved")  # different id; cooldown does not apply
    assert len(backend.played) == 2


# ---------------------------------------------------------------------------
# load_pack resets cooldowns
# ---------------------------------------------------------------------------


def test_load_pack_resets_cooldown() -> None:
    player, backend = _player("abbreviation_expanded")
    player.play("abbreviation_expanded")
    player.load_pack(
        SoundPack(
            name="T2",
            author="",
            description="",
            license="",
            events={"abbreviation_expanded": _WAV_A},
        )
    )
    player.play("abbreviation_expanded")
    assert len(backend.played) == 2


# ---------------------------------------------------------------------------
# Shutdown forwarded to backend
# ---------------------------------------------------------------------------


def test_shutdown_calls_backend() -> None:
    backend = _RecordingBackend()
    player = SoundPlayer(backend=backend)
    player.shutdown()
    assert backend.shutdown_called is True


# ---------------------------------------------------------------------------
# _WinsoundBackend (integration: queue + thread, no audio hardware)
# ---------------------------------------------------------------------------


def test_winsound_backend_queue_drops_excess() -> None:
    """Posting more items than _WINSOUND_QUEUE_MAX while the worker is blocked
    should never raise and should play at most MAX+1 sounds total."""
    import threading

    from quill.platform.sound_player import _WINSOUND_QUEUE_MAX

    unblock = threading.Event()
    played: list[bytes] = []

    backend = _WinsoundBackend.__new__(_WinsoundBackend)
    # Replace internal winsound with a slow callable
    import queue as _queue

    backend._winsound = type(
        "_FakeWS",
        (),
        {  # type: ignore[attr-defined]
            "SND_MEMORY": 4,
            "SND_NODEFAULT": 2,
            "PlaySound": staticmethod(lambda data, flags: (unblock.wait(), played.append(data))),
        },
    )()
    backend._queue = _queue.Queue(maxsize=_WINSOUND_QUEUE_MAX)
    backend._thread = threading.Thread(target=backend._worker, daemon=True)
    backend._thread.start()

    for i in range(10):
        backend.play_wav(bytes([i]))

    unblock.set()
    backend.shutdown()

    assert len(played) <= _WINSOUND_QUEUE_MAX + 1


# ---------------------------------------------------------------------------
# _NSSoundBackend (macOS fallback when sound_lib is absent -- no AppKit needed
# to test: __new__ bypasses the real __init__'s `from AppKit import NSSound`,
# and play_wav's `from Foundation import NSData` is satisfied via a fake
# module injected into sys.modules, same idea as the winsound fake above.)
# ---------------------------------------------------------------------------


def test_nssound_backend_plays_and_tracks_live_sounds(monkeypatch) -> None:
    import sys
    import types

    played: list[bytes] = []

    class _FakeSound:
        def __init__(self, data: bytes) -> None:
            self._data = data

        def play(self) -> None:
            played.append(self._data)

    class _FakeNSSoundClass:
        @classmethod
        def alloc(cls) -> _FakeNSSoundClass:
            return cls()

        def initWithData_(self, data: bytes) -> _FakeSound:
            return _FakeSound(data)

    class _FakeNSData:
        @staticmethod
        def dataWithBytes_length_(data: bytes, length: int) -> bytes:
            assert length == len(data)
            return data

    monkeypatch.setitem(sys.modules, "Foundation", types.SimpleNamespace(NSData=_FakeNSData))

    backend = _NSSoundBackend.__new__(_NSSoundBackend)
    backend._NSSound = _FakeNSSoundClass  # type: ignore[attr-defined]
    backend._live = []  # type: ignore[attr-defined]

    backend.play_wav(b"earcon-bytes")

    assert played == [b"earcon-bytes"]
    assert len(backend._live) == 1  # type: ignore[attr-defined]


def test_nssound_backend_applies_master_volume_to_each_sound(monkeypatch) -> None:
    """#10: NSSound has no global volume, so the master level must be applied to
    each played sound via setVolume_ — without this the earcon volume slider had
    no effect on macOS."""
    import sys
    import types

    applied: list[float] = []

    class _FakeSound:
        def __init__(self, data: bytes) -> None:
            self._data = data

        def play(self) -> None:
            pass

        def setVolume_(self, volume: float) -> None:
            applied.append(volume)

    class _FakeNSSoundClass:
        @classmethod
        def alloc(cls) -> _FakeNSSoundClass:
            return cls()

        def initWithData_(self, data: bytes) -> _FakeSound:
            return _FakeSound(data)

    class _FakeNSData:
        @staticmethod
        def dataWithBytes_length_(data: bytes, length: int) -> bytes:
            return data

    monkeypatch.setitem(sys.modules, "Foundation", types.SimpleNamespace(NSData=_FakeNSData))

    backend = _NSSoundBackend.__new__(_NSSoundBackend)
    backend._NSSound = _FakeNSSoundClass  # type: ignore[attr-defined]
    backend._live = []  # type: ignore[attr-defined]
    backend._volume = 1.0  # type: ignore[attr-defined]

    # Default volume is full; a fresh sound gets 1.0.
    backend.play_wav(b"a")
    # Lower the master volume and play again — the new sound gets 0.25.
    backend.set_volume(0.25)
    backend.play_wav(b"b")

    assert applied == [1.0, 0.25]


def test_nssound_backend_set_volume_clamps(monkeypatch) -> None:
    backend = _NSSoundBackend.__new__(_NSSoundBackend)
    backend._volume = 1.0  # type: ignore[attr-defined]
    backend.set_volume(2.0)  # type: ignore[attr-defined]
    assert backend._volume == 1.0  # type: ignore[attr-defined]
    backend.set_volume(-1.0)  # type: ignore[attr-defined]
    assert backend._volume == 0.0  # type: ignore[attr-defined]


def test_nssound_backend_bounds_live_sound_history(monkeypatch) -> None:
    import sys
    import types

    class _FakeSound:
        def play(self) -> None:
            pass

    class _FakeNSSoundClass:
        @classmethod
        def alloc(cls) -> _FakeNSSoundClass:
            return cls()

        def initWithData_(self, data: bytes) -> _FakeSound:
            return _FakeSound()

    class _FakeNSData:
        @staticmethod
        def dataWithBytes_length_(data: bytes, length: int) -> bytes:
            return data

    monkeypatch.setitem(sys.modules, "Foundation", types.SimpleNamespace(NSData=_FakeNSData))

    backend = _NSSoundBackend.__new__(_NSSoundBackend)
    backend._NSSound = _FakeNSSoundClass  # type: ignore[attr-defined]
    backend._live = []  # type: ignore[attr-defined]

    for i in range(_NSSoundBackend._MAX_LIVE + 5):
        backend.play_wav(bytes([i % 256]))

    assert len(backend._live) <= _NSSoundBackend._MAX_LIVE  # type: ignore[attr-defined]


def test_nssound_backend_playback_failure_never_raises() -> None:
    backend = _NSSoundBackend.__new__(_NSSoundBackend)

    class _RaisingNSSound:
        @classmethod
        def alloc(cls) -> _RaisingNSSound:
            raise RuntimeError("boom")

    backend._NSSound = _RaisingNSSound  # type: ignore[attr-defined]
    backend._live = []  # type: ignore[attr-defined]

    backend.play_wav(b"anything")  # must not raise


def test_nssound_backend_shutdown_clears_live_sounds() -> None:
    backend = _NSSoundBackend.__new__(_NSSoundBackend)
    backend._NSSound = object()  # type: ignore[attr-defined]
    backend._live = ["sound-a", "sound-b"]  # type: ignore[attr-defined]

    backend.shutdown()

    assert backend._live == []  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# _detect_backend fallback ordering (sound_lib -> winsound -> NSSound -> null)
# ---------------------------------------------------------------------------


def test_detect_backend_falls_back_to_nssound(monkeypatch) -> None:
    """When sound_lib and winsound are both unavailable (the macOS case),
    _detect_backend must try NSSound before giving up to _NullBackend."""
    import quill.platform.sound_player as sp

    class _StubNSSoundBackend:
        pass

    def _raise() -> None:
        raise RuntimeError("unavailable")

    monkeypatch.setattr(sp, "_SoundLibBackend", _raise)
    monkeypatch.setattr(sp, "_WinsoundBackend", _raise)
    monkeypatch.setattr(sp, "_NSSoundBackend", _StubNSSoundBackend)

    backend = sp._detect_backend()

    assert isinstance(backend, _StubNSSoundBackend)


def test_detect_backend_falls_back_to_null_when_everything_unavailable(
    monkeypatch,
) -> None:
    import quill.platform.sound_player as sp

    def _raise() -> None:
        raise RuntimeError("unavailable")

    monkeypatch.setattr(sp, "_SoundLibBackend", _raise)
    monkeypatch.setattr(sp, "_WinsoundBackend", _raise)
    monkeypatch.setattr(sp, "_NSSoundBackend", _raise)

    backend = sp._detect_backend()

    assert isinstance(backend, sp._NullBackend)


# ---------------------------------------------------------------------------
# #332 -- public set_volume / unregister_event(s) (was private _backend._output)
# ---------------------------------------------------------------------------


class _VolumeRecordingBackend(_RecordingBackend):
    """Recording backend that captures the volume set via set_volume."""

    def __init__(self) -> None:
        super().__init__()
        self.volume: float | None = None

    def set_volume(self, volume: float) -> None:
        self.volume = volume


def test_set_volume_clamps_and_forwards_to_backend() -> None:
    backend = _VolumeRecordingBackend()
    player = SoundPlayer(backend=backend)

    player.set_volume(0.5)
    assert backend.volume == 0.5

    # Values above 1.0 clamp down.
    player.set_volume(2.0)
    assert backend.volume == 1.0

    # Values below 0.0 clamp up.
    player.set_volume(-0.5)
    assert backend.volume == 0.0


def test_set_volume_is_silent_on_backends_without_output() -> None:
    backend = _RecordingBackend()  # no _output attr
    player = SoundPlayer(backend=backend)

    # Must not raise; the call is a no-op.
    player.set_volume(0.5)


def test_set_volume_ignores_non_numeric_argument() -> None:
    backend = _VolumeRecordingBackend()
    player = SoundPlayer(backend=backend)

    # Garbage in, no exception, no volume update.
    player.set_volume("nope")  # type: ignore[arg-type]
    assert backend.volume is None


def test_unregister_event_removes_a_single_event() -> None:
    player, _ = _player("alpha", "beta")
    assert "alpha" in player.loaded_event_ids()

    player.unregister_event("alpha")

    assert "alpha" not in player.loaded_event_ids()
    assert "beta" in player.loaded_event_ids()


def test_unregister_event_unknown_id_is_a_noop() -> None:
    player, _ = _player("alpha")
    player.unregister_event("does-not-exist")  # must not raise
    assert "alpha" in player.loaded_event_ids()


def test_unregister_events_removes_a_batch() -> None:
    player, _ = _player("a", "b", "c", "d")

    player.unregister_events(frozenset({"a", "c"}))

    remaining = player.loaded_event_ids()
    assert "a" not in remaining
    assert "c" not in remaining
    assert "b" in remaining
    assert "d" in remaining


# ---------------------------------------------------------------------------
# Burst bound (#2603): routine sounds in a burst do not stack over speech
# ---------------------------------------------------------------------------


class _FakeClock:
    """A clock the test moves by hand, so no test sleeps or races."""

    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def _burst_player(*event_ids: str) -> tuple[SoundPlayer, _RecordingBackend, _FakeClock]:
    backend = _RecordingBackend()
    clock = _FakeClock()
    pack = SoundPack(
        name="Burst",
        author="",
        description="",
        license="",
        events={eid: eid.encode() for eid in event_ids},
    )
    player = SoundPlayer(backend=backend, clock=clock)
    player.load_pack(pack)
    return player, backend, clock


_ROUTINE = [f"routine_{n}" for n in range(30)]


def test_a_burst_of_distinct_routine_events_plays_at_most_the_bound() -> None:
    from quill.platform.earcon_burst import ROUTINE_BURST_MAX

    player, backend, clock = _burst_player(*_ROUTINE)
    for event_id in _ROUTINE:  # thirty different events inside one second
        player.play(event_id)
        clock.now += 0.02
    assert backend.played == [e.encode() for e in _ROUTINE[:ROUTINE_BURST_MAX]]


def test_spaced_routine_events_all_play() -> None:
    from quill.platform.earcon_burst import ROUTINE_BURST_WINDOW_S

    player, backend, clock = _burst_player(*_ROUTINE)
    for event_id in _ROUTINE:
        player.play(event_id)
        clock.now += ROUTINE_BURST_WINDOW_S / 2
    assert len(backend.played) == len(_ROUTINE)


def test_the_bound_recovers_once_the_window_has_passed() -> None:
    from quill.platform.earcon_burst import ROUTINE_BURST_MAX, ROUTINE_BURST_WINDOW_S

    player, backend, clock = _burst_player(*_ROUTINE)
    for event_id in _ROUTINE[:10]:
        player.play(event_id)
    clock.now += ROUTINE_BURST_WINDOW_S
    player.play(_ROUTINE[10])
    assert len(backend.played) == ROUTINE_BURST_MAX + 1


def test_important_sounds_always_play_mid_burst() -> None:
    important = ["error", "warning", "ai_error", "scribe_failed", "weather_alert"]
    player, backend, clock = _burst_player(*_ROUTINE, *important)
    for event_id in _ROUTINE[:10]:
        player.play(event_id)
    for event_id in important:
        player.play(event_id)
        clock.now += 0.01
    assert backend.played[-len(important) :] == [e.encode() for e in important]


def test_user_initiated_sounds_always_play_mid_burst() -> None:
    player, backend, clock = _burst_player(*_ROUTINE, "text_copied", "undo_performed")
    for event_id in _ROUTINE[:10]:
        player.play(event_id)
    player.play("text_copied", user_initiated=True)
    clock.now += 0.01
    player.play("undo_performed", user_initiated=True)
    assert backend.played[-2:] == [b"text_copied", b"undo_performed"]


def test_bypassing_sounds_do_not_spend_the_routine_budget() -> None:
    from quill.platform.earcon_burst import ROUTINE_BURST_MAX

    player, backend, clock = _burst_player(*_ROUTINE, "error")
    player.play("error")
    clock.now += 0.1
    for event_id in _ROUTINE[:10]:
        player.play(event_id)
    assert len(backend.played) == 1 + ROUTINE_BURST_MAX


def test_preview_is_outside_the_burst_bound() -> None:
    player, backend, _clock = _burst_player(*_ROUTINE)
    for event_id in _ROUTINE[:10]:
        player.play(event_id)
    player.preview_wav(b"preview")
    assert backend.played[-1] == b"preview"


def test_important_classification_over_the_real_catalogue() -> None:
    """The narrowest rule the catalogue supports: errors, failures, warnings, alerts."""
    from quill.core.sound_events import SoundEvent
    from quill.platform.earcon_burst import is_important

    important = {str(e) for e in SoundEvent if is_important(str(e))}
    assert {"error", "warning", "ai_error", "scribe_failed", "weather_alert"} <= important
    suffixes = ("_error", "_failed", "_alert")
    assert all(e in {"error", "warning"} or e.endswith(suffixes) for e in important)
    assert not is_important("document_saved")
    assert not is_important("cast_new_episodes")
