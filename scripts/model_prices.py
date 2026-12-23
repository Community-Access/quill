"""Read public provider price tables for the scheduled check, without API keys.

Inspired by the price check in Kelly Ford's Image Description Toolkit.

The job only reads provider pages. Its JSON result is data for an isolated
issue writer (``.github/workflows/model-prices.yml``).

Every provider publishes its pricing page as Markdown, so that is what this
reads -- the same tables a person sees, without the page script:

* OpenAI and Claude: the page URL with ``.md`` appended (Markdown tables).
* Gemini: the AI Studio pricing page with ``.md`` appended (one section per
  model, each holding HTML tables; ``ai.google.dev`` redirects there).
* ElevenLabs: the API pricing page asked for ``Accept: text/markdown`` (one
  card per voice model, named for people rather than by model id).

What counts, and what the workflow does with it:

* A **difference** is real drift: a shipped rate that no longer matches the
  published one, or a shipped model the provider no longer lists or marks
  retired. Only differences open or update the issue.
* A provider that **could not be read** is named with the reason (HTTP status,
  a redirect, a missing section) and the others still compare. A shipped row
  whose price cell is ambiguous is unchecked in the same way. None of that is
  drift, so on its own it never writes an issue: it fails the run instead,
  with a job summary saying what was not read.
* **Notes** are worth a look but are not drift: models a provider lists that
  QUILL does not ship, and the rough text tiers (approximate by design) that
  differ from a published rate.
* **Provider notes** are the issue's Notes section: one line per provider in
  whole sentences -- each rate that changed from its old price to its new one,
  models no longer listed or marked retired, and models listed that QUILL does
  not ship -- so the issue reads well with a screen reader (#2566).

Standard output carries the JSON only when there is something for the issue
writer to do: differences to report, or a complete clean check that may close
the issue. Nothing to do is an empty output, which the workflow skips.
"""

from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import dataclass, field
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from quill.core.ai import cloud_tts, elevenlabs_tts, own_key_models, picture_cost

# The pages a person reads, cited in the issue.
SOURCES = {
    "openai": "https://developers.openai.com/api/docs/pricing",
    "gemini": "https://ai.google.dev/gemini-api/docs/pricing",
    "claude": "https://platform.claude.com/docs/en/about-claude/pricing",
    "elevenlabs": "https://elevenlabs.io/pricing/api",
}
# The Markdown each of those pages is published as, which is what is read.
READ_FROM = {
    "openai": "https://developers.openai.com/api/docs/pricing.md",
    "gemini": "https://aistudio.google.com/docs/pricing.md",
    "claude": "https://platform.claude.com/docs/en/about-claude/pricing.md",
    "elevenlabs": "https://elevenlabs.io/pricing/api",
}
LIMIT = 8_000_000
TIMEOUT = 25
# A generic client name: no person, address or account goes in a request.
USER_AGENT = "Mozilla/5.0 (compatible; quill-model-price-check/1.0)"
MODEL = {
    "openai": r"(?:gpt-[0-9]|o[0-9])[a-z0-9.-]*",
    "gemini": r"gemini-[0-9][a-z0-9.-]*",
    "claude": r"claude-[a-z]+-[0-9][0-9-]*",
    "elevenlabs": r"eleven_[a-z0-9_]+",
}
# ElevenLabs names its cards for people; these are the names each shipped model
# goes by on the pricing page.
ELEVENLABS_CARDS = {
    "eleven_multilingual_v2": ("v2 multilingual", "multilingual v2"),
    "eleven_flash_v2_5": ("flash / turbo", "flash v2.5", "flash"),
}


class Unreadable(Exception):
    """The page was fetched but does not hold the table this reader expects."""


@dataclass
class Reading:
    """What one provider's page says, before comparing it with the tables."""

    prices: dict[str, tuple[float, ...]] = field(default_factory=dict)
    unclear: dict[str, str] = field(default_factory=dict)
    retired: set[str] = field(default_factory=set)
    extra: list[str] = field(default_factory=list)  # listed under a non-id name

    def add(self, name, price, why=""):
        if name in self.retired:
            return
        if price is None:
            self.unclear.setdefault(name, why or "its price cell could not be read")
            return
        known = self.prices.get(name)
        if known is not None and known != price:
            self.prices.pop(name)
            self.unclear[name] = "listed twice with different prices"
        elif name not in self.unclear:
            self.prices[name] = price

    def listed(self):
        return set(self.prices) | set(self.unclear)


