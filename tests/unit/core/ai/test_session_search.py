"""Find in all saved conversations (#2535): the search, over synthetic stores."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from quill.core.ai import sessions as store
from quill.core.ai.session_search import (
    KEEP_SECONDS,
    MAX_HITS,
    ResultCache,
    SearchResult,
    hit_sentence,
    open_on_branch,
    progress_sentence,
    query_terms,
    result_sentence,
    said_when,
    search_sessions,
)


def _saved(directory: Path, title: str, *exchanges: tuple[str, str]) -> store.WritingSession:
    session = None
    for question, answer in exchanges:
        session = store.record_exchange(session, question, answer, directory=directory)
    assert session is not None
    session = store.WritingSession(
        session.session_id,
        title,
        session.created_at,
        session.updated_at,
        session.turns,
        session.current_turn_id,
    )
    store.save_session(session, directory=directory)
    return session


def test_query_words_and_quoted_phrases() -> None:
    assert query_terms('  Regex "look behind"  REGEX ') == ("look behind", "regex")
    assert query_terms("") == ()
    assert query_terms('"unclosed quote') == ("unclosed", "quote")


def test_every_word_must_be_in_the_message_in_any_order(tmp_path: Path) -> None:
    _saved(
        tmp_path,
        "Build",
        ("How do I run it?", "The database migration ran before the build finished."),
        ("And the regex?", "Use a look behind for that."),
    )
    result = search_sessions(tmp_path, "MIGRATION database")
    assert [hit.title for hit in result.hits] == ["Build"]
    assert result.hits[0].role == store.ROLE_ASSISTANT
    assert "database migration ran" in result.hits[0].snippet
    assert search_sessions(tmp_path, "migration regex").hits == ()  # not in one message
    assert len(search_sessions(tmp_path, '"look behind"').hits) == 1
    assert search_sessions(tmp_path, '"behind look"').hits == ()


def test_every_branch_is_searched_not_only_the_one_in_use(tmp_path: Path) -> None:
    session = _saved(tmp_path, "Plan", ("First question", "First answer"))
    root_answer = session.current_turn_id
    assert root_answer is not None
    session = store.record_exchange(
        session, "Try plan A", "Plan A uses sqlite.", directory=tmp_path
    )
    assert session is not None
    session = store.branch_from(session, root_answer)
    session = store.record_exchange(
        session, "Try plan B", "Plan B uses postgres.", directory=tmp_path
    )
    assert session is not None
    # The conversation is now on branch B; branch A is off the current path.
    assert all("sqlite" not in turn.text for turn in store.current_path(session))

    result = search_sessions(tmp_path, "sqlite")
    assert len(result.hits) == 1 and "sqlite" in result.hits[0].snippet

    opened = open_on_branch(session, result.hits[0].turn_id)
    assert opened is not None
    on_branch, index = opened
    shown = [turn.text for turn in store.current_path(on_branch)]
    assert shown == ["First question", "First answer", "Try plan A", "Plan A uses sqlite."]
    assert index == 3
    # A match on the branch in use keeps that branch.
    hit_b = search_sessions(tmp_path, "postgres").hits[0]
    kept = open_on_branch(session, hit_b.turn_id)
    assert kept is not None and kept[0].current_turn_id == session.current_turn_id
    assert open_on_branch(session, "no-such-turn") is None


def test_a_match_in_the_middle_of_a_branch_opens_the_whole_branch(tmp_path: Path) -> None:
    session = _saved(tmp_path, "Plan", ("Q1", "A1 needle"), ("Q2", "A2"))
    first_answer = store.current_path(session)[1].turn_id
    session = store.branch_from(session, store.current_path(session)[0].turn_id)
    session = store.record_exchange(session, "Other", "Other answer", directory=tmp_path)
    assert session is not None
    # "A1 needle" is not on the path now... it is: Q1 is shared. Use the turn itself.
    opened = open_on_branch(session, first_answer)
    assert opened is not None
    on_branch, index = opened
    assert [t.text for t in store.current_path(on_branch)] == ["Q1", "A1 needle", "Q2", "A2"]
    assert index == 1


def test_damaged_and_foreign_files_are_skipped(tmp_path: Path) -> None:
    _saved(tmp_path, "Good", ("needle?", "A needle."))
    (tmp_path / "broken.json").write_text("{not json", encoding="utf-8")
    (tmp_path / "other.json").write_text('{"hello": 1}', encoding="utf-8")
    result = search_sessions(tmp_path, "needle")
    assert {hit.title for hit in result.hits} == {"Good"}
    assert result.total == 3 and result.searched == 3 and not result.stopped


def test_it_stops_between_files_and_reports_progress(tmp_path: Path) -> None:
    for number in range(5):
        _saved(tmp_path, f"C{number}", ("needle", f"needle {number}"))
    seen: list[tuple[int, int]] = []
    result = search_sessions(
        tmp_path,
        "needle",
        should_stop=lambda: len(seen) >= 2,
        on_progress=lambda done, total: seen.append((done, total)),
    )
    assert result.stopped and result.searched == 2 and result.total == 5
    assert seen == [(1, 5), (2, 5)]
    assert result_sentence(result) == "Stopped after 2 of 5 conversations. 4 matches so far."


def test_an_empty_query_and_an_empty_store(tmp_path: Path) -> None:
    assert search_sessions(tmp_path / "missing", "x") == SearchResult(query="x")
    assert result_sentence(search_sessions(tmp_path, "x")) == (
        "There are no saved conversations to search."
    )
    _saved(tmp_path, "One", ("a", "b"))
    assert search_sessions(tmp_path, "  ").hits == ()
    assert result_sentence(search_sessions(tmp_path, "zebra")) == "No matches in 1 conversation."


def test_more_than_the_limit_says_so(tmp_path: Path) -> None:
    exchanges = [(f"needle {n}", f"needle answer {n}") for n in range(MAX_HITS // 2 + 2)]
    _saved(tmp_path, "Long", *exchanges)
    result = search_sessions(tmp_path, "needle")
    assert len(result.hits) == MAX_HITS and result.more
    assert result_sentence(result).startswith(f"More than {MAX_HITS} matches.")


def test_sentences() -> None:
    now = datetime(2026, 12, 25, 12, 0).astimezone()
    today = now.replace(hour=10, minute=42).isoformat()
    assert said_when(today, now) == "today 10:42"
    yesterday = now.replace(day=24, hour=10, minute=42).isoformat()
    assert said_when(yesterday, now) == "yesterday 10:42"
    assert said_when(now.replace(month=3, day=12, hour=9, minute=5).isoformat(), now) == (
        "12 March 9:05"
    )
    assert said_when(now.replace(year=2025, month=3, day=12).isoformat(), now) == (
        "12 March 2025 12:00"
    )
    assert said_when("nonsense", now) == ""
    assert progress_sentence(0, 32) == "Searching 32 conversations."
    assert progress_sentence(12, 32) == "Searching 32 conversations. 12 done."
    assert progress_sentence(0, 1) == "Searching 1 conversation."


def test_a_result_row_is_a_sentence(tmp_path: Path) -> None:
    _saved(tmp_path, "Build", ("How?", "Before that " * 10 + "the database migration ran. " * 8))
    hit = search_sessions(tmp_path, "migration").hits[0]
    now = datetime.now().astimezone()
    sentence = hit_sentence(hit, now)
    assert sentence.startswith("Build, today ")
    assert ", AI: ..." in sentence and sentence.endswith("...")
    assert "the database migration ran" in sentence and "\n" not in sentence


def test_the_last_search_is_kept_for_ten_minutes() -> None:
    cache = ResultCache()
    assert cache.recall(0.0) is None
    result = SearchResult(query="needle", total=3, searched=3)
    cache.keep(result, 100.0)
    assert cache.recall(100.0 + KEEP_SECONDS) is result
    assert cache.recall(100.0 + KEEP_SECONDS + 1) is None
    assert cache.recall(100.0) is None  # once dropped it does not come back
