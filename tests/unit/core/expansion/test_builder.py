"""The Template Builder's model: pieces, the text box's words, edits, preview and problems."""

from __future__ import annotations

import datetime
import re

import pytest

from quill.core.expansion import builder, dates
from quill.core.expansion.builder import Piece
from quill.core.expansion.builder_answers import step_kind
from quill.core.expansion.builder_pieces import (
    day_words,
    formula_words,
    opening,
    piece_from_token,
    shift_words,
)

#: Monday 28 December 2026, 9:05 in the evening.
NOW = datetime.datetime(2026, 12, 28, 21, 5)


@pytest.fixture(autouse=True)
def _united_states_region(monkeypatch: pytest.MonkeyPatch) -> None:
    """Windows' own region formats would make the examples depend on the machine."""
    monkeypatch.setattr(dates, "region_provider", lambda _name: "")


# -- every kind of piece, written and read back -------------------------------

PIECES: list[Piece] = [
    Piece("question", "text", "Customer name"),
    Piece("question", "text", "Customer name", "Ana", remember=True),
    Piece("question", "area", "Notes", "None yet"),
    Piece("question", "number", "Quantity", "1", places=2),
    Piece("question", "date", "Due", "+7 days", pattern="yyyy-MM-dd"),
    Piece("question", "date", "Due", "next monday"),
    Piece("question", "choice", "Tone", options=("Formal", "Friendly"), remember=True),
    Piece("question", "choices", "Toppings", options=("Cheese", "Ham")),
    Piece("question", "choices", "Toppings", options=("Cheese", "Ham"), join="\n"),
    Piece("question", "choices", "Toppings", options=("Cheese", "Ham"), join=" "),
    Piece("when", "date"),
    Piece("when", "date", pattern="iso"),
    Piece("when", "date", shift="+2 workdays"),
    Piece("when", "date", day="next friday", pattern="dddd d MMMM"),
    Piece("when", "time", pattern="HH:mm"),
    Piece("when", "time", shift="+30 minutes", pattern="h:mm tt"),
    Piece("when", "datetime", pattern="short"),
    Piece("when", "day"),
    Piece("when", "month"),
    Piece("when", "year"),
    Piece("optional", label="Include refund"),
    Piece("optional", label="Include survey", default="no"),
    Piece("if", label="Tone", value="Formal"),
    Piece("if", label="Include survey"),
    Piece("calc", value="Quantity*Price"),
    Piece("calc", value="sum(Price)", places=2),
    Piece("repeat", label="Line items", default="1"),
    Piece("repeat", label="Line items", default="3"),
    Piece("nested", "abbr", value="sig"),
    Piece("nested", "snippet", value="Address block"),
    Piece("key", "key", value="Tab"),
    Piece("key", "key", value="Shift+Tab"),
    Piece("key", "wait", value="500"),
    Piece("format", "bold"),
    Piece("format", "italic"),
    Piece("format", "underline"),
    Piece("format", "link", value="https://example.org"),
    Piece("format", "list"),
    Piece("format", "numbered list"),
    Piece("special", "cursor"),
    Piece("special", "clipboard"),
    Piece("special", "username"),
    Piece("special", "capture", value="1"),
]


@pytest.mark.parametrize("piece", PIECES, ids=lambda p: opening(p))
def test_every_piece_reads_back_as_itself(piece: Piece) -> None:
    assert piece_from_token(opening(piece)) == piece


@pytest.mark.parametrize(
    "raw",
    [
        "${field:Name}",
        "${field:Name=Ana; remember}",
        "${area:Notes}",
        "${number:Quantity=1; places=2}",
        "${datefield:Due=+7d; format=yyyy-MM-dd}",
        "${choice:Tone|Formal|Friendly}",
        "${choices:Toppings|Cheese|Ham|Olives; join=new line}",
        "${date}",
        "${date+7d}",
        "${date:yyyy-MM-dd}",
        "${date:next monday}",
        "${time:HH:mm}",
        "${datetime}",
        "${optional:Extra}",
        "${optional:Extra=no}",
        "${if:Tone=Formal}",
        "${repeat:Items=2}",
        "${calc:Quantity*Price; places=2}",
        "${abbr:sig}",
        "${key:Shift+Tab}",
        "${wait:250}",
        "${bold}",
        "${link:https://example.org}",
        "${numbered list}",
        "${cursor}",
    ],
)
def test_a_hand_written_token_is_written_back_exactly(raw: str) -> None:
    assert opening(piece_from_token(raw)) == raw


