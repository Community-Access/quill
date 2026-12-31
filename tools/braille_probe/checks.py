"""Every question the probe can ask, as a fixed list of answers.

A report is only comparable with another tester's when both chose from the
same answers, so nothing here is free text. Each question has one or more
answers that count as right, answers that are neutral (not asked, not tested,
no display), and the rest are wrong in a named way.

No wx in this module: the report's Decisions block and its unit tests use it.
"""

from __future__ import annotations

from dataclasses import dataclass

NOT_ANSWERED = "Not answered"
NOT_TESTED = "Did not test"
NO_DISPLAY = "I have no braille display"
NEUTRAL = {NOT_ANSWERED, NOT_TESTED, NO_DISPLAY}

SPEECH_CHOICES = [
    NOT_ANSWERED,
    "Correct: it read what I moved to",
    "Partly correct, late, or read too much",
    "Wrong: it read something else",
    "Silent",
    NOT_TESTED,
]

BRAILLE_CHOICES = [
    NOT_ANSWERED,
    "Correct: right text, cursor in the right place",
    "Right text, but the cursor is missing or in the wrong place",
    "Stuck on old text",
    "Blank",
    "Showed something else (a name, a type, or a message)",
    "Correct only after I panned or pressed a routing key",
    NO_DISPLAY,
    NOT_TESTED,
]

AFTER_MESSAGE_CHOICES = [
    NOT_ANSWERED,
    "The message appeared, then the display returned to my line by itself",
    "The message stayed until I pressed an arrow key",
    "The message stayed until I pressed a key on the display",
    "The message stayed and nothing brought my line back",
    "The message never appeared on the display",
    NO_DISPLAY,
    NOT_TESTED,
]

GOOD_SPEECH = {SPEECH_CHOICES[1]}
GOOD_BRAILLE = {BRAILLE_CHOICES[1]}
GOOD_AFTER = {AFTER_MESSAGE_CHOICES[1]}


@dataclass(frozen=True)
class Check:
    key: str
    label: str
    choices: tuple[str, ...]
    good: frozenset[str]
    #: A question with no right answer: the report records what was chosen.
    record_only: bool = False

    @property
    def options(self) -> list[str]:
        return list(self.choices)


def _check(key: str, label: str, good: str, *bad: str, braille: bool = True) -> Check:
    tail = (NO_DISPLAY, NOT_TESTED) if braille else (NOT_TESTED,)
    return Check(key, label, (NOT_ANSWERED, good, *bad, *tail), frozenset({good}))


def _yes_no(key: str, label: str, *, braille: bool = True, partly: bool = True) -> Check:
    bad = ("No", "Partly") if partly else ("No",)
    return _check(key, label, "Yes", *bad, braille=braille)


