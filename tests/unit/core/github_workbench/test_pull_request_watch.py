"""Fake existing GitHubApi, real readiness parsing and opt-in lifecycle."""

from __future__ import annotations

from typing import Any

import pytest

from quill.core.github.pull_request_watch import (
    POLL_SECONDS,
    PullRequestWatch,
    PullWatchTarget,
    read_pull_request_watch,
    repair_offer_is_current,
)

_HEAD = "a" * 40
_NEW_HEAD = "b" * 40


class FakeApi:
    local_key = "signed-in-account"

    def __init__(self, pull: dict[str, Any]) -> None:
        self.pull = pull
        self.reads: list[dict[str, object]] = []
        self.error = False

    def graphql(self, query, variables):
        assert "pageInfo" in query and "headRefOid" in query
        self.reads.append(dict(variables))
        if self.error:
            raise OSError("private auth error")
        return {"repository": {"pullRequest": self.pull}}

    def rest(self, *args, **kwargs):
        raise AssertionError("Watch must not use REST writes, log reads, or other routes")


def node(name, conclusion, status="COMPLETED"):
    return {
        "__typename": "CheckRun",
        "id": "id:" + name,
        "name": name,
        "conclusion": conclusion,
        "status": status,
        "isRequired": True,
    }


def pull(nodes, state="PENDING", *, head=_HEAD, actual_head=None, partial=False, closed="OPEN"):
    return {
        "state": closed,
        "headRefOid": head,
        "commits": {
            "nodes": [
                {
                    "commit": {
                        "oid": actual_head or head,
                        "statusCheckRollup": {
                            "state": state,
                            "contexts": {
                                "nodes": nodes,
                                "totalCount": len(nodes) + int(partial),
                                "pageInfo": {"hasNextPage": partial},
                            },
                        },
                    }
                }
            ]
        },
    }


def watch():
    return PullRequestWatch(PullWatchTarget("signed-in-account", "owner/repo", 42))


def begin(thing, time):
    return thing.begin_poll(time, account=thing.target.account, authorized=True)


def finish(thing, ticket, api, time):
    assert ticket is not None
    observed = read_pull_request_watch(api, ticket, still_authorized=thing.is_current)
    return thing.finish_poll(observed, time, account=thing.target.account, authorized=True)


def test_opt_in_and_minimum_poll_interval_success_finishes_and_stops():
    thing = watch()
    api = FakeApi(pull([node("test", None, "IN_PROGRESS")]))
    assert not thing.start(0, opted_in=False, authorized=True)
    assert not thing.start(0, opted_in=True, authorized=False)
    assert begin(thing, 0) is None and not api.reads
    assert thing.start(0, opted_in=True, authorized=True)
    ticket = begin(thing, 0)
    assert ticket and begin(thing, 1000) is None
    assert not finish(thing, ticket, api, 1).sentence
    assert begin(thing, POLL_SECONDS) is None
    api.pull = pull([node("test", "SUCCESS"), node("lint", "SUCCESS")], "SUCCESS")
    notice = finish(thing, begin(thing, POLL_SECONDS + 1), api, POLL_SECONDS + 2)
    assert notice.terminal and "All 2 reported checks passed" in notice.sentence
    assert not thing.active and begin(thing, 2000) is None
    assert all(row == {"o": "owner", "n": "repo", "i": 42} for row in api.reads)


def test_changed_failures_dedup_and_terminal_offer_only_explicit_followup():
    thing = watch()
    thing.start(0, opted_in=True, authorized=True)
    api = FakeApi(pull([node("test", "FAILURE"), node("lint", None, "IN_PROGRESS")]))
    notice = finish(thing, begin(thing, 0), api, 0)
    assert "1 check failed: test" in notice.sentence and not notice.terminal
    assert notice.failure_offer is None
    assert not finish(thing, begin(thing, 120), api, 120).sentence
    api.pull = pull([node("lint", "FAILURE"), node("test", None, "IN_PROGRESS")])
    assert "lint" in finish(thing, begin(thing, 240), api, 240).sentence
    api.pull = pull([node("lint", "FAILURE"), node("test", "SUCCESS")], "FAILURE")
    notice = finish(thing, begin(thing, 360), api, 360)
    assert notice.terminal and notice.failure_offer is not None
    assert notice.failure_offer.head == _HEAD
    assert notice.failure_offer.failed_names == ("lint",)
    assert notice.failure_offer.failed_ids == ("id:lint",)
    assert notice.announcement().text == notice.announcement().braille
    assert not repair_offer_is_current(
        notice.failure_offer, thing.target, thing.last_observation, explicitly_selected=False
    )
    assert repair_offer_is_current(
        notice.failure_offer, thing.target, thing.last_observation, explicitly_selected=True
    )
    from dataclasses import replace

    assert not repair_offer_is_current(
        notice.failure_offer,
        thing.target,
        replace(thing.last_observation, head=_NEW_HEAD),
        explicitly_selected=True,
    )
    assert not thing.active and begin(thing, 480) is None
    thing.close()
    assert thing.failure_offer is None


