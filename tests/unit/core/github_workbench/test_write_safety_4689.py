"""#4689 rows 1-10 and 17: Workbench writes are reported, gated and aimed safely.

Each test fails on the code before its fix. Against recorded fakes only; nothing
reaches GitHub.
"""

from __future__ import annotations

from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.github.access import AccessRow, plan_add, plan_remove
from quill.core.github.account_desk import SAFE_MODE_WRITE_SENTENCE, AccountDesk
from quill.core.github.across_by_name import survey
from quill.core.github.across_changes import apply, plan_move_open
from quill.core.github.batch import BatchItem, run
from quill.core.github.dry_run import DRY_RUN, DryRunStop, SafeModeStop, stop_request_if_dry
from quill.core.github.github_names import GitHubNameError, name_problem
from quill.core.github.items_errors import GitHubItemsError
from quill.core.github.permissions import REPO_ROLES, ViewerContext, WriteTier, check
from quill.core.github.rest_transport import GitHubRestError, request_json
from quill.core.github.row_admin import delete_milestone
from quill.core.github.sheet_engine import load, save, sentence
from quill.core.github.sheets_labels import LABEL
from quill.core.github.write_requirements import COMMAND_REQUIREMENTS, EDITOR_REQUIREMENTS
from quill.core.workbench.properties import FieldChange
from tests.github_api_fake import FakeGitHubApi

_KNOWN_KINDS = {"repo", "org", "team", "scope", "viewer", "self", "sign_in", "local"}


@pytest.fixture
def dry() -> Iterator[None]:
    DRY_RUN.set(True)
    yield
    DRY_RUN.set(False)


@pytest.fixture
def safe_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")


class _Refuse:
    def open(self, *_a: object, **_k: object) -> object:
        raise AssertionError("a refused write reached the network")


def _provider(token: str | None = "t") -> Any:
    from quill.core.github.items_provider import GitHubItemsProvider

    provider = GitHubItemsProvider.__new__(GitHubItemsProvider)
    provider._token = token
    return provider


# -- Row 1: a failed re-read after a save ---------------------------------------------

_IDENT = {"repo": "o/r", "name": "bug"}


def _label_api() -> FakeGitHubApi:
    api = FakeGitHubApi()

    def label() -> dict[str, str]:
        if api.writes():  # GitHub took the write, then the re-read fails
            raise GitHubRestError("Server Error", status=502)
        return {"name": "bug", "color": "d73a4a", "description": "Old"}

    api.answer("GET", "/repos/o/r/labels/bug", label)
    return api


def test_row1_a_save_whose_reread_fails_is_saved_and_said_unconfirmed() -> None:
    api = _label_api()
    loaded = load(api, LABEL, _IDENT)
    change = FieldChange("description", "Description", "Old", "New")
    outcome = save(api, LABEL, _IDENT, [change], loaded=loaded.values)
    assert ("PATCH", "/repos/o/r/labels/bug", {"description": "New"}) in api.writes()
    assert [c.key for c in outcome.done] == ["description"] and outcome.ok
    assert outcome.after["description"] == "New"
    said = sentence("Label bug", outcome)
    assert said.startswith("Label bug: description New.")
    assert "Saved, but could not read it back to confirm: Server Error" in said


def test_row1_a_batch_item_whose_reread_fails_is_done_not_failed() -> None:
    api = _label_api()
    loaded = load(api, LABEL, _IDENT)
    recorded: list[list[FieldChange]] = []
    results = run(
        api,
        LABEL,
        [BatchItem("bug", _IDENT, loaded.values)],
        [FieldChange("description", "Description", "Old", "New")],
        pace=0,
        done=lambda _item, changes: recorded.append(changes),
    )
    assert [r.status for r in results] == ["Done"]
    assert "could not read it back" in results[0].detail
    assert [c.key for c in recorded[0]] == ["description"]


# -- Row 2: write requirements GitHub's roles can satisfy --------------------------------


def test_row2_every_write_requirement_names_a_known_kind_and_repository_role() -> None:
    for command, (requirement, _tier) in {**COMMAND_REQUIREMENTS, **EDITOR_REQUIREMENTS}.items():
        for token in (t for t in requirement.split("+") if t):
            kind, _, value = token.partition(":")
            assert kind in _KNOWN_KINDS, (command, token)
            if kind == "repo":
                assert value in REPO_ROLES, (command, token)


def test_row2_a_writer_may_delete_a_release_and_an_unknown_requirement_refuses() -> None:
    requirement, tier = COMMAND_REQUIREMENTS["github.workbench.delete_release"]
    assert check(requirement, ViewerContext(repo_role="write"), tier) == ""
    assert check("repo:push", ViewerContext(repo_role="admin")) != ""  # not a role: refused
    assert "does not know what this needs" in check("mystery:thing", ViewerContext())
    assert check("local", ViewerContext()) == ""


# -- Row 3: Safe Mode at every GitHub door ---------------------------------------------


