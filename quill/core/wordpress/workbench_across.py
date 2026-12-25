"""Things in their own places, within a site and across sites (PRD 15.12; W8).

**Within one site** (:func:`scan_site`, :func:`kind_rows`): every value of a
kind gets its own row, wherever it is used, read from one pass over the
site's posts and pages:

- ``terms``: every term of every taxonomy, "accessibility: 48 posts";
- ``fields``: every custom field value, "Venue: Main Hall, on 31 items";
- ``authors``: "Sam: 120 posts, 4 drafts";
- ``media_usage``: "logo.png: used on 14 pages";
- ``patterns``: synced patterns, "Footer: used on 3 pages";
- ``links``: "https://old.example.org: linked from 22 pages";
- ``blocks``: blocks and shortcodes, "Columns block: on 40 pages";
- ``forms``: forms placed in content, "Form 4: on 5 pages".

**Across sites** (:func:`across_rows`): the same name on many sites, over
every site or a Site Set: terms by name, plugins, themes, users and
settings. Each row says where the copies differ ("Events: on 4 sites, 2
slugs"), and carries its **Variants** (each version and the sites with it)
and **Missing From** (the sites without it). :func:`fleet_rows` is the Fleet
view, every site in one list read row by row. :func:`same_everywhere_plan`
is "make them the same": the chosen variant, previewed site by site.

**A list a site will not give is never an empty list** (complete.md 8: partial
failures never appear as zero results). :func:`scan_site` keeps each refused
list in :attr:`SiteScan.unread` (its route and the site's own sentence), and
:func:`kind_rows` puts a row first that says so; :func:`gather_across` collects
the same per site, and :func:`across_rows` says "not read on" a site rather
than counting it as missing, so Make Them the Same never makes on a site
something it only failed to read there.

Wx-free; requests go through each site's own client.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from itertools import islice
from typing import Any

from quill.core.counted import plural
from quill.core.wordpress.api import WordPressApi, WordPressApiError
from quill.core.wordpress.media_match import media_use_pattern
from quill.core.wordpress.site import raw_text, rendered
from quill.core.wordpress.workbench_fleet import waiting_words
from quill.core.wordpress.workbench_no_rest import across_note
from quill.core.wordpress.workbench_rows import WbRow

__all__ = [
    "ACROSS_KINDS",
    "SITE_KINDS",
    "Across",
    "SiteScan",
    "across_rows",
    "fleet_rows",
    "gather_across",
    "kind_rows",
    "same_everywhere_plan",
    "scan_site",
    "scan_unread",
    "unread_note",
    "unread_row",
]

SITE_KINDS: Mapping[str, str] = {
    "terms": "Every Term",
    "fields": "Field Values",
    "authors": "Authors",
    "media_usage": "Media Usage",
    "patterns": "Patterns Used",
    "links": "Links",
    "blocks": "Blocks and Shortcodes",
    "forms": "Forms Used",
    "template_parts": "Template Parts",
}

ACROSS_KINDS: Mapping[str, str] = {
    "terms": "Tags and Categories",
    "plugins": "Plugins",
    "themes": "Themes",
    "users": "People",
    "settings": "Settings",
    "menus": "Menus",
    "patterns": "Synced Patterns",
    "app_passwords": "Application Passwords",
    "starter_pages": "Starter Pages",
    "forms": "Forms",
    "content_types": "Content Types",
    "role_pages": "Pages with a Role",
    "redirects": "Redirects",
    "spam_senders": "Spam Senders",
}

_HREF = re.compile(r"""href=["']([^"'#]+)["']""", re.IGNORECASE)
_BLOCK = re.compile(r"<!--\s+wp:([a-z0-9/-]+)(\s+(\{.*?\}))?\s+/?-->")
_SHORTCODE = re.compile(r"\[([a-z][a-z0-9_-]*)[\s\]]")
_REF = re.compile(r'"ref"\s*:\s*(\d+)')
_FORM = re.compile(r'(?:qaf|baf)/form\s+\{[^}]*"(?:formId|id)"\s*:\s*(\d+)')


@dataclass
class SiteScan:
    """One pass over a site's posts and pages, and its terms, media and people."""

    site: str
    items: list[Mapping[str, Any]] = field(default_factory=list)
    terms: list[tuple[str, Mapping[str, Any]]] = field(default_factory=list)
    media: list[Mapping[str, Any]] = field(default_factory=list)
    users: dict[int, str] = field(default_factory=dict)
    patterns: dict[int, str] = field(default_factory=dict)
    term_bases: dict[str, str] = field(default_factory=dict)  # taxonomy -> REST base
    template_parts: list[Mapping[str, Any]] = field(default_factory=list)  # block themes
    templates: list[Mapping[str, Any]] = field(default_factory=list)
    #: Each list the site would not give: "<route>: <the site's sentence>".
    unread: list[str] = field(default_factory=list)