@pytest.mark.parametrize(
    "raw", ["${foo}", "${field:}", "${key:Alt+F4}", "${wait:99999}", "${date+3 fortnights}"]
)
def test_what_the_builder_cannot_model_is_kept_as_code(raw: str) -> None:
    piece = piece_from_token(raw)
    assert piece.kind == "code"
    assert opening(piece) == raw
    assert builder.describe(piece).startswith("Code:")


def test_a_section_has_an_end_and_an_if_its_otherwise() -> None:
    section = Piece("if", label="Tone", value="Formal", otherwise=True)
    assert builder_pieces_closing(section) == ("${else}", "${end}")
    assert builder_pieces_closing(Piece("question", "text", "Name")) == ("", "")


def builder_pieces_closing(piece: Piece) -> tuple[str, str]:
    from quill.core.expansion.builder_pieces import closing, middle

    return middle(piece), closing(piece)


# -- said in words ------------------------------------------------------------


def test_steps_days_and_formulas_are_said_in_words() -> None:
    assert shift_words("+7d") == "7 days from today"
    assert shift_words("-1 month") == "1 month before today"
    assert shift_words("+2 workdays +1d") == "2 workdays from and 1 day from today"
    assert shift_words("+30 minutes", time=True) == "30 minutes from now"
    assert day_words("next monday") == "next Monday"
    assert formula_words("Quantity*Price") == "Quantity times Price"
    assert formula_words("sum(Price) - Discount") == "the total of Price minus Discount"


def test_each_piece_is_described_for_the_pieces_list() -> None:
    describe = builder.describe
    assert describe(PIECES[1]) == "Question: Customer name, one line, starts with Ana, remembered"
    assert describe(PIECES[6]) == "Question: Tone, one choice, from Formal or Friendly, remembered"
    assert describe(PIECES[4]) == "Question: Due, a date, starting 7 days from today"
    assert describe(Piece("when", "date", shift="+7d"), NOW) == (
        "Date, 7 days from today, such as January 04, 2027"
    )
    assert describe(Piece("when", "time", pattern="HH:mm"), NOW) == (
        "Time, written as the pattern HH:mm, such as 21:05"
    )
    assert describe(Piece("optional", label="Extra", default="no")) == (
        "Optional section: Extra, unchecked at first"
    )
    assert describe(Piece("if", label="Tone", value="Formal", otherwise=True)) == (
        "Section used when Tone is Formal, with other text otherwise"
    )
    assert describe(Piece("repeat", label="Items", default="2")) == (
        "Repeated rows: Items, starting with 2 rows"
    )
    assert describe(Piece("key", "key", value="Shift+Tab")) == "Press Shift+Tab, Quick Insert only"
    assert builder.marker(Piece("question", "text", "Name")) == "[Question: Name]"


# -- the steps' answers -------------------------------------------------------

