"""OPML import/export for the podcast library.

Exports the library only (subscribed, non-local shows, nested inside
``<outline>`` elements that mirror the library's folder tree exactly) --
local/imported podcasts have no feed URL to export, and the planned Inbox
and its folder tree (`docs/planning/podcasts.md`) are pure local curation
with no OPML equivalent. Import reconstructs that same folder tree from the
nesting and merges into existing subscriptions (``PodcastLibrary.add_show``
already refuses a duplicate feed URL).

Parsing untrusted OPML files goes through :mod:`quill.core.safe_xml`
(entity-expansion attacks disabled), never the bare stdlib parser. Building
the exported XML uses plain :mod:`xml.etree.ElementTree` construction, which
is not a parsing-of-untrusted-input operation and needs no hardening.
wx-free, strict-typed.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import format_datetime

from quill.core.coerce import bounded_depth
from quill.core.display_text import clean_display_text
from quill.core.error_codes import CodedError
from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.core.safe_xml import ParseError, UnsafeXMLError
from quill.core.safe_xml import fromstring as safe_fromstring


class OpmlError(CodedError):
    """An OPML file could not be parsed, or was empty of usable feeds."""

    code = "QUILL-PODCASTS-OPML"


def _show_outline_attrs(show: PodcastShow) -> dict[str, str]:
    """One ``<outline>``'s attributes, required first, optional when present.

    OPML 2.0 requires ``type``, ``text`` and ``xmlUrl`` of a subscription-list
    entry and calls ``description``, ``htmlUrl``, ``language``, ``title`` and
    ``version`` optional -- "useful when presenting a list of subscriptions to
    a user". We used to emit only the required three plus htmlUrl and title,
    so a file that arrived rich left poor: import somebody's list, export it
    again, and the descriptions were gone with nothing said. Empty attributes
    are omitted rather than written blank, because ``description=""`` asserts
    the feed has no description, which is a different claim from silence.
    """
    attrs = {
        "type": "rss",
        "text": show.title,
        "title": show.title,
        "xmlUrl": show.feed_url,
    }
    for name, value in (
        ("htmlUrl", show.homepage),
        ("description", show.description),
        ("language", show.language),
        ("category", show.category),
    ):
        if value:
            attrs[name] = value
    return attrs


def _write_head(root: ET.Element, title: str) -> ET.Element:
    """The ``<head>`` OPML 2.0 defines, with the parts we can honestly fill.

    ``docs`` is in the spec for a lovely reason -- "a pointer to this page for
    people who might stumble across the file on a web server 25 years from
    now and wonder what it is" -- and costs one line. ``dateCreated`` is the
    moment of export. Owner fields are deliberately absent: QUILL does not
    know who you are, and inventing an ownerName would put a claim in a file
    somebody may hand to a stranger.
    """
    head = ET.SubElement(root, "head")
    ET.SubElement(head, "title").text = title
    ET.SubElement(head, "dateCreated").text = format_datetime(datetime.now(UTC))
    ET.SubElement(head, "docs").text = "http://opml.org/spec2.opml"
    return head


def export_opml(library: PodcastLibrary) -> str:
    """Serialize the library (folders + subscribed non-local shows) to OPML."""
    root = ET.Element("opml", version="2.0")
    _write_head(root, "QUILL Podcast Subscriptions")
    body = ET.SubElement(root, "body")

    def _emit_folder(parent_xml: ET.Element, folder_id: str | None) -> None:
        child_folders = [f for f in library.folders if f.parent_folder_id == folder_id]
        for folder in child_folders:
            folder_xml = ET.SubElement(parent_xml, "outline", text=folder.name)
            _emit_folder(folder_xml, folder.id)
            _emit_shows(folder_xml, folder.id)

    def _emit_shows(parent_xml: ET.Element, folder_id: str | None) -> None:
        from quill.core.podcasts.folder_membership import placements

        for show in library.shows:
            if show.is_local or not show.feed_url:
                continue
            if folder_id not in placements(library, show):
                continue
            ET.SubElement(parent_xml, "outline", _show_outline_attrs(show))

    _emit_folder(body, None)
    _emit_shows(body, None)
    return ET.tostring(root, encoding="unicode", xml_declaration=False)


def export_subtree(library: PodcastLibrary, folder_id: str) -> str:
    """One folder and everything beneath it, as OPML.

    So a folder round-trips: somebody who has spent an evening arranging
    "Blindness" into six sub-folders can hand that arrangement to another
    machine, or to somebody else, without exporting their whole library --
    which is both more than they meant to share and less useful to receive.

    The chosen folder becomes the outermost outline, so importing it anywhere
    recreates the folder itself rather than spilling its shows into the root.
    """
    from quill.core.podcasts.folder_actions import subtree_folder_ids

    wanted = set(subtree_folder_ids(library, folder_id))
    if not wanted:
        return ""
    root = ET.Element("opml", version="2.0")
    folder = next((f for f in library.folders if f.id == folder_id), None)
    _write_head(root, folder.name if folder is not None else "QUILL Podcasts")
    body = ET.SubElement(root, "body")

    def _emit(parent_xml: ET.Element, current_id: str) -> None:
        from quill.core.podcasts.folder_membership import placements

        this_folder = next((f for f in library.folders if f.id == current_id), None)
        if this_folder is None:
            return
        folder_xml = ET.SubElement(parent_xml, "outline", text=this_folder.name)
        for child in library.folders:
            if child.parent_folder_id == current_id and child.id in wanted:
                _emit(folder_xml, child.id)
        for show in library.shows:
            if show.is_local or not show.feed_url or current_id not in placements(library, show):
                continue
            ET.SubElement(folder_xml, "outline", _show_outline_attrs(show))

    _emit(body, folder_id)
    return ET.tostring(root, encoding="unicode", xml_declaration=False)


@dataclass(slots=True)
class ImportedShow:
    title: str
    feed_url: str
    homepage: str
    folder_path: list[str]
    # The three OPML 2.0 attributes the spec calls optional for a subscription
    # list and describes, in as many words, as "useful when presenting a list
    # of subscriptions to a user" -- which is what a picker is. All defaulted,
    # so every existing caller and every file without them is unchanged.
    #
    #: The feed's own description. ACB's ``link.acb.org`` copy omits it; the
    #: Pinecast copy carries one for all 41 shows.
    description: str = ""
    #: The feed's language ("en", "en-US"). Spec: "the value of the top-level
    #: language element".
    language: str = ""
    #: Spec: "a string of comma-separated slash-delimited category strings, in
    #: the format defined by the RSS 2.0 category element". Kept verbatim
    #: rather than split: it is the *file's* grouping, and OPML allows both
    #: this and nested outlines, so a reader that flattened it would quietly
    #: lose the difference between "/Harvard/Berkman" and two separate tags.
    category: str = ""


def _display_text(raw: str) -> str:
    """A title or folder name with any *second* layer of escaping undone.

    Some exporters escape twice: Downcast writes ``We&amp;apos;re Alive``, so
    after the XML parser has done its job the title is still the literal
    ``We&apos;re Alive`` -- and a screen reader says "ampersand a-p-o-s
    semicolon" on every row, for good, because a refresh never renames a
    show. 47 of the 1,307 shows in one real Downcast export carried it.
    Unescaping a title that was escaped only once changes nothing.
    """
    return clean_display_text(raw).strip()


def _walk_outline(element: ET.Element, path: list[str]) -> list[ImportedShow]:
    results: list[ImportedShow] = []
    for child in element.findall("outline"):
        # OPML 2.0: isComment="true" means "this outline and everything under
        # it is commented out" -- the spec tells processors to ignore it. We
        # used to subscribe to it, which turns somebody's parked feed back on
        # behind their back. Only the literal "true" counts; the attribute is
        # defined as a string, and an absent one means false.
        if (child.get("isComment") or "").strip().lower() == "true":
            continue
        xml_url = child.get("xmlUrl", "").strip()
        if xml_url:
            title = _display_text(child.get("title") or child.get("text") or xml_url)
            results.append(
                ImportedShow(
                    title=title,
                    feed_url=xml_url,
                    homepage=child.get("htmlUrl", "").strip(),
                    folder_path=list(path),
                    # OPML 2.0 spells it "description"; some exporters use RSS's
                    # "summary" instead. Take whichever is there.
                    description=(child.get("description") or child.get("summary") or "").strip(),
                    language=(child.get("language") or "").strip(),
                    category=(child.get("category") or "").strip(),
                )
            )
            continue
        # No xmlUrl: a folder grouping outline. Recurse with an extended path.
        folder_name = _display_text(child.get("text") or child.get("title") or "")
        if folder_name:
            results.extend(_walk_outline(child, [*path, folder_name]))
        else:
            results.extend(_walk_outline(child, path))
    return results


def _walk_folders(element: ET.Element, path: list[str], found: list[list[str]]) -> None:
    for child in element.findall("outline"):
        if (child.get("isComment") or "").strip().lower() == "true":
            continue
        if child.get("xmlUrl", "").strip():
            continue
        name = _display_text(child.get("text") or child.get("title") or "")
        if name:
            found.append([*path, name])
            _walk_folders(child, [*path, name], found)
        else:
            _walk_folders(child, path, found)


def parse_opml_folders(text: str) -> list[list[str]]:
    """Every folder in the file, as a path of names, in document order.

    Including the **empty** ones. :func:`parse_opml` describes shows, and a
    folder only ever existed on import because a show was inside it -- so an
    empty folder, or one holding only empty folders, quietly vanished, and the
    order folders were created in was the order their first shows happened to
    appear (2026-10-04 folder test). Names are unescaped the same way titles
    are. A file that cannot be read yields no folders; :func:`parse_opml`
    is the one that says why.
    """
    try:
        root = safe_fromstring(text)
    except (ParseError, UnsafeXMLError):
        return []
    body = root.find("body")
    found: list[list[str]] = []
    if body is not None and _depth_ok(body):
        _walk_folders(body, [], found)
    return found


def parse_opml(text: str) -> list[ImportedShow]:
    """Parse OPML text into a flat list of shows, each carrying the folder
    path (by name) it was nested under."""
    try:
        root = safe_fromstring(text)
    except (ParseError, UnsafeXMLError) as error:
        raise OpmlError(f"That file could not be read as OPML: {error}") from error
    body = root.find("body")
    if body is None:
        return []
    if not _depth_ok(body):
        raise OpmlError(
            f"That file could not be read as OPML: its folders are nested more than "
            f"{MAX_OUTLINE_DEPTH} deep."
        )
    return _walk_outline(body, [])


#: Deeper than any real subscription list; a 3,000-deep file used to raise
#: RecursionError out of the walk instead of the reader's own error (#4697).
MAX_OUTLINE_DEPTH = 100


def _depth_ok(body: ET.Element) -> bool:
    return bounded_depth(body, lambda node: node.findall("outline"), limit=MAX_OUTLINE_DEPTH)


@dataclass(frozen=True, slots=True)
class OpmlValidationResult:
    """One feed's reachability check for the OPML import report (§import UX).

    ``ok`` is whether the feed answered; ``error`` carries the human-readable
    reason when it did not ("404 Not Found", "timeout", ...).
    """

    title: str
    feed_url: str
    ok: bool
    error: str = ""
    #: The feed's new address, when the server said -- with a 301 or 308 on
    #: every hop -- that it has moved for good. A temporary redirect never
    #: sets it (check.md bug 4).
    corrected_url: str = ""
    #: The subscription was actually updated to ``corrected_url`` (its
    #: "Follow permanent feed redirects" setting allowed it).
    applied: bool = False
    #: Why it failed, as a :mod:`feed_problems` kind (``gone``, ``removed``,
    #: ``timeout``...): what decides whether the import sends it to Feed
    #: Repair at once (podcastfix.md item 6). Empty for a feed that answered.
    kind: str = ""


@dataclass(slots=True)
class OpmlImportOutcome:
    """What an OPML import did: the shows added and the duplicates skipped.

    Iterable as ``(added_shows, skipped_duplicates)`` so existing callers
    that tuple-unpack the old return shape keep working unchanged.
    """

    added_shows: list[PodcastShow]
    skipped_duplicates: int

    def __iter__(self) -> Iterator[object]:
        yield self.added_shows
        yield self.skipped_duplicates


def decode_opml_bytes(data: bytes) -> str:
    """Decode a fetched OPML document defensively.

    UTF-8 with an optional BOM is the overwhelming real-world case; a
    latin-1 fallback means one stray byte can never fail a whole directory
    import (worst case: one mangled character in one show title).
    """
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def import_opml(
    library: PodcastLibrary,
    text: str,
    *,
    stream_only: bool = False,
    into_folder: str | None = None,
) -> OpmlImportOutcome:
    """Parse *text* and add every new show to *library* in place.

    Shows land in their reconstructed OPML folder path (created as needed);
    ``into_folder`` names a root folder to nest everything under instead
    (used by directory imports like ACB Media, so a bulk subscribe stays in
    its own folder). ``stream_only=True`` marks every added show
    ``playback_mode="stream"`` so a bulk import never queues dozens of
    downloads. The outcome tuple-unpacks as ``(added, skipped)`` for
    backward compatibility.
    """
    from quill.core.podcasts.subscriptions import new_id

    imported = parse_opml(text)
    added: list[PodcastShow] = []
    skipped = 0
    for entry in imported:
        path = list(entry.folder_path)
        if into_folder:
            path = [into_folder, *path]
        folder_id = library.find_or_create_folder_path(path) if path else None
        show = PodcastShow(
            id=new_id(),
            title=entry.title,
            feed_url=entry.feed_url,
            homepage=entry.homepage,
            folder_id=folder_id,
            # Carried so the file round-trips: export writes these back out,
            # and a list that arrives with descriptions leaves with them.
            description=entry.description,
            language=entry.language,
            category=entry.category,
        )
        if stream_only:
            from quill.core.podcasts.models import PodcastSettings

            show.settings = PodcastSettings(playback_mode="stream")
        if library.add_show(show):
            added.append(show)
        else:
            skipped += 1
    return OpmlImportOutcome(added_shows=added, skipped_duplicates=skipped)
