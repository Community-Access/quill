"""Accessible standalone HTML for a transcript."""

from __future__ import annotations

from html import escape
from urllib.parse import urldefrag

from quill.core.transcription.document import TranscriptDocument
from quill.core.transcription.options import TranscriptRenderOptions
from quill.core.transcription.render_common import (
    AUTOMATIC_NOTICE,
    EMPTY_TRANSCRIPT,
    Line,
    extra_groups,
    extras_position,
    layout,
    speaker_entries,
    stamp,
    subtitle,
)
from quill.io.html_page import standalone_html


def _time(value: str, audio: str = "") -> str:
    seconds = 0
    for component in value.split(":"):
        seconds = seconds * 60 + int(component)
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    duration = (f"{hours}H" if hours else "") + (f"{minutes}M" if minutes else "") + f"{secs}S"
    result = f'<time datetime="PT{duration}">{value}</time>'
    if audio.lower().startswith(("https://", "http://")):
        url = escape(urldefrag(audio).url)
        return f'<a href="{url}#t={seconds}" aria-label="Play from {value}">{result}</a>'
    return result


def _line(line: Line, bold: bool, audio: str) -> str:
    label = escape(line.label)
    if label and not line.time:
        label += ":"
    if label and bold:
        label = f"<strong>{label}</strong>"
    timed = f"({_time(line.time, audio)})" if line.time else ""
    if timed and label:
        timed += ":"
    return " ".join(part for part in (label, timed, escape(line.text)) if part)


def _group(heading: str, values: list[str], listed: bool) -> str:
    name = heading.lower()
    if listed:
        body = "<ul>" + "".join(f"<li>{escape(item)}</li>" for item in values) + "</ul>"
    else:
        body = "\n".join(f"<p>{escape(item)}</p>" for item in values)
    return f'<section aria-labelledby="{name}"><h2 id="{name}">{heading}</h2>\n{body}</section>'


def render_html(doc: TranscriptDocument, options: TranscriptRenderOptions) -> str:
    title = doc.meta.title.strip() or "Transcript"
    audio = doc.meta.audio_url
    out = [f"<header><h1>{escape(title)}</h1>"]
    if sub := subtitle(doc):
        out.append(f"<p>{escape(sub)}</p>")
    if doc.meta.automatic:
        out.append(f'<p role="note">{AUTOMATIC_NOTICE}</p>')
    out.append("</header>")
    if speakers := speaker_entries(doc, options):
        out.append(_group("Speakers", speakers, True))
    extras = [_group(*group) for group in extra_groups(doc, options)]
    bottom = extras_position(options) == "bottom"
    if not bottom:
        out.extend(extras)
    if options.wants_contents(len(doc.sections)):
        out.append('<nav aria-label="Contents"><h2>Contents</h2><ul>')
        for index, section in enumerate(doc.sections, 1):
            time = f" ({_time(stamp(section.start_ms))})" if options.show_heading_times else ""
            out.append(f'<li><a href="#s{index}">{escape(section.title)}{time}</a></li>')
        out.append("</ul></nav>")
    out.append('<section aria-label="Transcript">')
    if not doc.turns:
        out.append(f"<p>{EMPTY_TRANSCRIPT}</p>")
    index = 0
    for block in layout(doc, options):
        if block.section:
            index += 1
            time = (
                f" ({_time(stamp(block.section.start_ms), audio)})"
                if options.show_heading_times
                else ""
            )
            out.append(
                f'<section aria-labelledby="s{index}">'
                f'<h2 id="s{index}">{escape(block.section.title)}{time}</h2>'
            )
        for line in block.lines:
            if content := _line(line, options.label_style == "bold", audio):
                attr = ' class="continued"' if line.continuation else ""
                out.append(f"<p{attr}>{content}</p>")
        if block.section:
            out.append("</section>")
    out.append("</section>")
    if bottom:
        out.extend(extras)
    return standalone_html("\n".join(out), "html", title, lang=doc.meta.language)
