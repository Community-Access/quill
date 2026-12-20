"""Suggesting a station or podcast for the Community Picks catalogue.

**Nobody should need a GitHub account to suggest a radio station.** As of
2026-09-26 the in-app dialog does not go to GitHub at all: a suggestion is an
email to ``support@community-access.org``, written by
:func:`support_message` and handed to the person's own mail program exactly the
way Get Help from Support is. Every piece of feedback from Quill Radio now
reaches a person at Community Access who can answer it, and the app no longer
carries the bundled GitHub token it used to post with.

This module is the part with no wx and no network in it: checking what the
person typed, composing that email, and -- for the catalogue pipeline, which
still reads GitHub issues -- composing and reading back an issue body.
``issue_body`` is what the public web form and a curator filing an approved
suggestion produce, so ``picks-build.yml`` has one format to parse.

Design: docs/design/community-picks.md.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from quill.core.support_message import SupportMessage

#: Where suggestions land, and the labels that drive the pipeline.
REPO = "Community-Access/quill"
SUGGESTION_LABEL = "pick:suggestion"
APPROVED_LABEL = "pick:approved"

#: The kinds somebody may suggest. Mirrors community_picks.KNOWN_TYPES; kept
#: separate so a client can offer fewer kinds than it can read.
SUGGESTABLE_TYPES = ("stream", "podcast")

#: Fenced and labelled so a workflow can find it without parsing prose, and a
#: human reading the issue can still see exactly what was submitted.
_BLOCK_START = "```json pick"
_BLOCK_END = "```"

_MAX_TITLE = 120
_MAX_DESCRIPTION = 600


@dataclass(frozen=True, slots=True)
class Suggestion:
    """One proposed catalogue entry, as typed."""

    type: str
    title: str
    url: str
    description: str = ""
    language: str = ""
    homepage: str = ""
    collection: str = ""
    why: str = ""

    @property
    def is_podcast(self) -> bool:
        return self.type == "podcast"


@dataclass(frozen=True, slots=True)
class Validation:
    """What is wrong, in words somebody can act on."""

    errors: tuple[str, ...] = field(default=())

    @property
    def ok(self) -> bool:
        return not self.errors


def validate(suggestion: Suggestion, *, known_urls: set[str] | None = None) -> Validation:
    """Check a suggestion before it costs anybody anything.

    Catching a duplicate here costs one dialog; catching it after moderation
    costs a round trip through a person. Every message says what to do rather
    than what went wrong.
    """
    errors: list[str] = []
    if suggestion.type not in SUGGESTABLE_TYPES:
        errors.append("Choose whether this is a radio station or a podcast.")
    if not suggestion.title.strip():
        errors.append("Give it a name -- what would you call it in a list?")
    elif len(suggestion.title) > _MAX_TITLE:
        errors.append(f"The name is longer than {_MAX_TITLE} characters. Shorten it.")
    if len(suggestion.description) > _MAX_DESCRIPTION:
        errors.append(f"The description is longer than {_MAX_DESCRIPTION} characters. Shorten it.")

    url = suggestion.url.strip()
    if not url:
        errors.append(
            "Add the feed address." if suggestion.is_podcast else "Add the stream address."
        )
    elif not url.lower().startswith(("https://", "http://")):
        # http is accepted on purpose. 41% of the most-played stations in the
        # directory Radio already browses are http-only, among them small
        # community stations like Team-FM -- refusing them here would exclude
        # exactly the stations this project exists for, and would be stricter
        # than every other way Radio finds a station. What is refused is a
        # scheme that is not the web: javascript:, file:, data:.
        errors.append("The address should start with https:// or http://.")
    elif " " in url:
        errors.append("The address has a space in it. Check it was pasted whole.")
    elif any(ord(char) < 32 or ord(char) == 127 for char in url):
        # A line break or other control character would be carried into the
        # email and the issue body, where it ends the address line early.
        errors.append(
            "The address has a line break or hidden character in it. Check it was pasted whole."
        )

    if known_urls and _normalise(url) in known_urls:
        errors.append("That one is already in the Community Picks list.")
    return Validation(tuple(errors))


def _normalise(url: str) -> str:
    """Compare addresses the way a human would: scheme and slash noise aside."""
    text = url.strip().lower().rstrip("/")
    for prefix in ("https://", "http://"):
        if text.startswith(prefix):
            text = text[len(prefix) :]
    return text.removeprefix("www.")


def known_urls(catalogue: object) -> set[str]:
    """Every address the catalogue already offers, normalised for comparison."""
    picks = getattr(catalogue, "all_picks", ()) or ()
    return {
        _normalise(getattr(pick, "target", "")) for pick in picks if getattr(pick, "target", "")
    }


def issue_title(suggestion: Suggestion) -> str:
    kind = "Podcast" if suggestion.is_podcast else "Station"
    return f"[Pick] {kind}: {suggestion.title.strip()}"[:_MAX_TITLE]


def issue_body(suggestion: Suggestion, *, submitted_from: str = "") -> str:
    """The issue text: prose for a person, one JSON block for the workflow.

    Both, deliberately. A body only a machine can read makes moderation a
    guessing game; a body only a person can read makes the pipeline a
    transcription job.
    """
    payload = {
        "type": suggestion.type,
        "title": suggestion.title.strip(),
        "description": suggestion.description.strip(),
        "language": suggestion.language.strip(),
        "homepage": suggestion.homepage.strip(),
        "collection": suggestion.collection.strip(),
    }
    payload["feed_url" if suggestion.is_podcast else "stream_url"] = suggestion.url.strip()
    payload = {key: value for key, value in payload.items() if value}

    lines = [
        f"**{payload['title']}** -- suggested for the Community Picks list.",
        "",
        *_fact_lines(suggestion),
    ]
    if suggestion.why.strip():
        lines += ["", "Why it belongs:", "", suggestion.why.strip()]
    if submitted_from:
        lines += ["", f"_Submitted from {submitted_from}._"]
    # Typed text is escaped in the prose too: a backtick run there could open a
    # second ``json pick`` fence, and parse_issue_body refuses two blocks.
    lines = [_escape_backticks(line) for line in lines]
    lines += [
        "",
        "<!-- picks-build.yml reads the block below. Edit it, not the prose, "
        "to change what lands in the catalogue. -->",
        _BLOCK_START,
        _fenced_json(payload),
        _BLOCK_END,
    ]
    return "\n".join(lines)


def _escape_backticks(text: str) -> str:
    """Markdown-escape every backtick: typed text shows as typed and never opens a fence."""
    return text.replace("`", r"\`")


def _fenced_json(payload: dict[str, str]) -> str:
    r"""The JSON for the fenced block, with every backtick written as ``\u0060``.

    A backtick run in free text (a description quoting code) would otherwise
    close the fence early, and ``parse_issue_body`` would read a truncated
    block. The escape is ordinary JSON, so the value reads back unchanged.
    """
    return json.dumps(payload, indent=2, ensure_ascii=False).replace("`", r"\u0060")


def parse_issue_body(body: str) -> dict[str, str] | None:
    """Read back the JSON block. ``None`` when there is not exactly one.

    Used by the build workflow and by the review page. Refuses ambiguity: an
    issue somebody has edited into two blocks is one a person should look at,
    not one to guess about.
    """
    blocks = re.findall(
        re.escape(_BLOCK_START) + r"\s*(.*?)\s*" + re.escape(_BLOCK_END), body or "", re.S
    )
    if len(blocks) != 1:
        return None
    try:
        payload = json.loads(blocks[0])
    except ValueError:
        return None
    if not isinstance(payload, dict):
        return None
    return {str(key): str(value) for key, value in payload.items()}


def _fact_lines(suggestion: Suggestion) -> list[str]:
    """The typed facts, one per line: shared by the issue body and the email."""
    lines = [
        f"- Kind: {suggestion.type}",
        f"- Address: {suggestion.url.strip()}",
    ]
    if suggestion.description.strip():
        lines.append(f"- Description: {suggestion.description.strip()}")
    if suggestion.language.strip():
        lines.append(f"- Language: {suggestion.language.strip()}")
    if suggestion.collection.strip():
        lines.append(f"- Suggested group: {suggestion.collection.strip()}")
    return lines


def email_subject_line(suggestion: Suggestion) -> str:
    """The ``Suggestion: <name>`` summary the support subject is built from."""
    return f"Suggestion: {suggestion.title.strip()}"[:_MAX_TITLE]


def support_message(suggestion: Suggestion, *, product: str) -> SupportMessage:
    """The suggestion as a message to support (2026-09-26).

    Built on :class:`~quill.core.support_message.SupportMessage` rather than a
    format of its own, so it arrives at ``support@community-access.org`` in the
    shape every other message from the family does: product in the subject,
    the person's words first, the facts after. No JSON block: this is read by
    a person, and a curator who approves it files the catalogue entry.
    """
    kind = "podcast" if suggestion.is_podcast else "radio station"
    lines = [
        f"I would like to suggest a {kind} for the Community Picks list.",
        "",
        f"- Name: {suggestion.title.strip()}",
        *_fact_lines(suggestion),
    ]
    if suggestion.why.strip():
        lines += ["", "Why it belongs:", suggestion.why.strip()]
    return SupportMessage(
        product=product,
        summary=email_subject_line(suggestion),
        message="\n".join(lines),
        category="Station or podcast suggestion",
    )


__all__ = [
    "APPROVED_LABEL",
    "REPO",
    "SUGGESTABLE_TYPES",
    "SUGGESTION_LABEL",
    "Suggestion",
    "Validation",
    "email_subject_line",
    "issue_body",
    "issue_title",
    "known_urls",
    "parse_issue_body",
    "support_message",
    "validate",
]
