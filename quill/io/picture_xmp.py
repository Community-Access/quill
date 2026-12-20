"""A picture's words as XMP: what QUILL writes into a copy, and reads back.

One set of words goes into every picture QUILL describes -- QUILL Studio's
Save Described Copies, QUILL Scan's saved and shared pages, Quill Converter's
safe copies and the Picture Maker -- so they are built here once
(:class:`PictureWords`) and written as one XMP block:

* ``dc:description``: the whole description, for Windows, photo libraries and
  anything that reads XMP.
* ``Iptc4xmpCore:AltTextAccessibility``: the alternative text. Text of 250
  characters or fewer is used as it is; anything longer is shortened at a
  whole sentence (:func:`shorten_at_sentences`), never cut mid-word.
* ``Iptc4xmpCore:ExtDescrAccessibility``: the full text, written only when
  the alternative text was shortened or a separate extended description exists.
* ``dc:title``, when the caller has one (QUILL Scan's page title).
* **Provenance** (:class:`Provenance`) in QUILL's own namespace,
  ``https://quill.app/ns/picture-description/1.0/`` (prefix ``quillpd``):
  ``Origin`` (``ai``, ``edited`` or ``person``), ``DescribedBy`` (the AI
  connection), ``Model``, ``PromptStyle``, ``DescribedAt``, ``EditedAt``,
  ``ReviewedAt`` and ``App``. These say honestly who wrote the words and
  when the person changed them; nothing else about the person is kept.

The IPTC field choice follows Kelly Ford's MyPhotoLibraryDescribed (MIT;
``XmpFields.cs``); QUILL re-implements the idea and copies no code.

An XMP packet a picture already carried is **merged**, never replaced
(:func:`merged_xmp_packet`): only the properties named above give way, so a
rating, keywords or a photo library's face tags stay as they were. Reading
(:func:`read_xmp_fields`) never parses XML: the packet came from a file the
person chose, so the fields are found by pattern and unescaped, which cannot
expand an entity or reach the network.

wx-free, strict-typed and network-free.
"""

from __future__ import annotations

import html
import re
import time
from dataclasses import dataclass, fields, replace
from xml.sax.saxutils import escape

import regex

from quill.core.error_codes import CodedError

__all__ = [
    "ALT_TEXT_LIMIT",
    "DC_NAMESPACE",
    "IPTC_NAMESPACE",
    "QUILL_NAMESPACE",
    "DescribedCopyError",
    "PictureWords",
    "Provenance",
    "merged_xmp_packet",
    "picture_words",
    "read_xmp_fields",
    "shorten_at_sentences",
    "xmp_packet",
]

#: The longest alternative text written as it is (IPTC's own guidance).
ALT_TEXT_LIMIT = 250

RDF_NAMESPACE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
DC_NAMESPACE = "http://purl.org/dc/elements/1.1/"
IPTC_NAMESPACE = "http://iptc.org/std/Iptc4xmpCore/1.0/xmlns/"
#: QUILL's provenance namespace, documented in the module docstring and the
#: QUILL Studio PRD. Versioned so a later shape can sit beside this one.
QUILL_NAMESPACE = "https://quill.app/ns/picture-description/1.0/"

_ELLIPSIS = "…"
_BOM = "\ufeff"
#: Characters XML 1.0 cannot carry at all; they are dropped, never the words.
_NOT_XML = re.compile("[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")
_ABBREVIATIONS = frozenset({
    "mr",
    "mrs",
    "ms",
    "dr",
    "st",
    "jr",
    "sr",
    "prof",
    "vs",
    "etc",
    "e.g",
    "i.e",
    "no",
    "fig",
    "approx",
})
_SENTENCE_END = re.compile(r"[.!?…]+[\"'”’)\]]*(?=\s+|$)")


class DescribedCopyError(CodedError):
    """A described copy could not be written; the message is a sentence."""

    code = "QUILL-IO-PICTURE-METADATA-FAILED"


# -- who wrote it ------------------------------------------------------------------- #

#: Provenance field -> its XMP property name in QUILL's namespace.
_PROVENANCE_NAMES = {
    "origin": "Origin",
    "described_by": "DescribedBy",
    "model": "Model",
    "style": "PromptStyle",
    "described_at": "DescribedAt",
    "edited_at": "EditedAt",
    "reviewed_at": "ReviewedAt",
    "app": "App",
}
ORIGINS = ("ai", "edited", "person")


