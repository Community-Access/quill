"""Workbench correctness and safe-write, rows 33 to 43 of #4689.

Each test fails on the code before its fix: a rule GitHub would refuse, a
policy sentence for a validation error, an Actions PUT missing its required
field or forcing Actions on, two-factor claimed from a partial list, star
list membership cut at 100, one unreadable template ending the list, a
nonrecursive CODEOWNERS pattern matching deeper, a separator-only FUNDING
value, silently missing discussion replies, and re-runs never announced.
"""

from __future__ import annotations

from typing import Any

import pytest

from quill.core.github import security_advisories as sa
from quill.core.github import star_lists as sl
from quill.core.github.rest_transport import GitHubRestError
from quill.core.github.rulesets import RulesetError, ruleset_body
from quill.core.github.sheet_engine import adopted, plan
from quill.core.github.sheets_orgs import ORGANIZATION
from quill.core.github.sheets_repo import REPOSITORY
from quill.core.github.template_files import dump_funding, owners_for
from quill.core.workbench.properties import FieldChange

# -- Row 33: the ruleset editor only turns on rules it can fill in ------------------


def test_turning_on_a_rule_that_needs_settings_is_refused_before_saving() -> None:
    raw = {"name": "main", "target": "branch", "enforcement": "active", "rules": []}
    with pytest.raises(RulesetError, match="require a merge queue"):
        ruleset_body(raw, {"rules": ("require a merge queue",)})
    with pytest.raises(RulesetError, match="commit message pattern"):
        ruleset_body(raw, {"rules": ("block force pushes", "commit message pattern")})


def test_a_rule_github_already_has_is_kept_and_simple_rules_still_turn_on() -> None:
    queue = {"type": "merge_queue", "parameters": {"merge_method": "SQUASH"}}
    raw = {"name": "main", "rules": [queue]}
    body = ruleset_body(raw, {"rules": ("require a merge queue", "block force pushes")})
    assert body["rules"] == [queue, {"type": "non_fast_forward"}]


# -- Row 34: a 422 is a refused report, not the repository's policy -----------------


class _ReportApi:
    def __init__(self, error: GitHubRestError) -> None:
        self.error = error

    def rest(self, *_a: Any, **_k: Any) -> Any:
        raise self.error


def test_a_validation_refusal_says_github_s_reason_not_a_policy() -> None:
    api = _ReportApi(GitHubRestError("Validation Failed: description is too long", status=422))
    with pytest.raises(sa.AdvisoryError) as raised:
        sa.report_vulnerability(api, "o/r", "Crash", "Steps")  # type: ignore[arg-type]
    said = str(raised.value.args[0])
    assert "does not take private vulnerability reports" not in said
    assert "description is too long" in said
    with pytest.raises(sa.AdvisoryError, match="does not take private"):
        sa.report_vulnerability(
            _ReportApi(GitHubRestError("Not Found", status=404)),  # type: ignore[arg-type]
            "o/r",
            "Crash",
            "Steps",
        )


# -- Rows 35 and 37: Allowed actions sends the whole body, keeping what was loaded ---


def _sent(sheet: Any, ident: dict[str, str], loaded: dict[str, Any], *changes: FieldChange):
    return [(r.method, r.path, r.body) for r in plan(sheet, adopted(sheet, ident, loaded), changes)]


def test_org_allowed_actions_sends_the_loaded_enabled_repositories() -> None:
    ident = {"org": "acme"}
    change = FieldChange("allowed_actions", "Allowed actions", "all", "local_only")
    sent = _sent(ORGANIZATION, ident, {"actions_repositories": "selected"}, change)
    assert sent == [
        (
            "PUT",
            "/orgs/acme/actions/permissions",
            {"enabled_repositories": "selected", "allowed_actions": "local_only"},
        )
    ]


