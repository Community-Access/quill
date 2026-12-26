"""GATE-BRAILLE-ROWS: one row, one line, line numbers first, no colour (#2589, code.md 5.4).

A braille reader has one line of cells. A row laid out in columns, a row that
wraps into a second line, or a fact carried by colour is unreadable there, so
every row the task and review windows show is held to four rules:

1. **One row is one line.** No row builder returns a line break or a tab, and
   no row is padded with runs of spaces to line anything up.
2. **A row has a length it may not pass**, so a row is a few displays long,
   never a page: :data:`MAX_ROW` cells for a list row beyond the file's own
   path, :data:`MAX_USAGE_ROW` for a Usage sentence.
3. **Line numbers lead.** Every line of code Review Changes shows starts with
   its number, so a reader jumps by number and never hunts for it at the end.
4. **Nothing relies on colour, and nothing is a column.** State is a word in
   the row ("taken", "not taken", "Rejected."), and the windows' source has no
   colour call, no styled text and no multi-column list control.

The rows: Review Changes (the file list and each change's lines), the task
window's conversation (every sentence it writes) and saved transcript, and the
Usage view. There is no Tasks list in this build; the static half fails the
day one arrives as a column control in these modules.

What this cannot prove is how a display renders them: that check is written in
``docs/qa/screen-reader-checks-2026-10.md`` for a person with a display.

Shared by QUILL and QUILL Lite: both open these same windows.
"""

from __future__ import annotations

import ast
import importlib
import inspect
import re
from typing import Any

import pytest

from quill.core.ai.change_set import ChangeSet
from quill.core.ai.code_diff import describe_file, describe_hunk, numbered_lines

#: A list row's own words, beyond the path it names: two 40-cell displays.
MAX_ROW = 80
#: A Usage sentence, with its detail: four 80-cell lines.
MAX_USAGE_ROW = 320
#: A line of a change's heading or note (not the code itself, which is the file's).
MAX_HEADING = 160

_PADDING = re.compile(r" {2,}")
_NUMBERED = re.compile(r"^\d+: \S")


def _one_line(text: str) -> bool:
    return bool(text) and "\n" not in text and "\r" not in text and "\t" not in text


def _changes() -> ChangeSet:
    changes = ChangeSet()
    old = "".join(f"    value_{n} = {n}\n" for n in range(1, 41))
    new = old.replace("value_7 = 7", "value_7 = 70").replace(
        "    value_30 = 30\n", "    if ready:\n\t\tvalue_30 = 31\n        value_x = 0\n"
    )
    changes.propose_edit("src/pkg/deeply/nested/module_name.py", old, new, "Fix the totals.")
    changes.propose_create("docs/new_notes.md", "# Notes\n\nOne line.\n", "Notes were asked for.")
    changes.propose_delete("old/unused.py", "print('x')\n", "Nothing imports it.")
    changes.propose_rename("a.py", "pkg/b.py", "It belongs in the package.")
    return changes


# -- Review Changes ----------------------------------------------------------------- #


def test_every_file_row_is_one_short_line_with_its_state_in_words() -> None:
    changes = _changes()
    states: set[str] = set()
    for accept in (True, False):
        for change in changes.files:
            change.set_all(accept)
            row = change.row_text()
            assert _one_line(row), row
            assert not _PADDING.search(row), row  # nothing is lined up in columns
            assert row.startswith(change.path + ", ")  # the name leads, then what, then state
            assert len(row) - len(change.path) <= MAX_ROW, row
            states.add(row.rsplit(", ", 1)[1])
    edit = changes.files[0]
    edit.set_all(True)
    edit.hunks[0].accepted = False
    row = edit.row_text()
    states.add(row.rsplit(", ", 1)[1])
    assert _one_line(row) and len(row) - len(edit.path) <= MAX_ROW
    # The state is a word a display shows: never a colour, a tick or a glyph.
    assert states == {"taken", "not taken", f"1 of {edit.change_count} taken"}


def test_every_line_of_code_in_a_change_starts_with_its_line_number() -> None:
    changes = _changes()
    edit = changes.files[0]
    assert len(edit.hunks) >= 2
    for index in range(len(edit.hunks)):
        said = describe_hunk(edit, index)
        assert _one_line(said.heading) and len(said.heading) <= MAX_HEADING
        assert said.heading.startswith(f"Change {index + 1} of {len(edit.hunks)}, line")
        assert said.heading.rstrip(".").endswith(("Accepted", "Rejected"))  # state, in words
        lines = said.body.split("\n")
        code = [line for line in lines if line[:1].isdigit()]
        notes = [line for line in lines if not line[:1].isdigit()]
        assert code, said.body
        for line in code:
            assert _NUMBERED.match(line), line  # the number leads
            assert "\t" not in line  # indentation is a count, never cells of blanks
            assert not line.split(": ", 1)[1].startswith(" ")
        for line in notes:  # "Now:", "Was:", "New text, 3 lines:", the reason
            assert _one_line(line) and len(line) <= MAX_HEADING, line
            assert line.endswith((":", ".")), line


