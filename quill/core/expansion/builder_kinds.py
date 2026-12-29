"""The kinds of piece the Template Builder offers, and the simplest of their steps.

The shapes every step is made of (:class:`Ask`, :class:`StepForm`), the list
the builder offers when adding (:data:`KIND_CHOICES`), each step's window title
(:data:`TITLES`), and the steps that ask only a word or two -- an optional
section, repeated rows, another entry, keys, formatting, something from
elsewhere and raw code. The steps with real choices to make (a question, a
date, a section that depends on an answer, a calculation) are
:mod:`.builder_steps`.

Pure and wx-free.
"""

from __future__ import annotations

import datetime
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from quill.core.expansion import dates

Answers = Mapping[str, str]
Options = tuple[tuple[str, str], ...]


@dataclass(frozen=True, slots=True)
class Ask:
    """One question in a step.

    *control* is ``text``, ``lines`` (several lines), ``choice`` (pick one of
    *options*), ``combo`` (type, or pick one of *options*), ``check``,
    ``number`` (from *minimum* to *maximum*) or ``note`` (words to read, no
    answer). *shown* says when it is asked, from the other answers;
    *options_for* replaces *options* from the other answers.
    """

    name: str
    label: str
    control: str
    help: str
    options: Options = ()
    minimum: int = 0
    maximum: int = 0
    shown: Callable[[Answers], bool] | None = None
    options_for: Callable[[Answers], Options] | None = None

    def is_shown(self, answers: Answers) -> bool:
        return self.shown is None or self.shown(answers)

    def choices(self, answers: Answers) -> Options:
        return self.options_for(answers) if self.options_for is not None else self.options


@dataclass(frozen=True, slots=True)
class StepForm:
    kind: str
    #: The step's window title.
    title: str
    #: One or two sentences read at the top of the step.
    intro: str
    asks: tuple[Ask, ...] = field(default_factory=tuple)


@dataclass(frozen=True, slots=True)
class KindChoice:
    key: str
    name: str
    description: str
    example: str


@dataclass(frozen=True, slots=True)
class Question:
    """A question already in the template, for a step that refers to one."""

    label: str
    style: str
    choices: tuple[str, ...] = ()


#: What the builder offers when adding, in the order it offers them.
KIND_CHOICES: tuple[KindChoice, ...] = (
    KindChoice(
        "question",
        "A question to answer",
        "Inkwell asks you before it types, such as a customer's name.",
        "Dear [Question: Name], becomes Dear Ana, when you answer Ana.",
    ),
    KindChoice(
        "when",
        "Today's date or the time",
        "The date or time when it is typed, or a day worked out from today.",
        "Due [Date, 7 days from today] becomes Due {week}.",
    ),
    KindChoice(
        "optional",
        "An optional section",
        "Text typed only when you check its box in the form.",
        "A refund paragraph you include only when a refund was given.",
    ),
    KindChoice(
        "if",
        "A section that depends on an answer",
        "Text typed only for one answer, with other text otherwise.",
        "Dear Sir when the tone is Formal; Hi there otherwise.",
    ),
    KindChoice(
        "calc",
        "A calculation",
        "Works out a number from earlier answers, such as quantity times price.",
        "Quantity 3 and Price 2.50 give 7.50.",
    ),
    KindChoice(
        "repeat",
        "Repeated rows",
        "A block the form can add again and again, such as the lines of an invoice.",
        "One line for each item ordered, each with its own answers.",
    ),
    KindChoice(
        "nested",
        "Another abbreviation or snippet",
        "Puts in another entry's text, with its questions.",
        "Your signature, kept in one abbreviation and used in many.",
    ),
    KindChoice(
        "key",
        "Keys to press",
        "Presses Tab, Shift+Tab, Enter or another safe key, to fill a form. "
        "An entry that presses keys is used from Quick Insert only.",
        "A name, Tab, an address: two boxes of a web form filled at once.",
    ),
    KindChoice(
        "format",
        "Formatting",
        "Bold, italic, underline, a link or a list, where the program can take it.",
        "Please note in bold, then the rest in plain text.",
    ),
    KindChoice(
        "special",
        "Something from elsewhere",
        "Where the cursor goes afterwards, the clipboard, or your user name.",
        "The cursor left between the greeting and the signature.",
    ),
)

#: Each step's window title, by kind.
TITLES: dict[str, str] = {
    "question": "Question to Ask",
    "when": "Date or Time",
    "optional": "Optional Section",
    "if": "Section That Depends on an Answer",
    "calc": "Calculation",
    "repeat": "Repeated Rows",
    "nested": "Another Abbreviation or Snippet",
    "key": "Keys to Press",
    "format": "Formatting",
    "special": "Something From Elsewhere",
    "code": "Template Code",
}

#: The keys offered, all of them safe (:mod:`.keys`).
KEY_CHOICES: tuple[str, ...] = (
    "Tab",
    "Shift+Tab",
    "Enter",
    "Shift+Enter",
    "Escape",
    "Space",
    "Backspace",
    "Delete",
    "Up",
    "Down",
    "Left",
    "Right",
    "Home",
    "End",
    "Page Up",
    "Page Down",
    "Ctrl+Home",
    "Ctrl+End",
)

