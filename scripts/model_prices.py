"""Read public provider price tables for the scheduled check, without API keys.

Inspired by the price check in Kelly Ford’s Image Description Toolkit.

The job only reads provider pages. Its JSON result is data for an isolated
issue writer. A layout change or an ambiguous unit is an incomplete check.
"""

from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from quill.core.ai import cloud_tts, elevenlabs_tts, own_key_models, picture_cost

SOURCES = {
    "openai": "https://developers.openai.com/api/docs/pricing/",
    "gemini": "https://ai.google.dev/gemini-api/docs/pricing",
    "claude": "https://platform.claude.com/docs/en/about-claude/pricing",
    "elevenlabs": "https://elevenlabs.io/pricing/api",
}
LIMIT = 8_000_000
MODEL = {
    "openai": r"(?:gpt-[0-9]|o[0-9])[a-z0-9.-]*",
    "gemini": r"gemini-[0-9][a-z0-9.-]*",
    "claude": r"claude-(?:haiku|opus|sonnet)-[0-9][0-9-]*",
    "elevenlabs": r"eleven_[a-z0-9_]+",
}


class SameSite(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl).scheme != "https" or urlsplit(newurl).netloc != req.host:
            raise ValueError("unexpected redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    if url not in SOURCES.values():
        raise ValueError("unknown source")
    with build_opener(SameSite).open(Request(url), timeout=25) as response:
        data = response.read(LIMIT + 1)
        if len(data) > LIMIT or response.status != 200:
            raise ValueError("incomplete page")
        return data.decode("utf-8")


class Tables(HTMLParser):
    """Keep rows attached to their table and closest heading, never page-wide prices."""

    def __init__(self):
        super().__init__()
        self.tables = []
        self.headings = {}
        self.tag = ""
        self.parts = []
        self.rows = []
        self.row = []
        self.hidden = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden = True
        elif tag in ("h1", "h2", "h3", "h4", "td", "th", "caption", "p", "code") and not self.tag:
            self.tag = tag
            self.parts = []
        elif tag == "table":
            self.rows = []
        elif tag == "tr":
            self.row = []

    def handle_data(self, data):
        if self.tag and not self.hidden:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.hidden = False
        if tag == self.tag:
            value = " ".join("".join(self.parts).lower().split())
            if tag in ("td", "th"):
                self.row.append(value)
            elif tag.startswith("h"):
                self.headings = {k: v for k, v in self.headings.items() if k < tag}
                self.headings[tag] = value
            elif (
                tag == "caption"
                or re.search(r"per (?:1m|million) tokens", value)
                or re.fullmatch(MODEL["gemini"], value)
            ):
                self.headings[tag] = value
            self.tag = ""
        elif tag == "tr" and self.row:
            self.rows.append(self.row)
        elif tag == "table" and self.rows:
            self.tables.append((" ".join(self.headings.values()), self.rows))
            for key in ("caption", "code", "p"):
                self.headings.pop(key, None)
            self.rows = []


def money(cell):
    match = re.fullmatch(
        r"\$([0-9]+(?:\.[0-9]+)?)(?:\s*(?:/\s*mtok|"
        r"per (?:million|1m) tokens|\(text(?:, image)?\)))?",
        cell,
    )
    return float(match[1]) if match else None


def rates(provider, page):
    parser = Tables()
    parser.feed(page)
    parser.close()
    found = {}
    for heading, rows in parser.tables:
        header, *body = rows
        context = " ".join([heading, *header])
        if re.search(r"\b(?:batch|priority|flex|long context|fine-tuning)\b", context):
            continue
        if provider == "elevenlabs":
            columns = [
                i
                for i, h in enumerate(header)
                if re.fullmatch(r"(?:price|cost) per 1,?000 characters", h)
            ]
            if len(columns) != 1:
                continue
        else:
            columns = []
            for kind in ("input", "output"):
                hits = [
                    i
                    for i, h in enumerate(header)
                    if re.fullmatch(
                        rf"(?:base )?{kind}(?: tokens?)?(?: price)?(?: per (?:1m|million) tokens)?",
                        h,
                    )
                ]
                if len(hits) == 1:
                    columns.append(hits[0])
            if provider == "gemini" and not columns:
                paid = [i for i, h in enumerate(header) if h.startswith("paid tier")]
                models = re.findall(MODEL[provider], heading)
                if len(paid) != 1 or len(set(models)) != 1:
                    continue
                prices = [
                    r
                    for r in body
                    if r[0] in ("input price", "output price") and len(r) == len(header)
                ]
                if len(prices) != 2 or len({r[0] for r in prices}) != 2:
                    continue
                body = [[models[0], *(r[paid[0]] for r in sorted(prices))]]
                header = ["model", "input", "output"]
                columns = [1, 2]
            if len(columns) != 2:
                continue
        for row in body:
            if len(row) != len(header):
                continue
            name = row[0]
            if provider == "claude":
                name = name.replace(" ", "-").replace(".", "-")
            if not re.fullmatch(MODEL[provider], name):
                continue
            cells = [row[i] for i in columns]
            if provider != "elevenlabs" and not (
                re.search(r"(?:1m|million) tokens", context) or all("mtok" in x for x in cells)
            ):
                continue
            found.setdefault(name, set()).add(tuple(money(c) for c in cells))
    return {
        name: next(iter(values))
        for name, values in found.items()
        if len(values) == 1 and None not in next(iter(values))
    }


def pair(price):
    return price.input_per_million, price.output_per_million


def shipped():
    result = {
        k: {m: pair(p) for m, p in models.items()} for k, models in picture_cost.PRICES.items()
    }
    for model, price in cloud_tts._GEMINI_INPUT_PER_MILLION_TOKENS.items():
        result["gemini"][model] = (price, cloud_tts._GEMINI_OUTPUT_PER_MILLION_TOKENS[model])
    result["elevenlabs"] = {
        m: (elevenlabs_tts.PRICE_PER_1000_CHARS_USD,) for m, _ in elevenlabs_tts.MODELS
    }
    return result


def check(read):
    changes = []
    unchecked = []
    checked = 0
    for provider, expected in shipped().items():
        try:
            live = rates(provider, read(SOURCES[provider]))
        except Exception as exc:
            unchecked.append(f"{provider} fetch or parse failed ({type(exc).__name__}).")
            continue
        if not live:
            unchecked.append(f"{provider} has no readable standard price rows.")
            continue
        for name in sorted(expected.keys() - live.keys()):
            unchecked.append(
                f"{provider} {name} missing or ambiguous. Check availability and units."
            )
        for name, price in sorted(live.items()):
            if name not in expected:
                changes.append(f"{provider} {name} appears on the provider list. Review coverage.")
            else:
                checked += 1
                if expected[name] != price:
                    table = "picture" if name in picture_cost.PRICES.get(provider, {}) else "speech"
                    changes.append(
                        f"{provider} {name} {table} rates {expected[name]} vs published {price}."
                    )
            if provider in ("openai", "gemini") and name in own_key_models.usable([name], provider):
                tier = pair(own_key_models.estimate_for(name, provider))
                if tier != price:
                    changes.append(f"{provider} {name} rough tier {tier} vs published {price}.")
    return {"checked": checked, "changes": changes, "unchecked": unchecked}


def decision(report, exists):
    if report["changes"] or report["unchecked"] or not report["checked"]:
        return "update" if exists else "create"
    return "close" if exists else "none"


def main(read=fetch, out=sys.stdout):
    report = check(read)
    report["clean"] = decision(report, True) == "close"
    report["sources"] = SOURCES
    print(json.dumps(report, ensure_ascii=True), file=out)
    return int(bool(report["unchecked"]) or not report["checked"])


if __name__ == "__main__":
    raise SystemExit(main())