def test_row3_safe_mode_refuses_rest_writes_and_mutations_before_the_network(
    safe_mode: None,
) -> None:
    with pytest.raises(SafeModeStop, match="Safe Mode, so it did not send DELETE"):
        request_json("t", "DELETE", "/repos/o/r/labels/bug", opener=_Refuse())
    mutation = "mutation { addStar(input: {starrableId: 1}) { clientMutationId } }"
    with pytest.raises(SafeModeStop):
        stop_request_if_dry("POST", "/graphql", {"query": mutation})
    stop_request_if_dry("POST", "/graphql", {"query": "query { viewer { login } }"})
    stop_request_if_dry("GET", "/repos/o/r", None)


def test_row3_safe_mode_refuses_pygithub_writes_too(safe_mode: None) -> None:
    with pytest.raises(DryRunStop) as stopped:
        _provider()._require_write_access("merge a pull request")
    assert stopped.value.sentence == (
        "QUILL is in Safe Mode, so it did not merge a pull request. Nothing was changed."
    )


# -- Row 5: reads that need an account are not writes ----------------------------------


def test_row5_dry_run_and_safe_mode_leave_the_notification_inbox_readable(
    dry: None, safe_mode: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.github.notification_triage as triage

    inbox = object()
    monkeypatch.setattr(triage, "fetch_notification_inbox", lambda _t, **_k: inbox)
    assert _provider().fetch_notification_inbox() is inbox


def test_row5_dry_run_leaves_reactions_and_pending_deployments_readable(
    dry: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.github.reactions as reactions
    import quill.core.github.run_actions as run_actions

    rows = [{"content": "heart", "user": {"login": "jeff"}}]
    monkeypatch.setattr(
        reactions, "request_json", lambda *_a, **_k: SimpleNamespace(status=200, data=rows)
    )
    monkeypatch.setattr(
        run_actions,
        "request_json",
        lambda *_a, **_k: SimpleNamespace(status=200, data=[]),
    )
    provider = _provider()
    monkeypatch.setattr(provider, "fetch_viewer_login", lambda: "jeff", raising=False)
    assert provider.fetch_my_reactions("o/r", "issue", 7) == frozenset({"heart"})
    assert provider.fetch_pending_deployments("o/r", 9) == ()
    with pytest.raises(DryRunStop):
        provider._require_write_access("add a reaction")


def test_row5_a_read_still_needs_a_signed_in_account() -> None:
    with pytest.raises(GitHubItemsError, match="To read notifications you need a signed-in"):
        _provider(None).fetch_notification_inbox()


# -- Row 6: typed names never steer an API path --------------------------------------


@pytest.mark.parametrize(
    ("who", "kind"),
    [
        ("docs/../admins", "team"),
        ("kelly?role=admin", "person"),
        ("kelly#x", "person"),
        ("kelly@example.com", "person"),
        ("..", "team"),
    ],
)
def test_row6_a_name_that_is_not_a_github_name_is_refused(who: str, kind: str) -> None:
    with pytest.raises(GitHubNameError):
        plan_add("repository", {"repo": "o/r"}, who, kind, "write")


def test_row6_real_names_still_build_their_paths() -> None:
    team = plan_add("repository", {"repo": "o/r"}, "@doc-writers", "team", "write")
    assert team.path == "/orgs/o/teams/doc-writers/repos/o/r"
    person = plan_add("organization", {"org": "acme"}, " kelly ", "person", "member")
    assert person.path == "/orgs/acme/memberships/kelly"
    assert name_problem("acme/../etc", "repository")
    with pytest.raises(GitHubNameError):
        plan_add("team", {"org": "acme", "team": "docs"}, "acme/..", "repository", "read")


def test_row6_codeowners_names_that_are_not_github_names_are_never_looked_up() -> None:
    from quill.core.github.codeowners_check import check_owners

    asked: list[tuple[str, ...]] = []

    def user(login: str) -> str:
        asked.append((login,))
        return "write"

    def team(org: str, slug: str) -> bool:
        asked.append((org, slug))
        return True

    results = check_owners(
        "* @acme/docs/../admins @kelly?x @jeff\n", user_permission=user, team_can_push=team
    )
    states = {r.owner: r.state for r in results}
    assert states == {"@acme/docs/../admins": "problem", "@kelly?x": "problem", "@jeff": "ok"}
    assert asked == [("jeff",)]


# -- Rows 3 and 7: the other providers use the same gate ---------------------------------


@pytest.mark.parametrize(
    "make",
    [
        lambda: (
            __import__("quill.core.github.org_admin", fromlist=["x"]).GitHubOrgAdmin("t")._write
        ),
        lambda: (
            __import__("quill.core.github.issue_relations", fromlist=["x"])
            .GitHubIssueRelations("t")
            ._write
        ),
        lambda: (
            __import__("quill.core.github.issue_housekeeping", fromlist=["x"])
            .GitHubIssueHousekeeping("t")
            ._require_write_access
        ),
        lambda: (
            __import__("quill.core.github.repo_actions", fromlist=["x"])
            .GitHubRepoActions("t")
            ._require_write_access
        ),
    ],
)
def test_row7_each_provider_write_check_stops_in_dry_run_and_safe_mode(
    make: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    gate = make()
    gate("change something")  # signed in, neither switch on: allowed
    DRY_RUN.set(True)
    try:
        with pytest.raises(DryRunStop, match="Dry run"):
            gate("change something")
    finally:
        DRY_RUN.set(False)
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    with pytest.raises(SafeModeStop):
        gate("change something")


def test_row7_repo_actions_reads_stay_open_in_dry_run(dry: None) -> None:
    from quill.core.github.repo_actions import GitHubRepoActions

    GitHubRepoActions("t")._require_sign_in("list Actions caches")
    with pytest.raises(GitHubItemsError):
        GitHubRepoActions(None)._require_sign_in("list Actions caches")


# -- Row 8: removing an organization member is destructive ------------------------------


def test_row8_removing_an_organization_member_is_destructive() -> None:
    member = plan_remove("organization", {"org": "acme"}, AccessRow("kelly", "person", "member"))
    assert member.method == "DELETE" and member.path == "/orgs/acme/memberships/kelly"
    assert member.tier is WriteTier.DESTRUCTIVE
    invited = plan_remove("organization", {"org": "acme"}, AccessRow("sam", "invited", "member"))
    assert invited.tier is WriteTier.ACCESS
    collaborator = plan_remove("repository", {"repo": "o/r"}, AccessRow("kelly", "person", "read"))
    assert collaborator.tier is WriteTier.ACCESS


# -- Row 9: partial moves are said and kept ---------------------------------------------


class _AcrossApi:
    def __init__(self, answers: dict[tuple[str, str], Any]) -> None:
        self.answers = answers
        self.sent: list[tuple[str, str, Any]] = []

    def rest(self, method: str, path: str, *, body: Any = None, query: Any = None) -> Any:
        answer = self.answers.get((method, path))
        if method != "GET":
            self.sent.append((method, path, body))
            if isinstance(answer, Exception):
                raise answer
            return SimpleNamespace(status=200, data={}, headers={})
        if callable(answer):
            answer = answer(query or {})
        if answer is None:
            raise RuntimeError(f"404 Not Found: {path}")
        return SimpleNamespace(status=200, data=answer, headers={})


def test_row9_a_move_that_stops_part_way_reports_and_logs_what_moved() -> None:
    api = _AcrossApi({
        ("GET", "/repos/a/one"): {"default_branch": "main", "permissions": {"push": True}},
        ("GET", "/repos/a/one/milestones"): [
            {"title": "1.0", "number": 1, "state": "open", "open_issues": 2, "closed_issues": 0},
            {"title": "1.1", "number": 2, "state": "open", "open_issues": 0, "closed_issues": 0},
        ],
        ("GET", "/repos/a/one/milestones/1"): {"state": "open"},
        ("GET", "/repos/a/one/issues"): lambda q: (
            [{"number": 7}, {"number": 8}] if q.get("page") == "1" else []
        ),
        ("PATCH", "/repos/a/one/issues/8"): RuntimeError("403 Forbidden"),
    })  # fmt: skip
    found = survey(api, "milestones", ["a/one"])
    row = found.row("1.0")
    assert row is not None
    (one,) = apply(api, plan_move_open(found, row, "1.1"))
    assert not one.ok
    assert one.said.startswith("moved 1 open items to 1.1 (#7); then #8:")
    assert one.log is not None and "#7" in one.log.summary


# -- Row 10: the milestone on page two ---------------------------------------------------


def test_row10_delete_milestone_finds_a_milestone_past_the_first_page() -> None:
    api = FakeGitHubApi()
    first = [{"title": f"m{n}", "number": n} for n in range(1, 101)]
    second = [{"title": "2027.1", "number": 205, "open_issues": 1, "closed_issues": 2}]
    api.answer("GET", "/repos/o/r/milestones?page=1", first)
    api.answer("GET", "/repos/o/r/milestones?page=2", second)
    said = delete_milestone(api, "o/r", "2027.1")
    assert ("DELETE", "/repos/o/r/milestones/205", None) in api.writes()
    assert said == "Deleted the milestone 2027.1. Its 3 issues stay, with no milestone."


# -- Row 17: Account Desk in Safe Mode ---------------------------------------------------


def test_row17_follow_and_star_are_refused_in_safe_mode_even_with_a_permissive_hook() -> None:
    api = FakeGitHubApi()
    desk = AccountDesk(api, SimpleNamespace(), safe_mode=lambda: True)  # type: ignore[arg-type]
    hit = SimpleNamespace(login="kelly", kind="User")
    assert desk.toggle_follow(hit) == SAFE_MODE_WRITE_SENTENCE  # type: ignore[arg-type]
    assert desk.toggle_star("o/r") == SAFE_MODE_WRITE_SENTENCE
    assert api.calls == []
