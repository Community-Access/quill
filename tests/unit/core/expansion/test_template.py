"""The template language: fields, sections, calculations and rows (IW-TPL-1 to IW-TPL-13)."""

from __future__ import annotations

import datetime

from quill.core.expansion.fields import PICK_SEPARATOR, fill_fields, has_fields, parse_fields
from quill.core.expansion.template import parse_template
from quill.core.expansion.template_fill import (
    active_keys,
    fill_defaults,
    form_specs,
    render,
    template_problems,
)

TODAY = datetime.date(2026, 12, 28)


# -- fields (4.1) ------------------------------------------------------------


def test_each_field_kind_is_read() -> None:
    template = (
        "${field:Name} ${area:Notes} ${number:Quantity=1} ${datefield:Due=+7d} "
        "${choice:Tone|Formal|Friendly} ${choices:Toppings|Cheese|Ham|Olives; join=, }"
    )
    kinds = [(spec.label, spec.kind) for spec in parse_fields(template)]
    assert kinds == [
        ("Name", "text"),
        ("Notes", "area"),
        ("Quantity", "number"),
        ("Due", "date"),
        ("Tone", "choice"),
        ("Toppings", "choices"),
    ]


def test_a_multi_select_joins_what_was_picked_in_the_order_offered() -> None:
    template = "${choices:Toppings|Cheese|Ham|Olives; join=, }"
    assert fill_fields(template, {"toppings": "Olives" + PICK_SEPARATOR + "Cheese"}) == (
        "Cheese, Olives"
    )
    assert fill_fields(template, {"toppings": ""}) == ""
    assert fill_fields(template, {}) == ""


def test_a_multi_select_can_join_with_a_new_line() -> None:
    template = "${choices:Bring|Tea|Cake; join=new line}"
    assert fill_fields(template, {"bring": "Tea" + PICK_SEPARATOR + "Cake"}) == "Tea\nCake"


def test_two_lines_typed_in_a_multi_line_box_arrive_as_two_lines() -> None:
    assert fill_fields("Notes: ${area:Notes}", {"notes": "one\ntwo"}) == "Notes: one\ntwo"


def test_a_date_field_starts_a_week_from_today_in_the_long_date() -> None:
    spec = parse_fields("${datefield:Due=+7d}")[0]
    from quill.core.expansion.template_fill import initial_value

    assert initial_value(spec, TODAY) == "2027-01-04"
    assert render("${datefield:Due=+7d}", {}, today=TODAY) == "January 04, 2027"
    assert render("${datefield:Due; format=yyyy-MM-dd}", {"due": "2027-02-01"}) == "2027-02-01"


def test_remember_is_an_option_not_part_of_the_label() -> None:
    spec = parse_fields("${field:Name=Ana; remember}")[0]
    assert (spec.label, spec.default, spec.remember) == ("Name", "Ana", True)


def test_a_default_containing_a_semicolon_is_still_the_default() -> None:
    spec = parse_fields("${field:Code=a;b}")[0]
    assert spec.default == "a;b"


def test_a_choice_still_offers_its_first_option_as_the_default() -> None:
    assert fill_fields("${choice:Tone|Formal|Friendly}", {}) == "Formal"
    assert fill_fields("${choice:Tone|Formal|Friendly}", {"tone": "Rude"}) == "Formal"


# -- sections (4.2) -----------------------------------------------------------

REFUND = (
    "${optional:Include refund paragraph}"
    "We have refunded ${field:Amount} to your card. "
    "${end}Thanks."
)


def test_an_optional_section_is_a_check_box_and_drops_its_fields_unticked() -> None:
    specs = parse_fields(REFUND)
    assert [(s.label, s.kind) for s in specs] == [
        ("Include refund paragraph", "optional"),
        ("Amount", "text"),
    ]
    assert fill_fields(REFUND, {"amount": "5"}) == "We have refunded 5 to your card. Thanks."
    unticked = {"include refund paragraph": "no", "amount": "5"}
    assert fill_fields(REFUND, unticked) == "Thanks."
    assert active_keys(specs, unticked) == {"include refund paragraph"}


def test_an_optional_section_can_start_unticked() -> None:
    assert fill_fields("${optional:Extra=no}more ${end}end", {}) == "end"


GREETING = (
    "${choice:Tone|Formal|Friendly}"
    "${if:Tone=Formal}Dear ${field:Name},${else}Hi ${field:Name},${end}"
)


def test_a_conditional_section_follows_the_choice() -> None:
    assert fill_fields(GREETING, {"tone": "Formal", "name": "Ana"}) == "FormalDear Ana,"
    assert fill_fields(GREETING, {"tone": "Friendly", "name": "Ana"}) == "FriendlyHi Ana,"
    # Name is in both branches, so it is asked once and always.
    assert [s.label for s in parse_fields(GREETING)] == ["Tone", "Name"]


def test_a_nested_if_inside_an_else_resolves() -> None:
    template = (
        "${choice:Tone|Formal|Friendly|Warm}"
        "${if:Tone=Formal}Dear${else}${if:Tone=Warm}Dearest${else}Hi${end}${end}"
    )
    assert fill_fields(template, {"tone": "Formal"}).endswith("Dear")
    assert fill_fields(template, {"tone": "Warm"}).endswith("Dearest")
    assert fill_fields(template, {"tone": "Friendly"}).endswith("Hi")


