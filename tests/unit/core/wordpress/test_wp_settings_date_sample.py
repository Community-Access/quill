"""The Settings list's date and time examples are what PHP would write (#4693, #3333).

The example used to go through ``strftime`` one letter at a time: a backslash
literal was read as a format letter (a backslashed "at" came out with "pm" in it), the very
common ``jS`` read "9S", and a time zone letter was read out as itself.
"""

from __future__ import annotations

import pytest

from quill.core.wordpress import workbench_settings_help as wsh


@pytest.mark.parametrize(
    ("php", "reads"),
    [
        ("F j, Y", "November 9, 2026"),
        ("Y-m-d", "2026-11-09"),
        ("m/d/Y", "11/09/2026"),
        ("d/m/y", "09/11/26"),
        ("g:i a", "2:05 pm"),
        ("g:i A", "2:05 PM"),
        ("H:i", "14:05"),
        ("h:i:s", "02:05:00"),
        ("l, F jS, Y", "Monday, November 9th, 2026"),
        ("D, M j", "Mon, Nov 9"),
        ("N w z t L W", "1 1 312 30 0 46"),
    ],
)
def test_supported_letters_read_as_php_writes_them(php: str, reads: str) -> None:
    assert wsh._sample(php) == reads


@pytest.mark.parametrize(
    ("php", "reads"),
    [
        (r"j F Y \a\t g:i a", "9 November 2026 at 2:05 pm"),
        (r"\T\o\d\a\y: l", "Today: Monday"),
        (r"Y\\m", "2026" + chr(92) + "11"),
        ("Y\\", "2026"),  # a trailing backslash has nothing to protect
    ],
)
def test_a_backslash_makes_the_next_character_a_literal(php: str, reads: str) -> None:
    assert wsh._sample(php) == reads


def test_letters_php_gives_no_meaning_stay_as_written() -> None:
    assert wsh._sample("Y x q") == "2026 x q"


def test_a_time_zone_letter_is_named_as_left_out_not_read_as_the_result() -> None:
    said = wsh._sample("g:i a T")
    assert said.startswith("2:05 pm (")
    assert "the part written T follows the site's own clock" in said
    both = wsh._sample("H:i e P")
    assert both.startswith("14:05 (")
    assert "the parts written e, P follow the site's own clock" in both


def test_a_format_of_only_unsupported_letters_says_so() -> None:
    assert wsh._sample("c").startswith("nothing else (the part written c")


def test_the_settings_row_carries_the_honest_example() -> None:
    row = wsh.explain("date_format", {"date_format": r"jS \of F"})
    assert row == r"jS \of F: a date reads 9th of November."
    assert wsh.explain("time_format", {"time_format": ""}) == ": a time reads 2:05 pm."
