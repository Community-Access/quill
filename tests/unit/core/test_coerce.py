from __future__ import annotations

import pytest

from quill.core.coerce import (
    as_dict,
    as_float,
    as_int,
    as_list,
    as_str,
    bounded_depth,
    safe_int_text,
)

HOSTILE_NUMBERS: list[object] = [
    float("nan"),
    float("inf"),
    float("-inf"),
    "nan",
    "inf",
    "1e999",
    "²",
    "٣",
    "--5",
    "",
    "   ",
    None,
    True,
    False,
    [1],
    {"a": 1},
    "9" * 400,
]


@pytest.mark.parametrize("value", HOSTILE_NUMBERS)
def test_as_int_never_raises_and_falls_back(value: object) -> None:
    assert as_int(value, -7) == -7


@pytest.mark.parametrize("value", [*HOSTILE_NUMBERS, 10**400])
def test_as_float_never_raises_and_falls_back(value: object) -> None:
    assert as_float(value, 2.5) == 2.5


@pytest.mark.parametrize(
    ("value", "expected"),
    [(5, 5), ("5", 5), (" -3 ", -3), (3.0, 3), (2.5, 9), ("+4", 4)],
)
def test_as_int_accepts_ordinary_values(value: object, expected: int) -> None:
    assert as_int(value, 9) == expected


def test_as_int_range() -> None:
    assert as_int(5, 0, lo=1, hi=10) == 5
    assert as_int(0, 3, lo=1, hi=10) == 3
    assert as_int(11, 3, lo=1, hi=10) == 3


def test_as_float_range_and_text() -> None:
    assert as_float("1.5", 0.0, lo=0, hi=2) == 1.5
    assert as_float(3, 0.25, lo=0, hi=2) == 0.25
    assert as_float(1, 0.0) == 1.0


def test_safe_int_text() -> None:
    assert safe_int_text("42") == 42
    assert safe_int_text("-7") == -7
    assert safe_int_text("²") is None
    assert safe_int_text("1" * 19) is None
    assert safe_int_text("1_000") is None
    assert safe_int_text("") is None


def test_shapes() -> None:
    assert as_str(5, "x") == "x"
    assert as_str("abcdef", max_chars=3) == "abc"
    assert as_list({"a": 1}) == []
    assert as_list(None, [1]) == [1]
    assert as_dict([1]) == {}
    default = {"k": 1}
    copy = as_dict(None, default)
    assert copy == default
    assert copy is not default


def test_bounded_depth_is_iterative() -> None:
    node: dict[str, object] = {"kids": []}
    cursor = node
    for _ in range(50_000):
        child: dict[str, object] = {"kids": []}
        cursor["kids"] = [child]  # type: ignore[index]
        cursor = child
    assert bounded_depth(node, lambda n: n["kids"], limit=200) is False  # type: ignore[index]
    assert bounded_depth({"kids": [{"kids": []}]}, lambda n: n["kids"], limit=200) is True  # type: ignore[index]
