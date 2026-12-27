"""Every sentence and row label the apps use for Audiobookshelf.

In one place so the browse rows, the connect dialog and the tests agree, and
so a screen-reader user hears the same words everywhere. The rules (reviewed
with the accessibility lead, 2026-12-26):

* **Front-load what tells rows apart**: title, author and place first; the
  narrator and anything long last.
* **Silence means not started.** "Not started" on 340 rows is noise.
* **Time left, not a percentage**, once a book is under way: they say the
  same thing and the time is the one people act on.
* **A failure says what happened and what to do**, in that order.

wx-free, strict-typed, pure.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass

from quill.core.audiobookshelf import errors
from quill.core.audiobookshelf.address import PLAIN_HTTP_PUBLIC_REFUSAL, ServerAddress
from quill.core.audiobookshelf.models import Chapter, Episode, LibraryItem, MediaProgress

__all__ = [
    "FOCUS_ADDRESS",
    "FOCUS_CONNECT",
    "FOCUS_PASSWORD",
    "FOCUS_TOKEN",
    "PLAIN_HTTP_REFUSAL_SPOKEN",
    "Failure",
    "authors",
    "book_label",
    "chapter_label",
    "connect_failure",
    "connected",
    "duration",
    "episode_label",
    "pending_note",
    "resume_label",
    "show_label",
]

#: Where focus goes after a failure: the field the listener has to fix.
FOCUS_ADDRESS = "address"
FOCUS_PASSWORD = "password"
FOCUS_TOKEN = "token"
FOCUS_CONNECT = "connect"

#: The spoken half of the plain-http refusal; the result box and F1 carry
#: the whole of :data:`PLAIN_HTTP_PUBLIC_REFUSAL`, which is too long to speak.
PLAIN_HTTP_REFUSAL_SPOKEN = (
    "Quill will not use plain http over the internet, because your password "
    "would travel unencrypted. Type the server's https address."
)


def duration(seconds: float) -> str:
    """``35 hours 20 minutes``, ``6 minutes``, ``under a minute`` (pure)."""
    total = int(round(max(0.0, seconds) / 60.0))
    if total < 1:
        return "under a minute"
    hours, minutes = divmod(total, 60)
    parts: list[str] = []
    if hours:
        parts.append(f"{hours} hour{'' if hours == 1 else 's'}")
    if minutes:
        parts.append(f"{minutes} minute{'' if minutes == 1 else 's'}")
    return " ".join(parts)


def authors(names: str) -> str:
    """``"A, B, C"`` (the server's ``authorName``) -> ``"A and others"`` (pure)."""
    people = [p.strip() for p in names.split(",") if p.strip()]
    if not people:
        return ""
    if len(people) == 1:
        return people[0]
    if len(people) == 2:
        return f"{people[0]} and {people[1]}"
    return f"{people[0]} and others"


def _place(progress: MediaProgress | None, total: float) -> str:
    """``"20 hours 30 minutes left"``, ``"finished"``, or ``""`` for not started."""
    if progress is None:
        return ""
    if progress.is_finished:
        return "finished"
    length = progress.duration or total
    if progress.current_time <= 0 or length <= 0:
        return ""
    return f"{duration(length - progress.current_time)} left"


def book_label(item: LibraryItem) -> str:
    """A book's row: title, author, place or length, then the narrator."""
    parts = [item.title]
    who = authors(item.author)
    if who:
        parts.append(f"by {who}")
    place = _place(item.progress, item.duration)
    if place:
        parts.append(place)
    elif item.duration > 0:
        parts.append(duration(item.duration))
    if item.narrator:
        parts.append(f"read by {authors(item.narrator)}")
    return ", ".join(parts)


def show_label(item: LibraryItem, episode_count: int = 0) -> str:
    """A podcast's row: its name, then the author."""
    parts = [item.title]
    if item.author:
        parts.append(f"by {item.author}")
    if episode_count:
        parts.append(f"{episode_count} episode{'' if episode_count == 1 else 's'}")
    return ", ".join(parts)


def _date(ms: int) -> str:
    if ms <= 0:
        return ""
    try:
        moment = datetime.datetime.fromtimestamp(ms / 1000, tz=datetime.UTC)
    except (OverflowError, OSError, ValueError):
        return ""
    return f"{moment.day} {moment:%B %Y}"


def episode_label(episode: Episode) -> str:
    """``Title, 3 March 2026, 38 minutes left`` (or the length, or finished)."""
    parts = [episode.title]
    when = _date(episode.published_ms)
    if when:
        parts.append(when)
    place = _place(episode.progress, episode.duration)
    if place:
        parts.append(place)
    elif episode.duration > 0:
        parts.append(duration(episode.duration))
    return ", ".join(parts)


def chapter_label(index: int, chapter: Chapter) -> str:
    """``Chapter 1, Prelude, 6 minutes`` -- the title only when it adds something."""
    number = f"Chapter {index + 1}"
    parts = [number]
    title = chapter.title.strip()
    if title and title.casefold() not in (number.casefold(), str(index + 1)):
        parts.append(title)
    parts.append(duration(chapter.end - chapter.start))
    return ", ".join(parts)


def resume_label(position: float, chapters: tuple[Chapter, ...]) -> str:
    """The first row in a book: where Enter will start."""
    if position <= 0:
        return "Play from the beginning"
    label = f"Resume at {duration(position)}"
    for index in range(len(chapters) - 1, -1, -1):
        if chapters[index].start <= position:
            label += ", " + chapter_label(index, chapters[index]).rsplit(", ", 1)[0].replace(
                "Chapter", "chapter", 1
            )
            break
    return label


def starting(title: str, position_ms: int, *, resumed: bool, verbosity: str = "spoken") -> str:
    """The one sentence as a book starts: where it resumes, or that it plays.

    *verbosity* is Quill Radio's resume announcement setting: ``brief`` drops
    the time, ``silent`` says only that it plays.
    """
    if not resumed or position_ms < 1000 or verbosity == "silent":
        return f"Playing {title}."
    if verbosity == "brief":
        return f"Resuming {title}."
    from quill.core.radio.resume import spoken_resume

    return f"Resuming {title} at {spoken_resume(position_ms)}."


def pending_note(count: int) -> str:
    """The root row's note while places wait to be sent."""
    if count <= 0:
        return ""
    return f"progress for {count} {'book' if count == 1 else 'books'} not yet sent"


def connected(name: str, user_name: str, library_names: list[str], *, upgraded: bool) -> str:
    """The one success line: who, how many libraries, and their names."""
    how = " over HTTPS (the server redirected there)" if upgraded else ""
    who = f" as {user_name}" if user_name else ""
    count = len(library_names)
    if count == 0:
        libraries = "No libraries yet; add one in Audiobookshelf."
    else:
        noun = "library" if count == 1 else "libraries"
        libraries = f"{count} {noun}: {', '.join(library_names)}."
    return f"Connected to {name}{how}{who}. {libraries}"


@dataclass(frozen=True, slots=True)
class Failure:
    """What to say when a connection check fails, and where focus goes."""

    spoken: str
    #: The result box's text: the spoken line plus anything too long to speak.
    written: str
    focus: str


def _where(address: ServerAddress) -> str:
    default = 443 if address.is_https else 80
    return address.host if address.port == default else f"{address.host} port {address.port}"


def connect_failure(
    error: BaseException, address: ServerAddress, *, used_token: bool, server_name: str = ""
) -> Failure:
    """The sentence for a failed connection check (pure)."""
    where = _where(address)
    name = server_name or address.host
    credential = FOCUS_TOKEN if used_token else FOCUS_PASSWORD

    def same(text: str, focus: str) -> Failure:
        return Failure(text, text, focus)

    if isinstance(error, errors.AbsPlainHttpRefusedError):
        return Failure(PLAIN_HTTP_REFUSAL_SPOKEN, PLAIN_HTTP_PUBLIC_REFUSAL, FOCUS_ADDRESS)
    if isinstance(error, errors.AbsSafeModeError):
        return same("Audiobookshelf is turned off in Safe Mode.", FOCUS_CONNECT)
    if isinstance(error, errors.AbsUnreachableError):
        if error.kind == "dns":
            return same(f"Could not find {address.host}. Check the spelling.", FOCUS_ADDRESS)
        if error.kind == "timeout":
            return same(
                f"{where} did not answer in time. Check the address, and that the server "
                "is running.",
                FOCUS_ADDRESS,
            )
        return same(
            f"Nothing answered at {where}. Check the address and port, and that the server "
            "is running.",
            FOCUS_ADDRESS,
        )
    if isinstance(error, errors.AbsNotServerError):
        return same(
            f"{address.host} answered, but it is not an Audiobookshelf server. Check the "
            "path, for example /audiobookshelf.",
            FOCUS_ADDRESS,
        )
    if isinstance(error, errors.AbsUnauthorizedError):
        if used_token:
            return same(
                "The API token was not accepted. Make a new one in Audiobookshelf and "
                "paste it here.",
                FOCUS_TOKEN,
            )
        return same("The username or password was not accepted.", FOCUS_PASSWORD)
    if isinstance(error, errors.AbsForbiddenError):
        return same(
            "The server turned this account away (403). The account may be disabled; "
            "check it in Audiobookshelf.",
            credential,
        )
    if isinstance(error, errors.AbsProxyError):
        return same(
            f"The address answered, but its proxy could not reach Audiobookshelf "
            f"({error.status}). Audiobookshelf may be stopped.",
            FOCUS_CONNECT,
        )
    if isinstance(error, errors.AbsServerError):
        return same(
            f"Audiobookshelf answered with an error ({error.status}). Try again later.",
            FOCUS_CONNECT,
        )
    if isinstance(error, errors.AbsTooOldError):
        return same(
            f"This server runs Audiobookshelf {error.version}. Quill needs 2.0 or later.",
            FOCUS_CONNECT,
        )
    if isinstance(error, errors.AbsRedirectRefusedError):
        target = error.target or "another address"
        return same(
            f"That address sent Quill to a different server, {target}. Type that address "
            "if you trust it.",
            FOCUS_ADDRESS,
        )
    if isinstance(error, errors.AbsCertificateChangedError):
        return same(
            f"{name}'s certificate has changed since you trusted it. That happens when a "
            "server renews its certificate, and also when someone intercepts the "
            "connection. Quill will not connect until you trust the new one.",
            FOCUS_CONNECT,
        )
    if isinstance(error, errors.AbsCertificateUntrustedError):
        return same(
            f"Windows does not recognize {address.host}'s certificate.",
            FOCUS_CONNECT,
        )
    return same("The connection did not work. Try again.", FOCUS_CONNECT)
