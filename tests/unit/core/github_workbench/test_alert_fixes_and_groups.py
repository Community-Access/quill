"""Linked fixes (GX11d), alerts grouped by package or rule (GX11e), a list read whole (GX11a).

Recorded answers only: a fake GitHub, no network.
"""

from __future__ import annotations

from itertools import islice
from types import SimpleNamespace
from typing import Any

from quill.core.github.alert_fixes import fix_links, fix_values
from quill.core.github.alert_groups import alert_groups, group_alerts
from quill.core.github.every_page import Paging
from quill.core.github.explore import MOST_ROWS, GitHubExploreClient
from quill.core.github.notifications import GitHubSecurityAlert, list_security_alerts
from quill.core.github.quick_table_security import SECURITY_QUICK
from quill.core.github.rest_transport import GitHubRestError, RestResponse

_API = "https://api.github.com"


class Api:
    """GET answers by path; a list in pages of *size*, the next named in ``Link``."""

    def __init__(self, answers: dict[str, Any], size: int = 100, refuse: str = "") -> None:
        self.answers, self.size, self.refuse = answers, size, refuse
        self.sent: list[tuple[str, dict[str, str]]] = []

    def rest(self, method: str, path: str, *, body: Any = None, query: Any = None) -> RestResponse:
        assert method == "GET" and body is None
        asked = dict(query or {})
        self.sent.append((path, asked))
        if self.refuse and self.refuse in path:
            raise GitHubRestError("Resource not accessible", status=403)
        data = self.answers.get(path, [])
        if not isinstance(data, list):
            return RestResponse(200, {}, data)
        start = int(asked.get("after", "0"))
        headers = {}
        if start + self.size < len(data):
            nxt = start + self.size
            headers["link"] = f'<{_API}{path}?per_page={self.size}&after={nxt}>; rel="next"'
        return RestResponse(200, headers, data[start : start + self.size])


# -- GX11d ------------------------------------------------------------------------------------


def _dependabot(number: int = 4) -> dict[str, Any]:
    return {
        "number": number,
        "dependency": {"package": {"name": "lodash"}},
        "security_advisory": {"ghsa_id": "GHSA-35jh-r3h4-6jhm", "severity": "high"},
    }


def _pull(
    number: int, title: str, body: str = "", state: str = "open", merged: bool = False
) -> dict[str, Any]:
    return {
        "number": number,
        "title": title,
        "body": body,
        "state": state,
        "html_url": f"https://github.com/o/r/pull/{number}",
        "pull_request": {"merged_at": "2026-11-01" if merged else None},
    }


def test_a_dependabot_alert_links_to_the_pull_request_that_names_its_advisory() -> None:
    api = Api({
        "/repos/o/r/dependabot/alerts/4": _dependabot(),
        "/search/issues": {
            "items": [
                _pull(9, "Bump lodash from 4.17.20 to 4.17.19", "something else"),
                _pull(12, "Bump lodash from 4.17.20 to 4.17.21", "fixes ghsa-35JH-r3h4-6jhm"),
                {"number": 3, "title": "an issue, not a pull request"},
            ]
        },
    })
    found = fix_links(api, "o/r", "dependabot/alerts", 4)
    assert found.words.splitlines() == [
        "Pull request #12, open, for this advisory: Bump lodash from 4.17.20 to 4.17.21",
        "Pull request #9, open, about lodash: Bump lodash from 4.17.20 to 4.17.19",
    ]
    assert found.link == "https://github.com/o/r/pull/12"
    query = next(q for p, q in api.sent if p == "/search/issues")
    assert query["q"] == 'repo:o/r is:pr author:app/dependabot "lodash" in:title'


def test_a_merged_pull_request_is_said_merged_and_none_found_points_at_github() -> None:
    api = Api({
        "/repos/o/r/dependabot/alerts/4": _dependabot(),
        "/search/issues": {"items": [_pull(5, "Bump lodash", state="closed", merged=True)]},
    })
    assert "#5, merged" in fix_links(api, "o/r", "dependabot/alerts", 4).words
    none = Api({"/repos/o/r/dependabot/alerts/4": _dependabot(), "/search/issues": {"items": []}})
    said = fix_links(none, "o/r", "dependabot/alerts", 4)
    assert "No Dependabot pull request for lodash was found" in said.words and not said.link


