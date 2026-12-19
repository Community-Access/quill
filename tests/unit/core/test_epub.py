from __future__ import annotations

import re
import zipfile
from pathlib import Path

from quill.core.epub import load_epub_book, render_epub_book


def _math_equations(text: str) -> list[str]:
    """The spoken renderings inside each ``[Math Equation: ...]`` marker.

    Assertions use this rather than exact phrasing: the words depend on which
    math-speech backend is installed (MathCAT gives "1 half", the template
    fallback gives "the fraction 1 over 2"), so tests check that a non-empty
    equation was produced and wrapped, not how any one engine reads it.
    """
    return re.findall(r"\[Math Equation: ([^\]]+)\]", text)


def test_load_epub_book_reads_ncx_order(tmp_path: Path) -> None:
    target = tmp_path / "book.epub"
    toc = (
        '<?xml version="1.0"?>'
        '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/">'
        "<navMap>"
        '<navPoint id="a">'
        "<navLabel><text>Start</text></navLabel>"
        '<content src="text/ch1.xhtml"/>'
        "</navPoint>"
        "</navMap>"
        "</ncx>"
    )
    chapter = "<html><body><h1>One</h1><p>Hello EPUB</p></body></html>"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("toc.ncx", toc)
        archive.writestr("text/ch1.xhtml", chapter)
    book = load_epub_book(target)
    assert book.chapters[0].title == "Start"
    assert "Hello EPUB" in book.chapters[0].text
    assert book.chapters[0].headings[0].title == "One"
    assert book.chapters[0].headings[0].level == 1


def test_render_epub_book_includes_chapter_titles(tmp_path: Path) -> None:
    target = tmp_path / "book.epub"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("chapters/one.xhtml", "<html><body><p>First</p></body></html>")
    book = load_epub_book(target)
    report = render_epub_book(book)
    assert "# EPUB:" in report
    assert "## 1." in report


def test_load_epub_book_collects_multiple_headings(tmp_path: Path) -> None:
    target = tmp_path / "headings.epub"
    chapter = "<html><body><h1>Intro</h1><p>Hello</p><h2>Deep Dive</h2><p>More</p></body></html>"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("chapters/one.xhtml", chapter)
    book = load_epub_book(target)
    assert [heading.title for heading in book.chapters[0].headings] == ["Intro", "Deep Dive"]
    assert [heading.level for heading in book.chapters[0].headings] == [1, 2]


def test_true_headings_render_inline_for_single_key_navigation(tmp_path: Path) -> None:
    # Real headings must appear in the rendered body (as Markdown ``#`` lines)
    # so single-key H navigation can walk them -- previously the body was
    # flattened and the headings vanished from the text.
    target = tmp_path / "inline.epub"
    chapter = "<html><body><h1>Intro</h1><p>Hello</p><h2>Deep Dive</h2><p>More</p></body></html>"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("chapters/one.xhtml", chapter)
    book = load_epub_book(target)
    report = render_epub_book(book)
    assert "### Intro" in report  # h1 nested two levels under the ## chapter
    assert "#### Deep Dive" in report
    assert book.chapters[0].headings_inferred is False


def test_headings_inferred_from_class_when_no_true_tags(tmp_path: Path) -> None:
    # A hand-made chapter with no <h1>-<h6> tags: infer headings from class
    # names so navigation and the chapter outline still work.
    target = tmp_path / "inferred.epub"
    chapter = (
        "<html><body>"
        '<p class="chapterTitle">The Beginning</p>'
        "<p>Once upon a time.</p>"
        '<p class="subhead">A Turn</p>'
        "<p>Then things happened.</p>"
        "</body></html>"
    )
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("chapters/one.xhtml", chapter)
    book = load_epub_book(target)
    chapter_out = book.chapters[0]
    assert chapter_out.headings_inferred is True
    assert [h.title for h in chapter_out.headings] == ["The Beginning", "A Turn"]
    assert "The Beginning" in chapter_out.body
    report = render_epub_book(book)
    assert "### The Beginning" in report