ANSWERS: list[tuple[str, dict[str, str]]] = [
    ("question", {"label": "Name", "style": "text", "default": "Ana", "remember": "yes"}),
    ("question", {"label": "Qty", "style": "number", "default": "1", "places": "2"}),
    ("question", {"label": "Notes", "style": "area"}),
    ("question", {"label": "Tone", "style": "choice", "options": "Formal\nFriendly\nFormal"}),
    ("question", {"label": "Picks", "style": "choices", "options": "A\nB", "join": "line"}),
    (
        "question",
        {"label": "Due", "style": "date", "start_which": "after", "start_amount": "7"}
        | {"start_unit": "days", "format": "iso"},
    ),
    (
        "question",
        {"label": "Due", "style": "date", "start_which": "next", "start_weekday": "friday"},
    ),
    ("when", {"what": "date", "which": "before", "amount": "1", "unit": "months"}),
    ("when", {"what": "date", "which": "this", "weekday": "sunday", "format": "dddd"}),
    ("when", {"what": "time", "which": "after", "amount": "30", "unit": "minutes"}),
    ("when", {"what": "time", "format": "own", "own": "H.mm"}),
    ("when", {"what": "datetime", "which": "steps", "steps": "+1m +2d"}),
    ("when", {"what": "year"}),
    ("optional", {"label": "Extra", "checked": ""}),
    ("if", {"label": "Tone", "value": "Formal", "otherwise": "yes"}),
    ("calc", {"mode": "times", "first": "Qty", "second": "Price", "places": "2"}),
    ("calc", {"mode": "sum", "first": "Price"}),
    ("calc", {"mode": "own", "formula": "round(Qty*1.2)"}),
    ("repeat", {"label": "Items", "rows": "3"}),
    ("nested", {"style": "snippet", "value": "Address"}),
    ("key", {"style": "key", "key": "Shift+Tab"}),
    ("key", {"style": "wait", "wait": "750"}),
    ("format", {"style": "link", "value": "https://example.org"}),
    ("format", {"style": "numbered list"}),
    ("special", {"style": "clipboard"}),
    ("code", {"raw": "${later:stage}"}),
]


@pytest.mark.parametrize(("kind", "answers"), ANSWERS, ids=lambda x: str(x)[:40])
def test_answers_make_a_piece_and_a_piece_reopens_with_the_same_answers(
    kind: str, answers: dict[str, str]
) -> None:
    assert builder.check_answers(kind, answers) == ("", "")
    piece = builder.piece_from_answers(kind, answers)
    assert step_kind(piece) == kind
    again = builder.piece_from_answers(kind, builder.starting_answers(kind, piece))
    assert again == piece
    assert piece_from_token(opening(piece)) == Piece(**{**_fields(piece), "otherwise": False})


def _fields(piece: Piece) -> dict[str, object]:
    return {name: getattr(piece, name) for name in Piece.__slots__}  # type: ignore[attr-defined]


def test_answers_become_the_template_code_a_person_would_write() -> None:
    def code(kind: str, answers: dict[str, str]) -> str:
        return opening(builder.piece_from_answers(kind, answers))

    assert code(*ANSWERS[0]) == "${field:Name=Ana; remember}"
    assert code(*ANSWERS[3]) == "${choice:Tone|Formal|Friendly}"
    assert code(*ANSWERS[4]) == "${choices:Picks|A|B; join=new line}"
    assert code(*ANSWERS[5]) == "${datefield:Due=+7 days; format=iso}"
    assert code(*ANSWERS[6]) == "${datefield:Due=next friday}"
    assert code(*ANSWERS[7]) == "${date-1 month}"
    assert code(*ANSWERS[8]) == "${date:this sunday; format=dddd}"
    assert code(*ANSWERS[9]) == "${time+30 minutes}"
    assert code(*ANSWERS[15]) == "${calc:Qty*Price; places=2}"
    assert code(*ANSWERS[16]) == "${calc:sum(Price)}"


def test_a_new_step_starts_from_the_questions_already_asked() -> None:
    questions = builder.questions_in("${number:Qty} ${number:Price} ${choice:Tone|A|B}")
    assert [q.label for q in questions] == ["Qty", "Price", "Tone"]
    calc = builder.starting_answers("calc", None, questions)
    assert (calc["first"], calc["second"]) == ("Qty", "Price")
    assert builder.starting_answers("if", None, questions)["label"] == "Tone"
    form = builder.step_form("if", questions)
    value = next(ask for ask in form.asks if ask.name == "value")
    assert value.choices({"label": "tone"}) == (("A", "A"), ("B", "B"))


