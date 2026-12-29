"""GATE-INKPACKS: the community libraries page cannot disagree with the libraries.

``docs/site/inkwell/packs/index.html`` is an authored page with five generated
regions -- the counts, the semicolon examples, the contents, the catalogue of
all 36 libraries and the Try it data -- written by
``scripts/build_inkwell_packs_page.py`` from the pack modules in
``scripts/community_libraries/``. Those are the same modules ``build.py`` turns
into ``docs/site/libraries/``, the files Inkwell actually subscribes to, so:

- the regions must be current (a library that gained an entry changes its
  count here too), and
- what the page says must match the published files: every library in
  ``index.json`` has a card with its name, description and entry count, and
  every card's "all abbreviations" link lands on a heading that exists in the
  community libraries reference.

It also pins what the accessibility review asked of the page, because each is
easy to lose in an edit and none shows as a defect: one h1, a caption and
scoped headers on every table, the language of foreign-language samples, a
text alternative on every emoji, and the forms hidden until the script runs.
"""

from __future__ import annotations

import html
import importlib.util
import json
import re
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
_PAGE = _ROOT / "docs" / "site" / "inkwell" / "packs" / "index.html"
_PRODUCT = _ROOT / "docs" / "site" / "inkwell" / "index.html"
_BUILDER = _ROOT / "scripts" / "build_inkwell_packs_page.py"
_LIBRARIES = _ROOT / "docs" / "site" / "libraries"
_REFERENCE = _ROOT / "docs" / "site" / "docs" / "inkwell-community-libraries.html"
_SUFFIX = ".inkwell-library.json"


def _builder():
    name = "build_inkwell_packs_page"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, _BUILDER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses look their module up here
    spec.loader.exec_module(module)
    return module


def _page() -> str:
    return _PAGE.read_text(encoding="utf-8")


def _published() -> list[dict]:
    """Each row of index.json with its library file's entry count."""
    rows = json.loads((_LIBRARIES / "index.json").read_text(encoding="utf-8"))["libraries"]
    for row in rows:
        name = row["address"].rsplit("/", 1)[1]
        data = json.loads((_LIBRARIES / name).read_text(encoding="utf-8"))
        row["key"] = name.removesuffix(_SUFFIX)
        row["count"] = len(data["abbreviations"])
    return rows


def _article(page: str, key: str) -> str:
    match = re.search(rf'<article class="pack" id="pack-{re.escape(key)}".*?</article>', page, re.S)
    assert match, f"no card for {key}"
    return match.group(0)


def test_the_generated_regions_are_current() -> None:
    build = _builder()
    assert build.apply(_page(), build.rendered()) == _page().replace("\r\n", "\n"), (
        "docs/site/inkwell/packs/index.html is behind the community library data. "
        "Run: python scripts/build_inkwell_packs_page.py"
    )


def test_every_published_library_has_a_card_that_matches_it() -> None:
    page = _page()
    rows = _published()
    assert len(rows) == len(re.findall(r'<article class="pack"', page))
    for row in rows:
        card = _article(page, row["key"])
        assert f">{html.escape(row['name'])}</h4>" in card, row["name"]
        assert html.escape(row["description"]) in card, row["name"]
        assert f"<dt>Abbreviations</dt><dd>{row['count']:,}</dd>" in card, row["name"]
        assert f"All {row['count']:,} abbreviations in" in card, row["name"]


def test_the_counts_in_the_prose_match_the_published_libraries() -> None:
    page = _page()
    rows = _published()
    total = sum(r["count"] for r in rows)
    assert f"<strong>{len(rows)} libraries</strong>" in page
    assert f"<strong>{total:,} abbreviations</strong>" in page
    # The authored sentences that name the number.
    assert page.count(f"The {len(rows)} libraries") == 1
    assert page.count(f"Browse the {len(rows)} libraries") == 2
    product = _PRODUCT.read_text(encoding="utf-8")
    assert f"Explore the {len(rows)} community libraries" in product