def _taxonomies(api: WordPressApi) -> dict[str, str]:
    """Every taxonomy on posts or pages, by name, with its REST base under wp/v2."""
    bases = {"category": "categories", "post_tag": "tags"}
    try:
        found = api.get("wp/v2/taxonomies")
    except WordPressApiError:
        return bases
    for name, raw in found.items() if isinstance(found, dict) else ():
        if not isinstance(raw, dict) or name in bases:
            continue
        types = raw.get("types") or []
        namespace = str(raw.get("rest_namespace") or "wp/v2")
        if raw.get("rest_base") and namespace == "wp/v2" and {"post", "page"} & set(types):
            bases[str(name)] = str(raw["rest_base"])
    return bases


def _all(
    api: WordPressApi,
    route: str,
    params: Mapping[str, object],
    pages: int,
    unread: list[str] | None = None,
) -> list[Any]:
    """Up to *pages* pages of *route*; a refusal or a cap is kept in *unread*, never passed off.

    A site with more rows than the cap reads is said so, as a deliberate limit,
    so nothing is counted as unused or missing from part of a list. The read asks
    one row past the cap to know there is more, and keeps only the cap.
    """
    cap = pages * 100
    try:
        rows = list(
            islice(api.iter_collection(route, params, per_page=100, max_pages=pages + 1), cap + 1)
        )
    except WordPressApiError as exc:
        if unread is not None:
            unread.append(f"{route}: {exc.plain or exc}")
        return []
    if len(rows) > cap:
        if unread is not None:
            unread.append(f"{route}: only the first {cap} rows were read, a limit QUILL sets")
        return rows[:cap]
    return rows


def unread_note(site: str, unread: Sequence[str]) -> str:
    """The sentence a preview or result carries when *site* would not give some lists."""
    if not unread:
        return ""
    return (
        f"On {site}, QUILL could not read {'; '.join(unread)}. What is listed from {site} "
        "may be incomplete, and nothing there is counted as unused or missing."
    )


def unread_row(site: str, unread: Sequence[str], *, column: str = "value") -> WbRow:
    """A row, first in its list, saying which lists *site* would not give."""
    routes = ", ".join(u.partition(": ")[0] for u in unread)
    return WbRow(
        "unread",
        site,
        f"unread:{site}",
        {column: f"Not read on {site}", "used": routes, "count": ""},
        unread_note(site, unread),
        raw={"unread": list(unread)},
    )


def scan_site(api: WordPressApi, site: str, *, pages: int = 10) -> SiteScan:
    """Read what the within-site kinds need, a page of a hundred at a time."""
    scan = SiteScan(site)
    scan.term_bases = _taxonomies(api)
    term_fields = ",".join(sorted(set(scan.term_bases.values())))
    for kind in ("posts", "pages"):
        for raw in _all(
            api,
            f"wp/v2/{kind}",
            {
                "context": "edit",
                "status": "any",
                "_fields": "id,title,type,status,content,"
                "link,author,meta,featured_media,modified_gmt,slug," + term_fields,
            },
            pages,
            scan.unread,
        ):
            scan.items.append(raw)
    for taxonomy, base in scan.term_bases.items():
        for raw in _all(api, f"wp/v2/{base}", {"hide_empty": False}, pages, scan.unread):
            scan.terms.append((taxonomy, raw))
    scan.media = _all(
        api,
        "wp/v2/media",
        {"_fields": "id,title,source_url,media_details,mime_type,post,alt_text,description"},
        pages,
        scan.unread,
    )
    scan.users = {
        int(u.get("id", 0)): str(u.get("name", ""))
        for u in _all(api, "wp/v2/users", {"_fields": "id,name"}, pages, scan.unread)
    }
    scan.patterns = {
        int(p.get("id", 0)): raw_text(p.get("title")) or rendered(p.get("title"))
        for p in _all(
            api, "wp/v2/blocks", {"context": "edit", "_fields": "id,title"}, pages, scan.unread
        )
    }
    parts = {"context": "edit", "_fields": "id,slug,title,area,content,modified,source"}
    scan.template_parts = _all(api, "wp/v2/template-parts", parts, pages, scan.unread)
    if scan.template_parts:
        scan.templates = _all(api, "wp/v2/templates", parts, pages, scan.unread)
    return scan