def test_headings_inferred_from_standalone_bold_line(tmp_path: Path) -> None:
    target = tmp_path / "bold.epub"
    chapter = (
        "<html><body>"
        "<p><b>A Bold Title</b></p>"
        "<p>An ordinary paragraph of body text that is not a heading.</p>"
        "</body></html>"
    )
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("chapters/one.xhtml", chapter)
    book = load_epub_book(target)
    assert [h.title for h in book.chapters[0].headings] == ["A Bold Title"]
    assert book.chapters[0].headings_inferred is True


def test_long_bold_run_is_not_treated_as_a_heading(tmp_path: Path) -> None:
    target = tmp_path / "emphasis.epub"
    long_bold = (
        "<p><b>This is a very long bold sentence that is clearly emphasis "
        "inside a paragraph and not a short standalone title line</b></p>"
    )
    chapter = f"<html><body>{long_bold}<p>Body.</p></body></html>"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("chapters/one.xhtml", chapter)
    book = load_epub_book(target)
    assert book.chapters[0].headings == ()
    assert book.chapters[0].headings_inferred is False


def test_epub_math_parsing_extracts_mathml(tmp_path: Path) -> None:
    target = tmp_path / "math_mathml.epub"
    chapter = (
        "<html><body>"
        '<p>MathML: <math xmlns="http://www.w3.org/1998/Math/MathML">'
        "<mfrac><mn>1</mn><mn>2</mn></mfrac></math> inside text.</p>"
        "</body></html>"
    )
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("chapters/one.xhtml", chapter)
    book = load_epub_book(target)
    text = book.chapters[0].text
    equations = _math_equations(text)
    assert len(equations) == 1
    assert equations[0].strip()  # a non-empty rendering, whatever backend produced it
    assert "inside text." in text  # surrounding prose is preserved


def test_epub_math_parsing_extracts_latex_classes(tmp_path: Path) -> None:
    target = tmp_path / "math_latex_class.epub"
    chapter = (
        '<html><body><p>LaTeX span: <span class="math">x^2 + y^2 = z^2</span>.</p></body></html>'
    )
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("chapters/one.xhtml", chapter)
    book = load_epub_book(target)
    equations = _math_equations(book.chapters[0].text)
    assert len(equations) == 1
    assert equations[0].strip()


def test_epub_math_parsing_extracts_latex_delimiters(tmp_path: Path) -> None:
    target = tmp_path / "math_latex_delimiters.epub"
    chapter = (
        "<html><body><p>Inline: \\( a^2 + b^2 = c^2 \\) and block: $$ x = y $$.</p></body></html>"
    )
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("chapters/one.xhtml", chapter)
    book = load_epub_book(target)
    # Both the inline \( \) and the block $$ $$ equation become spoken markers.
    equations = _math_equations(book.chapters[0].text)
    assert len(equations) == 2
    assert all(equation.strip() for equation in equations)


def test_epub_math_parsing_handles_entities(tmp_path: Path) -> None:
    target = tmp_path / "math_entities.epub"
    chapter = (
        '<html><body><p>Comparison: <math xmlns="http://www.w3.org/1998/Math/MathML">'
        "<mi>x</mi><mo>&lt;</mo><mi>y</mi></math>.</p></body></html>"
    )
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("chapters/one.xhtml", chapter)
    book = load_epub_book(target)
    equations = _math_equations(book.chapters[0].text)
    assert len(equations) == 1
    assert "less than" in equations[0] or "<" in equations[0]


# -- #4699 D104: anchors, structural text, spine order, relative links ---------- #

_NCX_NS = "http://www.daisy.org/z3986/2005/ncx/"


