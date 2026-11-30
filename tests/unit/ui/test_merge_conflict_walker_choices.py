"""The merge-conflict walker has no default answer, and reads typed text (#3786)."""

from __future__ import annotations

import pytest

from quill.core.conflict_choices import ConflictChoices
from quill.core.local_git import parse_conflict_hunks, resolve_conflict_hunks

CONFLICTED = (
    "head\n"
    "<<<<<<< HEAD\nmine1\n=======\ntheirs1\n>>>>>>> b\n"
    "mid\n"
    "<<<<<<< HEAD\nmine2\n=======\ntheirs2\n>>>>>>> b\n"
    "tail\n"
)


def test_no_hunk_starts_answered() -> None:
    choices = ConflictChoices(5)
    assert choices.first_unresolved() == 0
    with pytest.raises(ValueError):
        choices.resolutions()


def test_first_unresolved_names_the_first_gap() -> None:
    choices = ConflictChoices(3)
    choices.keep(0, "theirs")
    choices.set_manual(2, "x")
    assert choices.first_unresolved() == 1
    choices.keep(1, "both")
    assert choices.resolutions() == ["theirs", "both", ("manual", "x")]


def test_manual_text_named_like_a_keep_choice_is_literal() -> None:
    hunks = parse_conflict_hunks(CONFLICTED)
    assert len(hunks) == 2
    out = resolve_conflict_hunks(CONFLICTED, [("manual", "ours"), ("manual", "")])
    assert out == "head\nours\nmid\ntail\n"


def test_manual_text_is_kept_per_hunk() -> None:
    choices = ConflictChoices(2)
    choices.set_manual(0, "first")
    assert choices.manual_text(1) == ""


def test_apply_is_refused_until_every_hunk_is_answered(wx_session_app) -> None:
    from quill.ui.local_git_dialogs import MergeConflictDialog

    announced: list[str] = []
    walker = MergeConflictDialog(
        None, "f.txt", parse_conflict_hunks(CONFLICTED), announce_cb=announced.append
    )
    try:

        class _Event:
            skipped = False

            def Skip(self) -> None:  # noqa: N802 - wx name
                self.skipped = True

        event = _Event()
        walker._on_apply(event)  # nothing chosen: must not close the dialog
        assert not event.skipped
        assert "no choice yet" in announced[-1]

        walker._choice.SetSelection(2)
        walker._save_current_choice()
        walker._move(1)
        walker._manual_ctrl.SetValue("typed")  # typing flips the radio to manual
        assert walker._choice.GetSelection() == 4
        event = _Event()
        walker._on_apply(event)
        assert event.skipped
        assert walker._choices.resolutions() == ["theirs", ("manual", "typed")]
    finally:
        walker.dialog.Destroy()