def _content(raw: Mapping[str, Any]) -> str:
    return raw_text(raw.get("content")) or rendered(raw.get("content"))


def _title(raw: Mapping[str, Any]) -> str:
    return raw_text(raw.get("title")) or rendered(raw.get("title")) or f"#{raw.get('id', '')}"


def _row(
    site: str, kind: str, key: str, name: str, count: int, where: str, places: list[str]
) -> WbRow:
    noun = "place" if count == 1 else "places"
    detail = f"{name}: {where}." if where else f"{name}: in {count} {noun}."
    if places:
        detail += " Used on: " + "; ".join(places[:20]) + ("..." if len(places) > 20 else "")
    return WbRow(
        "value",
        site,
        key,
        {"value": name, "used": where or f"{count} {noun}", "count": str(count)},
        detail,
        subkind=kind,
        raw={"places": places},
    )


def kind_rows(scan: SiteScan, kind: str) -> list[WbRow]:
    """The rows of one within-site kind, most used first."""
    site = scan.site
    rows: list[WbRow] = []
    if kind == "terms":
        for taxonomy, raw in scan.terms:
            count = int(raw.get("count", 0) or 0)
            word = {"category": "category", "post_tag": "tag"}.get(taxonomy, taxonomy)
            name = str(raw.get("name", ""))
            base = scan.term_bases.get(taxonomy) or (
                "categories" if taxonomy == "category" else "tags"
            )
            ident = int(raw.get("id", 0) or 0)
            used = [_title(i) for i in scan.items if ident in (i.get(base) or [])]
            rows.append(
                _row(
                    site,
                    kind,
                    f"{taxonomy}:{raw.get('id')}",
                    f"{name} ({word})",
                    count,
                    f"{plural(count, 'post')}",
                    used,
                )
            )
    elif kind == "template_parts":
        from quill.core.wordpress.workbench_by_name import part_uses

        for part in scan.template_parts:
            places = part_uses(scan, str(part.get("slug", "")))
            name = _title(part)
            area = str(part.get("area", "") or "")
            where = f"used by {len(places)} templates and pages" if places else "not placed"
            if area and area != "uncategorized":
                where += f", {area} area"
            rows.append(_row(site, kind, str(part.get("id", "")), name, len(places), where, places))
    elif kind == "authors":
        written: dict[int, Counter[str]] = defaultdict(Counter)
        for raw in scan.items:
            written[int(raw.get("author", 0) or 0)][str(raw.get("status", ""))] += 1
        for author, counts in written.items():
            name = scan.users.get(author, f"person {author}")
            said = ", ".join(f"{n} {s}" for s, n in counts.most_common())
            rows.append(_row(site, kind, str(author), name, sum(counts.values()), said, []))
    else:
        found: dict[str, list[str]] = defaultdict(list)
        # One pattern per file, built once -- an exact address or id, never a
        # stem substring (logo is not logo-dark.png).
        media_patterns = [
            (
                int(media.get("id", -1)),
                str(media.get("source_url", "") or ""),
                media_use_pattern(
                    str(media.get("source_url", "") or ""), int(media.get("id", 0) or 0)
                ),
            )
            for media in scan.media
        ]
        for raw in scan.items:
            text, title = _content(raw), _title(raw)
            values: set[str] = set()
            if kind == "fields":
                meta = raw.get("meta")
                for key, value in meta.items() if isinstance(meta, dict) else ():
                    if value not in ("", None, [], {}) and not str(key).startswith("_"):
                        values.add(f"{key}: {value}")
            elif kind == "media_usage":
                featured = int(raw.get("featured_media", 0) or 0)
                for media_id, url, pattern in media_patterns:
                    if pattern.search(text) or featured == media_id:
                        values.add(url.rsplit("/", 1)[-1])
            elif kind == "patterns":
                for ref in _REF.findall(text):
                    values.add(scan.patterns.get(int(ref), f"pattern {ref}"))
            elif kind == "links":
                values.update(_HREF.findall(text))
            elif kind == "blocks":
                values.update(f"{name} block" for name, _a, _b in _BLOCK.findall(text))
                values.update(f"[{code}] shortcode" for code in _SHORTCODE.findall(text))
            elif kind == "forms":
                values.update(f"Form {ident}" for ident in _FORM.findall(text))
            for value in values:
                found[value].append(title)
        if kind == "media_usage":
            for media in scan.media:
                name = str(media.get("source_url", "") or "").rsplit("/", 1)[-1]
                found.setdefault(name, [])
        for value, places in found.items():
            count = len(places)
            where = f"used on {plural(count, 'page')}" if count else "not used anywhere"
            rows.append(_row(site, kind, value, value, count, where, places))
    rows.sort(key=lambda r: -int(r.cell("count") or 0))
    missed = scan_unread(scan, kind)
    if missed:
        rows.insert(0, unread_row(site, missed))
    return rows


