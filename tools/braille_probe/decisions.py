"""From answers to verdicts: the Decisions block at the end of every report.

Each open concern in ``braille.md`` (its S, D, N and E numbers, and the
Phase 3 items) is a row here: the claim, the steps that decide it, and how.
``decide`` turns one report's answers into a verdict per concern, so two
testers' reports can be laid side by side.

No wx here. ``python decisions.py --markdown`` prints the concern-to-step map
that braille.md carries, so the table there is generated, not retyped.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from typing import Any

from checks import EDITOR_CHECKS, NEUTRAL, READING_CHECKS, is_good

CONFIRMED = "confirmed"
REFUTED = "refuted"
NOT_DECIDED = "not decided"
RECORDED = "recorded"

#: all_good: the claim holds when every answer is right; one wrong answer refutes it.
#: fault:    the claim is that something is broken; one wrong answer confirms it.
#: record:   no right answer; the verdict is the answer itself.
ALL_GOOD, FAULT, RECORD = "all_good", "fault", "record"


@dataclass(frozen=True)
class Concern:
    id: str
    claim: str
    needs: tuple[tuple[str, str], ...]  # (step id, field): speech, braille, after or a check key
    rule: str = ALL_GOOD
    readers: tuple[str, ...] = ()  # empty: any reader
    dpi: str = ""  # only decided when the probe ran in this DPI mode
    note: str = ""


@dataclass
class Verdict:
    concern: Concern
    verdict: str
    detail: str = ""
    evidence: list[str] = field(default_factory=list)


def _editor(step: str) -> tuple[tuple[str, str], ...]:
    return ((step, "braille"), *((step, key) for key in EDITOR_CHECKS))


def _reading(step: str, *more: str) -> tuple[tuple[str, str], ...]:
    return ((step, "braille"), *((step, key) for key in (*READING_CHECKS, *more)))


_BISECT = {
    "B01": "a bare RICHEDIT50W box, nothing of QUILL's around it",
    "B02": "the same with an accessibility object that answers only its name",
    "B03": "the same with an accessibility object that answers role, state and value",
    "B04": "the same inside QUILL's window nesting (notebook, panel, splitter)",
    "B05": "the same with QUILL's styles: selection always shown, no border, wrapped",
    "B06": "the same with QUILL's styles, not wrapped",
    "B07": "the same with its text passed at construction",
    "B08": "the same with system-edit emulation on",
    "B09": "the same with selection-change events on and a focus event sent by hand",
    "B10": "the same, read-only",
    "B11": "the same with a name set for screen readers",
}

_SURFACES = {
    "rich50": ("today's RICHEDIT50W editor", "Q01", "K11", "K15", "K21", "K31"),
    "rich20": ("RichEdit 2.0", "Q07", "K12", "K16", "K22", "K32"),
    "wxplain": ("the toolkit's plain edit box", "K01", "K13", "K17", "K23", "K33"),
    "rawedit": ("a raw Windows edit box", "K02", "K14", "K18", "K24", "K34"),
}

_FAULTS = {
    "Z01": ("Q23", "the time slider reads a time, not a percentage"),
    "Z02": ("C05", "progress reaches the braille display"),
    "Z03": ("T09", "the decimal number box accepts typing after Home"),
    "Z04": ("L02", "choosing rows with Ctrl+Space gives feedback"),
    "Z05": ("M11, Q05", "a box where Tab types a tab can be left"),
    "Z06": ("T02", "a read-only single-line field is reached by Tab"),
    "Z07": ("M14, M15", "Page Down in a long read-only box is spoken"),
}


def _build() -> list[Concern]:
    c: list[Concern] = []
    add = c.append
    add(Concern("S1", "A plain edit box is right in braille (the baseline)", _reading("M02")))
    add(
        Concern(
            "S2",
            "RICHEDIT50W boxes are blank or wrong in braille",
            (("M04", "braille"), ("Q01", "braille"), ("Q11", "braille")),
            rule=FAULT,
        )
    )
    add(
        Concern(
            "D1",
            "The JAWS settings name for this tool is known",
            (("setup", "JAWS settings name"),),
            rule=RECORD,
            readers=("JAWS",),
            note="Typed on the setup page after JAWS Key+Q.",
        )
    )
    for mode, label in (("unaware", "off"), ("system", "system-wide")):
        add(
            Concern(
                f"D2-{mode}",
                f"With DPI awareness {label}, RICHEDIT50W brailles",
                (("B01", "braille"), ("Q01", "braille")),
                dpi=mode,
                note="Run the decision set again after choosing this DPI mode on the setup page.",
            )
        )
    add(Concern("D4", "RichEdit 2.0 brailles natively, editable and read-only",
                (*_editor("Q07"), ("Q08", "braille"))))  # fmt: skip
    for step, what in _BISECT.items():
        add(Concern(f"D5-{step}", f"Braille is right in {what}", ((step, "braille"),)))
    add(Concern("E-A", "Today's RICHEDIT50W editor is right in braille", _editor("Q01")))
    add(Concern("E-B", "RichEdit 2.0 is right as an editor", _editor("Q07")))
    add(Concern("E-C-wx", "The toolkit's plain edit box is right as an editor", _editor("K01")))
    add(Concern("E-C-raw", "A raw Windows edit box is right as an editor", _editor("K02")))
    add(
        Concern(
            "E-C-M16",
            "A selection is marked with dots 7 and 8 in a plain box",
            (("K01", "selection_dots"), ("K02", "selection_dots"), ("M16", "braille")),
        )
    )
    add(
        Concern(
            "E-C-999",
            "Text starts in the first cell in a plain box, with and without a border",
            tuple((step, "cell_start") for step in ("K01", "K02", "K03", "K04")),
            note="If K01 or K03 is wrong and K02 and K04 are right, host the raw box.",
        )
    )
    for kind, (title, basic, quill, flash, brf, large) in _SURFACES.items():
        add(Concern(f"S11-message-{kind}", f"A QUILL message reaches the display and leaves "
                    f"by itself in {title}", ((quill, "after"),)))  # fmt: skip
        add(Concern(f"S11-cursor-{kind}", f"The braille cursor tracks the caret inside the "
                    f"line in {title}", ((basic, "cursor_on_char"),)))  # fmt: skip
        add(Concern(f"N5-{kind}", f"A JAWS flash message shows and leaves by itself over {title}",
                    ((flash, "after"),), readers=("JAWS",)))  # fmt: skip
        add(Concern(f"BRF-{kind}", f"A braille file can be proofread in {title}",
                    ((brf, "braille"), (brf, "proofread"))))  # fmt: skip
        add(Concern(f"LARGE-{kind}", f"Large files still follow the caret in {title}",
                    ((large, "large_1mb"), (large, "large_10mb"))))  # fmt: skip
    add(Concern("N1", "A plain reading box filled after creation with more than 64 KB is right",
                _reading("R06")))  # fmt: skip
    add(Concern("N1-swap", "Long text passed at construction is silently built as a rich "
                "box and is wrong in braille", (("R07", "braille"),), rule=FAULT))  # fmt: skip
    add(Concern("N3", "Links can be found and opened beside a plain reading box",
                (("R01", "link_open"),)))  # fmt: skip
    add(Concern("N5-list", "A JAWS flash message shows and leaves by itself over a list",
                (("X06", "after"),), readers=("JAWS",)))  # fmt: skip
    add(Concern("N5-burst", "How a burst of four messages reaches the display",
                (("X02", "burst"),), rule=RECORD))  # fmt: skip
    add(Concern("N5-warning", "A warning message shows and leaves by itself", (("X03", "after"),)))
    add(Concern("N6", "A speech-only message leaves the display on the line",
                (("X05", "stays_on_line"),)))  # fmt: skip
    add(Concern("N7", "A message can carry a short braille form", (("X01", "short_form"),)))
    add(Concern("N8", "Repeat Last Message puts the message back on the display",
                (("X04", "repeat_shown"),)))  # fmt: skip
    for step, (old, what) in _FAULTS.items():
        add(Concern(f"N10-{step}-fault", f"Today's control is at fault ({old}): not true that "
                    f"{what}", ((step, "fault_seen"),), rule=FAULT))  # fmt: skip
        add(Concern(f"N10-{step}-fix", f"With the candidate fix, {what}", ((step, "fix_works"),)))
    add(Concern("N10-D01", "Text replaced while reading keeps the place in a plain box",
                (("D01", "braille"),)))  # fmt: skip
    add(Concern("N10-D02", "Text replaced while reading keeps the place in a rich box",
                (("D02", "braille"),)))  # fmt: skip
    add(Concern("N10-M19", "Say all moves the display in a plain box", (("M19", "braille"),)))
    add(Concern("N10-M18", "Formatting is reported in a formatted rich box", (("M18", "speech"),)))
    add(Concern("N10-M02", "Ctrl+Home and Ctrl+End are both spoken", (("M02", "speech"),)))
    add(Concern("S9", "Where Home leaves the braille cursor in a single-line field",
                (("T10", "braille"),), rule=RECORD))  # fmt: skip
    add(Concern("P3-heading-50", "Real heading styles are announced and brailled by the reader "
                "(RICHEDIT50W)", (("H01", "heading_spoken"), ("H01", "heading_braille"))))  # fmt: skip
    add(Concern("P3-heading-bold", "Headings that are only bold and large are announced "
                "(expected: they are not)", (("H02", "heading_spoken"),), rule=RECORD))  # fmt: skip
    add(Concern("P3-heading-20", "Real heading styles are announced and brailled by the reader "
                "(RichEdit 2.0)", (("H03", "heading_spoken"), ("H03", "heading_braille"))))  # fmt: skip
    for step, where in (("H04", "RICHEDIT50W"), ("H05", "RichEdit 2.0")):
        add(Concern(f"P3-list-link-{step}", f"Real lists and links are announced and brailled "
                    f"({where})", ((step, "list_spoken"), (step, "link_spoken"),
                                   (step, "link_braille"))))  # fmt: skip
    add(Concern("P3-table-cell", "Moving the caret into a table cell puts that cell on the "
                "display", (("H06", "table_cell_braille"),)))  # fmt: skip
    add(Concern("P3-markdown-wx", "Headings, lists and a table as Markdown text are readable "
                "(toolkit plain box)", (("H07", "braille"), ("H07", "table_cell_braille"))))  # fmt: skip
    add(Concern("P3-markdown-raw", "Headings, lists and a table as Markdown text are readable "
                "(raw edit box)", (("H08", "braille"), ("H08", "table_cell_braille"))))  # fmt: skip
    add(Concern("P3-table-edges", "Entering table and Out of table are spoken and leave the "
                "display on the line", (("H09", "speech"), ("H09", "stays_on_line"))))  # fmt: skip
    for step, where in (("H10", "RICHEDIT50W"), ("H11", "RichEdit 2.0")):
        add(Concern(f"P3-attributes-{step}", f"Bold, italic and underline are marked by the "
                    f"reader ({where})", ((step, "attrs_braille"), (step, "attrs_speech"))))  # fmt: skip
    for old, new, what in (
        ("P01", "P02", "Extend Selection Mode"),
        ("P03", "P04", "the word-prediction list"),
        ("P05", "P06", "a Reveal Codes view"),
    ):
        add(Concern(f"P3-{old}", f"{what}, message only (as today), is right in braille",
                    ((old, "braille"),)))  # fmt: skip
        add(Concern(f"P3-{new}", f"{what}, moving the real caret or focus, is right in braille",
                    ((new, "braille"),)))  # fmt: skip
    for step, what, more in (
        ("R01", "a plain box with structure as text and an Open link list", ("link_open",)),
        ("R02", "a read-only RichEdit 2.0 box with real headings and a link",
         ("heading_spoken", "link_spoken")),
        ("R03", "a read-only RICHEDIT50W box with real headings and a link",
         ("heading_spoken", "link_spoken")),
        ("R05", "a list with one row for each line", ()),
    ):  # fmt: skip
        add(Concern(f"RO-{step}", f"Read-only content with structure is right in {what}",
                    ((step, "braille"), (step, "follows_keys"), (step, "refresh_place"),
                     *((step, key) for key in more))))  # fmt: skip
    add(Concern("RO-R04", "Read-only content with structure is right in a web view",
                (("R04", "braille"), ("R04", "web_focus"), ("R04", "web_quick_keys"),
                 ("R04", "web_table"), ("R04", "web_exit"))))  # fmt: skip
    return c


CONCERNS: list[Concern] = _build()

#: Concerns in braille.md that no probe step can decide, and where they go.
NOT_IN_PROBE = [
    ("D3", "A control app (Paperback) on the same machine", "Install it and read a book."),
    ("D6", "The summer testers run the same steps", "Send them the decision set."),
    ("D7", "Report to Vispero", "Send the reports once two testers agree."),
    ("N2", "Sweep of hand-built read-only rich boxes", "A code audit, then the gate (N4)."),
    ("N9", "The truth pass on docs and labels", "A documentation change."),
    ("N11", "The surface diagnostic says what it is", "Tested in the apps once built."),
    ("N12", "Braille rows in the QA record", "A documentation change."),
    ("E-perf", "The 50 MB performance gate", "GATE-PERF in the repository, not a person."),
    ("P3-apps", "Table arrows and Extend Selection in the real editors",
     "Re-run in QUILL and QUILL Lite after the winning surface lands."),
]  # fmt: skip


def _answer(results: dict[str, Any], setup: dict[str, str], step: str, name: str) -> str:
    if step == "setup":
        return (setup.get(name) or "").strip()
    result = results.get(step)
    if result is None:
        return ""
    if isinstance(result, dict):
        if name in ("speech", "braille", "after"):
            return result.get(name, "") or ""
        return (result.get("checks") or {}).get(name, "") or ""
    if name in ("speech", "braille", "after"):
        return getattr(result, name, "") or ""
    return (getattr(result, "checks", None) or {}).get(name, "") or ""


def decide(
    results: dict[str, Any],
    setup: dict[str, str],
    env: dict[str, Any],
    shown: set[str] | None = None,
) -> list[Verdict]:
    """One verdict per concern that applies to this run.

    *shown* is the set of step IDs in the chosen test set; a concern none of
    whose steps were shown is left out, so a short set gives a short block.
    """
    reader = setup.get("Screen reader", "")
    mode = str(env.get("dpi_mode", ""))
    out: list[Verdict] = []
    for concern in CONCERNS:
        if concern.readers and reader not in concern.readers:
            continue
        steps = {step for step, _ in concern.needs if step != "setup"}
        if shown is not None and steps and not steps & shown:
            continue
        if concern.dpi and concern.dpi != mode:
            continue
        answers = [(step, name, _answer(results, setup, step, name)) for step, name in concern.needs]
        evidence = [f"{step} {name}: {answer or 'Not answered'}" for step, name, answer in answers]
        missing = [
            f"{step} ({name})" for step, name, answer in answers if not answer or answer in NEUTRAL
        ]
        if concern.rule == RECORD:
            given = [answer for _, _, answer in answers if answer and answer not in NEUTRAL]
            if given:
                out.append(Verdict(concern, RECORDED, "; ".join(given), evidence))
            else:
                out.append(Verdict(concern, NOT_DECIDED, "missing " + ", ".join(missing), evidence))
            continue
        graded = [(step, name, is_good(name, answer)) for step, name, answer in answers]
        wrong = [f"{step} ({name})" for step, name, good in graded if good is False]
        if concern.rule == FAULT:
            if wrong:
                out.append(Verdict(concern, CONFIRMED, "wrong in " + ", ".join(wrong), evidence))
            elif missing:
                out.append(Verdict(concern, NOT_DECIDED, "missing " + ", ".join(missing), evidence))
            else:
                out.append(Verdict(concern, REFUTED, "every step was right", evidence))
            continue
        if wrong:
            out.append(Verdict(concern, REFUTED, "wrong in " + ", ".join(wrong), evidence))
        elif missing:
            out.append(Verdict(concern, NOT_DECIDED, "missing " + ", ".join(missing), evidence))
        else:
            out.append(Verdict(concern, CONFIRMED, "every step was right", evidence))
    return out


def editor_choice(verdicts: list[Verdict]) -> str:
    """The first editor option, in braille.md's order of preference, that held."""
    by_id = {verdict.concern.id: verdict.verdict for verdict in verdicts}
    order = (
        ("E-A", "E-A: keep RICHEDIT50W; it was right in this run"),
        ("E-B", "E-B: RichEdit 2.0 as the rich surface"),
        ("E-C-wx", "E-C: the toolkit's plain edit box"),
        ("E-C-raw", "E-C: a raw Windows edit box"),
    )
    held = [text for key, text in order if by_id.get(key) == CONFIRMED]
    open_ = [key for key, _ in order if by_id.get(key) == NOT_DECIDED]
    if held:
        also = f" Also right: {'; '.join(held[1:])}." if len(held) > 1 else ""
        return f"{held[0]}.{also}"
    if open_:
        return "Not decided: " + ", ".join(open_) + " still need answers."
    if not any(key in by_id for key, _ in order):
        return "Not asked in this test set."
    return "No candidate editor was right in every check in this run."