def test_partial_or_mismatched_head_never_claim_all_passed():
    thing = watch()
    thing.start(0, opted_in=True, authorized=True)
    api = FakeApi(pull([node("a", "SUCCESS")], "SUCCESS", partial=True))
    notice = finish(thing, begin(thing, 0), api, 0)
    assert not notice.terminal and "complete check list" in notice.sentence
    assert not finish(thing, begin(thing, 120), api, 120).sentence
    api.pull = pull([node("stale", "FAILURE")], "FAILURE", head=_NEW_HEAD, actual_head=_HEAD)
    notice = finish(thing, begin(thing, 240), api, 240)
    assert not notice.terminal and "verified against this head" in notice.sentence
    assert "stale" not in notice.sentence
    api.pull = pull([], "SUCCESS", head=_NEW_HEAD)
    assert not finish(thing, begin(thing, 360), api, 360).terminal


def test_close_unwatch_and_account_switch_discard_stale_worker_results():
    thing = watch()
    thing.start(0, opted_in=True, authorized=True)
    api = FakeApi(pull([node("test", "FAILURE")], "FAILURE"))
    ticket = begin(thing, 0)
    assert ticket is not None
    thing.stop()
    observed = read_pull_request_watch(api, ticket, still_authorized=thing.is_current)
    assert observed.unavailable and not api.reads
    assert not thing.finish_poll(
        observed, 1, account=thing.target.account, authorized=True
    ).sentence
    thing.start(10, opted_in=True, authorized=True)
    fresh = begin(thing, 10)
    assert fresh is not None and fresh != ticket
    observed = read_pull_request_watch(api, fresh, still_authorized=thing.is_current)
    assert len(api.reads) == 1
    assert not thing.finish_poll(observed, 11, account="other", authorized=True).sentence
    assert not thing.active
    thing.start(20, opted_in=True, authorized=True)
    assert thing.begin_poll(20, account=thing.target.account, authorized=False) is None
    assert not thing.active


def test_failure_backoff_and_no_raw_errors():
    thing = watch()
    thing.start(0, opted_in=True, authorized=True)
    api = FakeApi(pull([]))
    api.error = True
    notice = finish(thing, begin(thing, 0), api, 0)
    assert "Could not check" in notice.sentence and "private auth" not in notice.sentence
    assert begin(thing, 239) is None
    notice = finish(thing, begin(thing, 240), api, 240)
    assert not notice.sentence
    assert begin(thing, 719) is None
    api.error = False
    api.pull = pull([], closed="MERGED")
    notice = finish(thing, begin(thing, 720), api, 720)
    assert notice.terminal and "merged" in notice.sentence


def test_existing_client_identity_and_target_validation():
    with pytest.raises(ValueError):
        PullWatchTarget("account", "owner/../bad", 42)
    with pytest.raises(ValueError):
        PullWatchTarget("account", "owner/repo", True)
    thing = watch()
    thing.start(0, opted_in=True, authorized=True)
    api = FakeApi(pull([]))
    api.local_key = "other"
    ticket = begin(thing, 0)
    assert ticket is not None
    result = read_pull_request_watch(api, ticket, still_authorized=thing.is_current)
    assert result.unavailable and not api.reads


def test_egress_inventory_documents_explicit_watch():
    from quill.tools.network_egress_entries_github import GITHUB_WORKBENCH_EGRESS

    rationale = GITHUB_WORKBENCH_EGRESS["core/github/rest_transport.py::request_json"]
    assert "Watch This Pull Request" in rationale and "120 seconds" in rationale
    assert "five GraphQL pages" in rationale
    assert "never posts, repairs, reads logs" in rationale


def test_full_pagination_uses_existing_read_and_exact_context_count():
    thing = watch()
    thing.start(0, opted_in=True, authorized=True)
    first = pull([node("test", "SUCCESS")], "SUCCESS", partial=True)
    context = first["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["contexts"]
    context["pageInfo"]["endCursor"] = "next"
    last = pull([node("lint", "SUCCESS")], "SUCCESS")
    last["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["contexts"]["totalCount"] = 2

    class Pages(FakeApi):
        def graphql(self, query, variables):
            self.reads.append(dict(variables))
            return {"repository": {"pullRequest": last if variables.get("c") == "next" else first}}

    api = Pages(first)
    notice = finish(thing, begin(thing, 0), api, 0)
    assert notice.terminal and "All 2 reported checks passed" in notice.sentence
    assert len(api.reads) == 2 and api.reads[1]["c"] == "next"


def test_pagination_head_drift_cannot_report_old_failures():
    thing = watch()
    thing.start(0, opted_in=True, authorized=True)
    first = pull([node("old failure", "FAILURE")], "FAILURE", partial=True)
    first["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["contexts"]["pageInfo"][
        "endCursor"
    ] = "next"
    last = pull([node("new result", "SUCCESS")], "SUCCESS", head=_NEW_HEAD)

    class Pages(FakeApi):
        def graphql(self, query, variables):
            return {"repository": {"pullRequest": last if variables.get("c") == "next" else first}}

    notice = finish(thing, begin(thing, 0), Pages(first), 0)
    assert not notice.terminal and "old failure" not in notice.sentence


def test_unwatch_between_graphql_pages_stops_further_reads():
    thing = watch()
    thing.start(0, opted_in=True, authorized=True)
    first = pull([node("test", "SUCCESS")], "SUCCESS", partial=True)
    context = first["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["contexts"]
    context["pageInfo"]["endCursor"] = "next"

    class StopAfterPage(FakeApi):
        def graphql(self, query, variables):
            self.reads.append(dict(variables))
            thing.stop()
            return {"repository": {"pullRequest": first}}

    api = StopAfterPage(first)
    ticket = begin(thing, 0)
    assert ticket is not None
    observed = read_pull_request_watch(api, ticket, still_authorized=thing.is_current)
    assert observed.unavailable and len(api.reads) == 1
