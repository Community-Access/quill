"""The agent activity stream and the pending queue (#2576): pure records, no wx."""

from __future__ import annotations

from datetime import datetime

from quill.core.ai import activity_stream as streams
from quill.core.ai.activity_stream import ActivityStream, PendingQueue


def _stream() -> ActivityStream:
    return ActivityStream(clock=lambda: datetime(2026, 12, 25, 9, 30))


def _two_turns() -> ActivityStream:
    stream = _stream()
    stream.begin_turn("Add a --verbose flag.")
    stream.add_plan(["Read cli.py", "Add the flag"])
    stream.add(streams.ACTION, "Reading cli.py")
    stream.add(streams.DECISION, "Run pytest -q in proj? Allowed once.")
    stream.add(streams.CHANGED_FILE, "cli.py: 3 lines added")
    stream.add(streams.ANSWER, "I added the flag.")
    stream.add(streams.OUTCOME, "Turn 1 is done. 1 file changed.")
    stream.begin_turn("Now document it.")
    stream.add(streams.ACTION, "Reading README.md")
    return stream


def test_every_row_is_one_sentence_naming_its_turn_and_kind() -> None:
    rows = _two_turns().rows()

    assert rows[0] == "Turn 1. You asked: Add a --verbose flag."
    assert rows[1] == "Turn 1. Plan: 1. Read cli.py"
    assert rows[3] == "Turn 1. Action: Reading cli.py"
    assert rows[-1] == "Turn 2. Action: Reading README.md"
    assert all("\n" not in row for row in rows)


def test_rows_are_only_ever_appended() -> None:
    stream = _two_turns()
    before = stream.rows()

    stream.add(streams.PROBLEM, "The command failed.")

    assert stream.rows()[: len(before)] == before


def test_blank_text_records_nothing_and_an_unknown_kind_is_a_note() -> None:
    stream = _stream()

    assert stream.add(streams.ACTION, "   ") is None
    entry = stream.add("made-up", "Something happened.")

    assert entry is not None and entry.kind == streams.NOTE and entry.turn == 1


def test_latest_answer_is_found_for_the_jump() -> None:
    stream = _two_turns()

    index = stream.latest_index(streams.ANSWER)

    assert stream.rows()[index] == "Turn 1. Answer: I added the flag."
    assert _stream().latest_index(streams.ANSWER) == -1


def test_the_stream_is_a_document_with_a_heading_a_turn_and_a_part() -> None:
    text = _two_turns().render_markdown("Do a Project Task: activity")
    headings = [line for line in text.splitlines() if line.startswith("#")]

    assert headings == [
        "# Do a Project Task: activity",
        "## Turn 1",
        "### What you asked",
        "### Plan",
        "### Actions",
        "### Permission decisions",
        "### Changed files",
        "### Answer",
        "### Outcome",
        "## Turn 2",
        "### What you asked",
        "### Actions",
    ]
    assert "- 1. Read cli.py" in text and "Started at 09:30." in text
    assert "Nothing has happened" in _stream().render_markdown("T")


# -- the queue --------------------------------------------------------------------- #


def test_the_queue_never_reorders_when_a_request_is_answered() -> None:
    queue = PendingQueue()
    first = queue.add("Run pytest -q in proj?")
    second = queue.add("Review 2 changed files.")

    queue.resolve(first, "Allowed once.")
    third = queue.add("Continue after 40 steps?")

    assert queue.rows() == [
        "Answered: Run pytest -q in proj? Allowed once.",
        "Waiting for you: Review 2 changed files.",
        "Waiting for you: Continue after 40 steps?",
    ]
    assert [item.id for item in queue.items()] == [first.id, second.id, third.id]
    assert queue.waiting() == [second, third]  # answered in queue order
    assert queue.first_waiting_index() == 1


def test_stop_withdraws_every_request_in_place() -> None:
    queue = PendingQueue()
    queue.add("Run pytest -q in proj?")
    queue.add("Review 2 changed files.")

    queue.withdraw_all()

    assert queue.rows() == [
        "No longer waiting: Run pytest -q in proj?",
        "No longer waiting: Review 2 changed files.",
    ]
    assert queue.waiting() == [] and queue.first_waiting_index() == -1


def test_a_request_is_answered_once() -> None:
    queue = PendingQueue()
    item = queue.add("Run pytest -q in proj?")

    queue.resolve(item, "Not allowed.")
    queue.resolve(item, "Allowed once.")

    assert item.outcome == "Not allowed."


# -- turn status ---------------------------------------------------------------------- #


def test_status_before_anything_was_sent() -> None:
    said = streams.turn_status(_stream(), PendingQueue(), running=False)

    assert said == "No task has been started in this window."


def test_status_while_working_names_the_turn_the_time_and_the_last_step() -> None:
    said = streams.turn_status(_two_turns(), PendingQueue(), running=True, elapsed=75)

    assert said == "Working on turn 2, for 1 minute 15 seconds. Last step: Reading README.md."


def test_status_leaves_out_what_is_not_known() -> None:
    stream = _stream()
    stream.begin_turn("Do it.")

    said = streams.turn_status(stream, PendingQueue(), running=True)

    assert said == "Working on turn 1."  # no time, no step: neither is invented


def test_status_while_waiting_says_how_many_and_the_first_request() -> None:
    queue = PendingQueue()
    queue.add("Run pytest -q in proj?")
    queue.add("Review 2 changed files.")

    said = streams.turn_status(_two_turns(), queue, running=True)

    assert said == "Waiting for you. 2 requests are waiting. First: Run pytest -q in proj?"


def test_status_when_finished_and_when_failed() -> None:
    done = _stream()
    done.begin_turn("Do it.")
    done.add(streams.OUTCOME, "Turn 1 is done. 1 file changed.")
    failed = _stream()
    failed.begin_turn("Do it.")
    failed.add(streams.PROBLEM, "The task could not finish: no network.")

    assert streams.turn_status(done, PendingQueue(), running=False) == (
        "Turn 1 has ended. Turn 1 is done. 1 file changed."
    )
    assert streams.turn_status(failed, PendingQueue(), running=False) == (
        "Turn 1 stopped. The task could not finish: no network."
    )


def test_status_adds_only_the_extra_sentences_it_is_given() -> None:
    said = streams.turn_status(
        _two_turns(),
        PendingQueue(),
        running=True,
        extra=("", "Used so far: 3 steps"),
    )

    assert said.endswith("Last step: Reading README.md. Used so far: 3 steps.")