def test_a_new_deleted_or_renamed_file_reads_the_same_way() -> None:
    for change in _changes().files[1:]:
        said = describe_file(change)
        assert _one_line(said.heading) and len(said.heading) <= MAX_HEADING + len(change.path)
        assert said.heading.endswith(("Accepted.", "Rejected."))
        for line in said.body.split("\n"):
            assert _one_line(line), line
            if line[:1].isdigit():
                assert _NUMBERED.match(line) or line.endswith(": blank"), line


def test_indentation_is_said_as_a_count_and_only_when_it_changes() -> None:
    lines = numbered_lines(["def f():", "    a = 1", "    b = 2", "", "	return a"], 10)
    assert lines == [
        "10: indent 0, def f():",
        "11: indent 4, a = 1",
        "12: b = 2",  # the same indent is not said again
        "13: blank",
        "14: return a",  # a tab is one indent step, and is never shown as cells
    ]
    assert all(not _PADDING.search(line) and "	" not in line for line in lines)


# -- the conversation, the saved transcript and Usage -------------------------------- #


def _conversation_sentences() -> list[str]:
    from quill.core.ai import agent_task_words as task
    from quill.core.ai import project_task_words as project
    from quill.core.ai import task_failures as failures

    out = [v for k, v in vars(task).items() if k.isupper() and isinstance(v, str)]
    out += [
        v
        for k, v in vars(project).items()
        if k.isupper() and isinstance(v, str) and "INSTRUCTION" not in k
    ]
    for code in failures.EXPLANATIONS:
        found = failures.explain("The provider's own words.", code)
        out.append(found.spoken)
        if found.is_limit:
            out += [failures.paused_sentence(found), failures.paused_status(found)]
    out += [task.status_line("copilot", task.WORKING), task.task_grant_note("Run the tests")]
    out += [task.details_line("HTTP 429: quota"), project.status_line("codex", "proj", "Working")]
    out += [project.plan_ready(3), project.turn_started(2, True), project.change_marked(2, True)]
    out += [project.file_marked("cli.py", False), project.why_sentence("cli.py", "It was wrong.")]
    out.append(
        project.turn_summary(
            3,
            status="completed",
            written=["cli.py"],
            created=["tests/test_cli.py"],
            deleted=["old.py"],
            rejected=1,
            commands=project.commands_sentence(["pytest -q: Tests: 3 passed."]),
        )
    )
    return [text for text in out if text]


def test_every_sentence_the_conversation_writes_is_one_line() -> None:
    sentences = _conversation_sentences()
    assert len(sentences) > 80
    for text in sentences:
        assert _one_line(text), text
        assert not _PADDING.search(text), text


def test_the_saved_transcript_has_no_table_and_no_column() -> None:
    from quill.core.ai.project_transcript import TurnLog, render_markdown

    turn = TurnLog(
        number=1,
        instruction="Fix the totals.",
        plan=["Read cli.py.", "Change the sum."],
        changes=["cli.py, changed, 1 change, taken"],
        commands=["pytest -q: Tests: 3 passed."],
        written=["cli.py"],
        result="Turn 1 done.",
        answer="I fixed the totals.",
    )
    text = render_markdown("proj", [turn, TurnLog(number=2, instruction="Now the docs.")])
    lines = text.split("\n")
    assert any(line.startswith("#") for line in lines)  # headings to move by, not a table
    for line in lines:
        assert "\t" not in line
        assert not line.lstrip().startswith("|"), line  # no Markdown table row
        assert not _PADDING.search(line.strip()), line