# ---------------------------------------------------------------- fetching


class SameSite(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlsplit(newurl)
        if target.scheme != "https" or target.netloc != req.host:
            raise Unreadable(f"redirected to another site ({target.netloc}), not followed")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    if url not in READ_FROM.values():
        raise ValueError("unknown source")
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/markdown"})
    with build_opener(SameSite).open(request, timeout=TIMEOUT) as response:
        data = response.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise Unreadable("the page is larger than 8 MB")
        kind = response.headers.get("Content-Type", "")
        if "markdown" not in kind:
            raise Unreadable(f"served {kind or 'no content type'}, not Markdown")
        return data.decode("utf-8")


def reason(exc):
    """One plain sentence fragment saying why a provider could not be read."""
    if isinstance(exc, HTTPError):
        return f"HTTP {exc.code} {exc.reason}".strip()
    if isinstance(exc, TimeoutError):
        return f"no answer within {TIMEOUT} seconds"
    if isinstance(exc, URLError):
        return f"network error ({exc.reason})"
    if isinstance(exc, Unreadable):
        return str(exc)
    if isinstance(exc, UnicodeDecodeError):
        return "the page is not UTF-8 text"
    return f"{type(exc).__name__}: {exc}" if str(exc) else type(exc).__name__


# ---------------------------------------------------------------- Markdown


def clean(cell):
    """Cell text without footnote marks, link targets or emphasis, lowercased."""
    cell = re.sub(r"<sup>.*?</sup>", "", cell)
    cell = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", cell)
    cell = re.sub(r"<[^>]+>", " ", cell).replace("**", "").replace("`", "")
    return " ".join(cell.lower().split())


def sections(text, level):
    """``(heading, body)`` for each heading of exactly *level* ``#`` marks."""
    marker = re.compile(rf"^{'#' * level} (.+?)\s*$", re.MULTILINE)
    found = list(marker.finditer(text))
    for i, match in enumerate(found):
        end = found[i + 1].start() if i + 1 < len(found) else len(text)
        yield clean(re.sub(r"\{#[^}]*\}", "", match[1])), text[match.end() : end]


def pipe_tables(text):
    """Each Markdown pipe table in *text* as ``[header, *rows]`` of clean cells."""
    tables, rows = [], []
    for line in [*text.splitlines(), ""]:
        line = line.strip()
        if line.startswith("|") and line.endswith("|"):
            cells = [clean(c) for c in re.split(r"(?<!\\)\|", line[1:-1])]
            if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                rows.append(cells)
        elif rows:
            tables.append(rows)
            rows = []
    return tables


def column(header, pattern):
    hits = [i for i, h in enumerate(header) if re.fullmatch(pattern, h)]
    return hits[0] if len(hits) == 1 else None


def money(cell, unit=""):
    """A single dollar amount, optionally followed by *unit*; else None."""
    match = re.fullmatch(rf"\$([0-9]+(?:\.[0-9]+)?)\s*{unit}", cell)
    return float(match[1]) if match else None


def without_note(name):
    return re.sub(r"\s*\([^)]*\)", "", name).strip()


def read_openai(page):
    standard = [body for title, body in sections(page, 3) if title == "standard pricing data"]
    if len(standard) != 1:
        raise Unreadable(f"expected one 'Standard pricing data' section, found {len(standard)}")
    unit_text = clean(page[: page.find(standard[0])][-3000:])
    if "per 1m tokens" not in unit_text:
        raise Unreadable("the standard prices no longer say they are per 1M tokens")
    reading = Reading()
    for header, *rows in pipe_tables(standard[0]):
        if header[0] != "model":
            continue
        cols = [column(header, rf"(?:short context )?{kind}") for kind in ("input", "output")]
        if None in cols:
            continue
        for row in rows:
            if len(row) != len(header):
                continue
            name = without_note(row[0])
            if re.fullmatch(MODEL["openai"], name):
                cells = [money(row[i]) for i in cols]
                reading.add(name, None if None in cells else tuple(cells))
    if not reading.listed():
        raise Unreadable("the standard section has no table with Model, Input and Output columns")
    return reading


def read_claude(page):
    found = [body for title, body in sections(page, 2) if title == "model pricing"]
    if len(found) != 1:
        raise Unreadable(f"expected one 'Model pricing' section, found {len(found)}")
    reading = Reading()
    for header, *rows in pipe_tables(found[0]):
        cols = [
            column(header, r"(?:base )?input tokens"),
            column(header, r"output tokens"),
        ]
        if header[0] != "model" or None in cols:
            continue
        for row in rows:
            if len(row) != len(header):
                continue
            match = re.match(r"claude ([a-z]+) ([0-9]+(?:\.[0-9]+)?)\b", row[0])
            if not match:
                continue
            name = f"claude-{match[1]}-{match[2].replace('.', '-')}"
            note = " ".join(re.findall(r"\(([^)]*)\)", row[0]))
            if "retired" in note or "deprecated" in note:
                reading.prices.pop(name, None)
                reading.retired.add(name)
            elif re.search(r"\bover [0-9,]+ tokens", note):
                continue  # the long-prompt rate; the standard row says "up to"
            else:
                cells = [money(row[i], r"/\s*mtok") for i in cols]
                reading.add(name, None if None in cells else tuple(cells))
    if not reading.listed() and not reading.retired:
        raise Unreadable("no table with Model, Base input tokens and Output tokens columns")
    return reading


class CellTable(HTMLParser):
    """An HTML table's rows, each cell a list of its non-empty lines."""

    def __init__(self):
        super().__init__()
        self.rows, self.cell = [], None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.rows.append([])
        elif tag in ("td", "th"):
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None and self.rows:
            lines = "".join(self.cell).splitlines()
            self.rows[-1].append([x for x in (clean(line) for line in lines) if x])
            self.cell = None


def gemini_cell(lines):
    """The one standard rate in a Gemini paid-tier cell, or None if unclear.

    A cell can hold several lines: a rate per modality (text is the one the
    tables carry), a short- and a long-prompt rate (short is standard), and a
    rate now and one starting on a later date (the later one is what the
    tables plan for). Anything still ambiguous after that is None.
    """
    rates = []
    for line in lines:
        match = re.match(r"\$([0-9]+(?:\.[0-9]+)?)\b(.*)", line)
        if match and "equivalent to" not in line and "storage" not in line:
            rates.append((float(match[1]), match[2]))
    if any("prompts" in rest for _, rest in rates):
        rates = [r for r in rates if re.search(r"prompts (?:<=|up to)", r[1])]
    if any("text" in rest for _, rest in rates):
        rates = [r for r in rates if "text" in r[1]]
    if any("starting" in rest for _, rest in rates):
        rates = [r for r in rates if "starting" in r[1]][-1:]
    values = {value for value, _ in rates}
    return values.pop() if len(values) == 1 else None


def read_gemini(page):
    reading = Reading()
    for _, body in sections(page, 2):
        head = body.split("<table", 1)[0]
        names = set(re.findall(rf"`({MODEL['gemini']})`", head))
        if not names:
            continue
        # Each table with the line above it: "Standard", "Batch", "Flex" ...
        tables = re.findall(r"(\S[^\n]*)\n\s*<table>(.*?)</table>", body, re.DOTALL)
        standard = [html for label, html in tables if clean(label) == "standard"]
        if not standard and len(tables) == 1:
            standard = [tables[0][1]]
        price, why = gemini_rates(standard)
        for name in names:
            reading.add(name, price, why)
    if not reading.listed():
        raise Unreadable("no model section names a gemini model id before its price table")
    return reading


def gemini_rates(tables):
    if len(tables) != 1:
        return None, f"expected one Standard price table, found {len(tables)}"
    parser = CellTable()
    parser.feed(tables[0])
    first, *rows = parser.rows or [[]]
    header = [" ".join(cell) for cell in first]
    paid = column(header, r"paid tier.*")
    if paid is None or "per 1m tokens" not in header[paid]:
        return None, "the Standard table has no paid tier column priced per 1M tokens"
    cells = {}
    for row in rows:
        label = " ".join(row[0]) if row else ""
        for kind in ("input", "output"):
            if label.startswith(f"{kind} price") and len(row) == len(header):
                cells.setdefault(kind, []).append(row[paid])
    if sorted(cells) != ["input", "output"] or any(len(v) != 1 for v in cells.values()):
        return None, "the Standard table has no single input and output price row"
    rates = (gemini_cell(cells["input"][0]), gemini_cell(cells["output"][0]))
    if None in rates:
        return None, "its input or output price cell is ambiguous"
    return rates, ""


def read_elevenlabs(page):
    cards = {}
    for title, body in sections(page, 3):
        lines = [clean(line) for line in body.splitlines() if line.strip()]
        if "text to speech" not in lines:
            continue
        rates = [
            money(lines[i])
            for i in range(len(lines) - 1)
            if lines[i + 1] == "price per 1k characters"
        ]
        if rates:
            cards[title] = rates[0] if len(rates) == 1 else None
    if not cards:
        raise Unreadable("no text to speech card with a price per 1K characters")
    reading = Reading()
    for name, aliases in ELEVENLABS_CARDS.items():
        hits = [cards[a] for a in aliases if a in cards]
        if hits:
            price = hits[0]
            reading.add(name, None if price is None else (price,))
    names = {a for aliases in ELEVENLABS_CARDS.values() for a in aliases}
    reading.extra = sorted(set(cards) - names)
    return reading


READERS = {
    "openai": read_openai,
    "gemini": read_gemini,
    "claude": read_claude,
    "elevenlabs": read_elevenlabs,
}


# ---------------------------------------------------------------- comparing


def pair(price):
    return price.input_per_million, price.output_per_million


def shipped():
    result = {
        k: {m: pair(p) for m, p in models.items()} for k, models in picture_cost.PRICES.items()
    }
    for model, price in cloud_tts._GEMINI_INPUT_PER_MILLION_TOKENS.items():
        result["gemini"][model] = (price, cloud_tts._GEMINI_OUTPUT_PER_MILLION_TOKENS[model])
    result["elevenlabs"] = {
        m: (elevenlabs_tts.price_per_1000_chars(m),) for m, _ in elevenlabs_tts.MODELS
    }
    return result


#: How the Notes section names each provider, as a person would say it.
PROVIDER_NAMES = {
    "openai": "OpenAI",
    "gemini": "Google Gemini",
    "claude": "Claude",
    "elevenlabs": "ElevenLabs",
}


def dollars(value):
    """``$0.08``, ``$10.00``, ``$0.125``: cents always, more digits only when needed."""
    text = f"{value:.4f}".rstrip("0")
    whole, _, cents = text.partition(".")
    return f"${whole}.{cents.ljust(2, '0')}"


def rates(price):
    """A shipped or published rate as a phrase a screen reader says well."""
    if len(price) == 1:
        return f"{dollars(price[0])} per 1,000 characters"
    return f"{dollars(price[0])} input and {dollars(price[1])} output per million tokens"


def names(items):
    """``a``, ``a and b``, ``a, b and c``."""
    items = list(items)
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def plain_note(provider, *, moved=(), gone=(), retired=(), added=(), unread=""):
    """One provider's line for the issue's Notes section, in whole sentences.

    *moved* is ``(model, shipped, published)`` for each rate that changed; the
    others are model names. The sentences say old price, then new, and name
    models plainly, because the issue is read with a screen reader as often as
    it is looked at.
    """
    who = PROVIDER_NAMES.get(provider, provider)
    if unread:
        return f"{who}: could not be read this week ({unread}), so nothing is known about it."
    said = [f"{model} went from {rates(old)} to {rates(new)}." for model, old, new in moved]
    if gone:
        said.append(f"No longer listed: {names(gone)}.")
    if retired:
        said.append(f"Marked retired: {names(retired)}.")
    if added:
        said.append(f"Listed but not shipped by QUILL: {names(added)}.")
    return f"{who}: {' '.join(said) if said else 'no changes.'}"


def check(read):
    changes, unchecked, notes, provider_notes = [], [], [], []
    checked = 0
    read_ok = []
    for provider, expected in shipped().items():
        try:
            live = READERS[provider](read(READ_FROM[provider]))
        except Exception as exc:
            unchecked.append(f"{provider} could not be read: {reason(exc)}.")
            provider_notes.append(plain_note(provider, unread=reason(exc)))
            continue
        known = expected.keys() & (live.listed() | live.retired)
        if len(known) * 2 < len(expected):
            unchecked.append(
                f"{provider} could not be read: only {len(known)} of the {len(expected)} "
                "shipped models were found, so the page layout has probably changed."
            )
            provider_notes.append(plain_note(provider, unread="the page layout has changed"))
            continue
        read_ok.append(provider)
        moved, gone, retired = [], [], []
        for name in sorted(expected):
            if name in live.prices:
                checked += 1
                if expected[name] != live.prices[name]:
                    table = "picture" if name in picture_cost.PRICES.get(provider, {}) else "speech"
                    changes.append(
                        f"{provider} {name} {table} rates {expected[name]} "
                        f"vs published {live.prices[name]}."
                    )
                    moved.append((name, expected[name], live.prices[name]))
            elif name in live.unclear:
                unchecked.append(f"{provider} {name} not compared: {live.unclear[name]}.")
            elif name in live.retired:
                changes.append(f"{provider} {name} is marked retired on the price page.")
                retired.append(name)
            else:
                changes.append(
                    f"{provider} {name} is no longer on the price page. "
                    "Check whether it was renamed or retired."
                )
                gone.append(name)
        extra = sorted(live.listed() - expected.keys()) + live.extra
        if extra:
            notes.append(f"{provider} lists models QUILL does not ship: {', '.join(extra)}.")
        provider_notes.append(
            plain_note(provider, moved=moved, gone=gone, retired=retired, added=extra)
        )
        for name, price in sorted(live.prices.items()):
            if provider in ("openai", "gemini") and name in own_key_models.usable([name], provider):
                tier = pair(own_key_models.estimate_for(name, provider))
                if tier != price:
                    notes.append(f"{provider} {name} rough tier {tier} vs published {price}.")
    return {
        "checked": checked,
        "changes": changes,
        "unchecked": unchecked,
        "notes": notes,
        "provider_notes": provider_notes,
        "read": read_ok,
    }


def decision(report, exists):
    """What the issue writer should do: create, update, close or none."""
    if report["changes"]:
        return "update" if exists else "create"
    if not report["unchecked"] and report["checked"]:
        return "close" if exists else "none"
    return "none"  # nothing new to say; an incomplete check never closes


def summary(report):
    """The run's own account, for the job summary and the log."""
    lines = [
        "## Weekly model and price check",
        "",
        f"Read {len(report['read'])} of {len(READ_FROM)} providers "
        f"({', '.join(report['read']) or 'none'}); compared {report['checked']} shipped rows.",
        "",
    ]
    for title, key in (
        ("Notes, by provider", "provider_notes"),
        ("Could not read or compare", "unchecked"),
        ("Differences", "changes"),
        ("Notes (not drift)", "notes"),
    ):
        if report.get(key):
            lines += [f"### {title}", "", *(f"- {x}" for x in report[key]), ""]
    if report["changes"]:
        lines.append("Differences found, so the review issue is written.")
    elif not report["read"]:
        lines.append("No provider could be read, so nothing was compared and no issue is written.")
    elif report["unchecked"]:
        lines.append("No differences in what could be read. No issue is written; rerun later.")
    else:
        lines.append("Every shipped row matches its published rate.")
    return "\n".join(lines) + "\n"


def main(read=fetch, out=sys.stdout, log=sys.stderr):
    report = check(read)
    report["clean"] = decision(report, True) == "close"
    report["sources"] = SOURCES
    text = summary(report)
    print(text, file=log)
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(text)
    if report["changes"] or report["clean"]:
        print(json.dumps(report, ensure_ascii=True), file=out)
    return int(bool(report["unchecked"]) or not report["checked"])


if __name__ == "__main__":
    raise SystemExit(main())
