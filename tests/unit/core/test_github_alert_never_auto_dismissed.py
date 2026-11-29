"""Nothing dismisses a security alert unless a person chose it, and why (GX11f).

``test_github_alert_triage.py`` shows the explicit path works. These are the
negative half: every route that *reads*, *previews* or is *refused* sends no
write at all, so there is no way to close an alert that nobody asked to close.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.github import alert_triage
from quill.core.github.across_alerts import apply_dismiss, match_for, plan_dismiss
from quill.core.github.alert_triage import GitHubAlertTriageMixin
from quill.core.github.items_errors import GitHubItemsError
from quill.core.github.rest_transport import RestResponse


class _Api:
    """Answers GETs from a table and records every request, writes included."""

    def __init__(self, open_alerts: dict[str, list[dict[str, Any]]]) -> None:
        self.open_alerts = open_alerts
        self.requests: list[tuple[str, str]] = []

    def rest(self, method: str, path: str, *, body: Any = None, query: Any = None) -> Any:
        self.requests.append((method, path))
        if method == "GET":
            repo = path.removeprefix("/repos/").removesuffix("/dependabot/alerts")
            return SimpleNamespace(status=200, data=self.open_alerts.get(repo, []), headers={})
        return SimpleNamespace(status=200, data={"state": "dismissed"}, headers={})

    @property
    def writes(self) -> list[tuple[str, str]]:
        return [r for r in self.requests if r[0] != "GET"]


def _alert(number: int) -> dict[str, Any]:
    return {
        "number": number,
        "state": "open",
        "security_advisory": {"ghsa_id": "GHSA-1", "summary": "Prototype pollution"},
        "dependency": {"package": {"name": "lodash"}, "manifest_path": "package.json"},
    }


def _api() -> _Api:
    return _Api({"a/one": [_alert(3)], "a/two": [_alert(5), _alert(6)]})


def test_finding_and_previewing_the_matches_sends_no_write() -> None:
    api = _api()

    match = match_for(api, "a/one", "Dependabot", 3)
    plan = plan_dismiss(api, match, ["a/one", "a/two"], "tolerable_risk")

    assert [step.action for step in plan.steps] == ["dismiss", "dismiss"]
    assert api.requests, "the preview should have read the alerts"
    assert api.writes == []


@pytest.mark.parametrize("reason", ["", "because", "false positive", "TOLERABLE_RISK"])
def test_a_plan_without_one_of_githubs_reasons_is_refused_before_any_request(
    reason: str,
) -> None:
    api = _api()
    match = match_for(api, "a/one", "Dependabot", 3)
    before = len(api.requests)

    with pytest.raises(ValueError, match="is not a reason"):
        plan_dismiss(api, match, ["a/one"], reason)

    assert len(api.requests) == before and api.writes == []


def test_applying_a_plan_whose_steps_are_skipped_or_blocked_writes_nothing() -> None:
    api = _api()
    match = match_for(api, "a/one", "Dependabot", 3)
    plan = plan_dismiss(api, match, ["a/empty"], "tolerable_risk")
    assert plan.steps[0].action == "skip"

    results = apply_dismiss(api, match, plan)

    assert [r.ok for r in results] == [True]
    assert api.writes == []


def test_an_alert_closed_since_the_preview_is_not_written_again() -> None:
    api = _api()
    match = match_for(api, "a/one", "Dependabot", 3)
    plan = plan_dismiss(api, match, ["a/one"], "tolerable_risk")
    api.open_alerts["a/one"] = []  # somebody else closed it meanwhile

    (result,) = apply_dismiss(api, match, plan)

    assert result.ok is False
    assert api.writes == []


class _Provider(GitHubAlertTriageMixin):
    _token = "tok"  # noqa: S105

    def _require_write_access(self, action: str) -> None:
        return None


@pytest.fixture
def wire(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str, Any]]:
    sent: list[tuple[str, str, Any]] = []

    def fake(token: object, method: str, path: str, *, body: Any = None, query: Any = None, **_k):
        sent.append((method, path, body))
        return RestResponse(200, {}, [])

    monkeypatch.setattr(alert_triage, "request_json", fake)
    return sent


@pytest.mark.parametrize("reason", ["", "wontfix", "false_positive"])
def test_dismissing_with_no_valid_reason_sends_nothing(
    wire: list[tuple[str, str, Any]], reason: str
) -> None:
    # "false_positive" is code scanning's wording; Dependabot's is "inaccurate".
    with pytest.raises(GitHubItemsError):
        _Provider().set_security_alert_state("o/r", "dependabot", 7, dismiss=True, reason=reason)

    assert wire == []


def test_reading_closed_alerts_only_ever_reads(wire: list[tuple[str, str, Any]]) -> None:
    _Provider().fetch_closed_security_alerts("o/r")

    assert wire and {method for method, _path, _body in wire} == {"GET"}


def test_reopening_asks_for_open_and_never_carries_a_dismissal(
    wire: list[tuple[str, str, Any]],
) -> None:
    with pytest.raises(GitHubItemsError):  # the empty reply does not confirm it; that is fine
        _Provider().set_security_alert_state("o/r", "dependabot", 7, dismiss=False)

    assert wire == [("PATCH", "/repos/o/r/dependabot/alerts/7", {"state": "open"})]
