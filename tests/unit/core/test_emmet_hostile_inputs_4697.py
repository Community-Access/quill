"""#4697 row 6: Emmet bounds nesting and treats attribute values as literal data."""

from __future__ import annotations

import pytest

from quill.core.emmet import (
    MAX_NESTING,
    EmmetSyntaxError,
    expand_html_abbreviation,
    explain_abbreviation,
)


@pytest.mark.parametrize(
    "abbreviation",
    [
        "a" + ">a" * 3000,
        "(" * 3000 + "a" + ")" * 3000,
        "div" + ">div" * MAX_NESTING,
    ],
)
def test_excessive_nesting_is_a_syntax_refusal_not_a_recursion_error(abbreviation: str) -> None:
    with pytest.raises(EmmetSyntaxError, match="levels deep"):
        expand_html_abbreviation(abbreviation)
    with pytest.raises(EmmetSyntaxError, match="levels deep"):
        explain_abbreviation(abbreviation)


def test_nesting_up_to_the_limit_still_expands() -> None:
    html = expand_html_abbreviation("div" + ">div" * (MAX_NESTING - 1))
    assert html.count("<div>") == MAX_NESTING


def test_attribute_value_is_escaped_as_literal_data() -> None:
    html = expand_html_abbreviation('a[data-x=a"b<c]')
    assert 'data-x="a&quot;b&lt;c"' in html
    assert "<c" not in html


def test_quoted_attribute_value_with_markup_cannot_open_a_tag() -> None:
    html = expand_html_abbreviation("img[alt='<script>x</script>']")
    assert "<script>" not in html
    assert 'alt="&lt;script&gt;x&lt;/script&gt;"' in html


def test_canned_snippets_still_expand() -> None:
    assert expand_html_abbreviation("!").startswith("<!DOCTYPE html>")
    assert "snippet" in explain_abbreviation("skiplink")
