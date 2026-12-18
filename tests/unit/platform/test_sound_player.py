"""Tests for :mod:`quill.platform.sound_player`.

Uses an injected ``_RecordingBackend`` so no audio hardware is touched and
no async behaviour needs to be waited on -- ``play_wav`` records synchronously.
"""

from __future__ import annotations

import time
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.sound_events import SoundEvent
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
# Burst bound (#2603): background sounds in a burst do not stack over speech,
# and nothing else -- above all no keyboard-driven cue -- is ever capped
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


#: Ten distinct background events: a Cast refresh after sleep, in miniature.
_BACKGROUND = [
    "cast_new_episodes",
    "cast_download_complete",
    "progress_25",
    "progress_50",
    "progress_75",
    "progress_100",
    "progress_tick",
    "radio_search_working",
    "conversation_thinking_tick",
    "windows_dictation_working",
]


def _spend_the_budget(player: SoundPlayer, clock: _FakeClock) -> None:
    for event_id in _BACKGROUND:
        player.play(event_id)
        clock.now += 0.02


def test_a_burst_of_distinct_background_events_plays_at_most_the_bound() -> None:
    from quill.platform.earcon_burst import BACKGROUND_BURST_MAX

    player, backend, clock = _burst_player(*_BACKGROUND)
    _spend_the_budget(player, clock)
    assert backend.played == [e.encode() for e in _BACKGROUND[:BACKGROUND_BURST_MAX]]


def test_spaced_background_events_all_play() -> None:
    from quill.platform.earcon_burst import BACKGROUND_BURST_WINDOW_S

    player, backend, clock = _burst_player(*_BACKGROUND)
    for event_id in _BACKGROUND:
        player.play(event_id)
        clock.now += BACKGROUND_BURST_WINDOW_S / 2
    assert len(backend.played) == len(_BACKGROUND)


def test_the_bound_recovers_once_the_window_has_passed() -> None:
    from quill.platform.earcon_burst import BACKGROUND_BURST_MAX, BACKGROUND_BURST_WINDOW_S

    player, backend, clock = _burst_player(*_BACKGROUND)
    for event_id in _BACKGROUND[:-1]:
        player.play(event_id)
    clock.now += BACKGROUND_BURST_WINDOW_S
    player.play(_BACKGROUND[-1])
    assert len(backend.played) == BACKGROUND_BURST_MAX + 1


def test_every_non_background_event_in_the_catalogue_plays_mid_burst() -> None:
    """The cap is opt-in by event: everything outside the list is never capped.

    Copy, cut, paste, undo, heading and table cues, search results, errors and
    alerts -- every catalogue event that is not background -- played one after
    another, 10 ms apart, straight after the background budget is spent.
    """
    from quill.core.sound_events import SoundEvent
    from quill.platform.earcon_burst import is_background

    others = [str(e) for e in SoundEvent if not is_background(str(e))]
    player, backend, clock = _burst_player(*_BACKGROUND, *others)
    _spend_the_budget(player, clock)
    for event_id in others:
        player.play(event_id)
        clock.now += 0.01
    assert backend.played[-len(others) :] == [e.encode() for e in others]


def test_uncapped_sounds_do_not_spend_the_background_budget() -> None:
    from quill.platform.earcon_burst import BACKGROUND_BURST_MAX

    player, backend, clock = _burst_player(*_BACKGROUND, "text_copied", "heading_jumped")
    player.play("text_copied")
    player.play("heading_jumped")
    clock.now += 0.1
    _spend_the_budget(player, clock)
    assert len(backend.played) == 2 + BACKGROUND_BURST_MAX


def test_preview_is_outside_the_burst_bound() -> None:
    player, backend, clock = _burst_player(*_BACKGROUND)
    _spend_the_budget(player, clock)
    player.preview_wav(b"preview")
    assert backend.played[-1] == b"preview"


def test_the_background_list_is_exactly_the_reviewed_set() -> None:
    """Frozen: widening the cap to a new event is a decision, not a side effect.

    Every entry must be a real catalogue event, none may be an error, failure,
    warning or alert, and none of the keyboard-driven cues may ever join it.
    """
    from quill.core.sound_events import SoundEvent
    from quill.platform.earcon_burst import BACKGROUND_EVENTS

    progress = {f"progress_{n}" for n in range(5, 101, 5)}
    assert BACKGROUND_EVENTS == {
        "cast_new_episodes",
        "cast_download_complete",
        *progress,
        "progress_tick",
        "radio_search_working",
        "windows_dictation_working",
        "conversation_thinking_tick",
        "keepalive",
    }
    assert BACKGROUND_EVENTS <= {str(e) for e in SoundEvent}
    assert not [e for e in BACKGROUND_EVENTS if e in {"error", "warning"}]
    assert not [e for e in BACKGROUND_EVENTS if e.endswith(("_error", "_failed", "_alert"))]
    keyboard = {
        "text_cut",
        "text_copied",
        "text_pasted",
        "text_deleted",
        "undo_performed",
        "redo_performed",
        "nothing_to_undo",
        "heading_jumped",
        "table_entered",
        "list_entered",
        "document_top",
        "document_bottom",
        "selection_started",
        "selection_completed",
        "search_found",
        "search_not_found",
        "search_wrapped",
        "quill_key_pressed",
        "cast_download_started",
    }
    assert not BACKGROUND_EVENTS & keyboard


