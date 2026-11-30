"""Access Voice Radio: the disability-media station, a branch in Browse.

Access Voice Radio is a free, 24-hour internet radio station from Access
Information News, founded by Aaron Di Blasi. Every show is a podcast about
disability, made by the people who live it. Shows start on the hour, world news
plays just before each hour, and between shows the station reads headlines from
two newsletters the community already trusts: Top Tech Tidbits (the weekly
assistive technology roundup) and Access Information News (disability news).
Behind it is the PWD Media Distribution Co-op. It opened in November 2026, was
announced to the BITS marketing list on 30 November 2026, and Jeff asked for it
to sit in Quill Radio the way Double Tap Live does (2026-11-30).

The stream is the station's own AzuraCast (Icecast) server, read from the
player on accessvoiceradio.com: a 192 kbps MP3 and a 64 kbps low-data MP3. Both
carry ICY titles, so What's Playing reads the show or segment the way it does
for any other station. Bundled and static like ACB Media and Double Tap Live:
seeing the branch needs no network. wx-free, strict-typed.
"""

from __future__ import annotations

from quill.core.radio.models import RadioStation

__all__ = [
    "CATEGORY_LABEL",
    "HOMEPAGE",
    "LOW_DATA_STREAM_URL",
    "STREAM_URL",
    "access_voice_stations",
]

CATEGORY_LABEL = "Access Voice Radio"
HOMEPAGE = "https://accessvoiceradio.com/"
STREAM_URL = "https://stream.accessvoiceradio.com/listen/access_voice/radio.mp3"
LOW_DATA_STREAM_URL = "https://stream.accessvoiceradio.com/listen/access_voice/lowdata.mp3"

_NOTES = (
    "A free, 24-hour station from Access Information News: every show is a "
    "podcast about disability, made by the people who live it. Shows start on "
    "the hour, world news plays just before each hour, and between shows you "
    "hear headlines from Top Tech Tidbits and Access Information News. The "
    "schedule and the catch-up page are at accessvoiceradio.com."
)

_TAGS = (CATEGORY_LABEL, "Disability", "Accessibility", "News", "Talk", "Podcast")


def access_voice_stations() -> list[RadioStation]:
    """The station at full quality, then its low-data stream."""
    return [
        RadioStation(
            name="Access Voice Radio",
            stream_url=STREAM_URL,
            homepage=HOMEPAGE,
            language="English",
            tags=_TAGS,
            codec="MP3",
            bitrate_kbps=192,
            source=CATEGORY_LABEL,
            notes=_NOTES,
        ),
        RadioStation(
            name="Access Voice Radio (low data)",
            stream_url=LOW_DATA_STREAM_URL,
            homepage=HOMEPAGE,
            language="English",
            tags=_TAGS,
            codec="MP3",
            bitrate_kbps=64,
            source=CATEGORY_LABEL,
            notes="The same station at 64 kbps, for a slow or metered connection. " + _NOTES,
        ),
    ]
