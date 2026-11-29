"""A single repository's ruleset delete, and a new bypass actor in an edit (RS-1).

The organization delete is covered in ``test_rulesets_teams_roles.py``; this is
the repository's own, which uses a different path and the same typed-name rule.
"""

from __future__ import annotations

import pytest

from quill.core.github.resource_engine import ResourceError, delete
from quill.core.github.resource_specs import spec_for
from quill.core.github.rest_transport import GitHubRestError
from quill.core.github.rulesets import bypass_roles, ruleset_body
from tests.github_api_fake import FakeGitHubApi


def test_a_repository_ruleset_is_deleted_at_its_own_path_and_only_that_one() -> None:
    api = FakeGitHubApi()
    spec = spec_for("repo_rulesets")
    assert spec is not None and spec.typed_delete

    said = delete(api, spec, "acme/site", "42")

    assert said == "Deleted the ruleset 42."
    assert api.writes() == [("DELETE", "/repos/acme/site/rulesets/42", None)]


def test_the_organization_delete_is_a_different_path() -> None:
    api = FakeGitHubApi()
    spec = spec_for("org_rulesets")
    assert spec is not None

    delete(api, spec, "acme", "42")

    assert api.writes() == [("DELETE", "/orgs/acme/rulesets/42", None)]


def test_a_refused_delete_says_so_and_is_not_reported_as_done() -> None:
    api = FakeGitHubApi()
    api.answer(
        "DELETE",
        "/repos/acme/site/rulesets/42",
        GitHubRestError("403 Must have admin rights to Repository.", status=403),
    )
    spec = spec_for("repo_rulesets")
    assert spec is not None

    with pytest.raises(ResourceError) as caught:
        delete(api, spec, "acme/site", "42")

    assert "Deleted" not in str(caught.value)


_RAW = {
    "name": "Protect main",
    "target": "branch",
    "enforcement": "active",
    "bypass_actors": [
        {"actor_type": "Team", "actor_id": 77, "bypass_mode": "pull_request"},
        {"actor_type": "Integration", "actor_id": 9, "bypass_mode": "always"},
    ],
    "rules": [],
}


def test_adding_a_bypass_role_keeps_the_team_and_the_app_and_adds_the_role() -> None:
    body = ruleset_body(_RAW, {"bypass_roles": ("maintainers",)})

    actors = body["bypass_actors"]
    assert {"actor_type": "Team", "actor_id": 77, "bypass_mode": "pull_request"} in actors
    assert {"actor_type": "Integration", "actor_id": 9, "bypass_mode": "always"} in actors
    assert {"actor_type": "RepositoryRole", "actor_id": 2, "bypass_mode": "always"} in actors
    assert len(actors) == 3
    assert bypass_roles(actors) == ("maintainers",)


def test_clearing_the_roles_leaves_teams_and_apps_alone() -> None:
    raw = {
        **_RAW,
        "bypass_actors": [
            *_RAW["bypass_actors"],
            {"actor_type": "RepositoryRole", "actor_id": 5, "bypass_mode": "pull_request"},
        ],
    }

    body = ruleset_body(raw, {"bypass_roles": ()})

    assert body["bypass_actors"] == _RAW["bypass_actors"]


def test_a_role_already_held_keeps_its_bypass_mode() -> None:
    raw = {
        **_RAW,
        "bypass_actors": [
            {"actor_type": "RepositoryRole", "actor_id": 5, "bypass_mode": "pull_request"}
        ],
    }

    body = ruleset_body(raw, {"bypass_roles": ("admins", "writers")})

    modes = {a["actor_id"]: a["bypass_mode"] for a in body["bypass_actors"]}
    assert modes == {5: "pull_request", 4: "always"}
