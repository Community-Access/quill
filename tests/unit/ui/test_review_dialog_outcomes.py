"""User review commands with synthetic rows, no file deletion or AI call."""

from types import SimpleNamespace as NS
from unittest.mock import MagicMock, Mock

import pytest

from quill.core.spelling.announcements import AccessibilityAnnouncer
from quill.ui import recovery_dialog as recovery
from quill.ui.ai_grammar_check_dialog import AIGrammarCheckDialog
from quill.ui.spelling_review_dialog import SpellingReviewDialog


@pytest.mark.parametrize(
    "action", ["accept_current", "skip_current", "accept_category", "skip_category", "accept_all"]
)
def test_grammar_actions_keep_filtered_row_and_say_changed_count(action):
    host = AIGrammarCheckDialog.__new__(AIGrammarCheckDialog)
    host._wx = NS(LIST_STATE_SELECTED=1, LIST_STATE_FOCUSED=2)
    host._issues = [NS(category=c, category_label=c) for c in ("a", "b", "a")]
    host._accepted = set()
    host._skipped = set()
    host._displayed_indices = [0, 2]
    host._list = Mock()
    host._list.GetFirstSelected.return_value = 1
    host._list.GetItemCount.return_value = 2
    host._repopulate_current_filter = Mock()
    host._update_detail = Mock()
    host._announce = Mock()
    getattr(host, "_" + action)()
    expected = {0, 2} if action == "accept_all" else {0, 2} if action.endswith("category") else {2}
    assert (host._accepted if action.startswith("accept") else host._skipped) == expected
    host._list.SetItemState.assert_called_once_with(1, 3, 3)
    host._update_detail.assert_called_once_with(1)
    host._announce.assert_called_once()
    said = host._announce.call_args.args[0]
    assert str(len(expected)) in said
    assert ("Accepted" if action.startswith("accept") else "Skipped") in said


def _grammar_host(skipped, accepted, displayed):
    host = AIGrammarCheckDialog.__new__(AIGrammarCheckDialog)
    host._wx = NS(LIST_STATE_SELECTED=1, LIST_STATE_FOCUSED=2)
    host._issues = [NS(category="a", category_label="a") for _ in range(4)]
    host._accepted = set(accepted)
    host._skipped = set(skipped)
    host._displayed_indices = list(displayed)
    host._list = Mock()
    host._list.GetFirstSelected.return_value = 0
    host._repopulate_current_filter = Mock()
    host._update_detail = Mock()
    host._announce = Mock()
    return host


def test_accept_all_remaining_leaves_skipped_and_accepted_alone():
    host = _grammar_host(skipped={1}, accepted={0}, displayed=[0, 1, 2, 3])
    host._accept_all()
    assert host._accepted == {0, 2, 3}
    assert host._skipped == {1}
    host._announce.assert_called_once_with("Accepted 2 suggestions.")


def test_accept_all_remaining_with_nothing_left_changes_nothing_and_says_so():
    host = _grammar_host(skipped={1, 2}, accepted={0, 3}, displayed=[0, 1, 2, 3])
    host._accept_all()
    assert host._accepted == {0, 3}
    assert host._skipped == {1, 2}
    host._announce.assert_called_once_with("No remaining suggestions to accept.")
    host._repopulate_current_filter.assert_not_called()


@pytest.mark.parametrize("wrap", [False, True])
def test_spelling_advances_schedule_next_word_and_keep_outcome(wrap):
    host = SpellingReviewDialog.__new__(SpellingReviewDialog)
    host._session = Mock()
    host._session.should_wrap.return_value = wrap
    host._session.is_complete.return_value = False
    host._session.current.return_value = NS(word="next")
    host._session.position.return_value = 2
    host._session.total.return_value = 3
    host._populate_current_issue = Mock()
    said = []
    host._announcer = AccessibilityAnnouncer(said.append)
    host._announcer._voice = Mock()
    host._advance_or_complete("Changed one.")
    host._announcer._voice.spell_later.assert_called_once_with("next", delay_ms=800)
    assert " ".join(said).count("Changed one.") == 1
    assert ("Wrapping" in " ".join(said)) == wrap


def test_recovery_empty_and_partial_discard_report_without_moving_unchanged_focus(monkeypatch):
    wx = MagicMock()
    first, second = Mock(), Mock()
    wx.CheckBox.side_effect = [first, second]
    monkeypatch.setattr(recovery, "wx", wx)
    for name in (
        "summarise_recovery",
        "row_label",
        "describe_plan",
        "apply_modal_ids",
        "dip_size",
        "set_accessible_name",
    ):
        monkeypatch.setattr(recovery, name, Mock())
    monkeypatch.setattr("quill.ui.spoken_name.set_spoken_name", Mock())
    said = []
    count = 0

    def modal(*args):
        nonlocal count
        count += 1
        first.GetValue.return_value = count == 2
        second.GetValue.return_value = False
        if count == 2:
            assert first.SetFocus.call_count == 1
        if count == 3:
            return recovery._ID_NOT_NOW
        return recovery._ID_DISCARD_CHECKED

    monkeypatch.setattr(recovery, "show_modal_dialog", modal)
    slots = (Mock(), Mock())
    for slot in slots:
        slot.mode = "text"
        slot.original_path = ""
        slot.content_path.read_bytes.return_value = b"sample"
    answer = recovery.ask_recovery(None, recovery.Triage(offer=slots), announce=said.append)
    assert answer.discard == (slots[0],)
    assert len(said) == 2
    assert "Nothing is checked" in said[0]
    assert "1 document still listed" in said[1]
    second.SetFocus.assert_called_once()
