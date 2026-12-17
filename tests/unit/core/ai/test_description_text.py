"""clean_description: an AI picture answer as plain words (#2276), with hostile samples."""

import pytest

from quill.core.ai.description_text import clean_description


@pytest.mark.parametrize(
    ("raw", "clean"),
    [
        ("A **red** barn under a *grey* sky.", "A red barn under a grey sky."),
        ("***Very*** important and __also__ _this_.", "Very important and also this."),
        ("**_both at once_**", "both at once"),
        ("## Summary\nA dog on a beach.", "Summary\nA dog on a beach."),
        ("# Title #", "Title"),
        ("- one\n- two\n* three\n+ four\n\u2022 five", "one\ntwo\nthree\nfour\nfive"),
        ("> quoted words", "quoted words"),
        ("See [the chart](https://example.com/c.png) here.", "See the chart here."),
        ("![a cat](cat.png)", "a cat"),
        ("Press `Ctrl+C` to copy.", "Press Ctrl+C to copy."),
        ("~~old~~ new", "old new"),
        ("Tom &amp; Jerry, don&#8217;t", "Tom & Jerry, don\u2019t"),
    ],
)
def test_markdown_becomes_words(raw, clean):
    assert clean_description(raw) == clean


def test_invisible_and_direction_characters_are_removed():
    raw = (
        "zero\u200bwidth, joined\u2060word, cgj\u034fhere, "
        "\u202eevil\u202c and \u2067iso\u2069 \ufeff"
    )
    assert clean_description(raw) == "zerowidth, joinedword, cgjhere, evil and iso"


def test_spaces_that_look_like_spaces_become_one():
    assert clean_description("a\u00a0b\u202fc\u3000d\te") == "a b c d e"


def test_code_fences_are_unwrapped_and_their_words_kept():
    raw = "```text\nA lighthouse at dusk.\n```"
    assert clean_description(raw) == "A lighthouse at dusk."
    assert clean_description("~~~\nline one\n~~~") == "line one"


def test_a_table_is_one_line_per_row():
    raw = "| Item | Count |\n|---|:---:|\n| Apples | 3 |\n| Pears | 5 |"
    assert clean_description(raw) == "Item, Count\nApples, 3\nPears, 5"


def test_paragraphs_stay_and_blank_runs_collapse():
    raw = "First paragraph.\n\n\n\nSecond   paragraph.\r\n\r\n---\r\nThird."
    assert clean_description(raw) == "First paragraph.\n\nSecond paragraph.\n\nThird."


@pytest.mark.parametrize(
    "plain",
    [
        "The file_name label reads snake_case_value.",
        "A sign says 5*3*2 = 30.",
        "An asterisk * alone, and an underscore _ alone.",
        "Price: $5 - $10, 50% off!",
        "A diagram of C# and F# logos.",
    ],
)
def test_ordinary_punctuation_is_kept(plain):
    assert clean_description(plain) == plain


@pytest.mark.parametrize("empty", ["", "   ", None, "\u200b\u200b", "```\n```", "---"])
def test_empty_answers_are_empty(empty):
    assert clean_description(empty) == ""


def test_never_raises_on_hostile_input():
    hostile = "**" * 5000 + "[" * 3000 + "`" * 3000 + "|" * 2000 + "\n" * 2000
    assert isinstance(clean_description(hostile), str)


def test_alt_text_drafts_arrive_clean():
    import json

    from quill.core.ai.reviewed_picture_alt import LENGTHS, parse_drafts

    answer = json.dumps({key: f"**{key}** words\u200b about ## a [map](x)" for key in LENGTHS})
    drafts = parse_drafts("```json\n" + answer + "\n```")
    assert drafts == {key: f"{key} words about ## a map" for key in LENGTHS}


def test_a_draft_that_is_only_markup_is_incomplete():
    import json

    from quill.core.ai.reviewed_picture_alt import LENGTHS, parse_drafts

    answer = {key: f"{key} text" for key in LENGTHS}
    answer[next(iter(LENGTHS))] = "**\u200b**"
    with pytest.raises(ValueError, match="Incomplete"):
        parse_drafts(json.dumps(answer))
