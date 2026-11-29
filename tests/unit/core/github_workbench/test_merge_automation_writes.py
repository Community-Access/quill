"""Every write ``merge_automation`` makes, and the refusals it rephrases (GX09d)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.github import merge_automation as ma
from quill.core.github.review_errors import GitHubReviewError
from quill.core.github.review_graphql import ReviewGraphQLError

_SIGNED_IN = SimpleNamespace(is_authenticated=True, token="tok")  # noqa: S106
_ANONYMOUS = SimpleNamespace(is_authenticated=False, token=None)
_LOOKUP = {"repository": {"pullRequest": {"id": "PR_node", "headRefOid": "abc123"}}}


class _Wire:
    """A fake GraphQL transport: records every call, answers by mutation name."""

    def __init__(self, replies: dict[str, Any]) -> None:
        self.replies = replies
        self.calls: list[tuple[str, str, dict[str, Any]]] = []

    def __call__(self, token: str, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        self.calls.append((token, query, variables))
        for name, reply in self.replies.items():
            if name in query:
                if isinstance(reply, Exception):
                    raise reply
                return reply  # type: ignore[no-any-return]
        raise AssertionError(f"unexpected query: {query}")


def _wire(monkeypatch: pytest.MonkeyPatch, **replies: Any) -> _Wire:
    wire = _Wire({"pullRequest(number": _LOOKUP, **replies})
    monkeypatch.setattr(ma, "_request", wire)
    return wire


def _writes(wire: _Wire) -> list[dict[str, Any]]:
    return [v for _t, q, v in wire.calls if "mutation" in q]


def test_enable_sends_the_chosen_method_for_the_looked_up_node(monkeypatch) -> None:
    wire = _wire(
        monkeypatch,
        enablePullRequestAutoMerge={
            "enablePullRequestAutoMerge": {
                "pullRequest": {"autoMergeRequest": {"enabledAt": "now", "mergeMethod": "SQUASH"}}
            }
        },
    )

    said = ma.enable_auto_merge(_SIGNED_IN, "o/r", 7, "Squash and merge")

    assert _writes(wire) == [{"id": "PR_node", "method": "SQUASH"}]
    assert "Auto-merge is on for pull request #7" in said and "squash" in said


def test_enable_without_githubs_confirmation_does_not_claim_it(monkeypatch) -> None:
    _wire(
        monkeypatch,
        enablePullRequestAutoMerge={
            "enablePullRequestAutoMerge": {"pullRequest": {"autoMergeRequest": None}}
        },
    )

    with pytest.raises(GitHubReviewError, match="did not confirm"):
        ma.enable_auto_merge(_SIGNED_IN, "o/r", 7, "Rebase and merge")


def test_an_unknown_method_label_sends_nothing(monkeypatch) -> None:
    wire = _wire(monkeypatch)

    with pytest.raises(GitHubReviewError, match="Choose a merge method"):
        ma.enable_auto_merge(_SIGNED_IN, "o/r", 7, "Fast forward")

    assert wire.calls == []


def test_disable_is_confirmed_only_when_the_request_is_gone(monkeypatch) -> None:
    wire = _wire(
        monkeypatch,
        disablePullRequestAutoMerge={
            "disablePullRequestAutoMerge": {"pullRequest": {"autoMergeRequest": None}}
        },
    )

    assert ma.disable_auto_merge(_SIGNED_IN, "o/r", 7) == "Auto-merge is off for pull request #7."
    assert _writes(wire) == [{"id": "PR_node"}]


def test_disable_that_leaves_the_request_standing_raises(monkeypatch) -> None:
    _wire(
        monkeypatch,
        disablePullRequestAutoMerge={
            "disablePullRequestAutoMerge": {
                "pullRequest": {"autoMergeRequest": {"enabledAt": "now"}}
            }
        },
    )

    with pytest.raises(GitHubReviewError, match="did not confirm auto-merge is off"):
        ma.disable_auto_merge(_SIGNED_IN, "o/r", 7)


def test_enqueue_defaults_to_the_looked_up_head_and_says_the_position(monkeypatch) -> None:
    wire = _wire(
        monkeypatch,
        enqueuePullRequest={"enqueuePullRequest": {"mergeQueueEntry": {"id": "E", "position": 3}}},
    )

    said = ma.enqueue_pull_request(_SIGNED_IN, "o/r", 7)

    assert _writes(wire) == [{"id": "PR_node", "head": "abc123"}]
    assert said == "Pull request #7 is in the merge queue at position 3."


def test_enqueue_pins_the_head_the_reviewer_previewed(monkeypatch) -> None:
    wire = _wire(
        monkeypatch,
        enqueuePullRequest={"enqueuePullRequest": {"mergeQueueEntry": {"id": "E"}}},
    )

    said = ma.enqueue_pull_request(_SIGNED_IN, "o/r", 7, expected_head="previewed")

    assert _writes(wire)[0]["head"] == "previewed"
    assert said == "Pull request #7 is in the merge queue."


def test_enqueue_without_an_entry_is_not_claimed(monkeypatch) -> None:
    _wire(monkeypatch, enqueuePullRequest={"enqueuePullRequest": {"mergeQueueEntry": None}})

    with pytest.raises(GitHubReviewError, match="did not confirm #7 joined"):
        ma.enqueue_pull_request(_SIGNED_IN, "o/r", 7)


def test_dequeue_sends_the_node_and_requires_the_entry_key(monkeypatch) -> None:
    wire = _wire(
        monkeypatch,
        dequeuePullRequest={"dequeuePullRequest": {"mergeQueueEntry": None}},
    )

    said = ma.dequeue_pull_request(_SIGNED_IN, "o/r", 7)

    assert said == "Pull request #7 is out of the merge queue."
    assert _writes(wire) == [{"id": "PR_node"}]


def test_dequeue_with_an_empty_reply_raises(monkeypatch) -> None:
    _wire(monkeypatch, dequeuePullRequest={"dequeuePullRequest": {}})

    with pytest.raises(GitHubReviewError, match="did not confirm #7 left"):
        ma.dequeue_pull_request(_SIGNED_IN, "o/r", 7)


@pytest.mark.parametrize(
    "call",
    [
        lambda p: ma.enable_auto_merge(p, "o/r", 7, "Squash and merge"),
        lambda p: ma.disable_auto_merge(p, "o/r", 7),
        lambda p: ma.enqueue_pull_request(p, "o/r", 7),
        lambda p: ma.dequeue_pull_request(p, "o/r", 7),
    ],
)
def test_anonymous_viewers_write_nothing(monkeypatch, call) -> None:
    wire = _wire(monkeypatch)

    with pytest.raises(GitHubReviewError, match="Sign in to GitHub"):
        call(_ANONYMOUS)

    assert wire.calls == []


@pytest.mark.parametrize("full_name, number", [("noslash", 7), ("o/r", 0), ("/r", 1)])
def test_a_malformed_target_is_refused_before_any_request(monkeypatch, full_name, number) -> None:
    wire = _wire(monkeypatch)

    with pytest.raises(GitHubReviewError, match="owner/repo"):
        ma.disable_auto_merge(_SIGNED_IN, full_name, number)

    assert wire.calls == []


def test_a_missing_pull_request_is_named(monkeypatch) -> None:
    monkeypatch.setattr(ma, "_request", lambda *_a, **_k: {"repository": {"pullRequest": None}})

    with pytest.raises(GitHubReviewError, match="did not return pull request #9"):
        ma.disable_auto_merge(_SIGNED_IN, "o/r", 9)


@pytest.mark.parametrize(
    "refusal, advice",
    [
        ("Auto merge is not allowed for this repository", "turned off for this repository"),
        ("Pull request is in clean status", "Merge it instead"),
        ("Merge queue is not enabled", "has no merge queue"),
        ("Merge method not enabled for this repository", "choose another one"),
        ("Must have admin rights to Repository", "write access"),
    ],
)
def test_known_refusals_become_what_to_do(monkeypatch, refusal, advice) -> None:
    _wire(monkeypatch, enablePullRequestAutoMerge=ReviewGraphQLError(refusal))

    with pytest.raises(GitHubReviewError) as caught:
        ma.enable_auto_merge(_SIGNED_IN, "o/r", 7, "Create a merge commit")

    assert "Could not turn on auto-merge. " in str(caught.value)
    assert advice in str(caught.value)


def test_an_unknown_refusal_is_quoted_not_invented(monkeypatch) -> None:
    _wire(monkeypatch, dequeuePullRequest=ReviewGraphQLError("something new"))

    with pytest.raises(GitHubReviewError, match="GitHub said: something new"):
        ma.dequeue_pull_request(_SIGNED_IN, "o/r", 7)