def test_a_refused_lookup_is_said_and_is_never_no_fix() -> None:
    api = Api({"/repos/o/r/dependabot/alerts/4": _dependabot()}, refuse="search")
    said = fix_links(api, "o/r", "dependabot/alerts", 4).words
    assert "could not be read" in said and "this is not a none" in said
    gone = Api({}, refuse="alerts")
    assert "could not be read" in fix_links(gone, "o/r", "code-scanning/alerts", 2).words


def test_a_code_scanning_alert_says_where_it_was_last_seen_and_claims_no_fix() -> None:
    sha = "abcdef1234567890"
    api = Api({
        "/repos/o/r/code-scanning/alerts/2": {
            "fixed_at": "2026-11-20T10:00:00Z",
            "most_recent_instance": {"commit_sha": sha},
        },
        f"/repos/o/r/commits/{sha}/pulls": [{"number": 31}, {"number": 33}],
    })
    found = fix_links(api, "o/r", "code-scanning/alerts", 2)
    assert found.words == (
        "Fixed 2026-11-20. GitHub last saw this alert at commit abcdef1, in pull requests "
        "#31, #33. GitHub does not name the change that fixed a code scanning alert."
    )
    assert found.link == f"https://github.com/o/r/commit/{sha}"


def test_a_secret_gives_the_commit_it_was_found_in_and_still_says_to_revoke_it() -> None:
    sha = "0123456789abcdef"
    api = Api({
        "/repos/o/r/secret-scanning/alerts/8/locations": [
            {"type": "commit", "details": {"commit_sha": sha}},
            {"type": "issue_title", "details": {}},
        ],
        f"/repos/o/r/commits/{sha}/pulls": [],
    })
    found = fix_links(api, "o/r", "secret-scanning/alerts", 8)
    assert found.words.startswith("The secret was found in commit 0123456, in no pull request.")
    assert "Revoke it where it was issued" in found.words
    values = fix_values(api, {"repo": "o/r", "alert_path": "secret-scanning/alerts", "number": "8"})
    assert values["fix_link"].endswith(sha)


def test_the_fix_page_is_looked_up_and_the_static_note_is_gone() -> None:
    from quill.core.github.sheets_security import SECURITY_ALERT

    keys = [f.key for f in SECURITY_ALERT.sheet.fields()]
    assert "fix_note" in keys and "fix_link" in keys
    assert any(read.fetch is fix_values for read in SECURITY_ALERT.reads)


# -- GX11e ------------------------------------------------------------------------------------


def _org_alert(repo: str, package: str, ghsa: str, severity: str) -> dict[str, Any]:
    return {
        "repository": {"full_name": repo},
        "dependency": {"package": {"name": package}},
        "security_advisory": {"ghsa_id": ghsa, "severity": severity},
    }


def test_the_organization_view_says_lodash_high_in_five_repositories() -> None:
    rows = [_org_alert(f"acme/r{i}", "lodash", "GHSA-1", "high") for i in range(5)]
    rows += [_org_alert("acme/r0", "left-pad", "GHSA-2", "low")]
    code = [
        {
            "repository": {"full_name": "acme/r1"},
            "rule": {"id": "js/eval", "security_severity_level": "critical"},
            "tool": {"name": "CodeQL"},
        }
    ]
    secrets = [
        {"repository": {"full_name": "acme/r2"}, "secret_type_display_name": "GitHub token"}
    ] * 2
    api = Api(
        {
            "/orgs/acme/dependabot/alerts": rows,
            "/orgs/acme/code-scanning/alerts": code,
            "/orgs/acme/secret-scanning/alerts": secrets,
        },
        size=4,
    )
    said = alert_groups(api, {"org": "acme"}, whole=True)
    assert said.splitlines() == [
        "Open security alerts in acme, grouped by what they are about, worst first.",
        "js/eval (CodeQL), critical: 1 alert in 1 repository (code scanning).",
        "lodash, high: 5 alerts in 5 repositories (Dependabot).",
        "left-pad, low: 1 alert in 1 repository (Dependabot).",
        "GitHub token: 2 alerts in 1 repository (secret scanning).",
        "Read every page: 9 alerts in 4 pages.",
    ]
    secret = next(q for p, q in api.sent if "secret-scanning" in p)
    assert secret["hide_secret"] == "true"


