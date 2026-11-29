"""Slice C (Policy): New Organization Ruleset, create and remove classic branch protection,
and adding a team or app as a bypass actor. Recorded fakes only; nothing reaches GitHub."""

from __future__ import annotations

from typing import Any

import pytest

from quill.core.github.branch_protection import (
    ProtectionRefused,
    protect_branch,
    read_protection,
    remove_protection,
    starter_body,
)
from quill.core.github.rest_transport import GitHubRestError
from quill.core.github.ruleset_new import RulesetRefused, create_ruleset, ruleset_request
from quill.core.github.rulesets import bypass_others, ruleset_body, ruleset_values
from tests.unit.core.test_github_across_held_writes import FakeApi

# -- RS-2: a stand-alone New Organization Ruleset -------------------------------------


def test_an_organization_ruleset_names_the_repositories_it_covers() -> None:
    body = ruleset_request(
        "Org main", "branch", "~DEFAULT_BRANCH", ["non_fast_forward"], repositories=["~ALL"]
    )
    assert body["conditions"] == {
        "ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []},
        "repository_name": {"include": ["~ALL"], "exclude": []},
    }
    named = ruleset_request("Docs", "tag", "v*", ["update"], repositories=[" docs-* ", ""])
    assert named["conditions"]["repository_name"]["include"] == ["docs-*"]  # type: ignore[index]
    with pytest.raises(RulesetRefused, match="Name the repositories"):
        ruleset_request("x", "branch", "~ALL", ["deletion"], repositories=["  "])
    own = ruleset_request("x", "branch", "~ALL", ["deletion"])
    assert "repository_name" not in own["conditions"]  # type: ignore[operator]


def test_an_organization_ruleset_is_posted_to_the_organization_and_said_from_the_answer() -> None:
    body = ruleset_request(
        "Org main", "branch", "~DEFAULT_BRANCH", ["non_fast_forward"], repositories=["~ALL"]
    )
    api = FakeApi({
        ("GET", "/orgs/acme/rulesets"): [],
        ("POST", "/orgs/acme/rulesets"): {**body, "id": 7},
    })
    said = create_ruleset(api, "acme", body, organization=True)
    assert said == "Made the ruleset Org main in the organization acme, as described."
    ((method, path, sent),) = api.sent
    assert (method, path) == ("POST", "/orgs/acme/rulesets") and sent == body
    api.answers[("POST", "/orgs/acme/rulesets")] = {**body, "enforcement": "disabled"}
    assert "but GitHub has it as:" in create_ruleset(api, "acme", body, organization=True)


def test_an_organization_ruleset_with_a_taken_name_or_no_owner_sends_nothing_new() -> None:
    body = ruleset_request("Org main", "branch", "~ALL", ["deletion"], repositories=["~ALL"])
    taken = FakeApi({("GET", "/orgs/acme/rulesets"): [{"name": "ORG MAIN", "id": 1}]})
    with pytest.raises(RulesetRefused, match="the organization acme already has a ruleset"):
        create_ruleset(taken, "acme", body, organization=True)
    assert taken.sent == []
    refused = FakeApi({
        ("GET", "/orgs/acme/rulesets"): [],
        ("POST", "/orgs/acme/rulesets"): GitHubRestError("403 Forbidden", status=403),
    })
    with pytest.raises(RulesetRefused, match="needs an organization owner"):
        create_ruleset(refused, "acme", body, organization=True)


# -- RS-3: create and remove classic branch protection --------------------------------

PATH = "/repos/o/r/branches/main/protection"
PROTECTED: dict[str, Any] = {
    "url": "https://api.github.com/x",
    "required_pull_request_reviews": {"required_approving_review_count": 2},
    "enforce_admins": {"enabled": False},
    "allow_force_pushes": {"enabled": False},
    "allow_deletions": {"enabled": False},
}
UNPROTECTED = GitHubRestError("404 Branch not protected", status=404)


def test_the_first_protection_is_a_pull_request_with_force_pushes_and_deletion_blocked() -> None:
    body = starter_body(2)
    assert body["required_pull_request_reviews"] == {"required_approving_review_count": 2}
    assert body["allow_force_pushes"] is False and body["allow_deletions"] is False
    assert set(body) >= {"required_status_checks", "enforce_admins", "restrictions"}
    assert starter_body(0)["required_pull_request_reviews"] is None
    with pytest.raises(ProtectionRefused, match="0 to 10"):
        starter_body(11)


def test_protecting_a_branch_reads_first_then_says_what_github_returned() -> None:
    api = FakeApi({("GET", PATH): UNPROTECTED, ("PUT", PATH): PROTECTED})
    said = protect_branch(api, "o/r", "main", approvals=2)
    assert said.startswith("Protected main in o/r: ")
    ((method, path, body),) = api.sent
    assert (method, path) == ("PUT", PATH)
    assert body["required_pull_request_reviews"] == {"required_approving_review_count": 2}