def test_org_changing_both_sends_the_new_repositories_last() -> None:
    sent = _sent(
        ORGANIZATION,
        {"org": "acme"},
        {"actions_repositories": "all"},
        FieldChange("actions_repositories", "Repositories", "all", "none"),
        FieldChange("allowed_actions", "Allowed actions", "all", "local_only"),
    )
    assert sent[-1] == ("PUT", "/orgs/acme/actions/permissions", {"enabled_repositories": "none"})
    assert sent[0][2] == {"enabled_repositories": "all", "allowed_actions": "local_only"}


def test_repo_allowed_actions_keeps_actions_off_when_they_were_off() -> None:
    change = FieldChange("allowed_actions", "Allowed actions", "all", "local_only")
    sent = _sent(REPOSITORY, {"repo": "o/r"}, {"actions_enabled": False}, change)
    assert sent == [
        (
            "PUT",
            "/repos/o/r/actions/permissions",
            {"enabled": False, "allowed_actions": "local_only"},
        )
    ]


def test_repo_turning_actions_on_and_choosing_allowed_ends_with_actions_on() -> None:
    sent = _sent(
        REPOSITORY,
        {"repo": "o/r"},
        {"actions_enabled": False},
        FieldChange("actions_enabled", "Actions enabled", False, True),
        FieldChange("allowed_actions", "Allowed actions", "all", "local_only"),
    )
    assert sent[-1] == ("PUT", "/repos/o/r/actions/permissions", {"enabled": True})


# -- Row 36: two-factor is "not known" past a full 2FA-off page ---------------------


def _org_people(off: list[str]) -> tuple[str, ...]:
    from quill.core.github.sheets_orgs import _two_factor_off

    values: dict[str, Any] = {"member_logins": ("me", "ana"), "owner_logins": ("me",)}
    values.update(_two_factor_off({"items": [{"login": login} for login in off]}))
    assert ORGANIZATION.derive is not None
    members = ORGANIZATION.derive(values)["members"]
    assert isinstance(members, tuple)
    return members


def test_two_factor_is_not_claimed_on_from_a_truncated_list() -> None:
    full_page = [f"user{n}" for n in range(100)]
    assert _org_people(full_page)[1] == "ana, person, member, direct, two-factor not known"
    assert _org_people(["kim"])[1] == "ana, person, member, direct, two-factor on"


# -- Row 38: star list membership reads past the first 100 --------------------------