@dataclass(frozen=True, slots=True)
class Provenance:
    """Who or what wrote a picture's words, and when the person changed them.

    *origin* is ``ai`` (written by an AI, unchanged), ``edited`` (written by an
    AI, then edited by you), ``person`` (written by you) or ``""`` when the app
    does not know -- a reviewed safe copy records only that you approved it.
    """

    origin: str = ""
    described_by: str = ""
    model: str = ""
    style: str = ""
    described_at: str = ""
    edited_at: str = ""
    reviewed_at: str = ""
    app: str = ""

    def is_empty(self) -> bool:
        return not any(getattr(self, f.name) for f in fields(self))

    def sentence(self) -> str:
        """ "Written by AI (claude-sonnet-5, Accessibility style) on 2026-12-09.
        Edited by you on 2026-12-10." -- for a reader and the folder document."""
        parts: list[str] = []
        how = ", ".join(
            p
            for p in (self.described_by, self.model, f"{self.style} style" if self.style else "")
            if p
        )
        when = f" on {self.described_at[:10]}" if self.described_at else ""
        if self.origin in ("ai", "edited"):
            parts.append(f"Written by AI{f' ({how})' if how else ''}{when}.")
        elif self.origin == "person":
            parts.append(f"Written by you{when}.")
        if self.edited_at:
            parts.append(f"Edited by you on {self.edited_at[:10]}.")
        if self.reviewed_at:
            parts.append(f"Approved by you on {self.reviewed_at[:10]}.")
        if self.app and parts:
            parts.append(f"Saved by {self.app}.")
        return " ".join(parts)


# -- the words -------------------------------------------------------------------- #


def _plain(text: str) -> str:
    return _NOT_XML.sub("", text.replace(_BOM, "")).strip()


def _is_abbreviation(text: str, end: int) -> bool:
    """Whether the full stop at *end* closes an abbreviation such as "Mrs."."""
    start = end
    while start > 0 and (text[start - 1].isalpha() or text[start - 1] == "."):
        start -= 1
    word = text[start:end].lower().rstrip(".")
    return word in _ABBREVIATIONS or (len(word) == 1 and word.isalpha())


def _sentences(text: str) -> list[str]:
    found: list[str] = []
    start = 0
    for match in _SENTENCE_END.finditer(text):
        if match.group().startswith(".") and _is_abbreviation(text, match.start()):
            continue
        found.append(text[start : match.end()].strip())
        start = match.end()
    rest = text[start:].strip()
    if rest:
        found.append(rest)
    return [s for s in found if s]


def shorten_at_sentences(text: str, limit: int = ALT_TEXT_LIMIT) -> str:
    """*text* if it is *limit* characters or fewer; else the whole sentences that fit.

    A first sentence longer than *limit* is shortened at its last clause
    (comma, semicolon or dash) that fits, or else its last whole word, with an
    ellipsis -- never cut through a word. The full text always goes in the
    extended description beside it.
    """
    words = " ".join(text.split())
    if len(words) <= limit:
        return words
    kept = ""
    for sentence in _sentences(words):
        joined = f"{kept} {sentence}".strip()
        if len(joined) > limit:
            break
        kept = joined
    if kept:
        return kept
    room = words[: limit - 1]
    clause = max(room.rfind(", "), room.rfind("; "), room.rfind(" - "), room.rfind(" — "))
    if clause > limit // 3:
        return room[:clause].rstrip(" ,;-—") + _ELLIPSIS
    space = room.rfind(" ")
    return (room[:space] if space > 0 else room).rstrip(" ,;:") + _ELLIPSIS


@dataclass(frozen=True, slots=True)
class PictureWords:
    """Everything written into one picture: build it with :func:`picture_words`."""

    alt: str
    description: str
    extended: str = ""
    title: str = ""
    provenance: Provenance = Provenance()

    @property
    def shortened(self) -> bool:
        return bool(self.extended) and self.alt != self.extended