@pytest.mark.parametrize(
    ("kind", "answers", "name", "words"),
    [
        ("question", {"label": "", "style": "text"}, "label", "Give the question a name"),
        ("question", {"label": "A=b", "style": "text"}, "label", "cannot have"),
        ("question", {"label": "Qty", "style": "number", "default": "lots"}, "default", "number"),
        ("question", {"label": "Tone", "style": "choice", "options": " \n"}, "options", "least"),
        (
            "question",
            {"label": "Tone", "style": "choice", "options": "a|b"},
            "options",
            "cannot have",
        ),
        (
            "question",
            {"label": "Due", "style": "date", "start_which": "steps", "start_steps": "+3 zz"},
            "start_steps",
            "cannot be read",
        ),
        ("when", {"what": "date", "format": "own", "own": ""}, "own", "Type the pattern"),
        ("when", {"what": "date", "which": "steps", "steps": ""}, "steps", "Type the steps"),
        ("optional", {"label": ""}, "label", "Give the check box a name"),
        ("calc", {"mode": "times", "first": "Qty", "second": ""}, "second", "other answer"),
        ("calc", {"mode": "own", "formula": ""}, "formula", "Type the formula"),
        ("nested", {"style": "abbr", "value": ""}, "value", "trigger or name"),
        ("format", {"style": "link", "value": ""}, "value", "address"),
        ("code", {"raw": "date"}, "raw", "one piece of code"),
        ("question", {"label": "Name", "style": "text", "default": "x; remember"}, "", "as it is"),
    ],
)
def test_a_wrong_answer_is_said_with_the_question_it_belongs_to(
    kind: str, answers: dict[str, str], name: str, words: str
) -> None:
    found_name, sentence = builder.check_answers(kind, answers)
    assert found_name == name
    assert words in sentence


def test_a_piece_its_step_cannot_show_is_changed_as_code() -> None:
    assert step_kind(piece_from_token("${key:Ctrl+Shift+Left}")) == "code"
    assert step_kind(piece_from_token("${date+1d:next monday}")) == "code"
    assert step_kind(piece_from_token("${capture:1}")) == "code"
    assert step_kind(piece_from_token("${key:Tab}")) == "key"


def test_every_step_gives_each_question_its_own_access_key() -> None:
    questions = builder.questions_in("${number:Qty}")
    for kind in builder.TITLES:
        form = builder.step_form(kind, questions, NOW)
        letters = [
            re.search(r"&(\w)", ask.label).group(1).lower()  # type: ignore[union-attr]
            for ask in form.asks
            if ask.control != "note"
        ]
        assert len(letters) == len(set(letters)), (kind, letters)


def test_every_kind_offered_has_a_step_a_title_and_a_known_f1_purpose() -> None:
    from quill.core import inkwell_surface_help

    offered = [choice.key for choice in builder.KIND_CHOICES]
    assert offered == [k for k in builder.TITLES if k != "code"]
    for title in (
        *builder.TITLES.values(),
        "Template Builder",
        "Add Something That Changes",
        "Finish the Template",
        "Result With Your Answers",
        "Try With My Own Answers",
    ):
        assert inkwell_surface_help.is_known_title(title), title
    week = builder.kind_example(builder.KIND_CHOICES[1], NOW)
    assert "January 04, 2027" in week


def test_format_choices_show_an_example_of_each() -> None:
    from quill.core.expansion.builder_steps import format_options

    times = dict(format_options("time", NOW))
    assert times["h:mm tt"] == "12-hour time, as 9:05 PM"
    assert times["HH:mm"] == "24-hour time, as 21:05"
    assert dict(format_options("date", NOW))["iso"].endswith("2026-12-28")


# -- the text box -------------------------------------------------------------

TEMPLATE = (
    "Dear ${field:Name; remember},\n"
    "${optional:Refund}We refunded ${number:Amount=10} on ${date+7d:yyyy-MM-dd}.${end}\n"
    "${choice:Tone|Formal|Friendly}${if:Tone=Formal}Regards${else}Cheers${end}\n"
    "${repeat:Items}${field:Item} ${number:Price}\n${end}"
    "Total ${calc:sum(Price)}${key:Tab}${bold}Thanks${end} ${abbr:sig}${cursor}"
)