_ALL = [
    _check(
        "cell_start",
        "Where each line starts on the display",
        "In the first cell",
        "One cell in (the second cell)",
        "Further in than that",
        "The line is blank",
    ),
    _check(
        "cursor_on_char",
        "The braille cursor is under the character the caret is on",
        "Yes, and it moves with every arrow key",
        "No: it stays at the start of the line",
        "No: it is on a different character",
        "No cursor is shown",
    ),
    _check(
        "routing",
        "A cursor routing key moves the caret to that cell",
        "Yes",
        "No: nothing happens",
        "No: the caret goes somewhere else",
        "My display has no routing keys",
    ),
    _check(
        "selection_dots",
        "Selected text is marked on the display (dots 7 and 8)",
        "Yes",
        "No: nothing marks the selection",
        "Partly: some of it is marked",
    ),
    _check(
        "last_line_blank",
        "The empty last line shows as a blank line",
        "Yes",
        "No: it shows the line above",
        "No: it shows something else",
    ),
    _yes_no("typing", "Each letter you type appears on the display as you type it"),
    _yes_no("follows_keys", "Ctrl+Home, Ctrl+End and Page Down each moved the display"),
    _check(
        "say_all",
        "During say all, the display moved along with the speech",
        "Yes",
        "No: it stayed where I started",
        "It jumped to the end only when speech stopped",
    ),
    _check(
        "refresh_place",
        "After the text refreshed, the display stayed on your line",
        "Yes",
        "No: it went blank",
        "No: it jumped to another line",
        "No: it kept the old text",
    ),
    _check(
        "heading_spoken",
        "Speech said heading and its level by itself",
        "Yes: heading and level",
        "Heading, but no level",
        "No: it read it as ordinary text",
        braille=False,
    ),
    _check(
        "heading_braille",
        "The display marked the heading",
        "Yes: a heading mark or level is shown",
        "No: it looks like ordinary text",
        "The line is blank",
    ),
    _check(
        "list_spoken",
        "Speech said the bullet or the number of each list item",
        "Yes",
        "No",
        "Only on some items",
        braille=False,
    ),
    _check(
        "link_spoken",
        "Speech said link when the caret reached the link",
        "Yes",
        "No",
        braille=False,
    ),
    _check(
        "link_braille",
        "The display marked the link",
        "Yes",
        "No: it looks like ordinary text",
        "The line is blank",
    ),
    _check(
        "link_open",
        "You could find a link and open it from the keyboard",
        "Yes, easily",
        "Yes, but it took effort",
        "No",
        braille=False,
    ),
    _check(
        "table_cell_braille",
        "After moving to a cell, the display shows that cell's text with the cursor on it",
        "Yes",
        "It shows the whole row, cursor on the cell",
        "It shows the row, cursor at the start",
        "It shows something else",
        "Blank",
    ),
    _check(
        "table_spoken",
        "The screen reader itself announced the row or column",
        "Yes",
        "No: only the cell text",
        "No: nothing was spoken",
        braille=False,
    ),
    _check(
        "attrs_braille",
        "Bold, italic and underlined words are marked on the display",
        "Yes",
        "No",
        "Only when I ask for the attribute display",
    ),
    _check(
        "attrs_speech",
        "When asked (JAWS Insert+F, NVDA NVDA+F) speech reports bold, italic and underline",
        "Yes, for the word under the caret",
        "It reports only the base font",
        "No",
        braille=False,
    ),
    _check(
        "proofread",
        "The braille file can be proofread cell for cell",
        "Yes: every cell matches the character",
        "No: the display translates or contracts it",
        "No: the line is blank",
        "No: cells are shifted or missing",
    ),
    _check(
        "large_1mb",
        "With 1 MB of text loaded, the display still follows the caret",
        "Yes, with no delay",
        "Yes, but slowly",
        "No",
    ),
    _check(
        "large_10mb",
        "With 10 MB of text loaded, the display still follows the caret",
        "Yes, with no delay",
        "Yes, but slowly",
        "No",
        "The tool stopped responding",
    ),
    _check(
        "fault_seen",
        "The first control (as the apps have it today) showed the fault",
        "No: it worked correctly",
        "Yes: the fault is there",
        braille=False,
    ),
    _check(
        "fix_works",
        "The second control (the candidate fix) worked correctly",
        "Yes, in speech and braille",
        "In speech only",
        "In braille only",
        "No",
        braille=False,
    ),
    _yes_no("left_ctrl_tab", "Ctrl+Tab took you out of the box", braille=False, partly=False),
    _yes_no("left_f6", "F6 took you out of the box", braille=False, partly=False),
    _yes_no("tab_reached", "Tab reached the field", braille=False, partly=False),
    _check(
        "short_form",
        "The display showed the short form while speech said the long form",
        "Yes: r2 c3 on the display, row 2, column 3 in speech",
        "The display showed the long form",
        "The display showed nothing",
    ),
    Check(
        "burst",
        "How the four quick messages reached the display",
        (
            NOT_ANSWERED,
            "All four, one after another",
            "Only the last one",
            "One message joining them",
            "Some but not all",
            "None",
            NO_DISPLAY,
            NOT_TESTED,
        ),
        frozenset(),
        record_only=True,
    ),
    _check(
        "repeat_shown",
        "Repeat Last Message put the message back on the display",
        "Yes, and it went away again by itself",
        "Yes, but it stayed until I pressed a key",
        "It was spoken but not shown",
        "No",
    ),
    _check(
        "stays_on_line",
        "While the message was spoken, the display stayed on your line",
        "Yes",
        "No: the message took the display",
    ),
    _check(
        "web_focus",
        "Tab put you in the page",
        "Yes",
        "No: focus skipped it",
        "Yes, but the reader said nothing",
        braille=False,
    ),
    _check(
        "web_quick_keys",
        "The reader's own quick keys worked (H heading, T table, K or Tab link)",
        "Yes, all of them",
        "Some of them",
        "No",
        braille=False,
    ),
    _check(
        "web_table",
        "In the table, Ctrl+Alt+arrows read each cell with its headers",
        "Yes",
        "Cells but no headers",
        "No",
        braille=False,
    ),
    _check(
        "web_exit",
        "F6 took you back out of the page",
        "Yes",
        "No: I was stuck in the page",
        "Only Tab got me out",
        braille=False,
    ),
    Check(
        "home_cursor",
        "After Home, where the braille cursor is",
        (
            NOT_ANSWERED,
            "On the first character of the field",
            "On the label, before the field",
            "No cursor shown",
            NO_DISPLAY,
            NOT_TESTED,
        ),
        frozenset({"On the first character of the field"}),
    ),
]

CHECKS: dict[str, Check] = {check.key: check for check in _ALL}

#: The five questions every candidate editor is asked, in this order.
EDITOR_CHECKS = ("cell_start", "cursor_on_char", "routing", "selection_dots", "last_line_blank")
#: The same without the editing-only one, for read-only boxes.
READING_CHECKS = ("cell_start", "cursor_on_char", "routing", "follows_keys")


def is_good(field: str, answer: str) -> bool | None:
    """True right, False wrong, None not yet known (neutral or record-only)."""
    if answer in NEUTRAL or not answer:
        return None
    if field == "speech":
        return answer in GOOD_SPEECH
    if field == "braille":
        return answer in GOOD_BRAILLE
    if field == "after":
        return answer in GOOD_AFTER
    check = CHECKS.get(field)
    if check is None or check.record_only:
        return None
    return answer in check.good