#: Beyond posts and pages (which every kind reads), the lists each kind depends on.
_KIND_ROUTES: Mapping[str, tuple[str, ...]] = {
    "authors": ("wp/v2/users",),
    "media_usage": ("wp/v2/media",),
    "patterns": ("wp/v2/blocks",),
    "template_parts": ("wp/v2/template-parts", "wp/v2/templates"),
}


def scan_unread(scan: SiteScan, kind: str) -> list[str]:
    """The lists the scan could not read that *kind*'s rows depend on."""
    wanted = {"wp/v2/posts", "wp/v2/pages", *_KIND_ROUTES.get(kind, ())}
    if kind == "terms":
        wanted |= {f"wp/v2/{base}" for base in scan.term_bases.values()}
    return [u for u in scan.unread if u.partition(": ")[0] in wanted]


# -- across sites -------------------------------------------------------------------


@dataclass
class Across:
    """One name across sites: its variants and the sites missing it."""

    kind: str
    name: str
    variants: dict[str, list[str]]  # variant words -> sites with it
    missing: list[str]
    raw: dict[str, Mapping[str, Any]] = field(default_factory=dict)  # site -> object

    @property
    def sites(self) -> list[str]:
        return sorted({s for group in self.variants.values() for s in group})

    @property
    def sentence(self) -> str:
        count = len(self.sites)
        said = f"{self.name}: on {count} site{'s' if count != 1 else ''}"
        if len(self.variants) > 1:
            said += f", {len(self.variants)} versions"
        if self.missing:
            said += f", missing from {len(self.missing)}"
        return said


def _plugin_name(raw: Mapping[str, Any]) -> str:
    name = raw.get("name")
    return str(
        name.get("rendered", "") if isinstance(name, dict) else name or raw.get("plugin", "")
    )


def gather_across(
    kind: str,
    sites: Sequence[tuple[str, WordPressApi]],
    unread: dict[str, list[str]] | None = None,
) -> dict[str, dict[str, Mapping[str, Any]]]:
    """For *kind*, each name and, by site, the object that site has under it.

    A list a site will not give goes in *unread* (site -> "<route>: <why>"),
    which :func:`across_rows` takes so that site is "not read", never "missing".
    """
    found: dict[str, dict[str, Mapping[str, Any]]] = defaultdict(dict)
    for site, api in sites:
        missed: list[str] = []
        if kind == "terms":
            for word, route in (("category", "wp/v2/categories"), ("tag", "wp/v2/tags")):
                for raw in _all(api, route, {"hide_empty": False}, 5, missed):
                    found[f"{raw.get('name', '')} ({word})"][site] = raw
        elif kind == "plugins":
            for raw in _all(api, "wp/v2/plugins", {}, 2, missed):
                found[_plugin_name(raw)][site] = raw
        elif kind == "themes":
            for raw in _all(api, "wp/v2/themes", {}, 2, missed):
                name = raw.get("name")
                found[str(name.get("rendered", "") if isinstance(name, dict) else name)][site] = raw
        elif kind == "users":
            for raw in _all(api, "wp/v2/users", {"context": "edit"}, 5, missed):
                key = str(raw.get("email") or raw.get("username") or raw.get("name", ""))
                found[key][site] = raw
        elif kind == "settings":
            try:
                settings = api.get("wp/v2/settings")
            except WordPressApiError as exc:
                settings = {}
                missed.append(f"wp/v2/settings: {exc.plain or exc}")
            for key, value in settings.items() if isinstance(settings, dict) else ():
                found[str(key)][site] = {"value": value}
        elif kind in ("menus", "patterns", "app_passwords"):
            from quill.core.wordpress.workbench_across_ops import gather_more

            for name, raw in gather_more(kind, site, api, missed).items():
                found[name][site] = raw
        else:
            from quill.core.wordpress.workbench_across_more import gather_more_kinds

            for name, raw in gather_more_kinds(kind, site, api, missed).items():
                found[name][site] = raw
        if missed and unread is not None:
            unread.setdefault(site, []).extend(missed)
    return dict(found)


