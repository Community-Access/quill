"""A versioned QUILL Cast link carries only Apple IDs, never an address to fetch."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

PREFIX = "quillcast://episode/v1/apple/"
SWITCH = "--episode-link"
_MAX_LINK = len(PREFIX) + 44
_PATTERN = re.compile(re.escape(PREFIX) + r"([a-z]{2})/([1-9][0-9]{0,19})/([1-9][0-9]{0,19})")


@dataclass(frozen=True, slots=True)
class EpisodeIdentity:
    country: str
    show_id: str
    episode_id: str

    def apple_url(self) -> str:
        return (
            f"https://podcasts.apple.com/{self.country}/podcast/"
            f"id{self.show_id}?i={self.episode_id}"
        )


def parse_link(link: str) -> EpisodeIdentity | None:
    if len(link) > _MAX_LINK:
        return None
    matched = _PATTERN.fullmatch(link)
    return EpisodeIdentity(*matched.groups()) if matched else None


def make_link(country: str, show_id: str, episode_id: str) -> str:
    value = f"{PREFIX}{country}/{show_id}/{episode_id}"
    return value if parse_link(value) is not None else ""


def launch_link(arguments: Sequence[str]) -> tuple[bool, str]:
    """Recognize a protocol invocation; reject malformed or extra arguments."""
    if SWITCH in arguments:
        if len(arguments) != 2 or arguments[0] != SWITCH:
            return True, ""
        value = arguments[1]
        return True, value if parse_link(value) else ""
    if any(argument.lower().startswith("quillcast:") for argument in arguments):
        if len(arguments) != 1:
            return True, ""
        return True, arguments[0] if parse_link(arguments[0]) else ""
    return False, ""
