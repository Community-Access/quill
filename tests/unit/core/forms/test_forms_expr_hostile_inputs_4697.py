"""Issue #4697 row 19: round() with places past a double's range must not raise.

QAF's PHP ``round()`` gets infinity from ``php_intpow10`` and hands the value
back unrounded (or 0 for a huge negative scale); the port matches that rather
than raising Python's OverflowError out of a calculation or a rule.
"""

from __future__ import annotations

import pytest

from quill.core.forms import rules
from quill.core.forms.expr_eval import _php_round, evaluate


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("round(1.5, 400)", 1.5),
        ("round(1.5, -400)", 0),
        ("round(1.5, 1000000000000000000000000000000)", 1.5),
        ("round(1.5, -1000000000000000000000000000000)", 0),
        ("round(0.000001, 400)", 1e-06),
    ],
)
def test_round_with_out_of_range_places_matches_php(text: str, expected: float) -> None:
    assert evaluate(text) == expected


def test_round_in_range_is_unchanged() -> None:
    assert evaluate("round(1.25, 1)") == 1.3
    assert evaluate("round(1234.5, -2)") == 1200
    assert evaluate("round(2.5)") == 3


@pytest.mark.parametrize("places", [float("inf"), float("-inf"), float("nan")])
def test_non_finite_places_count_as_zero(places: float) -> None:
    assert evaluate("round(1.5, #p)", {"values": {"p": places}}) == 2


def test_value_past_a_double_rounds_to_infinity_without_raising() -> None:
    assert _php_round(10**400, 2) == float("inf")
    assert _php_round(-(10**400), 2) == float("-inf")


def test_tiny_value_with_huge_places_does_not_raise() -> None:
    for places in (300, 320, 400, 2000, -2000):
        _php_round(1e-300, places)
        _php_round(5e-324, places)


def test_rule_using_round_400_does_not_crash_the_form() -> None:
    model = {
        "pages": [
            {
                "id": "p1",
                "items": [
                    {"id": "n", "type": "number", "label": "N"},
                    {"id": "c", "type": "number", "label": "C", "calculation": "round(#n, 400)"},
                ],
            }
        ],
        "rules": [],
    }
    state = rules.evaluate_form(model, {"n": 1.5})  # type: ignore[arg-type]
    assert state.calculated["c"] == 1.5