class _StarApi:
    """A list of 150 repositories, served 100 then 50."""

    def __init__(self, *, more_pages: bool = True) -> None:
        self.more_pages = more_pages
        self.sent: list[str] = []

    def rest(self, *_a: Any, **_k: Any) -> Any:
        raise AssertionError

    def graphql(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        def page(start: int, stop: int, more: bool) -> dict[str, Any]:
            return {
                "pageInfo": {"hasNextPage": more, "endCursor": f"c{stop}" if more else None},
                "nodes": [{"nameWithOwner": f"o/r{n}"} for n in range(start, stop)],
            }

        if "viewer" in query:
            node = {"id": "UL_1", "name": "Big", "isPrivate": False, "items": page(0, 100, True)}
            return {"viewer": {"lists": {"nodes": [node]}}}
        if "node(id" in query:
            self.sent.append(str(variables.get("after")))
            return {"node": {"items": page(100, 150, not self.more_pages)}}
        if "repository(owner" in query:
            return {"repository": {"id": "R_1"}}
        return {}


def test_star_lists_read_every_page_of_a_list() -> None:
    api = _StarApi()
    [found] = sl.fetch_lists(api)  # type: ignore[arg-type]
    assert len(found.repositories) == 150 and found.complete
    assert ("o/r140", "") in found.repositories
    assert api.sent == ["c100"]


def test_a_list_read_only_in_part_refuses_an_unseen_removal() -> None:
    api = _StarApi(more_pages=False)
    [found] = sl.fetch_lists(api)  # type: ignore[arg-type]
    assert not found.complete
    warnings: list[str] = []
    sl.list_rows([found], warnings)
    assert any("Only the first repositories" in w for w in warnings)
    with pytest.raises(sl.StarListError, match="cannot tell"):
        sl.set_lists_for(api, "o/r999", [], [found])  # type: ignore[arg-type]
    assert "on: Big" in sl.set_lists_for(api, "o/r999", [found], [found])  # type: ignore[arg-type]


# -- Row 39: one unreadable template leaves the rest -------------------------------


class _LazyEntry:
    """A ContentFile whose decoded_content is a request that fails."""

    path = ".github/ISSUE_TEMPLATE/bad.md"
    name = "bad.md"
    size = 10
    sha = "s"
    html_url = ""

    @property
    def decoded_content(self) -> bytes:
        raise RuntimeError("network went away")


def test_an_unreadable_template_is_marked_and_does_not_stop_the_scan() -> None:
    from quill.core.github.template_catalog import _Scan

    scan = _Scan(object(), "o/r")
    scan.add("issue", _LazyEntry(), inherited=False)
    [entry] = scan.entries
    assert entry.problem == "could not be read"


# -- Row 40: docs/* owns one level only --------------------------------------------


def test_a_single_star_pattern_is_not_recursive() -> None:
    rules = "* @all\ndocs/* @writers\n/build/logs/ @ops\napps/** @apps\n"
    assert owners_for(rules, "docs/getting-started.md").owners == ("@writers",)
    assert owners_for(rules, "docs/build-app/troubleshooting.md").owners == ("@all",)
    assert owners_for(rules, "build/logs/a/b.log").owners == ("@ops",)
    assert owners_for(rules, "apps/x/y.py").owners == ("@apps",)


# -- Row 41: FUNDING separator-only values ----------------------------------------


def test_a_separator_only_funding_value_is_skipped() -> None:
    assert dump_funding({"github": " , ,", "patreon": "me"}) == "patreon: me\n"
    assert dump_funding({"custom": ","}) == ""


# -- Row 42: Read as Document warns when replies are cut ---------------------------


class _DiscussionApi:
    def rest(self, *_a: Any, **_k: Any) -> Any:
        raise AssertionError

    def graphql(self, _query: str, _variables: dict[str, Any]) -> dict[str, Any]:
        reply = {"body": "r", "author": {"login": "b"}}
        comment = {
            "body": "c",
            "author": {"login": "a"},
            "replies": {"totalCount": 130, "nodes": [reply] * 100},
        }
        return {
            "repository": {
                "discussion": {
                    "number": 7,
                    "title": "T",
                    "body": "b",
                    "comments": {"totalCount": 1, "nodes": [comment]},
                }
            }
        }


def test_read_as_document_says_how_many_replies_are_missing() -> None:
    from quill.core.github.thread_document import _fetch_discussion

    doc = _fetch_discussion(_DiscussionApi(), "o/r", 7)  # type: ignore[arg-type]
    assert any("30 replies are not here" in w for w in doc.warnings)


# -- Row 43: a re-run is a new run to a watch --------------------------------------


class _RunsApi:
    def __init__(self) -> None:
        self.attempt = 1

    def graphql(self, *_a: Any, **_k: Any) -> Any:
        raise AssertionError

    def rest(self, _method: str, _path: str, **_k: Any) -> Any:
        from quill.core.github.rest_transport import RestResponse

        run = {
            "id": 5,
            "run_attempt": self.attempt,
            "name": "CI",
            "head_branch": "main",
            "conclusion": "success" if self.attempt > 1 else "failure",
        }
        return RestResponse(200, {}, {"workflow_runs": [run]})


def test_a_rerun_of_a_watched_run_is_announced() -> None:
    from quill.core.github.watches import Watch, check_watch

    api = _RunsApi()
    watch = Watch(id="w", kind="run", repository="o/r")
    watch, said = check_watch(api, watch, now=lambda: 1.0)  # type: ignore[arg-type]
    assert said == [] and watch.seen == ("5",)  # first attempt keeps the bare id
    watch, said = check_watch(api, watch, now=lambda: 2.0)  # type: ignore[arg-type]
    assert said == []
    api.attempt = 2
    watch, said = check_watch(api, watch, now=lambda: 3.0)  # type: ignore[arg-type]
    assert said == ["CI (re-run, attempt 2) finished on main: success, in o/r."]