def test_every_reference_link_lands_on_a_heading() -> None:
    reference = _REFERENCE.read_text(encoding="utf-8")
    ids = set(re.findall(r'\bid="([^"]+)"', reference))
    links = re.findall(r'href="/docs/inkwell-community-libraries\.html#([^"]+)"', _page())
    assert len(links) == len(_published())
    missing = [a for a in links if a not in ids]
    assert not missing, f"anchors absent from the community libraries reference: {missing}"


def test_every_try_it_sample_is_a_real_abbreviation() -> None:
    page = _page()
    published: dict[str, set[str]] = {}
    for row in _published():
        data = json.loads((_LIBRARIES / (row["key"] + _SUFFIX)).read_text(encoding="utf-8"))
        published[row["key"]] = {a["abbreviation"] for a in data["abbreviations"]}
    for key, triggers in published.items():
        card = _article(page, key)
        shown = [html.unescape(t) for t in re.findall(r'<th scope="row"><kbd>([^<]+)</kbd>', card)]
        assert shown, f"{key} has nothing to try"
        assert set(shown) <= triggers, f"{key}: {set(shown) - triggers}"
    data = re.search(r'<script type="application/json" id="try-data">(.*?)</script>', page, re.S)
    assert data
    rows = json.loads(data.group(1))
    every = set().union(*published.values())
    assert rows and {r["t"] for r in rows} <= every


def test_tables_have_captions_and_scoped_headers() -> None:
    for path in (_PAGE, _PRODUCT):
        text = path.read_text(encoding="utf-8")
        tables = re.findall(r"<table\b.*?</table>", text, re.S)
        assert tables, path.name
        for table in tables:
            assert "<caption>" in table, path.name
            unscoped = re.search(r"<th(?=[\s>])(?![^>]*\bscope=)", table)
            assert not unscoped, f"{path.name}: a th without scope"


def test_one_h1_and_no_skipped_heading_levels() -> None:
    for path in (_PAGE, _PRODUCT):
        text = path.read_text(encoding="utf-8")
        main = text[text.index("<main") : text.index("</main>")]
        levels = [int(n) for n in re.findall(r"<h([1-6])\b", main)]
        assert levels.count(1) == 1 and levels[0] == 1, path.name
        for a, b in zip(levels, levels[1:], strict=False):
            assert b <= a + 1, f"{path.name}: h{a} followed by h{b}"


def test_foreign_language_samples_carry_their_language() -> None:
    page = _page()
    for key, lang in _builder().LANGS.items():
        card = _article(page, key)
        cells = re.findall(r"<tr><th scope=\"row\">.*?</th><td([^>]*)>", card)
        assert cells and all(f'lang="{lang}"' in c for c in cells), key


def test_every_emoji_has_a_text_alternative() -> None:
    page = _page()
    card = _article(page, "emoji")
    cells = re.findall(r"<tr><th scope=\"row\">.*?</th><td>(.*?)</td>", card)
    assert cells
    for cell in cells:
        assert re.search(r'role="img" aria-label="[^"]+"', cell), cell


def test_the_forms_wait_for_the_script() -> None:
    """Without JavaScript neither form shows, so no control on the page does nothing."""
    page = _page()
    for form in ("find-box", "try-box"):
        assert re.search(rf'<form [^>]*id="{form}"[^>]*\bhidden\b', page), form
    assert 'src="/inkwell/packs/packs.js"' in page


def test_inkwell_offers_no_download_until_it_is_released() -> None:
    """Inkwell is unreleased: no page may link to a release that does not exist."""
    for path in (_PAGE, _PRODUCT):
        text = path.read_text(encoding="utf-8")
        body = re.sub(r"<!--.*?-->", "", text, flags=re.S)
        assert "releases/download" not in body, path.name
        assert 'id="get-released"' not in body, path.name
