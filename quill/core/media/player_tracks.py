"""Read local audio options from mpv's track list and keep stable, private preferences."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any

from quill.core.radio.audio_tracks import is_described, language_name

# Containers often use ISO 639-2/B or 639-2/T where Radio receives 639-1.
_CODES = dict(
    ara="ar",
    ben="bn",
    ces="cs",
    cze="cs",
    dan="da",
    deu="de",
    ger="de",
    ell="el",
    gre="el",
    eng="en",
    spa="es",
    fin="fi",
    fra="fr",
    fre="fr",
    heb="he",
    hin="hi",
    hun="hu",
    ind="id",
    ita="it",
    jpn="ja",
    kor="ko",
    mal="ml",
    mar="mr",
    nld="nl",
    dut="nl",
    nor="no",
    pan="pa",
    pol="pl",
    por="pt",
    ron="ro",
    rum="ro",
    rus="ru",
    swe="sv",
    tam="ta",
    tel="te",
    tha="th",
    tur="tr",
    ukr="uk",
    vie="vi",
    zho="zh",
    chi="zh",
)


def _label(raw: object) -> str:
    if not isinstance(raw, str):
        return ""
    return " ".join("".join(c if c.isprintable() else " " for c in raw[:500]).split())[:160]


def _number(raw: object) -> int | None:
    if isinstance(raw, str) and raw.isascii() and raw.isdigit() and len(raw) <= 9:
        return int(raw)
    return None


@dataclass(frozen=True, slots=True)
class AudioOption:
    track_id: int
    index: int
    language: str
    title: str
    described: bool
    active: bool
    codec: str
    channels: str

    @property
    def token(self) -> str:
        values = [
            self.track_id,
            self.language,
            self.title,
            self.described,
            self.codec,
            self.channels,
        ]
        return hashlib.sha256(json.dumps(values).encode()).hexdigest()

    @property
    def name(self) -> str:
        base = self.language.lower().split("-", 1)[0]
        lang = language_name(_CODES.get(base, base)) if base and base != "und" else ""
        parts = [lang] if lang else []
        if self.title and self.title.casefold() != lang.casefold():
            parts.append(self.title)
        if self.described:
            parts.append("described audio")
        if not parts:
            parts.append("Language and title unavailable")
        if self.channels:
            parts.append(self.channels)
        parts.append(f"Track {self.index + 1}")
        return ", ".join(parts)

    def row(self) -> str:
        return self.name + (" (selected)" if self.active else "")


def read_options(client: Any, *, require_order: bool = False) -> list[AudioOption]:
    """Map only internal audio streams. MPV track IDs differ from FFmpeg indices."""
    if client is None:
        return []
    count = _number(client.get_str("track-list/count"))
    if not count:
        return []
    if count > 2048:
        raise ValueError("The track list is too large to verify.")
    selected = _number(client.get_str("aid"))
    data = []
    used = set()
    for i in range(count):
        key = f"track-list/{i}/"
        if client.get_str(key + "type") != "audio":
            continue
        if client.get_flag(key + "external") is True:
            if client.get_flag(key + "selected") is True or (
                selected and selected == _number(client.get_str(key + "id"))
            ):
                raise ValueError("The active audio is in an external file.")
            continue
        track = _number(client.get_str(key + "id"))
        if not track or track in used:
            raise ValueError("The audio track identifiers are unavailable.")
        used.add(track)
        ff_index = _number(client.get_str(key + "ff-index"))
        data.append((ff_index, key, track))
    if len({x for x, _, _ in data}) == len(data) and all(x is not None for x, _, _ in data):
        data.sort(key=lambda entry: entry[0] or 0)
    elif require_order and len(data) > 1:
        raise ValueError("Could not verify the order of this file's audio tracks.")
    tracks = []
    for index, (_, key, track_id) in enumerate(data):
        language = _label(client.get_str(key + "lang"))
        title = _label(client.get_str(key + "title"))
        described = client.get_flag(key + "visual-impaired") is True or is_described(
            title, language
        )
        active = selected == track_id if selected else client.get_flag(key + "selected") is True
        tracks.append(
            AudioOption(
                track_id,
                index,
                language,
                title,
                described,
                active,
                _label(client.get_str(key + "codec")),
                _label(client.get_str(key + "demux-channels")),
            )
        )
    return tracks


def switch(client: Any, option: AudioOption | None) -> None:
    if client is None:
        raise ValueError("The playback engine cannot switch audio tracks.")
    if option and not any(t.token == option.token for t in read_options(client)):
        raise ValueError("The audio track list changed. Open Audio Track again.")
    desired = str(option.track_id) if option else "auto"
    if client.set_str("aid", desired) < 0 or (
        option and _number(client.get_str("aid")) != option.track_id
    ):
        raise OSError("The playback engine could not switch audio tracks.")


def clip_index(client: Any) -> int:
    options = read_options(client, require_order=True)
    if not options:
        return 0
    current = next((row for row in options if row.active), None)
    if current:
        return current.index
    if len(options) == 1:
        return 0
    raise ValueError("Select an audio track before making this clip.")
