"""Actual read-only native review seam, fake remote plus synthetic local Git."""

from __future__ import annotations

import os
import sys
from dataclasses import replace
from types import SimpleNamespace

import pytest

from quill.ui import pr_repair_review as review
from tests.unit.core.github import test_pr_repair_intent as repo_support

repo = repo_support.repo
ReadOnlyRunner = repo_support.ReadOnlyRunner


class Lane:
    def __init__(self):
        self.jobs = []

    def submit(self, name, work, done, failed):
        self.jobs.append((name, work, done, failed))

    def drain(self):
        _, work, done, failed = self.jobs.pop(0)
        try:
            result = work()
        except Exception as exc:
            failed(exc)
        else:
            done(result)


def _fixture(repo, monkeypatch, **changes):
    root, path, current, offer, ready = repo
    calls, shown, approved, notes, choices = [], [], [], [], []
    flags = {"allowed": True, "selected": True}
    state = {"ready": ready}
    api = SimpleNamespace(local_key=offer.target.account)
    lane = Lane()
    runner = ReadOnlyRunner()

    def read(actual_api, repository, number, *, complete_checks, checks_continue):
        assert actual_api is api and repository == offer.target.repository
        assert number == offer.target.number and complete_checks and checks_continue()
        calls.append((repository, number))
        return state["ready"]

    def choose():
        choices.append(True)
        return root, root.with_name("repair")

    def show(intent):
        shown.append(intent)
        text = review.review_text(intent)
        assert offer.head in text and str(root) in text and current in text
        assert (
            str(intent.destination) in text
            and intent.branch in text
            and offer.failed_ids[0] in text
        )
        assert not intent.can_execute
        return True

    monkeypatch.setattr(review.merge_readiness, "load_readiness", read)
    options = dict(
        api=api,
        target=offer.target,
        offer=offer,
        runner=runner,
        authorized=lambda: flags["allowed"],
        selected=lambda: flags["selected"],
        choose_folders=choose,
        submit=lane.submit,
        show_review=show,
        on_reviewed=approved.append,
        announce=notes.append,
    )
    options.update(changes)
    owner = review.LocalRepairReview(**options)
    return SimpleNamespace(
        owner=owner,
        lane=lane,
        calls=calls,
        shown=shown,
        approved=approved,
        notes=notes,
        choices=choices,
        flags=flags,
        state=state,
        api=api,
        root=root,
        path=path,
        runner=runner,
    )


def test_only_explicit_setup_and_continue_do_two_fresh_scoped_reads(repo, monkeypatch):
    f = _fixture(repo, monkeypatch)
    assert not f.owner.begin(explicitly_selected=False)
    assert not f.calls and not f.choices
    assert f.owner.begin(explicitly_selected=True)
    assert not f.owner.begin(explicitly_selected=True)
    assert f.choices == [True] and not f.calls and not f.approved
    f.lane.drain()
    assert len(f.calls) == len(f.shown) == len(f.lane.jobs) == 1 and not f.approved
    f.lane.drain()
    assert len(f.calls) == 2 and f.approved == f.shown and not f.approved[0].can_execute
    assert "No worktree was created" in f.notes[-1]
    assert not f.approved[0].destination.exists()
    assert f.path.read_text(encoding="utf-8") == "uncommitted user work"


def test_cancel_dialog_or_changed_owner_does_not_request_again(repo, monkeypatch):
    f = _fixture(repo, monkeypatch, show_review=lambda _intent: False)
    assert f.owner.begin(explicitly_selected=True)
    f.lane.drain()
    assert len(f.calls) == 1 and not f.lane.jobs and not f.approved
    f = _fixture(repo, monkeypatch)
    f.owner.begin(explicitly_selected=True)
    f.flags["selected"] = False
    f.lane.drain()
    assert not f.shown and not f.lane.jobs and not f.approved


def test_stale_fresh_head_or_local_folder_after_continue_refuses(repo, monkeypatch):
    f = _fixture(repo, monkeypatch)
    f.owner.begin(explicitly_selected=True)
    f.lane.drain()
    f.state["ready"] = replace(f.state["ready"], head="a" * 40)
    f.lane.drain()
    assert len(f.calls) == 2 and not f.approved and "Could not verify" in f.notes[-1]
    f = _fixture(repo, monkeypatch)
    f.owner.begin(explicitly_selected=True)
    f.lane.drain()
    f.shown[0].destination.mkdir()
    f.lane.drain()
    assert not f.approved and "Could not verify" in f.notes[-1]


def test_stopped_queued_or_duplicate_delivery_cannot_show_or_recheck(repo, monkeypatch):
    f = _fixture(repo, monkeypatch)
    f.owner.begin(explicitly_selected=True)
    f.owner.cancel()
    f.lane.drain()
    assert not f.calls and not f.shown and not f.approved
    f = _fixture(repo, monkeypatch)
    f.owner.begin(explicitly_selected=True)
    _, work, done, _failed = f.lane.jobs.pop()
    intent = work()
    done(intent)
    done(intent)  # duplicate old UI delivery must not reopen the review
    assert len(f.shown) == len(f.lane.jobs) == 1
    f.api.local_key = "other-account"
    f.lane.drain()
    assert len(f.calls) == 1 and not f.approved


def test_control_bearing_check_id_is_refused_not_truncated(repo, monkeypatch):
    f = _fixture(repo, monkeypatch)
    f.owner.begin(explicitly_selected=True)
    f.lane.drain()
    with pytest.raises(ValueError, match="displayed safely"):
        review.review_text(replace(f.shown[0], failed_ids=("first\nforged row",)))


@pytest.mark.skipif(
    sys.platform != "win32"
    and not os.environ.get("DISPLAY")
    and not os.environ.get("WAYLAND_DISPLAY"),
    reason="Native dialog needs a display",
)
def test_native_dialog_read_only_identity_help_and_cancel_default(
    repo, monkeypatch, wx_session_app, request
):
    import wx

    from quill.ui.app_context_help import ensure_help_provider

    # The actual WorkbenchFrame installs the provider before building its UI.
    # This bare native frame needs the same setup, isolated from other tests.
    previous_provider = wx.HelpProvider.Get()
    request.addfinalizer(lambda: wx.HelpProvider.Set(previous_provider))
    ensure_help_provider(wx)

    f = _fixture(repo, monkeypatch)
    f.owner.begin(explicitly_selected=True)
    f.lane.drain()
    intent = f.shown[0]
    parent = wx.Frame(None)
    dialog = review.LocalRepairReviewDialog(parent, intent)
    try:
        assert dialog.details.GetValue() == review.review_text(intent)
        assert not dialog.details.IsEditable()
        assert dialog.details.GetName() == "Repair setup"
        assert all(
            c.GetHelpText() for c in (dialog.details, dialog.continue_button, dialog.cancel_button)
        )
        assert dialog.GetDefaultItem() is dialog.cancel_button
        assert dialog.GetAffirmativeId() == wx.ID_NONE
    finally:
        dialog.Destroy()
        parent.Destroy()