def test_an_if_on_a_tick_box_or_any_answer() -> None:
    template = "${optional:Survey=no}${end}${if:Survey}Take our survey.${end}"
    assert fill_fields(template, {"survey": "yes"}) == "Take our survey."
    assert fill_fields(template, {"survey": "no"}) == ""


def test_fields_inside_sections_appear_in_document_order() -> None:
    template = "${field:A}${optional:Opt}${field:B}${if:A=x}${field:C}${end}${end}${field:D}"
    assert [s.label for s in parse_fields(template)] == ["A", "Opt", "B", "C", "D"]


def test_a_field_in_an_inactive_branch_is_not_active() -> None:
    specs = parse_fields(GREETING + "${if:Tone=Formal}${field:Title}${end}")
    assert "title" in active_keys(specs, {"tone": "Formal"})
    assert "title" not in active_keys(specs, {"tone": "Friendly"})


# -- calculations and rows (4.4) ---------------------------------------------


def test_a_calculation_over_number_fields() -> None:
    template = "${number:Quantity=1} x ${number:Price} = ${calc:Quantity*Price}"
    assert fill_fields(template, {"quantity": "3", "price": "2.50"}) == "3 x 2.50 = 7.50"
    assert fill_fields(template, {"quantity": "3", "price": "2"}) == "3 x 2 = 6"


def test_a_calculation_with_labels_that_have_spaces_and_places() -> None:
    template = "${number:Unit price}${calc:Unit price * 3; places=1}"
    assert fill_fields(template, {"unit price": "1.25"}) == "1.253.8"


def test_repeating_rows_type_the_section_once_per_row_with_their_own_answers() -> None:
    template = "${repeat:Line items}${field:Item}: ${number:Price}\n${end}Total ${calc:sum(Price)}"
    specs = parse_fields(template, {"line items": "3"})
    assert [s.caption for s in specs if s.kind != "repeat"] == [
        "Item, Line items 1",
        "Price, Line items 1",
        "Item, Line items 2",
        "Price, Line items 2",
        "Item, Line items 3",
        "Price, Line items 3",
    ]
    answers = {"line items": "3"}
    for row, (item, price) in enumerate([("Tea", "2.50"), ("Cake", "4"), ("Jam", "1")], start=1):
        answers[f"item/line items#{row}"] = item
        answers[f"price/line items#{row}"] = price
    assert fill_fields(template, answers) == "Tea: 2.50\nCake: 4\nJam: 1\nTotal 7.50"


def test_a_calculation_inside_a_row_uses_that_row() -> None:
    template = "${repeat:Lines}${number:Qty}x${number:Each}=${calc:Qty*Each};${end}"
    answers = {
        "lines": "2",
        "qty/lines#1": "2",
        "each/lines#1": "3",
        "qty/lines#2": "4",
        "each/lines#2": "5",
    }
    assert fill_fields(template, answers) == "2x3=6;4x5=20;"


def test_an_invalid_calculation_types_nothing_and_is_reported() -> None:
    assert fill_fields("${calc:2+}", {}) == ""
    assert any("calc" in p for p in template_problems("${calc:2+}"))
    assert any("not a field" in p for p in template_problems("${calc:Nope*2}"))


def test_a_calculation_never_runs_code() -> None:
    assert fill_fields("${calc:__import__('os')}", {}) == ""
    assert template_problems("${calc:__import__('os')}")


# -- the parser (IW-TPL-9) ----------------------------------------------------


def test_the_parser_is_tolerant_and_reports_in_words() -> None:
    problems = template_problems("${optional:Open}text ${else} ${frobnicate} ${end}${end}")
    assert "an else is not inside an if section" in problems
    assert "${frobnicate} is not something Inkwell knows" in problems
    assert "an end has no section to close" in problems
    assert "the section Open is never closed with an end" in template_problems("${optional:Open}x")


def test_an_if_naming_a_field_the_entry_never_asks_is_reported() -> None:
    assert any("never asks" in p for p in template_problems("${if:Ghost=1}x${end}"))


def test_later_stage_variables_pass_through_untouched() -> None:
    template = "${field:Name} ${date} ${cursor} ${key:Tab} ${bold}x${end} ${clipboard}"
    assert fill_fields(template, {"name": "Ana"}) == (
        "Ana ${date} ${cursor} ${key:Tab} ${bold}x${end} ${clipboard}"
    )
    assert template_problems(template) == []


def test_formatting_ends_pair_with_their_marks_inside_sections() -> None:
    template = "${optional:Note}${bold}Note:${end} read this${end}"
    assert fill_fields(template, {}) == "${bold}Note:${end} read this"
    assert fill_fields(template, {"note": "no"}) == ""


def test_a_template_with_only_variables_needs_no_form() -> None:
    assert has_fields("On ${date} at ${time}") is False
    assert has_fields("${optional:Extra}x${end}") is True
    assert has_fields("${calc:2*3}") is False
    assert fill_defaults("${calc:2*3}") == "6"
    assert fill_defaults("plain text") == "plain text"


def test_form_specs_accepts_a_parsed_template() -> None:
    tree = parse_template("${field:A}")
    assert [s.label for s in form_specs(tree)] == ["A"]