def test_a_repository_view_counts_advisories_and_says_a_refused_kind_is_not_zero() -> None:
    rows = [
        {
            "dependency": {"package": {"name": "x"}},
            "security_advisory": {"ghsa_id": g, "severity": "medium"},
        }
        for g in ("GHSA-a", "GHSA-b", "GHSA-b")
    ]
    api = Api({"/repos/o/r/dependabot/alerts": rows}, refuse="code-scanning")
    said = alert_groups(api, {"repo": "o/r"}, whole=False)
    assert "x, medium: 3 alerts, 2 advisories (Dependabot)." in said
    assert "in 1 repository" not in said  # a repository's own list does not say where
    assert "Code scanning: GitHub would not show these to you, so this is not a zero." in said


def test_nothing_open_is_said_and_the_group_commands_never_write() -> None:
    api = Api({})
    said = alert_groups(api, {"repo": "o/r"}, Paging(), whole=False)
    assert said.startswith("No open security alerts in o/r.")
    assert group_alerts({}) == []
    grouping = [q for q in SECURITY_QUICK if q.verb.startswith("alert_groups")]
    assert len(grouping) == 2 and not any(q.writes for q in grouping)


def test_both_scopes_are_quick_commands_that_read_every_page() -> None:
    by = {q.verb: q for q in SECURITY_QUICK}
    assert by["alert_groups_repo"].menu == ("repository",) and by["alert_groups_repo"].paged
    assert by["alert_groups_org"].menu == ("organization",) and by["alert_groups_org"].paged


# -- GX11a ------------------------------------------------------------------------------------


class _Repo:
    """PyGithub's lazy list: counts how many rows the caller drew."""

    def __init__(self, total: int) -> None:
        self.total, self.drawn = total, 0

    def _rows(self) -> Any:
        for i in range(self.total):
            self.drawn += 1
            yield SimpleNamespace(
                number=i + 1,
                state="open",
                security_advisory=None,
                dependency=None,
                html_url="",
                created_at=None,
            )

    def get_dependabot_alerts(self, state: str) -> Any:
        return self._rows()

    def get_codescan_alerts(self, state: str) -> Any:
        return iter(())

    def get_secret_scanning_alerts(self, *_a: Any, **_k: Any) -> Any:
        return iter(())


def test_a_repositorys_alert_list_reads_past_the_first_fifty() -> None:
    repo = _Repo(230)
    out = list_security_alerts(repo, limit=MOST_ROWS, take=lambda it, n: list(islice(it, n)))
    assert len([a for a in out if a.alert_type == "Dependabot"]) == 230
    assert repo.drawn == 230


def test_the_security_view_asks_for_every_row_and_says_when_the_ceiling_cut_it() -> None:
    asked: list[int] = []

    def alerts(_repo: str, *, limit: int) -> list[GitHubSecurityAlert]:
        asked.append(limit)
        return [GitHubSecurityAlert(i + 1, "open", "high", "p", "s") for i in range(MOST_ROWS)]

    provider = SimpleNamespace(
        fetch_security_alerts=alerts, _gh=object(), _repo=lambda _name: object()
    )
    client = GitHubExploreClient(provider)  # type: ignore[arg-type]
    result = client.fetch_with_status("security", repo="o/r", limit=50)
    assert asked == [MOST_ROWS] and len(result.items) == MOST_ROWS
    assert f"first {MOST_ROWS}" in result.warning
