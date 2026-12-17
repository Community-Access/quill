"""Only template fields, never characters in ordinary input, select the context."""

from quill.core.ai.family_prompts import fill_family_prompt
from quill.core.prompt_fill import fill_prompt


def test_selected_text_is_literal_even_when_it_documents_the_fields():
    selection = "Examples: {document}, {title}, {selection}."
    assert fill_prompt("Read {selection}", selection=selection, document="Draft", title="A") == (
        "Read " + selection
    )


def test_document_and_fallback_are_literal():
    assert (
        fill_prompt("{document}", selection="x", document="Label {title}", title="A")
        == "Label {title}"
    )
    assert fill_prompt("{document}", selection="{title}", title="A") == "{title}"


def test_family_context_cannot_request_another_field():
    assert (
        fill_family_prompt(" {context} ", context="The word {selection}", selection="A")
        == "The word {selection}"
    )


def test_repeated_adjacent_and_unknown_fields_and_backslashes():
    assert (
        fill_prompt("{selection}{title}{selection} {unknown} {context}", selection=r"\1", title="T")
        == r"\1T\1 {unknown} {context}"
    )


def test_family_substitutes_only_original_tokens():
    assert (
        fill_family_prompt(
            "{document}/{selection}/{context}/{title}",
            document="{title}",
            selection="{context}",
            context="{document}",
            title="{selection}",
        )
        == "{title}/{context}/{document}/{selection}"
    )
