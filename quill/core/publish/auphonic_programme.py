"""Programme information for an Auphonic production (#2200, #2182).

A production carries more than its sound: who made it, which series it belongs
to, a short and a long description, an episode number and a website. Auphonic
writes them into the finished file's tags and show page.

Six facts, two of which Quill already had: the **author** is the production's
``artist`` and the **series or album** its ``album`` (``AuphonicChoices.artist``
and ``.album``, :mod:`quill.core.publish.auphonic_plan`). This module adds the
other four and puts all six into words in one place, so the Tags window, the
confirmation and the history say the same thing.

Session-only, like Accessible Auphonic's: these belong to one production, so they
are never written to settings, never saved into a preset
(:mod:`quill.core.publish.auphonic_preset_save` builds a preset from processing
and outputs only) and never carried to the next production. Each production's
own values are remembered in its history entry, in plain words, so a person can
see what a past production was sent with.

Metadata field names (Auphonic's ``metadata`` object): ``artist``, ``album``,
``subtitle`` (the short description), ``summary`` (the long description),
``track`` (the episode number) and ``url`` (the website). UNVERIFIED against a live
production: ``subtitle`` and ``summary`` are what the API pages list for short and
long descriptions and ``track`` for the number, read through a summarising reader
and never seen on a live account. The live run (#2200) must confirm all four;
the names live in one table (:data:`METADATA_KEYS`) so a correction is one line.

Pure and wx-free: no network, no files.
"""

from __future__ import annotations

from dataclasses import dataclass

from quill.core.error_codes import CodedError

#: Auphonic ``metadata`` key for each programme fact this module owns. UNVERIFIED
#: (see the module docstring): the four that are new here.
METADATA_KEYS: dict[str, str] = {
    "short_description": "subtitle",
    "long_description": "summary",
    "episode": "track",
    "website": "url",
}

#: A short description is a line or two; Auphonic shows it beside the title.
SHORT_DESCRIPTION_MAX = 255
LONG_DESCRIPTION_MAX = 4000
EPISODE_MAX = 20
WEBSITE_MAX = 2000


class AuphonicProgrammeError(CodedError):
    """Programme information was asked for that cannot be sent."""

    code = "QUILL-PUBLISH-AUPHONIC-PROGRAMME"


@dataclass(frozen=True, slots=True)
class ProgrammeInfo:
    """The four programme facts Quill did not already carry; empty means "send none"."""

    short_description: str = ""
    long_description: str = ""
    episode: str = ""
    website: str = ""

    def cleaned(self) -> ProgrammeInfo:
        """The same facts with the edges trimmed; a long description keeps its line breaks."""
        return ProgrammeInfo(
            " ".join(self.short_description.split()),
            self.long_description.strip(),
            self.episode.strip(),
            self.website.strip(),
        )

    @property
    def is_empty(self) -> bool:
        return not any(self.cleaned().metadata())

    def problem(self) -> str:
        """Why this cannot be sent, as one sentence; ``""`` when it can."""
        info = self.cleaned()
        if len(info.short_description) > SHORT_DESCRIPTION_MAX:
            return (
                f"The short description is {len(info.short_description)} characters; "
                f"Auphonic takes up to {SHORT_DESCRIPTION_MAX}. Put the rest in the long "
                "description."
            )
        if len(info.long_description) > LONG_DESCRIPTION_MAX:
            return (
                f"The long description is {len(info.long_description)} characters; "
                f"Auphonic takes up to {LONG_DESCRIPTION_MAX}."
            )
        if info.episode:
            if len(info.episode) > EPISODE_MAX or "\n" in info.episode:
                return (
                    f"The episode number is a short number or label, up to {EPISODE_MAX} "
                    "characters, on one line."
                )
        if info.website:
            site = info.website
            if (
                not site.lower().startswith(("http://", "https://"))
                or " " in site
                or len(site) > WEBSITE_MAX
                or len(site.split("://", 1)[1]) < 3
            ):
                return (
                    "The website must be an address starting with http:// or https://, "
                    "with no spaces."
                )
        return ""

    def metadata(self) -> dict[str, str]:
        """The ``metadata`` entries to send: only the facts that were filled in."""
        info = self.cleaned()
        return {
            METADATA_KEYS[name]: value
            for name, value in (
                ("short_description", info.short_description),
                ("long_description", info.long_description),
                ("episode", info.episode),
                ("website", info.website),
            )
            if value
        }

    def describe(self) -> list[str]:
        """One plain line per filled-in fact, for the confirmation and the history."""
        info = self.cleaned()
        lines: list[str] = []
        if info.short_description:
            lines.append(f"Short description: {info.short_description}")
        if info.long_description:
            words = len(info.long_description.split())
            lines.append(f"Long description: {words} word{'s' if words != 1 else ''}")
        if info.episode:
            lines.append(f"Episode number: {info.episode}")
        if info.website:
            lines.append(f"Website: {info.website}")
        return lines
