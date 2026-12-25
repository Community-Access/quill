"""Long answers (#2530): what is said when a reply arrives, and Read in QUILL.

A short reply is spoken whole. A long one is spoken as its first sentence and
one clause with its length; the whole reply stays in the transcript and is
never read out by itself. A code block says what it is and how long it is.
"""

from __future__ import annotations

import os
import stat
from datetime import datetime

from quill.core.ai.chat_navigation import first_line_sentence, number_messages, row_label
from quill.core.ai.reading_copy import (
    KEEP,
    conversation_markdown,
    is_reading_copy,
    newest_reply_offset,
    write_reading_copy,
)
from quill.core.ai.spoken_answer import (
    LONG_REPLY_WORDS,
    describe_code_blocks,
    first_sentence_and_length,
    is_long_reply,
    speakable_line,
    spoken_delivery,
)

LONG_TAIL = "word " * 100


def test_a_short_reply_is_spoken_whole() -> None:
    assert spoken_delivery("A haiku has **three** lines.") == "A haiku has three lines."
    assert not is_long_reply("A haiku has three lines.")


def test_a_reply_at_the_limit_is_still_spoken_whole() -> None:
    text = " ".join(["word"] * LONG_REPLY_WORDS)
    assert spoken_delivery(text) == text


def test_a_long_reply_is_its_first_sentence_and_its_length() -> None:
    said = spoken_delivery("The migration ran cleanly. " + LONG_TAIL)
    assert said == "The migration ran cleanly. And 100 more words."
    assert is_long_reply("The migration ran cleanly. " + LONG_TAIL)


def test_an_abbreviation_does_not_end_the_first_sentence() -> None:
    said = spoken_delivery("Use a tool, e.g. ruff, for this. " + LONG_TAIL)
    assert said.startswith("Use a tool, e.g. ruff, for this. And ")


def test_a_heading_is_spoken_with_the_sentence_under_it() -> None:
    said = spoken_delivery("# Summary\n\nThe migration ran. " + LONG_TAIL)
    assert said == "Summary. The migration ran. And 100 more words."


def test_markdown_is_heard_as_sentences_not_symbols() -> None:
    said = spoken_delivery("**Yes.** Read the [guide](https://example.com/g). " + LONG_TAIL)
    assert said.startswith("Yes. And ")
    assert "*" not in said and "http" not in said


def test_a_list_opens_with_its_first_item() -> None:
    said = spoken_delivery("- First do this.\n- Then that.\n\n" + LONG_TAIL)
    assert said.startswith("First do this. And ")


def test_a_table_row_is_read_as_a_sentence() -> None:
    said = spoken_delivery("| Name | Size |\n|---|---|\n| a.txt | 4 KB |\n\n" + LONG_TAIL)
    assert said.startswith("Name, Size.")
    assert "|" not in said


def test_one_paragraph_with_no_full_stop_is_cut_on_a_word() -> None:
    said = spoken_delivery("word " * 300)
    assert said == " ".join(["word"] * LONG_REPLY_WORDS) + ". And 240 more words."


def test_one_more_word_is_singular() -> None:
    opening = " ".join(["word"] * LONG_REPLY_WORDS) + "."
    assert spoken_delivery(opening + " last").endswith("And 1 more word.")


def test_a_code_block_says_its_language_and_its_length() -> None:
    text = "Run this:\n```python\nimport os\n\nprint(os.name)\n```\nDone."
    assert speakable_line(text) == "Run this: Code block, Python, 3 lines. Done."


def test_a_code_block_with_no_language_one_line_or_empty() -> None:
    assert describe_code_blocks("```\nrm -rf build\n```") == "Code block, 1 line."
    assert describe_code_blocks("~~~\n~~~") == "Code block, empty."
    assert describe_code_blocks("```rust\nfn main() {}\n") == "Code block, rust, 1 line."


def test_code_is_never_read_out_when_a_reply_arrives() -> None:
    code = "\n".join(f"line_{n} = {n}" for n in range(200))
    said = spoken_delivery(f"Here it is.\n```python\n{code}\n```")
    assert said == "Here it is. Code block, Python, 200 lines."
    assert "line_7" not in said


def test_first_sentence_of_one_sentence_says_nothing_about_more() -> None:
    assert first_sentence_and_length("Just this.") == "Just this."
    assert first_sentence_and_length("") == ""


# -- the messages list ------------------------------------------------------- #


def test_a_list_row_is_the_whole_message_as_words() -> None:
    message = number_messages([("AI", "# Plan\n\nFirst. " + LONG_TAIL + "\n```\nx\n```")])[0]
    label = row_label(message)
    assert label.startswith("Message 1 of 1, AI: Plan First. word word")
    assert label.endswith("Code block, 1 line.")
    assert "\n" not in label and "#" not in label


def test_hearing_only_the_first_line_of_a_message() -> None:
    message = number_messages([("You", "Hi."), ("AI", "The answer is 4. " + LONG_TAIL)])[1]
    assert first_line_sentence(message) == (
        "Message 2 of 2, AI: The answer is 4. And 100 more words."
    )


# -- Read in QUILL ----------------------------------------------------------- #

PAIRS = [
    ("You", "How do I migrate?"),
    ("AI", "# Steps\n\nDo this.\n\n## Detail\n\nMore."),
    ("You", "And then?"),
    ("AI", "Then stop."),
]


def test_the_reading_copy_has_a_heading_per_message() -> None:
    markdown = conversation_markdown(PAIRS, "Migration")
    lines = markdown.splitlines()
    assert lines[0] == "# Migration"
    headings = [line for line in lines if line.startswith("## ")]
    assert headings == [
        "## Message 1 of 4, You",
        "## Message 2 of 4, AI",
        "## Message 3 of 4, You",
        "## Message 4 of 4, AI",
    ]


def test_a_replys_own_headings_nest_under_its_message() -> None:
    markdown = conversation_markdown(PAIRS, "Migration")
    assert "### Steps" in markdown and "#### Detail" in markdown
    assert "\n# Steps" not in markdown


def test_the_caret_goes_to_the_newest_message() -> None:
    markdown = conversation_markdown(PAIRS, "Migration")
    at = newest_reply_offset(markdown)
    assert markdown[at:].startswith("## Message 4 of 4, AI")
    assert newest_reply_offset("no headings here") == 0


def test_the_copy_is_written_read_only_in_its_own_folder(tmp_path) -> None:
    folder = tmp_path / "ai-reading"
    path = write_reading_copy(
        folder, 'What: is "this"?', "# T\n", now=datetime(2026, 12, 25, 9, 5, 7)
    )
    assert path.parent == folder
    assert path.name == "What is this 2026-12-25 090507.md"
    assert path.read_text(encoding="utf-8") == "# T\n"
    assert not os.access(path, os.W_OK) or not (path.stat().st_mode & stat.S_IWRITE)
    assert is_reading_copy(path, folder)
    assert not is_reading_copy(tmp_path / "other.md", folder)
    assert not is_reading_copy(None, folder)


def test_only_the_newest_copies_are_kept(tmp_path) -> None:
    for n in range(KEEP + 5):
        write_reading_copy(tmp_path, "c", f"{n}\n", now=datetime(2026, 1, 1, 0, n // 60, n % 60))
    assert len(list(tmp_path.glob("*.md"))) <= KEEP
