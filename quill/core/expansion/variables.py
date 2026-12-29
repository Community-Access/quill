"""The Insert Variable catalogue: every piece of syntax, in plain words.

The abbreviation manager's Insert Variable menu is built from
:data:`CATALOGUE`, so nobody has to type ``${...}`` by hand (IW-TPL-6,
IW-SR-10). Each :class:`Variable` has a plain name, a sentence saying what it
does, the group it is listed under, and the questions (:class:`Part`) to ask
before it is inserted; :func:`insert_text` turns the answers into the text to
put at the caret.

The catalogue is also the checklist: a test asserts that every keyword the
template language reads has an entry here, so a new piece of syntax cannot ship
without a way to insert it.

Pure data and wx-free; the menu is the UI's job.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Part:
    """One thing to ask before inserting: a prompt, its answer's name, a default."""

    name: str
    prompt: str
    default: str = ""
    #: An answer that may be left empty.
    optional: bool = False


@dataclass(frozen=True, slots=True)
class Variable:
    #: The menu row: "Text box".
    name: str
    #: The help sentence for the row.
    description: str
    #: The submenu it is listed under.
    group: str
    #: The text inserted, with ``{part}`` for each answer.
    pattern: str
    parts: tuple[Part, ...] = ()
    #: The template keyword this inserts, for the coverage test.
    keyword: str = ""
    #: Text inserted after the caret (a section's ``${end}``), so a section is
    #: inserted open and closed with the caret inside it.
    closing: str = ""


_LABEL = Part("label", "What should the box be called?", "Name")

#: The groups, in menu order.
GROUPS: tuple[str, ...] = (
    "Questions",
    "Sections",
    "Dates and times",
    "Calculations",
    "Other entries",
    "Keys",
    "Formatting",
    "Text from elsewhere",
)