class _ClipboardEvent:
    """What wx hands EVT_TEXT_COPY: the handler must Skip() it."""

    def __init__(self) -> None:
        self.skipped = False

    def Skip(self) -> None:  # noqa: N802 - wx API shape
        self.skipped = True


def test_ctrl_c_copy_cue_plays_through_its_real_call_path_during_a_background_burst(
    monkeypatch,
) -> None:
    """The review's regression: drive Ctrl+C's own call path, not a flag.

    The background burst goes in through ``companion_cues.post_cue``, the call
    Cast's feed check makes (podcast_refresh.py). Then Ctrl+C in QUILL: the
    EVT_TEXT_COPY handler ``CueMixin.bind_clipboard_cues`` installs ->
    ``action`` -> ``cue`` -> ``sound_manager.post_sound`` -> ``SoundPlayer.play``
    -> backend. QUILL Lite's Copy All (Ctrl+F8, ``_cue`` -> ``post_cue``) and a
    heading jump follow. Fake backend and fake clock throughout.
    """
    from types import SimpleNamespace

    from quill.apps.lite_window_commands import DocumentCommandsMixin
    from quill.core.sound_events import SoundEvent
    from quill.platform.earcon_burst import BACKGROUND_BURST_MAX
    from quill.ui import sound_manager
    from quill.ui.companion_cues import post_cue
    from quill.ui.main_frame_cues import CueMixin

    player, backend, clock = _burst_player(*_BACKGROUND, "text_copied", "heading_jumped")
    manager = sound_manager._SoundManager.__new__(sound_manager._SoundManager)
    manager.player = player
    manager.enabled = True
    manager._indent_event_ids = frozenset()
    monkeypatch.setattr(sound_manager, "_manager", manager)
    monkeypatch.setattr(sound_manager, "_feedback_mode", "sound")

    for event_id in _BACKGROUND:  # the burst, through the production entry point
        post_cue(event_id)
        clock.now += 0.02
    assert len(backend.played) == BACKGROUND_BURST_MAX  # the cap really is spent

    class _Frame(CueMixin):
        settings = SimpleNamespace(action_feedback="sound")

    copy_handler = _Frame()._clipboard_cue(SoundEvent.TEXT_COPIED)
    event = _ClipboardEvent()
    copy_handler(event)  # Ctrl+C
    assert backend.played[-1] == b"text_copied"
    assert event.skipped

    clock.now += 0.1  # past the same-event cooldown, still inside the burst window
    DocumentCommandsMixin._cue(None, SoundEvent.TEXT_COPIED)  # QUILL Lite's Ctrl+F8
    assert backend.played[-1] == b"text_copied"

    _Frame().cue(SoundEvent.HEADING_JUMPED)
    assert backend.played[-1] == b"heading_jumped"
    assert len(backend.played) == BACKGROUND_BURST_MAX + 3


@pytest.mark.parametrize(
    ("event", "can_act"),
    [
        (SoundEvent.TEXT_CUT, "CanCut"),
        (SoundEvent.TEXT_COPIED, "CanCopy"),
        (SoundEvent.TEXT_PASTED, "CanPaste"),
    ],
)
def test_clipboard_cues_require_a_native_clipboard_action(event, can_act) -> None:
    """Stock control events cover every route, but rejected/no-op actions stay silent."""
    from quill.ui.main_frame_cues import CueMixin

    frame = CueMixin()
    frame.action = Mock()
    editor = SimpleNamespace(**{can_act: lambda: False})
    editor.GetSelection = lambda: (0, 0)

    handler = frame._clipboard_cue(event, editor)
    event_object = _ClipboardEvent()
    handler(event_object)

    frame.action.assert_not_called()
    assert event_object.skipped


@pytest.mark.parametrize(
    ("event", "can_act"),
    [
        (SoundEvent.TEXT_CUT, "CanCut"),
        (SoundEvent.TEXT_COPIED, "CanCopy"),
        (SoundEvent.TEXT_PASTED, "CanPaste"),
    ],
)
def test_clipboard_cues_fire_once_for_an_accepted_action(event, can_act) -> None:
    from quill.ui.main_frame_cues import CueMixin

    frame = CueMixin()
    frame.action = Mock()
    editor = SimpleNamespace(**{can_act: lambda: True})
    editor.GetSelection = lambda: (0, 4)

    handler = frame._clipboard_cue(event, editor)
    event_object = _ClipboardEvent()
    handler(event_object)

    frame.action.assert_called_once()