def test_the_text_box_shows_words_and_turns_back_into_the_same_template() -> None:
    shown = builder.layout(TEMPLATE)
    assert "${" not in shown.text
    assert shown.text.startswith("Dear [Question: Name],\n[Optional: Refund]We refunded")
    assert "[When Tone is Formal]Regards[Otherwise]Cheers[End of When Tone is Formal]" in shown.text
    assert builder.to_template(shown.text, shown.markers) == TEMPLATE
    first = builder.locate(TEMPLATE)
    assert len(shown.positions) == len(first)
    assert shown.text[shown.positions[1] :].startswith("[Optional: Refund]")


def test_editing_around_the_words_keeps_the_pieces() -> None:
    shown = builder.layout("Hi ${field:Name}.")
    edited = shown.text.replace("Hi ", "Hello there, ")
    assert builder.to_template(edited, shown.markers) == "Hello there, ${field:Name}."
    broken = shown.text.replace("[Question: Name]", "[Question: Nam]")
    assert builder.to_template(broken, shown.markers) == "Hi [Question: Nam]."


def test_words_already_in_the_text_are_never_mistaken_for_a_piece() -> None:
    template = "Paste [Clipboard] here: ${clipboard}"
    shown = builder.layout(template)
    assert shown.text == "Paste [Clipboard] here: [Clipboard 2]"
    assert builder.to_template(shown.text, shown.markers) == template


def test_two_different_pieces_with_the_same_words_are_numbered() -> None:
    template = "${field:Name} ${field:Name=Ana}"
    shown = builder.layout(template)
    assert shown.text == "[Question: Name] [Question: Name 2]"
    assert builder.to_template(shown.text, shown.markers) == template


def test_a_piece_goes_in_at_the_caret() -> None:
    text, markers, caret = builder.insert_piece(
        "Dear ,", {}, 5, 5, Piece("question", "text", "Name")
    )
    assert (text, caret) == ("Dear [Question: Name],", 21)
    assert builder.to_template(text, markers) == "Dear ${field:Name},"


def test_a_section_wraps_the_selection_and_leaves_the_caret_inside() -> None:
    piece = Piece("if", label="Tone", value="Formal", otherwise=True)
    text, markers, caret = builder.insert_piece("Say Dear Sir.", {}, 4, 12, piece)
    assert builder.to_template(text, markers) == "Say ${if:Tone=Formal}Dear Sir${else}${end}."
    assert text[caret:].startswith("[Otherwise]")
    text, markers, caret = builder.insert_piece("", {}, 0, 0, Piece("format", "list"))
    assert builder.to_template(text, markers) == "${list}\n\n${end}"
    assert text[:caret] == "[Bulleted list]\n"


# -- changing a piece ---------------------------------------------------------


def test_the_pieces_list_says_each_piece_and_where_it_is() -> None:
    rows = builder.piece_rows(TEMPLATE, NOW)
    assert rows[0] == "Question: Name, one line, remembered"
    assert rows[2] == "Question: Amount, a number, starts with 10, inside Optional: Refund"
    assert rows[5] == "Section used when Tone is Formal, with other text otherwise"
    assert rows[-1] == "Cursor goes here"


def test_changing_a_piece_rewrites_only_that_piece() -> None:
    index = 0
    changed = builder.replace_piece(TEMPLATE, index, Piece("question", "text", "Full name"))
    assert changed.startswith("Dear ${field:Full name},\n${optional:Refund}")
    assert (
        changed[len("Dear ${field:Full name},") :]
        == TEMPLATE[len("Dear ${field:Name; remember},") :]
    )


def test_an_if_gains_and_loses_its_otherwise_without_losing_words() -> None:
    template = "${if:Tone=Formal}Dear Sir${end}"
    gained = builder.replace_piece(
        template, 0, Piece("if", label="Tone", value="Formal", otherwise=True)
    )
    assert gained == "${if:Tone=Formal}Dear Sir${else}${end}"
    lost = builder.replace_piece(
        "${if:Tone=Formal}A${else}B${end}", 0, Piece("if", label="Tone", value="Formal")
    )
    assert lost == "${if:Tone=Formal}AB${end}"