CATALOGUE: tuple[Variable, ...] = (
    Variable(
        "Text box",
        "Asks for a line of text when the entry expands.",
        "Questions",
        "${{field:{label}}}",
        (_LABEL,),
        keyword="field",
    ),
    Variable(
        "Text box with a starting value",
        "Asks for a line of text, starting with a value you choose.",
        "Questions",
        "${{field:{label}={default}}}",
        (_LABEL, Part("default", "What should it start with?")),
        keyword="field",
    ),
    Variable(
        "Text box that remembers",
        "Asks for a line of text, starting with whatever was typed there last time.",
        "Questions",
        "${{field:{label}; remember}}",
        (_LABEL,),
        keyword="field",
    ),
    Variable(
        "Box for several lines",
        "Asks for text that can run over several lines. Enter makes a new line; Tab moves on.",
        "Questions",
        "${{area:{label}}}",
        (Part("label", "What should the box be called?", "Notes"),),
        keyword="area",
    ),
    Variable(
        "Number",
        "Asks for a number, which a calculation can use.",
        "Questions",
        "${{number:{label}={default}}}",
        (
            Part("label", "What is the number called?", "Quantity"),
            Part("default", "What should it start at?", "1"),
        ),
        keyword="number",
    ),
    Variable(
        "Date",
        "Asks for a date with a date picker. The start can be a step from today, such as +7d.",
        "Questions",
        "${{datefield:{label}={default}}}",
        (
            Part("label", "What is the date called?", "Due"),
            Part("default", "Start how far from today?", "+7d", True),
        ),
        keyword="datefield",
    ),
    Variable(
        "Choose one",
        "Offers a list to choose one from; the first is chosen unless you change it.",
        "Questions",
        "${{choice:{label}|{options}}}",
        (
            Part("label", "What is the choice called?", "Tone"),
            Part("options", "What are the options? Separate them with a bar.", "Formal|Friendly"),
        ),
        keyword="choice",
    ),
    Variable(
        "Choose several",
        "Offers a list to pick several from; the picks are typed joined by a comma.",
        "Questions",
        "${{choices:{label}|{options}; join=, }}",
        (
            Part("label", "What is the list called?", "Toppings"),
            Part("options", "What are the options? Separate them with a bar.", "Cheese|Ham|Olives"),
        ),
        keyword="choices",
    ),
    Variable(
        "Optional section",
        "Text typed only when its check box is ticked in the form.",
        "Sections",
        "${{optional:{label}}}",
        (Part("label", "What should the check box say?", "Include this paragraph"),),
        keyword="optional",
        closing="${end}",
    ),
    Variable(
        "Section for one answer",
        "Text typed only when a choice has a particular answer, with other text otherwise.",
        "Sections",
        "${{if:{label}={value}}}",
        (
            Part("label", "Which choice does it depend on?", "Tone"),
            Part("value", "Which answer?", "Formal"),
        ),
        keyword="if",
        closing="${else}${end}",
    ),
    Variable(
        "Repeating rows",
        "Text the form can add again and again, such as invoice lines or attendees.",
        "Sections",
        "${{repeat:{label}}}",
        (Part("label", "What are the rows called?", "Line items"),),
        keyword="repeat",
        closing="${end}",
    ),
    Variable(
        "Today's date",
        "The long date, as December 08, 2026.",
        "Dates and times",
        "${{date}}",
        keyword="date",
    ),
    Variable(
        "Date in a format",
        "The date in a pattern you choose, such as yyyy-MM-dd or dddd d MMMM.",
        "Dates and times",
        "${{date:{format}}}",
        (Part("format", "Which pattern?", "yyyy-MM-dd"),),
        keyword="date",
    ),
    Variable(
        "Date in the Windows short or long format",
        "The date as your Windows region writes it. Answer short or long.",
        "Dates and times",
        "${{date:{format}}}",
        (Part("format", "Short or long?", "short"),),
        keyword="date",
    ),
    Variable(
        "Date before or after today",
        "A date some days, weeks, months or workdays away, such as +7d, -1m or +2 workdays.",
        "Dates and times",
        "${{date{step}}}",
        (Part("step", "How far, and which way?", "+7d"),),
        keyword="date",
    ),
    Variable(
        "Named day",
        "A day in words, such as next monday, last friday or tomorrow.",
        "Dates and times",
        "${{date:{day}}}",
        (Part("day", "Which day?", "next monday"),),
        keyword="date",
    ),
    Variable(
        "Time",
        "The time now in the plain time style (09:05 AM unless you chose another), "
        "or in a pattern such as HH:mm.",
        "Dates and times",
        "${{time{format}}}",
        (Part("format", "Which pattern? Leave empty for the plain time style.", "", True),),
        keyword="time",
    ),
    Variable(
        "Time, 12-hour",
        "The time on the 12-hour clock, such as 2:30 PM.",
        "Dates and times",
        "${{time:12-hour}}",
        keyword="time",
    ),
    Variable(
        "Time, 24-hour",
        "The time on the 24-hour clock, such as 14:30.",
        "Dates and times",
        "${{time:24-hour}}",
        keyword="time",
    ),
    Variable(
        "Time, Windows short time",
        "The time as the Windows region settings write it, such as 2:30 PM.",
        "Dates and times",
        "${{time:short}}",
        keyword="time",
    ),
    Variable(
        "Date and time",
        "Today's date and the time together.",
        "Dates and times",
        "${{datetime}}",
        keyword="datetime",
    ),
    Variable(
        "Day, month or year",
        "Just today's day of the month, this month's name, or this year.",
        "Dates and times",
        "${{{part}}}",
        (Part("part", "Day, month or year?", "year"),),
        keyword="day",
    ),
    Variable(
        "Calculation",
        "Works out a sum over number boxes, such as Quantity*Price or sum(Price).",
        "Calculations",
        "${{calc:{formula}}}",
        (Part("formula", "What should it work out?", "Quantity*Price"),),
        keyword="calc",
    ),
    Variable(
        "Another abbreviation",
        "Puts another abbreviation's text here, with its questions.",
        "Other entries",
        "${{abbr:{name}}}",
        (Part("name", "Which abbreviation? Give its trigger.", "sig"),),
        keyword="abbr",
    ),
    Variable(
        "A snippet",
        "Puts a snippet's text here, with its questions.",
        "Other entries",
        "${{snippet:{name}}}",
        (Part("name", "Which snippet? Give its trigger or name.", ""),),
        keyword="snippet",
    ),
    Variable(
        "Press a key",
        "Presses Tab, Enter, Shift+Tab or another safe key. An entry with keys is "
        "reached from Quick Insert only, and Backspace does not undo it.",
        "Keys",
        "${{key:{key}}}",
        (Part("key", "Which key?", "Tab"),),
        keyword="key",
    ),
    Variable(
        "Wait",
        "Waits a moment before typing on, for a form that is slow to move.",
        "Keys",
        "${{wait:{milliseconds}}}",
        (Part("milliseconds", "How many milliseconds?", "500"),),
        keyword="wait",
    ),
    Variable(
        "Bold",
        "Bold text where it can be pasted; plain text elsewhere.",
        "Formatting",
        "${{bold}}",
        keyword="bold",
        closing="${end}",
    ),
    Variable(
        "Italic",
        "Italic text where it can be pasted; plain text elsewhere.",
        "Formatting",
        "${{italic}}",
        keyword="italic",
        closing="${end}",
    ),
    Variable(
        "Underline",
        "Underlined text where it can be pasted; plain text elsewhere.",
        "Formatting",
        "${{underline}}",
        keyword="underline",
        closing="${end}",
    ),
    Variable(
        "Link",
        "Words that link to an address; in plain text the address follows the words.",
        "Formatting",
        "${{link:{address}}}",
        (Part("address", "Which address?", "https://"),),
        keyword="link",
        closing="${end}",
    ),
    Variable(
        "Bulleted list",
        "Each line until the end is a bullet.",
        "Formatting",
        "${{list}}\n",
        keyword="list",
        closing="\n${end}",
    ),
    Variable(
        "Numbered list",
        "Each line until the end is numbered.",
        "Formatting",
        "${{numbered list}}\n",
        keyword="numbered list",
        closing="\n${end}",
    ),
    Variable(
        "Where the cursor goes",
        "Leaves the cursor here after the text is typed.",
        "Text from elsewhere",
        "${{cursor}}",
        keyword="cursor",
    ),
    Variable(
        "The clipboard",
        "Whatever text is on the clipboard.",
        "Text from elsewhere",
        "${{clipboard}}",
        keyword="clipboard",
    ),
    Variable(
        "Your user name",
        "Your Windows user name.",
        "Text from elsewhere",
        "${{username}}",
        keyword="username",
    ),
    Variable(
        "A folder's path",
        "The real path of one of your folders, such as Downloads or Documents.",
        "Text from elsewhere",
        "${{folder:{name}}}",
        (
            Part(
                "name",
                "Which folder? Downloads, Documents, Desktop, Pictures, Music, Videos, "
                "Home or Temp.",
                "Downloads",
            ),
        ),
        keyword="folder",
    ),
    Variable(
        "Part of a pattern trigger",
        "For a pattern trigger: the text one of its bracketed parts matched.",
        "Text from elsewhere",
        "${{capture:{number}}}",
        (Part("number", "Which part? 1 is the first bracket.", "1"),),
        keyword="capture",
    ),
)


def by_group() -> list[tuple[str, list[Variable]]]:
    """The catalogue as menu sections, in :data:`GROUPS` order."""
    return [(group, [v for v in CATALOGUE if v.group == group]) for group in GROUPS]


def insert_text(variable: Variable, answers: Mapping[str, str] | None = None) -> tuple[str, str]:
    """``(before_caret, after_caret)``: what to insert, with the caret between.

    A part left unanswered takes its default; an optional part left empty
    drops its ``=`` or ``:`` with it, so "Time" with no pattern is ``${time}``.
    """
    answers = dict(answers or {})
    values: dict[str, str] = {}
    for part in variable.parts:
        value = answers.get(part.name, "").strip() or part.default
        values[part.name] = value
    text = variable.pattern.format(**values)
    for part in variable.parts:
        if part.optional and not values[part.name]:
            text = text.replace("=}", "}").replace(":}", "}")
    if variable.keyword == "time" and values.get("format"):
        text = text.replace("${time" + values["format"], "${time:" + values["format"])
    return text, variable.closing
