"""Writers given odd values: RTF characters, header templates, list nesting (#2704)."""

from __future__ import annotations

import re
import threading
from html.parser import HTMLParser

import pytest

from quill.core.lists.model import FlatList, ListItem, ListType
from quill.core.lists.render import render_html
from quill.core.transcribe.talk import KeyHeldGate
from quill.io.header_footer_export import _substitute_static
from quill.io.rtf import rtf_to_markdown
from quill.io.rtf_styles import escape_rtf_text

# -- RTF \u ------------------------------------------------------------------ #


@pytest.mark.parametrize(
    "text", ["\U0001f600", "a\U0001f9d1\u200d\U0001f9afb", "\uffe5", "\u4e2d\u6587", "é"]
)
def test_every_unicode_escape_fits_a_signed_16_bit_number(text: str) -> None:
    values = [int(v) for v in re.findall(r"\\u(-?\d+)\?", escape_rtf_text(text))]

    assert values
    assert all(-32768 <= value <= 32767 for value in values)


def test_an_emoji_is_written_as_its_surrogate_pair() -> None:
    assert escape_rtf_text("\U0001f600") == "\\u-10179?\\u-8704?"


@pytest.mark.parametrize("text", ["Smile \U0001f600 done", "Yen \uffe5 and \u4e2d\u6587", "café"])
def test_what_is_written_reads_back_as_the_same_text(text: str) -> None:
    rtf = "{\\rtf1\\ansi\\uc1 " + escape_rtf_text(text) + "}"

    assert text in rtf_to_markdown(rtf)


# -- header/footer templates ------------------------------------------------- #


@pytest.mark.parametrize(
    "template",
    ["{title[40]}", "{title.missing}", "{title[x]}", "{", "{0}", "{title!z}", "{date:%q%q}"],
)
def test_a_template_that_cannot_be_filled_is_written_as_typed(template: str) -> None:
    result = _substitute_static(template, title="Book", filename="book.docx", date="2026-12-24")

    assert isinstance(result, str)
    assert result  # never an exception, never nothing


def test_ordinary_tokens_are_still_filled_and_page_is_kept() -> None:
    result = _substitute_static(
        "{title} - {filename} - {date} - {page}",
        title="Book",
        filename="book.docx",
        date="2026-12-24",
    )

    assert result == "Book - book.docx - 2026-12-24 - {page}"


# -- nested list HTML -------------------------------------------------------- #


class _Nesting(HTMLParser):
    """Records each element's parent, and fails on a close that matches nothing."""

    def __init__(self) -> None:
        super().__init__()
        self.stack: list[str] = []
        self.parents: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "input":
            return
        self.parents.append((tag, self.stack[-1] if self.stack else ""))
        self.stack.append(tag)

    def handle_endtag(self, tag: str) -> None:
        assert self.stack and self.stack[-1] == tag, f"stray </{tag}> with open {self.stack}"
        self.stack.pop()


def _check(html: str) -> list[tuple[str, str]]:
    parser = _Nesting()
    parser.feed(html)
    parser.close()
    assert parser.stack == []
    for tag, parent in parser.parents:
        if tag in ("ul", "ol"):
            assert parent in ("", "li"), f"<{tag}> directly inside <{parent}>"
        if tag == "li":
            assert parent in ("ul", "ol")
    return parser.parents


def _flat(list_type: ListType, *items: ListItem) -> FlatList:
    return FlatList(list_type=list_type, items=list(items), ordered_start=1)


def test_a_nested_list_sits_inside_the_item_above_it() -> None:
    html = render_html(_flat(ListType.BULLET, ListItem("a"), ListItem("b", level=1), ListItem("c")))

    assert html == (
        "<ul>\n  <li>a\n    <ul>\n      <li>b</li>\n    </ul>\n  </li>\n  <li>c</li>\n</ul>"
    )
    _check(html)


@pytest.mark.parametrize("list_type", [ListType.BULLET, ListType.ORDERED, ListType.CHECKLIST])
@pytest.mark.parametrize(
    "levels",
    [
        (0, 1, 2, 1, 0),
        (0, 1, 2),
        (0, 3, 0),  # a jump of three has nothing to hang on: one level deeper
        (2, 1, 0),  # a first item cannot be nested in anything
        (0, 1, 1, 2, 2, 0, 1),
        (0, 0, 0),
    ],
)
def test_every_shape_of_list_is_well_nested(list_type: ListType, levels: tuple[int, ...]) -> None:
    items = [ListItem(f"item {n}", level=level) for n, level in enumerate(levels)]

    parents = _check(render_html(_flat(list_type, *items)))

    assert sum(1 for tag, _ in parents if tag == "li") == len(levels)


# -- KeyHeldGate ------------------------------------------------------------- #


class _Controller:
    def __init__(self) -> None:
        self.phrases: list[int] = []

    def on_phrase(self, phrase: int) -> None:
        self.phrases.append(phrase)

    def on_finished(self) -> None:
        pass


def test_no_phrase_is_lost_when_the_key_comes_up_while_phrases_arrive() -> None:
    controller = _Controller()
    gate = KeyHeldGate(controller, held=lambda: True)
    count = 4000
    done = threading.Event()

    def speak() -> None:
        for n in range(count):
            gate.on_phrase(n)
        done.set()

    released: list[int] = []
    real = controller.on_phrase
    lock = threading.Lock()

    def collect(phrase: int) -> None:
        with lock:
            released.append(phrase)
        real(phrase)

    controller.on_phrase = collect  # type: ignore[method-assign]
    thread = threading.Thread(target=speak)
    thread.start()
    while not done.is_set():
        gate.release()
    thread.join()
    gate.release()

    assert sorted(released) == list(range(count))
    assert gate.waiting == 0