def test_a_branch_already_protected_is_never_overwritten() -> None:
    api = FakeApi({("GET", PATH): PROTECTED})
    with pytest.raises(ProtectionRefused, match="already protected"):
        protect_branch(api, "o/r", "main")
    assert api.sent == []


def test_a_refused_protection_says_so_and_a_missing_branch_is_not_taken_for_unprotected() -> None:
    api = FakeApi({
        ("GET", PATH): UNPROTECTED,
        ("PUT", PATH): GitHubRestError("403 Forbidden", status=403),
    })
    with pytest.raises(ProtectionRefused, match="needs admin access"):
        protect_branch(api, "o/r", "main")
    gone = FakeApi({("GET", PATH): GitHubRestError("404 Branch not found", status=404)})
    with pytest.raises(ProtectionRefused, match="could not be read"):
        read_protection(gone, "o/r", "main")


def test_removing_protection_confirms_from_a_second_read() -> None:
    reads = iter([PROTECTED, UNPROTECTED])

    def read(_query: Any) -> Any:
        found = next(reads)
        if isinstance(found, Exception):
            raise found
        return found

    api = FakeApi({("GET", PATH): read})
    said = remove_protection(api, "o/r", "main", seen=PROTECTED)
    assert said == "Removed all protection from main in o/r. GitHub shows it unprotected."
    assert [(m, p) for m, p, _b in api.sent] == [("DELETE", PATH)]


def test_protection_changed_since_it_was_read_is_a_conflict_and_nothing_is_sent() -> None:
    changed = {**PROTECTED, "enforce_admins": {"enabled": True}}
    api = FakeApi({("GET", PATH): changed})
    with pytest.raises(ProtectionRefused, match="changed on GitHub since you looked"):
        remove_protection(api, "o/r", "main", seen=PROTECTED)
    assert api.sent == []


def test_removing_protection_that_is_still_there_afterwards_is_not_claimed() -> None:
    api = FakeApi({("GET", PATH): PROTECTED})
    with pytest.raises(ProtectionRefused, match="still protected"):
        remove_protection(api, "o/r", "main", seen=PROTECTED)
    gone = FakeApi({("GET", PATH): UNPROTECTED})
    assert "nothing to remove" in remove_protection(gone, "o/r", "main", seen=PROTECTED)
    assert gone.sent == []


# -- RS-1: a team or an app as a bypass actor -----------------------------------------

RULESET: dict[str, Any] = {
    "name": "Protect main",
    "target": "branch",
    "enforcement": "active",
    "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
    "rules": [{"type": "deletion"}],
    "bypass_actors": [
        {"actor_type": "RepositoryRole", "actor_id": 5, "bypass_mode": "always"},
        {"actor_type": "Team", "actor_id": 12, "bypass_mode": "pull_request"},
    ],
}


def test_the_sheet_lists_the_teams_and_apps_that_may_bypass() -> None:
    assert ruleset_values(RULESET)["bypass_others"] == ("team 12 (pull requests only)",)
    assert bypass_others(RULESET["bypass_actors"]) == ("team 12 (pull requests only)",)


def test_adding_a_team_and_an_app_sends_them_and_keeps_the_roles() -> None:
    body = ruleset_body(
        RULESET, {"bypass_others": ("team 12 (pull requests only)", "team 30", "App 7")}
    )
    assert body["bypass_actors"] == [
        {"actor_type": "Team", "actor_id": 12, "bypass_mode": "pull_request"},
        {"actor_type": "Team", "actor_id": 30, "bypass_mode": "always"},
        {"actor_type": "Integration", "actor_id": 7, "bypass_mode": "always"},
        {"actor_type": "RepositoryRole", "actor_id": 5, "bypass_mode": "always"},
    ]


def test_taking_every_team_and_app_off_keeps_the_roles_and_an_untouched_list_keeps_all() -> None:
    body = ruleset_body(RULESET, {"bypass_others": ()})
    assert body["bypass_actors"] == [
        {"actor_type": "RepositoryRole", "actor_id": 5, "bypass_mode": "always"}
    ]
    kept = ruleset_body(RULESET, {"bypass_roles": ("admins", "maintainers")})
    team = {"actor_type": "Team", "actor_id": 12, "bypass_mode": "pull_request"}
    assert team in kept["bypass_actors"]  # type: ignore[operator]


def test_a_bypass_line_that_is_not_a_team_or_an_app_is_refused_before_anything_is_sent() -> None:
    with pytest.raises(ValueError, match="is not a team or an app"):
        ruleset_body(RULESET, {"bypass_others": ("docs-team",)})
