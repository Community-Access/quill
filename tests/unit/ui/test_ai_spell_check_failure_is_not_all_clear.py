"""A failed AI paragraph check must never be reported as 'no issues'."""

from __future__ import annotations

import time

import pytest

from quill.core.ai import spell_check
from quill.ui.ai_spell_check_dialog import AISpellCheckInteractiveDialog
from tests.wx_session import shared_wx_app


@pytest.fixture
def spell_dialog():
    shared_wx_app()
    dialog = AISpellCheckInteractiveDialog(
        None,
        ["Teh first paragraph."],
        connection=object(),
        api_key="k",
        show_modal_dialog=lambda *_a, **_k: 0,
        apply_to_document=lambda _c: None,
    )
    yield dialog
    dialog.dialog.Destroy()


def _run_fetch(dialog, wx_call_after) -> None:
    queued: list = []
    wx_call_after(lambda fn, *a, **k: queued.append((fn, a, k)))
    dialog._start_fetch_paragraph(0)
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and not any(
        fn == dialog._on_paragraph_done for fn, _a, _k in queued
    ):
        time.sleep(0.01)
    for fn, args, kwargs in queued:  # in the order the UI thread would run them
        fn(*args, **kwargs)


@pytest.mark.parametrize(
    "failure",
    [spell_check.SpellCheckError("bad key"), RuntimeError("bad key")],
)
def test_a_failed_check_says_so_and_never_claims_no_issues(
    spell_dialog, wx_call_after, monkeypatch, failure
) -> None:
    def boom(*_a, **_k):
        raise failure

    monkeypatch.setattr(spell_check, "ai_spell_check", boom)

    _run_fetch(spell_dialog, wx_call_after)

    status = spell_dialog._status.GetLabel()
    assert "could not be checked" in status and "bad key" in status
    assert "no issues" not in status
    assert spell_dialog._next_btn.IsEnabled()  # the user can move on, never stuck


def test_a_clean_paragraph_still_reports_no_issues(
    spell_dialog, wx_call_after, monkeypatch
) -> None:
    monkeypatch.setattr(spell_check, "ai_spell_check", lambda *_a, **_k: [])

    _run_fetch(spell_dialog, wx_call_after)

    assert "no issues" in spell_dialog._status.GetLabel()