def test_every_usage_row_is_one_sentence_line() -> None:
    from quill.core.ai.chatgpt_usage import LocalCount
    from quill.core.ai.connection_choice import ConnectionFacts
    from quill.core.ai.connection_usage import RateLimitSnapshot, usage_rows
    from quill.core.ai.copilot_quota import CopilotQuota, QuotaBucket

    busy = LocalCount(
        requests_today=1234,
        requests_this_week=56789,
        input_tokens_today=1_234_567,
        output_tokens_today=7_654_321,
        input_tokens_this_week=12_345_678,
        output_tokens_this_week=87_654_321,
    )
    limits = RateLimitSnapshot(
        limit_requests=10000,
        remaining_requests=9876,
        reset_requests="1m30s",
        limit_tokens=2_000_000,
        remaining_tokens=1_999_000,
        reset_tokens="6m0s",
    )
    quota = CopilotQuota({"premium_interactions": QuotaBucket(300, 41, 86.3, "2026-11-01")})
    seen = 0
    for provider in ("openai", "anthropic", "gemini", "ollama"):
        for counted in (True, False):
            facts = ConnectionFacts(
                stored="auto",
                free_connected=True,
                chatgpt_signed_in=True,
                own_key_ready=True,
                own_key_provider=provider,
                copilot_signed_in=True,
                copilot_available=True,
                codex_available=True,
            )
            rows = usage_rows(
                facts,
                app_name="QUILL Lite",
                chatgpt_count=busy if counted else None,
                own_key_limits=limits if counted else None,
                copilot_quota=quota if counted else None,
            )
            assert {row.connection for row in rows} == {
                "free",
                "chatgpt",
                "copilot",
                "codex",
                "own_key",
            }
            for row in rows:
                text = f"{row.sentence} {row.detail}".strip()  # as the Usage list shows it
                assert _one_line(text), text
                assert not _PADDING.search(text), text
                assert len(text) <= MAX_USAGE_ROW, (len(text), text)
                assert ": " in row.sentence[:40] or ", " in row.sentence[:40]  # whose row, first
                seen += 1
    assert seen == 40


# -- the windows: no column control, no colour, no styled text ------------------------ #

#: Every module that builds a task, review, approval or usage window.
WINDOW_MODULES = (
    "quill.ui.agent_window",
    "quill.ui.agent_window_notices",
    "quill.ui.agent_window_queue",
    "quill.ui.agent_window_questions",
    "quill.ui.agent_window_insight",
    "quill.ui.agent_approval",
    "quill.ui.project_task_window",
    "quill.ui.project_review_dialog",
    "quill.ui.project_command_dialog",
    "quill.ui.hosted_ai_usage",
)
#: Controls that lay a row out in columns, or draw it themselves.
_COLUMN_CONTROLS = {
    "ListCtrl",
    "ListView",
    "DataViewCtrl",
    "DataViewListCtrl",
    "DataViewTreeCtrl",
    "Grid",
    "TreeListCtrl",
    "UltimateListCtrl",
    "VListBox",
    "HtmlListBox",
    "SimpleHtmlListBox",
}
#: Calls that make colour or text style carry something.
_COLOUR_CALLS = {
    "SetForegroundColour",
    "SetBackgroundColour",
    "SetOwnForegroundColour",
    "SetOwnBackgroundColour",
    "SetItemForegroundColour",
    "SetItemBackgroundColour",
    "SetItemTextColour",
    "SetStyle",
    "SetDefaultStyle",
    "AppendColumn",
    "InsertColumn",
    "SetTabs",
}


def _names_used(module_name: str) -> set[str]:
    tree = ast.parse(inspect.getsource(importlib.import_module(module_name)))
    used: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            used.add(node.attr)
        elif isinstance(node, ast.Name):
            used.add(node.id)
    return used


@pytest.mark.parametrize("module_name", WINDOW_MODULES)
def test_no_task_or_review_window_uses_columns_colour_or_styled_text(module_name: str) -> None:
    used = _names_used(module_name)
    assert not used & _COLUMN_CONTROLS, sorted(used & _COLUMN_CONTROLS)
    assert not used & _COLOUR_CALLS, sorted(used & _COLOUR_CALLS)
    assert "TE_RICH" not in used and "TE_RICH2" not in used  # plain text: nothing to style


def test_the_lists_in_these_windows_are_plain_single_column_lists(wx_session_app: Any) -> None:
    wx = pytest.importorskip("wx")
    from quill.ui.project_review_dialog import ProjectReviewDialog

    dialog = ProjectReviewDialog(None, _changes(), lambda _text: None)
    try:
        assert type(dialog.files) is wx.ListBox
        rows = [dialog.files.GetString(i) for i in range(dialog.files.GetCount())]
        assert rows == [change.row_text() for change in _changes().files]  # shown as built
        assert all(_one_line(row) for row in rows)
        # What a change's field shows: the file, the heading, then numbered lines.
        shown = dialog.details.GetValue().split("\n")
        assert shown[0].startswith("src/pkg/deeply/nested/module_name.py. Change 1 of ")
        assert any(_NUMBERED.match(line) for line in shown[1:])
        assert not dialog.details.GetWindowStyleFlag() & (wx.TE_RICH | wx.TE_RICH2)
    finally:
        dialog.Destroy()
