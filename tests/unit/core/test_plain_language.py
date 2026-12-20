from quill.core.plain_language import lint_plain_language


def test_lint_plain_language_finds_controlled_vocabulary_terms() -> None:
    text = "We will utilize this path in order to commence processing."
    issues = lint_plain_language(text)
    assert [issue.suggestion for issue in issues] == ["use", "to", "start"]


def test_lint_plain_language_reports_line_and_column() -> None:
    text = "Line one.\nPlease leverage this."
    issues = lint_plain_language(text)
    leverage_issue = next(issue for issue in issues if issue.suggestion == "use")
    assert leverage_issue.line == 2
    assert leverage_issue.column == 8


def test_an_empty_vocabulary_finds_nothing() -> None:
    """#4714 row 27: {} was falsy and quietly became the built-in list."""
    assert lint_plain_language("We will utilize this.", {}) == []


def test_line_and_column_are_right_on_every_line() -> None:
    text = "utilize\n\nfirst then utilize\nlast utilize"
    issues = lint_plain_language(text, {"utilize": "use"})
    assert [(issue.line, issue.column) for issue in issues] == [(1, 1), (3, 12), (4, 6)]