def decisions_lines(
    results: dict[str, Any],
    setup: dict[str, str],
    env: dict[str, Any],
    shown: set[str] | None = None,
) -> list[str]:
    verdicts = decide(results, setup, env, shown)
    out = ["DECISIONS (worked out from the answers above)"]
    if not verdicts:
        return [*out, "  No concern is decided by the steps in this test set."]
    counts: dict[str, int] = {}
    for verdict in verdicts:
        counts[verdict.verdict] = counts.get(verdict.verdict, 0) + 1
    out.append("  " + ", ".join(f"{count} {name}" for name, count in sorted(counts.items())) + ".")
    out.append(f"  Editor surface: {editor_choice(verdicts)}")
    out.append("")
    for verdict in verdicts:
        concern = verdict.concern
        out.append(f"  {concern.id}: {concern.claim}")
        out.append(f"    Verdict: {verdict.verdict.upper()} ({verdict.detail})")
        out.append("    From: " + "; ".join(verdict.evidence))
        if concern.note and verdict.verdict == NOT_DECIDED:
            out.append(f"    Note: {concern.note}")
    return out


def markdown() -> str:
    """The concern-to-step map, as the table braille.md carries."""
    rows = ["| Concern | Claim | Steps | Reader | Outcome |", "|---|---|---|---|---|"]
    for concern in CONCERNS:
        steps: list[str] = []
        for step, _ in concern.needs:
            label = "setup page" if step == "setup" else step
            if label not in steps:
                steps.append(label)
        reader = ", ".join(concern.readers) or "JAWS and NVDA"
        if concern.dpi:
            reader += f"; DPI mode {concern.dpi}"
        rows.append(f"| {concern.id} | {concern.claim} | {', '.join(steps)} | {reader} | |")
    rows.append("")
    rows.append("Cannot be tested in the probe:")
    rows.append("")
    rows.append("| Concern | What | Where it is tested instead |")
    rows.append("|---|---|---|")
    for key, what, where in NOT_IN_PROBE:
        rows.append(f"| {key} | {what} | {where} |")
    return "\n".join(rows)


if __name__ == "__main__":
    if "--markdown" in sys.argv:
        sys.stdout.reconfigure(encoding="utf-8")
        print(markdown())
