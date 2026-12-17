"""Recording output and episode identity. No wx objects, credentials or callback handles.

These choices travel with the queued job, including when a different app
resumes it. A chapter is a separate destination with an explicit range.
Reject damaged ranges instead of converting them to whole episodes.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from typing import Any

from quill.core.transcription.options import TIMESTAMP_CHOICES, TranscriptRenderOptions

FORMATS = ("document", "docx", "md", "txt", "html", "vtt", "srt", "json")
DESTINATIONS = ("new", "cursor", "review", "episode", "chapter")
INVALID = "This recording's saved choices are incomplete. Start a new transcription."


def _time(value: Any) -> bool:
    return type(value) is int and 0 <= value < 2**53


@dataclass(frozen=True, slots=True)
class Episode:
    """An offline Cast key and optional chapter in episode time, never a media URL."""

    show_id: str
    guid: str
    title: str
    show: str = ""
    chapters: tuple[tuple[int, str], ...] = ()
    start_ms: int | None = None
    end_ms: int | None = None

    def __post_init__(self) -> None:
        if not (
            all(
                isinstance(item, str) and "\n" not in item and "\r" not in item
                for item in (self.show_id, self.guid, self.title, self.show)
            )
            and self.show_id.strip()
            and self.guid.strip()
            and all(_time(start) and isinstance(name, str) for start, name in self.chapters)
        ):
            raise ValueError(INVALID)
        if self.start_ms is None:
            if self.end_ms is not None:
                raise ValueError(INVALID)
        elif (
            not _time(self.start_ms)
            or self.end_ms is None
            or not _time(self.end_ms)
            or (self.end_ms and self.end_ms <= self.start_ms)
        ):
            raise ValueError(INVALID)

    @property
    def key(self) -> str:
        if self.start_ms is None:
            return self.guid
        from quill.core.podcasts.chapter_audio import chapter_cache_key

        return chapter_cache_key(self.guid, self.start_ms)


@dataclass(frozen=True, slots=True)
class RecordingOutput:
    """Presentation preferences are local. They never form part of a provider request."""

    format: str = "document"
    sections: str = "chapters"
    show_speakers: bool = True
    timestamps: str = "headings"
    interval_minutes: int = 5
    episode: Episode | None = None

    def __post_init__(self) -> None:
        if not (
            self.format in FORMATS
            and self.sections in ("chapters", "find", "none")
            and type(self.show_speakers) is bool
            and self.timestamps in TIMESTAMP_CHOICES
            and type(self.interval_minutes) is int
            and 1 <= self.interval_minutes <= 1440
        ):
            raise ValueError(INVALID)

    def render_options(self, preferences: TranscriptRenderOptions) -> TranscriptRenderOptions:
        return replace(
            preferences,
            show_speakers=self.show_speakers,
            timestamps=self.timestamps,
            interval_minutes=self.interval_minutes,
        )

    def to_mapping(self) -> dict[str, Any]:
        return asdict(self)


def output_for(destination: str, data: Any) -> RecordingOutput | None:
    """Read the queue extension. Older jobs have no presentation overrides."""
    if destination not in DESTINATIONS or not isinstance(data, dict):
        raise ValueError(INVALID)
    if not data and destination in ("new", "cursor", "review"):
        return None
    try:
        settings = dict(data)
        source = settings.pop("episode", None)
        episode = None
        if source is not None:
            if not isinstance(source, dict):
                raise ValueError(INVALID)
            fields = dict(source)
            chapters = tuple((start, name) for start, name in fields.pop("chapters", ()))
            episode = Episode(chapters=chapters, **fields)
        if (episode is not None) != (destination in ("chapter", "episode")):
            raise ValueError(INVALID)
        if episode is not None and (episode.start_ms is not None) != (destination == "chapter"):
            raise ValueError(INVALID)
        return RecordingOutput(episode=episode, **settings)
    except (TypeError, ValueError) as error:
        raise ValueError(INVALID) from error