def test_removing_a_section_keeps_its_text() -> None:
    template = "${optional:Refund}We refunded ${number:Amount}.${end} Bye"
    assert builder.remove_piece(template, 0) == "We refunded ${number:Amount}. Bye"
    assert builder.remove_piece(template, 1) == "${optional:Refund}We refunded .${end} Bye"


def test_moving_swaps_neighbours_in_the_same_section_with_everything_inside() -> None:
    template = "A ${field:One} B ${optional:Two}x${field:Three}${end} C ${date}"
    moved = builder.move_piece(template, 0, 1)
    assert moved == ("A ${optional:Two}x${field:Three}${end} B ${field:One} C ${date}", 2)
    back = builder.move_piece(moved[0], 0, 1)
    assert back is not None and back[0] == template
    assert builder.move_piece(template, 0, -1) is None
    assert builder.move_piece(template, 2, 1) is None  # Three is alone inside Two
    assert builder.move_piece(template, 3, -1) == (
        "A ${field:One} B ${date} C ${optional:Two}x${field:Three}${end}",
        1,
    )


def test_a_stray_end_is_a_piece_that_can_be_removed() -> None:
    located = builder.locate("text ${end}")
    assert [item.piece.kind for item in located] == ["code"]
    assert builder.remove_piece("text ${end}", 0) == "text "


# -- the preview --------------------------------------------------------------


def test_sample_answers_use_defaults_then_stand_ins_and_show_two_rows() -> None:
    answers = builder.sample_answers(TEMPLATE, NOW.date())
    assert answers["name"] == "(Name)"
    assert answers["amount"] == "10"
    assert answers["tone"] == "Formal"
    assert answers["items"] == "2"
    assert answers["item/items#2"] == "(Item 2)"
    assert answers["price/items#1"] == builder.NUMBER_SAMPLE


def test_preview_shows_what_would_be_typed() -> None:
    text = builder.preview(TEMPLATE, now=NOW, lookup=lambda kind, name: "Ana Smith")
    assert text == (
        "Dear (Name),\nWe refunded 10 on 2027-01-04.\nFormalRegards\n"
        "(Item 1) 2\n(Item 2) 2\nTotal 4 (press Tab) Thanks Ana Smith (cursor goes here)"
    )


def test_preview_says_what_cannot_be_known_yet() -> None:
    text = builder.preview(
        "${username} ${clipboard} ${abbr:sig} ${day} ${month} ${year} ${wait:300}", now=NOW
    )
    assert text == (
        "(your user name) (the clipboard) (the abbreviation sig) 28 December 2026 "
        "(wait 300 milliseconds)"
    )


def test_preview_with_given_answers_is_the_real_result() -> None:
    text = builder.preview(
        "${choice:Tone|Formal|Friendly}${if:Tone=Formal}Dear Sir${else}Hi ${field:Name}${end}",
        answers={"tone": "Friendly", "name": "Ana"},
        now=NOW,
    )
    assert text == "FriendlyHi Ana"


def test_problems_are_said_in_words_with_their_piece() -> None:
    template = "${if:Mood=Happy}x${end} ${calc:Qty*Prise} ${optional:Open} ${abbr:nope}"
    found = builder.problems(template, lambda kind, name: None)
    assert any(p.startswith("[When Mood is Happy] names mood") for p in found), found
    assert any(p.startswith("[Calculation: Qty times Prise]:") for p in found), found
    assert any(p.startswith("[Optional: Open]: The section Open is never closed") for p in found)
    assert any(p == "[Abbreviation: nope]: There is no abbreviation called nope." for p in found)
    assert all("${" not in p for p in found)


def test_finish_has_the_summary_the_reading_and_the_code() -> None:
    finished = builder.finish("Dear ${field:Name},${key:Tab}", now=NOW)
    assert finished.summary == "1 line, 1 field: Name, presses keys, Quick Insert only"
    assert finished.typed == "Dear (Name), (press Tab)"
    assert finished.reading == "Dear (a box for Name),(press Tab)"
    assert finished.code == "Dear ${field:Name},${key:Tab}"
    assert finished.problems == ()
