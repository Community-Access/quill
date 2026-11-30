"""Unit tests for quill.core.spelling.session.ReviewSession."""

from quill.core.spelling.session import ReviewSession, _case_match

SMALL_DICT: set[str] = {
    "the",
    "cat",
    "sat",
    "on",
    "mat",
    "quick",
    "brown",
    "fox",
    "jumped",
    "over",
    "lazy",
    "dog",
    "hello",
    "world",
    "is",
    "a",
    "test",
    "this",
    "accommodate",
    "separate",
    "definitely",
}


def _session(text: str, dictionary: set[str] | None = None) -> ReviewSession:
    d = dictionary if dictionary is not None else SMALL_DICT
    return ReviewSession(text=text, dictionary=d)


# ------------------------------------------------------------------
# Basic issue detection
# ------------------------------------------------------------------


def test_no_issues_on_clean_text():
    s = _session("the cat sat on the mat")
    assert s.is_complete()
    assert s.total() == 0


def test_detects_single_misspelling():
    s = _session("the cat satt on the mat")
    assert not s.is_complete()
    assert s.total() >= 1
    issue = s.current()
    assert issue is not None
    assert issue.word == "satt"


def test_total_includes_all_issues():
    s = _session("teh catt sat on teh maat")
    assert s.total() >= 2


def test_position_starts_at_one():
    s = _session("teh cat")
    assert s.position() == 1


# ------------------------------------------------------------------
# apply_change
# ------------------------------------------------------------------


def test_apply_change_returns_op():
    s = _session("the catt sat")
    ops = s.apply_change("cat")
    assert len(ops) == 1
    start, old_end, repl = ops[0]
    assert repl == "cat"
    assert start >= 0
    assert old_end > start


def test_apply_change_advances_to_next():
    s = _session("teh catt sat")
    s.apply_change("the")
    # After changing "teh" → "the", next issue should be "catt".
    if not s.is_complete():
        issue = s.current()
        assert issue is not None
        assert issue.word == "catt"


def test_apply_change_updates_counters():
    s = _session("teh cat")
    s.apply_change("the")
    c = s.get_counters()
    assert c.changed == 1
    assert c.reviewed == 1


# ------------------------------------------------------------------
# apply_change_all
# ------------------------------------------------------------------


def test_change_all_replaces_all_occurrences():
    s = _session("teh cat and teh dog")
    ops = s.apply_change_all("the")
    # Both "teh" occurrences should be replaced.
    assert len(ops) == 2


def test_change_all_updates_counters():
    s = _session("teh cat teh dog")
    s.apply_change_all("the")
    c = s.get_counters()
    assert c.changed_all == 2


# ------------------------------------------------------------------
# apply_ignore_once
# ------------------------------------------------------------------


def test_ignore_once_advances_index():
    s = _session("teh catt sat")
    s.apply_ignore_once()
    assert s.position() == 2


def test_ignore_once_counted():
    s = _session("teh cat")
    s.apply_ignore_once()
    assert s.get_counters().ignored_once == 1


# ------------------------------------------------------------------
# apply_ignore_all
# ------------------------------------------------------------------


def test_ignore_all_removes_word_from_session():
    s = _session("teh cat and teh dog")
    # "teh" appears twice
    s.apply_ignore_all()
    # After ignore_all, "teh" should not appear in any remaining issue.
    remaining = []
    while not s.is_complete():
        issue = s.current()
        if issue:
            remaining.append(issue.word.lower())
        s.apply_ignore_once()
    assert "teh" not in remaining


# ------------------------------------------------------------------
# undo
# ------------------------------------------------------------------


def test_undo_change_restores_text():
    s = _session("teh cat")
    s.apply_change("the")
    assert s.get_counters().changed == 1
    undo_ops = s.undo_last()
    assert s.get_counters().changed == 0
    # Undo op should restore original word.
    assert len(undo_ops) == 1
    _, _, repl = undo_ops[0]
    assert repl == "teh"


def test_undo_ignore_once_restores_issue():
    s = _session("teh cat")
    s.apply_ignore_once()
    assert s.position() == 2 or s.is_complete()
    s.undo_last()
    assert s.position() == 1
    assert not s.is_complete()


def test_can_undo_false_initially():
    s = _session("teh cat")
    assert not s.can_undo()


def test_can_undo_true_after_action():
    s = _session("teh cat")
    s.apply_ignore_once()
    assert s.can_undo()


# ------------------------------------------------------------------
# Scope
# ------------------------------------------------------------------


def test_scope_limits_issues():
    text = "teh cat teh dog"
    # Only check the first "teh" (first 3 chars).
    s = ReviewSession(text=text, dictionary=SMALL_DICT, scope_start=0, scope_end=3)
    assert s.total() == 1