def _variant(kind: str, raw: Mapping[str, Any]) -> str:
    if kind == "terms":
        return f"slug {raw.get('slug', '')}"
    if kind == "plugins":
        return f"version {raw.get('version', '')}, {raw.get('status', '')}"
    if kind == "themes":
        return f"version {raw.get('version', '')}, {raw.get('status', '')}"
    if kind == "users":
        roles = raw.get("roles") or []
        return f"{roles[0] if roles else 'no role'}"
    return str(raw.get("value"))


def across_rows(
    kind: str,
    found: Mapping[str, Mapping[str, Mapping[str, Any]]],
    every_site: Sequence[str],
    unread: Mapping[str, Sequence[str]] | None = None,
) -> list[WbRow]:
    """One row per name: where it is, how the copies differ, and where it is missing.

    A site in *unread* (from :func:`gather_across`) is never "missing": its row
    says the list was not read there, and a row first in the list says why.
    """
    refused = {s: list(unread[s]) for s in every_site if unread and unread.get(s)}
    rows: list[WbRow] = [
        unread_row(site, reasons, column="name") for site, reasons in refused.items()
    ]
    for name, by_site in sorted(found.items(), key=lambda kv: (-len(kv[1]), kv[0].casefold())):
        variants: dict[str, list[str]] = defaultdict(list)
        for site, raw in by_site.items():
            variants[_variant(kind, raw)].append(site)
        missing = [s for s in every_site if s not in by_site and s not in refused]
        not_read = {s: refused[s] for s in every_site if s not in by_site and s in refused}
        item = Across(kind, name, dict(variants), missing, dict(by_site))
        lines = [f"{words}: {', '.join(sorted(sites))}" for words, sites in item.variants.items()]
        detail = item.sentence + ". Variants: " + "; ".join(lines)
        if missing:
            detail += ". Missing from: " + ", ".join(missing)
        if not_read:
            detail += ". Not read on: " + ", ".join(not_read)
        detail += "." + across_note(kind) if kind in ("plugins", "themes") else ""
        rows.append(
            WbRow(
                "across",
                "",
                name,
                {
                    "name": name,
                    "sites": str(len(item.sites)),
                    "versions": str(len(item.variants)),
                    "missing": ", ".join(missing),
                },
                detail if detail.endswith(".") else detail + ".",
                subkind=kind,
                raw={
                    "variants": item.variants,
                    "missing": missing,
                    "objects": item.raw,
                    "unread": not_read,
                },
            )
        )
    return rows


def same_everywhere_plan(row: WbRow, variant: str) -> list[tuple[str, str]]:
    """(site, what will happen) for making every site match *variant* of *row*."""
    variants: Mapping[str, list[str]] = row.raw.get("variants") or {}
    missing: list[str] = list(row.raw.get("missing") or [])
    plan: list[tuple[str, str]] = []
    for words, sites in variants.items():
        for site in sites:
            if words == variant:
                plan.append((site, "already matches; nothing to do"))
            else:
                plan.append((site, f"changes from {words} to {variant}"))
    for site in missing:
        plan.append((site, f"gets {row.key}, as {variant}"))
    for site, reasons in (row.raw.get("unread") or {}).items():
        why = "; ".join(r.partition(": ")[2] or r for r in reasons)
        plan.append((site, f"not read: {why}; nothing is sent there"))
    return plan


def fleet_rows(facts: Iterable[tuple[str, Mapping[str, Any]]]) -> list[WbRow]:
    """The Fleet view: every site in one list, read row by row."""
    rows: list[WbRow] = []
    for site, fact in facts:
        parts = [f"WordPress {fact.get('version') or 'version not said'}"]
        if fact.get("waiting") is not None:
            parts.append(waiting_words(fact))
        if fact.get("plugins") is not None:
            parts.append(f"{fact['plugins']} plugins")
        if fact.get("health"):
            parts.append(f"health {fact['health']}")
        if fact.get("error"):
            parts = [f"not answering: {fact['error']}"]
        rows.append(
            WbRow(
                "fleet",
                site,
                site,
                {"site": site, "state": ", ".join(parts)},
                f"{site}: {', '.join(parts)}.",
            )
        )
    return rows