def picture_words(
    text: str,
    *,
    alt: str = "",
    extended: str = "",
    title: str = "",
    provenance: Provenance | None = None,
) -> PictureWords:
    """The words for one picture from a description *text*.

    With no *alt*, the alternative text is *text* (shortened at a sentence when
    longer than 250 characters). *extended* is a separate long description;
    when there is none and the alternative text was shortened, it is the full
    *text*. ``dc:description`` holds the alternative text and the extended
    text together, so no field ever holds less than the person approved.
    Raises :class:`DescribedCopyError` when there are no words at all.
    """
    text, alt, extended, title = (_plain(v) for v in (text, alt, extended, title))
    if not (text or alt or extended):
        raise DescribedCopyError("There is no description to save into the picture.")
    chosen = " ".join(alt.split()) if alt else shorten_at_sentences(text or extended)
    if not extended and " ".join((text or alt).split()) != chosen:
        extended = text or alt  # the alternative text was shortened: keep it all
    if " ".join(extended.split()) == chosen:
        extended = ""
    head = text or chosen
    if not extended or extended in head:
        description = head
    elif extended.startswith(head.rstrip(_ELLIPSIS)):
        description = extended  # the long text already begins with the short one
    else:
        description = f"{head}\n\n{extended}"
    return PictureWords(
        alt=chosen,
        description=description,
        extended=extended,
        title=title,
        provenance=provenance or Provenance(),
    )


def _as_words(words: PictureWords | str) -> PictureWords:
    return words if isinstance(words, PictureWords) else picture_words(words)


# -- writing ------------------------------------------------------------------------ #


def _alt(tag: str, value: str, rdf: str) -> str:
    text = escape(value, {'"': "&quot;"})
    return f'<{tag}><{rdf}:Alt><{rdf}:li xml:lang="x-default">{text}</{rdf}:li></{rdf}:Alt></{tag}>'


def _block(words: PictureWords, rdf: str = "rdf") -> str:
    body = ""
    if words.title:
        body += _alt("dc:title", words.title, rdf)
    body += _alt("dc:description", words.description, rdf)
    body += _alt("Iptc4xmpCore:AltTextAccessibility", words.alt, rdf)
    if words.extended:
        body += _alt("Iptc4xmpCore:ExtDescrAccessibility", words.extended, rdf)
    for attribute, name in _PROVENANCE_NAMES.items():
        value = getattr(words.provenance, attribute)
        if value:
            body += f"<quillpd:{name}>{escape(_plain(value))}</quillpd:{name}>"
    return (
        f'<{rdf}:Description {rdf}:about="" xmlns:dc="{DC_NAMESPACE}" '
        f'xmlns:Iptc4xmpCore="{IPTC_NAMESPACE}" xmlns:quillpd="{QUILL_NAMESPACE}">'
        f"{body}</{rdf}:Description>"
    )


def xmp_packet(words: PictureWords | str) -> bytes:
    """A complete XMP packet holding *words* (a fresh copy has no other XMP)."""
    return (
        f'<?xpacket begin="{_BOM}" id="W5M0MpCehiHzreSzNTczkc9d"?>'
        '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
        f'<rdf:RDF xmlns:rdf="{RDF_NAMESPACE}">{_block(_as_words(words))}</rdf:RDF>'
        '</x:xmpmeta><?xpacket end="w"?>'
    ).encode()


_RDF_CLOSE = re.compile(r"</(?P<prefix>[A-Za-z_][\w.-]*):RDF\s*>")


def _prefixes(text: str, namespace: str) -> set[str]:
    declared = r"xmlns:([A-Za-z_][\w.-]*)\s*=\s*[\"']" + re.escape(namespace) + r"[\"']"
    return set(re.findall(declared, text))


_MAX_MERGE_BYTES = 4 * 1024 * 1024
_MERGE_SECONDS = 1.0


def _without(text: str, prefix: str, name: str, deadline: float) -> str:
    """*text* with every ``prefix:name`` property taken out, element or attribute."""
    tag = re.escape(prefix) + ":" + name

    def remove(pattern: str, source: str, flags: int = 0) -> str:
        try:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError
            return str(regex.sub(pattern, "", source, flags=flags, timeout=remaining))
        except TimeoutError as exc:
            raise DescribedCopyError(
                "Metadata took too long to merge, try a simpler copy."
            ) from exc

    text = remove(rf"<{tag}(\s[^>]*)?/>", text)
    text = remove(rf"<({tag})(\s[^>]*)?>.*?</\1\s*>", text, flags=regex.DOTALL)
    return remove(rf"\s{tag}\s*=\s*(\"[^\"]*\"|'[^']*')", text)