def test_scope_excludes_out_of_range():
    text = "good text teh bad"
    ws = text.index("teh")
    s = ReviewSession(text=text, dictionary=SMALL_DICT, scope_start=0, scope_end=ws)
    assert s.total() == 0


# ------------------------------------------------------------------
# Case matching helper
# ------------------------------------------------------------------


def test_case_match_upper():
    assert _case_match("TEH", "the") == "THE"


def test_case_match_title():
    assert _case_match("Teh", "the") == "The"


def test_case_match_lower():
    assert _case_match("teh", "the") == "the"


# ------------------------------------------------------------------
# Ranked spelling mode (Alt+Shift+F7, community feature request)
# ------------------------------------------------------------------


def test_ranked_session_starts_on_most_frequent_word():
    # "teh" occurs 3 times, "wrold" once -- ranked mode should present a
    # "teh" occurrence first even though "wrold" comes first in the text.
    text = "wrold teh cat teh sat teh mat"
    s = ReviewSession(text=text, dictionary=SMALL_DICT, ranked=True)
    issue = s.current()
    assert issue is not None
    assert issue.word == "teh"


def test_unranked_session_stays_in_document_order():
    text = "wrold teh cat teh sat teh mat"
    s = ReviewSession(text=text, dictionary=SMALL_DICT, ranked=False)
    issue = s.current()
    assert issue is not None
    assert issue.word == "wrold"


def test_ranked_session_change_all_surfaces_next_most_frequent():
    # After Change All clears every "teh", "wrold" (the only one left)
    # should become current -- the ranking re-evaluates after each action.
    text = "wrold teh cat teh sat teh mat"
    s = ReviewSession(text=text, dictionary=SMALL_DICT, ranked=True)
    s.apply_change_all("the")
    issue = s.current()
    assert issue is not None
    assert issue.word == "wrold"


def test_ranked_session_ignore_once_moves_to_next_occurrence_of_same_word():
    text = "teh cat teh sat teh mat wrold"
    s = ReviewSession(text=text, dictionary=SMALL_DICT, ranked=True)
    first = s.current()
    assert first is not None and first.word == "teh"
    s.apply_ignore_once()
    second = s.current()
    # Still "teh" -- two occurrences remain, still the most frequent word.
    assert second is not None
    assert second.word == "teh"


def test_the_review_skips_words_the_host_has_already_ignored() -> None:
    """F7 was the one route that did not honour the session ignores.

    The live check, Ctrl+F7 and the right-click menu all consult the window's
    IgnoreList; the full review built its ReviewSession without it, so a word
    somebody had deliberately skipped was the first thing the review stopped on
    (bad.md S6).
    """
    from quill.core.spelling.context_menu import IgnoreList

    text = "brxwn zzqua"
    ignores = IgnoreList()
    ignores.ignore_word("brxwn")

    session = ReviewSession(text=text, dictionary=set(), ignores=ignores)
    assert [issue.word for issue in session._issues] == ["zzqua"]


def test_no_ignore_list_is_the_old_behaviour() -> None:
    session = ReviewSession(text="brxwn zzqua", dictionary=set())
    assert [issue.word for issue in session._issues] == ["brxwn", "zzqua"]


def test_an_ignore_list_that_raises_costs_the_filtering_not_the_review() -> None:
    """A list that cannot answer must not be able to stop F7 opening."""

    class _Broken:
        def skips(self, _text, _item):
            raise RuntimeError("no")

    session = ReviewSession(text="brxwn", dictionary=set(), ignores=_Broken())
    assert [issue.word for issue in session._issues] == ["brxwn"]


def test_undoing_a_document_scope_add_leaves_the_personal_dictionary_alone(
    tmp_path, monkeypatch
) -> None:
    # The undo used to rebuild personal.json from the *personal* scope whatever
    # scope the word went to, writing an empty list over the user's whole
    # personal dictionary (review #2233).
    from quill.core.spell_dictionaries import add_word_to_scope

    personal = tmp_path / "data"
    add_word_to_scope("keepme", "personal", None, None, personal)
    document = tmp_path / "essay.txt"
    session = ReviewSession(text="zzzword here", dictionary=set(SMALL_DICT))
    session.add_to_dict("document", document, None, personal)
    assert (tmp_path / "essay.txt.quill-dict.json").exists()
    session.undo_last()
    saved = (personal / "dictionaries" / "personal.json").read_text(encoding="utf-8")
    assert "keepme" in saved
    assert "zzzword" not in (tmp_path / "essay.txt.quill-dict.json").read_text(encoding="utf-8")
