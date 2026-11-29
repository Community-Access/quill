"""Slice C in the window: New Organization Ruleset from an organization's Rulesets, and
Protect Branch and Remove Protection from a branch's row. The handlers over stubbed
questions and a recorded fake of GitHub's API; nothing is shown and nothing is sent."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.github.items_provider import GitHubBranch
from quill.core.github.rest_transport import GitHubRestError
from tests.unit.core.test_github_across_held_writes import FakeApi

PATH = "/repos/o/r/branches/dev/protection"
PROTECTED: dict[str, Any] = {
    "url": "https://api.github.com/x",
    "required_pull_request_reviews": {"required_approving_review_count": 1},
    "enforce_admins": {"enabled": False},
}
UNPROTECTED = GitHubRestError("404 Branch not protected", status=404)


class _Base:
    signed_in = True

    def __init__(self, picks: list[int], texts: list[str], api: FakeApi, node: str = "") -> None:
        self.picks, self.texts, self.api = list(picks), list(texts), api
        self.said: list[str] = []
        self.asked: list[str] = []
        self.frame = SimpleNamespace(
            current=SimpleNamespace(key=node), reload=lambda: self.said.append("(reloaded)")
        )

    def github_api(self) -> Any:
        return self.api

    def _say(self, text: str) -> None:
        self.said.append(text)

    def _choose(self, *_a: Any) -> int:
        return self.picks.pop(0)

    def _confirm(self, _title: str, question: str) -> bool:
        self.asked.append(question)
        return True

    def _ask_text(self, *_a: Any, **_kw: Any) -> str:
        return self.texts.pop(0)

    def _background(self, _name: str, work: Any, done: Any) -> None:
        done(work())

    def _repo_for(self, ref: Any) -> str:
        return str(ref.instance)


def _ruleset_window(**kw: Any) -> Any:
    from quill.ui.github_workbench_new_ruleset import GitHubWorkbenchNewRulesetMixin

    class Window(_Base, GitHubWorkbenchNewRulesetMixin):
        def _check_rules(self, *_a: Any) -> list[int]:
            return [1]

    return Window(**kw)


def _protection_window(**kw: Any) -> Any:
    from quill.ui.github_workbench_branch_protection import GitHubWorkbenchProtectionMixin

    class Window(_Base, GitHubWorkbenchProtectionMixin):
        pass

    return Window(**kw)


def _branch(protected: bool) -> GitHubBranch:
    return GitHubBranch(name="dev", commit_sha="abc", protected=protected, default_branch="main")


# -- RS-2 -------------------------------------------------------------------------------


def test_new_organization_ruleset_asks_which_repositories_then_posts_to_the_organization() -> None:
    api = FakeApi({("GET", "/orgs/acme/rulesets"): []})
    # branches, every repository, the default branch, on
    window = _ruleset_window(picks=[0, 0, 0, 0], texts=["Org main"], api=api, node="org_rulesets")
    assert window._fits_new_org_ruleset(None) and not window._fits_new_ruleset(None)
    window._do_new_org_ruleset(SimpleNamespace(instance="acme"), None)
    (question,) = window.asked
    assert question.startswith("The ruleset Org main in the organization acme. ")
    ((method, path, body),) = api.sent
    assert (method, path) == ("POST", "/orgs/acme/rulesets")
    assert body["conditions"]["repository_name"] == {"include": ["~ALL"], "exclude": []}
    assert [r["type"] for r in body["rules"]] == ["non_fast_forward"]
    assert window.said[0] == "Made the ruleset Org main in the organization acme, as described."
    assert window.said[-1] == "(reloaded)"


def test_new_organization_ruleset_by_repository_name_pattern() -> None:
    api = FakeApi({("GET", "/orgs/acme/rulesets"): []})
    window = _ruleset_window(
        picks=[0, 1, 0, 1], texts=["Docs", "docs-*, site"], api=api, node="org_rulesets"
    )
    window._do_new_org_ruleset(SimpleNamespace(instance="acme"), None)
    ((_m, _p, body),) = api.sent
    assert body["conditions"]["repository_name"]["include"] == ["docs-*", "site"]
    assert body["enforcement"] == "disabled"


def test_new_organization_ruleset_sends_nothing_when_a_question_is_cancelled() -> None:
    api = FakeApi({})
    window = _ruleset_window(picks=[0, -1], texts=["Org main"], api=api, node="org_rulesets")
    window._do_new_org_ruleset(SimpleNamespace(instance="acme"), None)
    assert api.sent == [] and window.said == []


def test_the_organization_command_is_new_here_in_org_rulesets_only() -> None:
    from quill.core.github.item_shortcuts import NEW_HERE
    from quill.ui.github_workbench_development import DEVELOPMENT_VERBS

    assert NEW_HERE["org_rulesets"] == "github.workbench.new_org_ruleset"
    assert "new_org_ruleset" in DEVELOPMENT_VERBS
    here = _ruleset_window(picks=[], texts=[], api=FakeApi({}), node="repo_rulesets")
    assert not here._fits_new_org_ruleset(None) and here._fits_new_ruleset(None)


# -- RS-3 -------------------------------------------------------------------------------


def test_protect_branch_asks_says_what_it_will_do_then_reports_githubs_answer() -> None:
    api = FakeApi({("GET", PATH): UNPROTECTED, ("PUT", PATH): PROTECTED})
    window = _protection_window(picks=[], texts=["2"], api=api)
    row = _branch(protected=False)
    assert window._fits_protect_branch(row) and not window._fits_remove_protection(row)
    window._do_protect_branch(SimpleNamespace(instance="o/r"), row)
    (question,) = window.asked
    assert "a pull request with 2 approvals" in question and "force pushes" in question
    ((method, path, body),) = api.sent
    assert (method, path) == ("PUT", PATH)
    assert body["required_pull_request_reviews"] == {"required_approving_review_count": 2}
    assert window.said[0].startswith("Protected dev in o/r: ")
    assert window.said[-1] == "(reloaded)"


def test_protect_branch_refuses_a_bad_number_before_asking_or_sending() -> None:
    api = FakeApi({})
    window = _protection_window(picks=[], texts=["many"], api=api)
    window._do_protect_branch(SimpleNamespace(instance="o/r"), _branch(protected=False))
    assert window.said == ["Approvals are a whole number, 0 to 10. Nothing was protected."]
    assert window.asked == [] and api.sent == []


def test_remove_protection_says_what_it_has_asks_and_confirms_from_a_second_read() -> None:
    reads = iter([PROTECTED, PROTECTED, UNPROTECTED])

    def read(_query: Any) -> Any:
        found = next(reads)
        if isinstance(found, Exception):
            raise found
        return found

    api = FakeApi({("GET", PATH): read})
    window = _protection_window(picks=[], texts=[], api=api)
    row = _branch(protected=True)
    assert window._fits_remove_protection(row) and not window._fits_protect_branch(row)
    window._do_remove_protection(SimpleNamespace(instance="o/r"), row)
    (question,) = window.asked
    assert question.startswith("Remove all protection from dev in o/r? It has: ")
    assert [(m, p) for m, p, _b in api.sent] == [("DELETE", PATH)]
    assert window.said[0] == "Removed all protection from dev in o/r. GitHub shows it unprotected."


def test_remove_protection_changed_meanwhile_sends_nothing() -> None:
    changed = {**PROTECTED, "enforce_admins": {"enabled": True}}
    reads = iter([PROTECTED, changed])
    api = FakeApi({("GET", PATH): lambda _q: next(reads)})
    window = _protection_window(picks=[], texts=[], api=api)

    def background(_name: str, work: Any, done: Any) -> None:
        try:
            done(work())
        except Exception as exc:  # the window's own runner says a refusal this way
            window.said.append(str(exc))

    window._background = background
    window._do_remove_protection(SimpleNamespace(instance="o/r"), _branch(protected=True))
    assert api.sent == []
    assert "changed on GitHub since you looked" in window.said[0]


def test_the_branch_verbs_and_rows_are_registered_with_a_requirement() -> None:
    from quill.core.github.item_actions import GITHUB_ACTIONS
    from quill.core.github.write_requirements import COMMAND_REQUIREMENTS
    from quill.ui.github_workbench_development import DEVELOPMENT_VERBS

    for verb in ("protect_branch", "remove_protection"):
        assert verb in DEVELOPMENT_VERBS
        assert f"github.workbench.{verb}" in COMMAND_REQUIREMENTS
    rows = {row.command_id for row in GITHUB_ACTIONS.rows_for("branch")}
    assert {"github.workbench.protect_branch", "github.workbench.remove_protection"} <= rows


@pytest.mark.parametrize("protected", [True, False])
def test_a_row_that_is_not_a_branch_offers_neither(protected: bool) -> None:
    window = _protection_window(picks=[], texts=[], api=FakeApi({}))
    assert not window._fits_protect_branch(object()) and not window._fits_remove_protection(
        object()
    )