def merged_xmp_packet(existing: bytes, words: PictureWords | str) -> bytes:
    """*existing*, an XMP packet, holding *words* in place of the words it had.

    Everything else in the packet is kept as it was written: only the
    description fields (and ``dc:title`` when *words* has a title) and QUILL's
    provenance, under whatever prefixes the packet gives them, are taken out,
    and one ``rdf:Description`` with the new ones is added before ``</rdf:RDF>``.
    A packet that cannot be read as text, or has no ``rdf:RDF``, gives way to a
    fresh :func:`xmp_packet`.
    """
    if len(existing) > _MAX_MERGE_BYTES:
        raise DescribedCopyError("Metadata is too large to merge, choose a smaller copy.")
    deadline = time.monotonic() + _MERGE_SECONDS
    chosen = _as_words(words)
    try:
        text = existing.decode("utf-8")
    except UnicodeDecodeError:
        return xmp_packet(chosen)
    if _RDF_CLOSE.search(text) is None:
        return xmp_packet(chosen)
    for prefix in _prefixes(text, DC_NAMESPACE):
        text = _without(text, prefix, "description", deadline)
        if chosen.title:
            text = _without(text, prefix, "title", deadline)
    for prefix in _prefixes(text, IPTC_NAMESPACE):
        text = _without(text, prefix, "AltTextAccessibility", deadline)
        text = _without(text, prefix, "ExtDescrAccessibility", deadline)
    for prefix in _prefixes(text, QUILL_NAMESPACE):
        text = _without(text, prefix, r"[A-Za-z]\w*", deadline)
    close = list(_RDF_CLOSE.finditer(text))[-1]
    block = _block(chosen, close.group("prefix"))
    return (text[: close.start()] + block + text[close.start() :]).encode("utf-8")


# -- reading ------------------------------------------------------------------------ #


def _value(content: str) -> str:
    """The text of a property: an rdf:Alt's x-default (or first) item, else its text."""
    items = re.findall(
        r"<(?:[\w.-]+:)?li\b([^>]*)>(.*?)</(?:[\w.-]+:)?li\s*>", content, flags=re.DOTALL
    )
    if items:
        default = [body for attributes, body in items if "x-default" in attributes]
        content = (default or [items[0][1]])[0]
    content = re.sub(r"<!\[CDATA\[(.*?)\]\]>", lambda m: escape(m.group(1)), content, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", "", content)).strip()


def _property(text: str, prefixes: set[str], name: str) -> str:
    for prefix in sorted(prefixes):
        tag = re.escape(prefix) + ":" + name
        element = re.search(rf"<{tag}(?:\s[^>]*)?>(.*?)</{tag}\s*>", text, flags=re.DOTALL)
        if element and _value(element.group(1)):
            return _value(element.group(1))
        attribute = re.search(rf"\s{tag}\s*=\s*(\"[^\"]*\"|'[^']*')", text)
        if attribute:
            return html.unescape(attribute.group(1)[1:-1]).strip()
    return ""


def read_xmp_fields(packet: bytes | str) -> PictureWords | None:
    """The words an XMP *packet* carries, or None when it carries none.

    An alternative text found without a description is the description too,
    and the other way round, so a caller always has both to show.
    """
    text = packet.decode("utf-8", "replace") if isinstance(packet, bytes) else packet
    dc = _prefixes(text, DC_NAMESPACE)
    iptc = _prefixes(text, IPTC_NAMESPACE)
    quill = _prefixes(text, QUILL_NAMESPACE)
    description = _property(text, dc, "description")
    alt = _property(text, iptc, "AltTextAccessibility")
    extended = _property(text, iptc, "ExtDescrAccessibility")
    if not (description or alt or extended):
        return None
    provenance = Provenance(**{
        attribute: _property(text, quill, name) for attribute, name in _PROVENANCE_NAMES.items()
    })
    return PictureWords(
        alt=alt or shorten_at_sentences(description or extended),
        description=description or alt or extended,
        extended=extended,
        title=_property(text, dc, "title"),
        provenance=provenance,
    )


def with_provenance(words: PictureWords, provenance: Provenance) -> PictureWords:
    """*words* carrying *provenance* in place of the one they had."""
    return replace(words, provenance=provenance)