_KEYS_NOTE = (
    "An entry that presses keys is used from Quick Insert only: typing its "
    "abbreviation does nothing, so Enter can never send a form by surprise, and "
    "Backspace does not take it back. Only safe keys are offered."
)


def _example_now(now: datetime.datetime | None) -> datetime.datetime:
    return now or datetime.datetime.now()


def kind_example(choice: KindChoice, now: datetime.datetime | None = None) -> str:
    """The example sentence for a kind, with any real date written out."""
    moment = _example_now(now)
    week = dates.render_token("date", "+7d", moment)
    return choice.example.replace("{week}", week)


def _is(name: str, *values: str) -> Callable[[Answers], bool]:
    return lambda answers: answers.get(name, "") in values


def _simple_form(kind: str) -> StepForm:  # noqa: PLR0911 - one branch per kind
    if kind == "optional":
        return StepForm(
            kind,
            TITLES[kind],
            "Name the check box the form shows. Text you type inside the section is "
            "used only when it is checked.",
            (
                Ask("label", "&Check box says:", "text", "Such as Include the refund paragraph."),
                Ask("checked", "Checked at &first", "check", "Whether the box starts checked."),
            ),
        )
    if kind == "repeat":
        return StepForm(
            kind,
            TITLES[kind],
            "Name the rows. Questions you put inside are asked once for each row, and "
            "the form has an Add another button.",
            (
                Ask("label", "&Rows are called:", "text", "Such as Line items or Attendees."),
                Ask(
                    "rows",
                    "Rows to &start with:",
                    "number",
                    "How many rows the form shows at first.",
                    minimum=1,
                    maximum=50,
                ),
            ),
        )
    if kind == "nested":
        return StepForm(
            kind,
            TITLES[kind],
            "Name another entry. Its text, and its questions, go in here.",
            (
                Ask(
                    "style",
                    "&Put in:",
                    "choice",
                    "An abbreviation, by its trigger, or a snippet.",
                    (("abbr", "Another abbreviation"), ("snippet", "A snippet")),
                ),
                Ask("value", "&Trigger or name:", "text", "Such as sig for a signature."),
            ),
        )
    if kind == "key":
        return StepForm(
            kind,
            TITLES[kind],
            "Choose a key to press, or a moment to wait for a slow form.",
            (
                Ask("note", "", "note", _KEYS_NOTE),
                Ask(
                    "style",
                    "&Do:",
                    "choice",
                    "Press a key, or wait.",
                    (("key", "Press a key"), ("wait", "Wait a moment")),
                ),
                Ask(
                    "key",
                    "&Key:",
                    "choice",
                    "Tab and Shift+Tab move between boxes; Enter can send a form.",
                    tuple((k, k) for k in KEY_CHOICES),
                    shown=_is("style", "key"),
                ),
                Ask(
                    "wait",
                    "&Milliseconds:",
                    "number",
                    "A thousand milliseconds is one second; the longest wait is five seconds.",
                    minimum=50,
                    maximum=5000,
                    shown=_is("style", "wait"),
                ),
            ),
        )
    if kind == "format":
        return StepForm(
            kind,
            TITLES[kind],
            "Choose the formatting. Text you type inside it is formatted; where a "
            "program cannot take formatting, the words are typed plainly.",
            (
                Ask(
                    "style",
                    "&Formatting:",
                    "choice",
                    "A link keeps its address after its words where formatting cannot go.",
                    (
                        ("bold", "Bold"),
                        ("italic", "Italic"),
                        ("underline", "Underline"),
                        ("link", "A link"),
                        ("list", "A bulleted list, one line for each bullet"),
                        ("numbered list", "A numbered list, one line for each item"),
                    ),
                ),
                Ask(
                    "value",
                    "&Address:",
                    "text",
                    "The web or mail address, such as https://example.org.",
                    shown=_is("style", "link"),
                ),
            ),
        )
    if kind == "special":
        return StepForm(
            kind,
            TITLES[kind],
            "Choose what goes here when the entry is used.",
            (
                Ask(
                    "style",
                    "&Put in:",
                    "choice",
                    "The cursor is left here after typing; the clipboard and your user "
                    "name are read when the entry is used.",
                    (
                        ("cursor", "Where the cursor goes after typing"),
                        ("clipboard", "The text on the clipboard"),
                        ("username", "Your Windows user name"),
                    ),
                ),
            ),
        )
    return StepForm(
        "code",
        TITLES["code"],
        "This piece is written in template code the builder does not have a step for.",
        (Ask("raw", "&Code:", "text", "The piece exactly as the template has it."),),
    )


__all__ = [
    "KEY_CHOICES",
    "KIND_CHOICES",
    "TITLES",
    "Answers",
    "Ask",
    "KindChoice",
    "Options",
    "Question",
    "StepForm",
    "kind_example",
]
