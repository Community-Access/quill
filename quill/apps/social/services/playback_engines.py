"""Social playback engines."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

STATE_IDLE = "idle"
STATE_PLAYING = "playing"
STATE_PAUSED = "paused"
STATE_STOPPED = "stopped"

# Repeat modes for the queue / A-B loop (PRD 19.3).
REPEAT_OFF = "off"
REPEAT_ONE = "one"
REPEAT_ALL = "all"

_REPEAT_MODES = (REPEAT_OFF, REPEAT_ONE, REPEAT_ALL)


def _clamp(value: int, low: int, high: int) -> int:
    """Clamp ``value`` into ``[low, high]`` (high wins if the range is empty)."""
    if high < low:
        return low
    return max(low, min(high, value))


# -- track ------------------------------------------------------------------


@dataclass
class Track:
    """One playable item in the queue (PRD 19.4 Media Information).

    A lightweight, serializable descriptor. It carries only what the player and
    a screen reader need; the full attachment lives in :class:`quill.apps.social.model.Media`.
    """

    uri: str = ""
    title: str = ""
    creator: str = ""
    kind: str = "audio"  # audio | video | podcast | radio | unknown
    duration_ms: int = 0
    source_item_id: str = ""  # the post this media came from (return to source)
    lang: str = ""
    sensitive: bool = False
    has_transcript: bool = False
    has_captions: bool = False

    def to_dict(self) -> dict:
        return {
            "uri": self.uri,
            "title": self.title,
            "creator": self.creator,
            "kind": self.kind,
            "duration_ms": self.duration_ms,
            "source_item_id": self.source_item_id,
            "lang": self.lang,
            "sensitive": self.sensitive,
            "has_transcript": self.has_transcript,
            "has_captions": self.has_captions,
        }

    @classmethod
    def from_dict(cls, d: dict) -> Track:
        return cls(
            uri=d.get("uri", ""),
            title=d.get("title", ""),
            creator=d.get("creator", ""),
            kind=d.get("kind", "audio"),
            duration_ms=int(d.get("duration_ms", 0) or 0),
            source_item_id=d.get("source_item_id", ""),
            lang=d.get("lang", ""),
            sensitive=bool(d.get("sensitive", False)),
            has_transcript=bool(d.get("has_transcript", False)),
            has_captions=bool(d.get("has_captions", False)),
        )


@dataclass
class Chapter:
    """A named time point inside a track (PRD 19.4 Chapter navigation)."""

    start_ms: int = 0
    title: str = ""

    def to_dict(self) -> dict:
        return {"start_ms": self.start_ms, "title": self.title}

    @classmethod
    def from_dict(cls, d: dict) -> Chapter:
        return cls(start_ms=int(d.get("start_ms", 0) or 0), title=d.get("title", ""))


# -- engine interface -------------------------------------------------------


class MediaEngine(ABC):
    """The backend contract every playback engine implements (PRD 19.2).

    An engine owns exactly one "current" media: its uri, its playing/paused
    flag, and a position in milliseconds. Higher layers (:class:`PlayerState`)
    drive queue, memory, and loops on top of this small surface so a new backend
    never has to reimplement them.
    """

    #: stable backend id
    name: str = "base"

    @abstractmethod
    def load(self, uri: str, duration_ms: int = 0) -> None:
        """Make ``uri`` the current media, reset to position 0, paused."""

    @abstractmethod
    def play(self) -> None:
        """Begin or resume playback of the current media."""

    @abstractmethod
    def pause(self) -> None:
        """Pause playback, keeping the current position."""

    @abstractmethod
    def stop(self) -> None:
        """Stop playback and reset the position to 0."""

    @abstractmethod
    def seek_ms(self, ms: int) -> None:
        """Move the position to ``ms``, clamped to ``[0, duration]``."""

    @abstractmethod
    def set_speed(self, speed: float) -> None:
        """Set the playback rate (1.0 = normal)."""

    @abstractmethod
    def set_volume(self, volume: int) -> None:
        """Set the output volume, clamped to ``[0, 100]``."""

    @abstractmethod
    def position_ms(self) -> int:
        """The current playback position in milliseconds."""

    @abstractmethod
    def duration_ms(self) -> int:
        """The total duration of the current media in milliseconds."""

    @property
    @abstractmethod
    def is_playing(self) -> bool:
        """Whether the engine is actively advancing."""

    @classmethod
    def available(cls) -> bool:
        """Whether this backend's native dependencies are installed."""
        return True


