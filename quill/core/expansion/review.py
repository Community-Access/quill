"""Hear before you insert: summaries and read-backs of an entry (IW-SR-4).

Three things a listener needs before an expansion lands somewhere it cannot
easily be taken back from:

* :func:`summary` -- what Quick Insert says beside an entry's name: "3 lines,
  2 fields: Name, Date".
* :func:`spoken_template` -- the whole text with every variable named in
  words ("cursor goes here", "today's date"), for the key that reads an entry
  aloud.
* :func:`review_text` -- the finished text exactly as it will be typed, keys
  and waits said in words, for the fill-in form's Review button and for
  "Review before typing".

Pure and wx-free.
"""

from __future__ import annotations

import datetime
import re

from quill.core.expansion import dates, keys
from quill.core.expansion.formatting import plain_text_fallback
from quill.core.expansion.template_fill import fill_defaults, form_specs

_TOKEN = re.compile(r"\$\{([^{}]*)\}")

#: How each variable is named when a template is read aloud.
_SPOKEN: dict[str, str] = {
    "cursor": "cursor goes here",
    "clipboard": "the clipboard",
    "selection": "the selected text",
    "username": "your user name",
    "day": "today's day of the month",
    "month": "this month's name",
    "year": "this year",
    "end": "end of section",
    "else": "otherwise",
}

_KIND_WORDS: dict[str, str] = {
    "field": "a box for {}",
    "input": "a box for {}",
    "area": "a box of several lines for {}",
    "number": "a number for {}",
    "datefield": "a date for {}",
    "choice": "a choice of {}",
    "choices": "several choices of {}",
    "optional": "an optional section, {}",
    "if": "a section used when {}",
    "repeat": "rows of {}",
    "calc": "the result of {}",
    "abbr": "the entry {}",
    "snippet": "the snippet {}",
    "capture": "captured part {}",
    "link": "a link to {}",
}


def _lines(text: str) -> int:
    return text.count("\n") + 1 if text else 0


def summary(template: str) -> str:
    """ "3 lines, 2 fields: Name, Date" -- or "1 line" when nothing is asked."""
    rendered = fill_defaults(template)
    count = _lines(rendered.strip("\n"))
    parts = [f"{count} line" + ("" if count == 1 else "s")]
    specs = [spec for spec in form_specs(template) if spec.kind not in ("repeat",)]
    if specs:
        labels = []
        for spec in specs:
            if spec.label not in labels:
                labels.append(spec.label)
        noun = "field" if len(labels) == 1 else "fields"
        parts.append(f"{len(labels)} {noun}: " + ", ".join(labels))
    if keys.has_keys(template):
        parts.append("presses keys, Quick Insert only")
    return ", ".join(parts)


def _spoken_token(content: str) -> str:
    stripped = content.strip()
    folded = " ".join(stripped.split()).casefold()
    if folded in _SPOKEN:
        return _SPOKEN[folded]
    match = dates.DATE_TOKEN.fullmatch("${" + stripped + "}")
    if match:
        kind, rest = match.group(1), match.group(2)
        noun = {"date": "today's date", "time": "the time", "datetime": "the date and time"}[kind]
        return noun + (f" {rest.strip()}" if rest.strip() else "")
    keyword, colon, body = stripped.partition(":")
    word = " ".join(keyword.split()).casefold()
    if word == "key" and colon:
        return f"press {body.strip()}"
    if word == "wait" and colon:
        return f"wait {body.strip()} milliseconds"
    if word in ("bold", "italic", "underline"):
        return f"start {word}"
    if word in ("list", "bullet list", "numbered list"):
        return f"start a {word}"
    if colon and word in _KIND_WORDS:
        label = body.split(";")[0].split("|")[0].split("=")[0].strip()
        return _KIND_WORDS[word].format(label or "nothing")
    return stripped


def spoken_template(template: str) -> str:
    """*template* with every variable named in words, for reading aloud."""
    return _TOKEN.sub(lambda m: f"({_spoken_token(m.group(1))})", template)


def review_text(filled: str, *, now: datetime.datetime | None = None, clipboard: str = "") -> str:
    """The finished text as it will be typed, keys and waits said in words.

    *filled* is the template after the form (or the entry with nothing to
    ask); this works out its dates and sections and says where the cursor
    will land, so what is heard is what arrives.
    """
    text = dates.resolve_dates(fill_defaults(filled), now)
    if clipboard:
        text = text.replace("${clipboard}", clipboard)
    text = plain_text_fallback(text)
    out: list[str] = []
    try:
        segments = keys.split_segments(text)
    except keys.KeySyntaxError as error:
        return f"Cannot be typed: {error.args[0]}"
    for segment in segments:
        if isinstance(segment, keys.TextSegment):
            out.append(segment.text.replace("${cursor}", " (cursor goes here) "))
        elif isinstance(segment, keys.KeySegment):
            out.append(f" (press {segment.press.spoken}) ")
        else:
            out.append(f" (wait {segment.milliseconds} milliseconds) ")
    return re.sub(r"[ ]{2,}", " ", "".join(out)).strip()