def _ncx(*points: tuple[str, str]) -> str:
    body = "".join(
        f'<navPoint id="p{i}"><navLabel><text>{label}</text></navLabel>'
        f'<content src="{src}"/></navPoint>'
        for i, (label, src) in enumerate(points)
    )
    return f'<?xml version="1.0"?><ncx xmlns="{_NCX_NS}"><navMap>{body}</navMap></ncx>'


def test_toc_anchors_into_one_file_read_that_chapter_once(tmp_path: Path) -> None:
    target = tmp_path / "anchors.epub"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr(
            "toc.ncx",
            _ncx(
                ("Chapter", "ch1.xhtml"),
                ("Section A", "ch1.xhtml#a"),
                ("Section B", "ch1.xhtml#b"),
                ("Next", "ch2.xhtml#top"),
            ),
        )
        archive.writestr("ch1.xhtml", "<html><body><p>Only once</p></body></html>")
        archive.writestr("ch2.xhtml", "<html><body><p>Second</p></body></html>")
    book = load_epub_book(target)
    assert [c.title for c in book.chapters] == ["Chapter", "Next"]
    assert render_epub_book(book).count("Only once") == 1


def test_head_title_style_and_script_are_not_read_as_text(tmp_path: Path) -> None:
    target = tmp_path / "styled.epub"
    chapter = (
        "<html><head><title>Running Title</title>"
        "<style>p { color: red; }</style></head>"
        "<body><script>var secret = 1;</script><!-- editor note -->"
        "<p>Visible words</p></body></html>"
    )
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("ch1.xhtml", chapter)
    text = load_epub_book(target).chapters[0].text
    assert text == "Visible words"


def test_without_a_toc_the_spine_sets_the_order(tmp_path: Path) -> None:
    target = tmp_path / "spine.epub"
    opf = (
        '<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf">'
        "<manifest>"
        '<item id="c2" href="Text/ch2.xhtml" media-type="application/xhtml+xml"/>'
        '<item id="c10" href="Text/ch10.xhtml" media-type="application/xhtml+xml"/>'
        '<item id="c1" href="Text/ch1.xhtml" media-type="application/xhtml+xml"/>'
        "</manifest>"
        '<spine><itemref idref="c1"/><itemref idref="c2"/><itemref idref="c10"/></spine>'
        "</package>"
    )
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("OEBPS/content.opf", opf)
        for n in (1, 2, 10):
            archive.writestr(
                f"OEBPS/Text/ch{n}.xhtml", f"<html><body><p>Part {n}</p></body></html>"
            )
    book = load_epub_book(target)
    assert [c.text for c in book.chapters] == ["Part 1", "Part 2", "Part 10"]


def test_toc_links_resolve_relative_to_the_toc_file(tmp_path: Path) -> None:
    target = tmp_path / "relative.epub"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr(
            "OEBPS/nav/toc.ncx",
            _ncx(("Spaced", "../Text/chapter%20one.xhtml#s1"), ("Eleven", "../Text/ch11.xhtml")),
        )
        archive.writestr(
            "OEBPS/Text/chapter one.xhtml", "<html><body><p>Spaced text</p></body></html>"
        )
        archive.writestr("OEBPS/Text/ch11.xhtml", "<html><body><p>Eleven text</p></body></html>")
        archive.writestr("OEBPS/Text/1.xhtml", "<html><body><p>Decoy</p></body></html>")
    book = load_epub_book(target)
    assert [(c.title, c.text) for c in book.chapters] == [
        ("Spaced", "Spaced text"),
        ("Eleven", "Eleven text"),
    ]


def test_a_partial_name_never_matches_a_longer_file_name(tmp_path: Path) -> None:
    target = tmp_path / "suffix.epub"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("toc.ncx", _ncx(("One", "1.xhtml"), ("Escape", "../../outside.xhtml")))
        archive.writestr("ch11.xhtml", "<html><body><p>Wrong file</p></body></html>")
    book = load_epub_book(target)
    assert book.chapters == ()