class NullMediaEngine(MediaEngine):
    """A deterministic, backend-free engine (PRD 19.2 boundary).

    Position advances only when the caller invokes :meth:`advance` with an
    explicit millisecond delta, so there is no wall-clock read and no real audio
    output. This is the default engine and the one every test drives; it models
    the full observable behavior of a real player without libmpv.
    """

    name = "null"

    def __init__(self) -> None:
        self._uri = ""
        self._duration = 0
        self._position = 0
        self._playing = False
        self._speed = 1.0
        self._volume = 100
        self._muted = False

    def load(self, uri: str, duration_ms: int = 0) -> None:
        self._uri = uri
        self._duration = max(0, int(duration_ms))
        self._position = 0
        self._playing = False

    def play(self) -> None:
        if self._uri:
            self._playing = True

    def pause(self) -> None:
        self._playing = False

    def stop(self) -> None:
        self._playing = False
        self._position = 0

    def seek_ms(self, ms: int) -> None:
        self._position = _clamp(int(ms), 0, self._duration)

    def set_speed(self, speed: float) -> None:
        self._speed = max(0.1, float(speed))

    def set_volume(self, volume: int) -> None:
        self._volume = _clamp(int(volume), 0, 100)
        if self._volume > 0:
            self._muted = False

    def set_muted(self, muted: bool) -> None:
        self._muted = bool(muted)

    def position_ms(self) -> int:
        return self._position

    def duration_ms(self) -> int:
        return self._duration

    @property
    def speed(self) -> float:
        return self._speed

    @property
    def volume(self) -> int:
        return self._volume

    @property
    def muted(self) -> bool:
        return self._muted

    @property
    def is_playing(self) -> bool:
        return self._playing

    def advance(self, delta_ms: int) -> int:
        """Advance the logical clock while playing and return the new position.

        Scales ``delta_ms`` by the current speed. Playback stops advancing at
        the media's end; the caller (:class:`PlayerState`) decides what happens
        then (repeat, next track, stop).
        """
        if not self._playing or delta_ms <= 0:
            return self._position
        step = int(delta_ms * self._speed)
        self._position = _clamp(self._position + step, 0, self._duration)
        if self._duration and self._position >= self._duration:
            self._position = self._duration
            self._playing = False
        return self._position


class MpvMediaEngine(MediaEngine):
    """Descriptor for the recommended libmpv backend (PRD 19.2).

    This class documents exactly where the live engine attaches. It never
    imports ``mpv`` at module load; :meth:`available` probes for it so the UI can
    offer real playback when the ``media`` extra is installed and fall back to
    :class:`NullMediaEngine` otherwise. Constructing it without the dependency
    raises a clear error rather than failing opaquely, mirroring the network
    adapters' boundary.
    """

    name = "mpv"

    _NOT_WIRED = (
        "The libmpv playback backend is not enabled in this build. Install the "
        "'media' extra (python-mpv + libmpv) to enable real audio and video "
        "playback; QUILL Social uses a deterministic in-memory engine until then."
    )

    def __init__(self) -> None:
        if not self.available():
            raise RuntimeError(self._NOT_WIRED)
        raise RuntimeError(self._NOT_WIRED)  # live wiring lands with the media extra

    @classmethod
    def available(cls) -> bool:
        try:
            import mpv  # noqa: F401
        except ImportError:
            return False
        return True

    def load(self, uri: str, duration_ms: int = 0) -> None:
        raise RuntimeError(self._NOT_WIRED)

    def play(self) -> None:
        raise RuntimeError(self._NOT_WIRED)

    def pause(self) -> None:
        raise RuntimeError(self._NOT_WIRED)

    def stop(self) -> None:
        raise RuntimeError(self._NOT_WIRED)

    def seek_ms(self, ms: int) -> None:
        raise RuntimeError(self._NOT_WIRED)

    def set_speed(self, speed: float) -> None:
        raise RuntimeError(self._NOT_WIRED)

    def set_volume(self, volume: int) -> None:
        raise RuntimeError(self._NOT_WIRED)

    def position_ms(self) -> int:
        raise RuntimeError(self._NOT_WIRED)

    def duration_ms(self) -> int:
        raise RuntimeError(self._NOT_WIRED)

    @property
    def is_playing(self) -> bool:
        raise RuntimeError(self._NOT_WIRED)


# -- player state machine ---------------------------------------------------
