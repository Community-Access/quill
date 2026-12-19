"""Authenticated, redirect-refusing transport for GitHub Projects GraphQL."""

from __future__ import annotations

from typing import Any

from quill.core.github.auth_diagnostics import github_exception_hint
from quill.core.github.project_models import GitHubProjectsError
from quill.core.github.rate_limits import is_wait_message
from quill.core.github.rest_transport import GitHubRestError, request_json

_REDIRECTS = (301, 302, 303, 307, 308)

_NOT_FOUND = "GitHub found no such Project or item, or will not show it to this account."
_FORBIDDEN = (
    "GitHub refused: this account may not change this Project. It needs write access to "
    "the Project, and a sign-in with the project scope."
)
_SCOPES = (
    "GitHub refused: your sign-in lacks the project scope. Sign in with GitHub again, from "
    "Manage GitHub Accounts, to grant it."
)

_REFUSALS = (("INSUFFICIENT_SCOPES", _SCOPES), ("FORBIDDEN", _FORBIDDEN), ("NOT_FOUND", _NOT_FOUND))


def refusal_words(errors: object) -> str:
    """GraphQL *errors* as one plain sentence, GitHub's own words after it."""
    rows = [row for row in errors if isinstance(row, dict)] if isinstance(errors, list) else []
    kinds = {str(row.get("type", "")) for row in rows}
    said = "; ".join(str(row.get("message", "")) for row in rows if row.get("message"))
    lead = next(
        (words for kind, words in _REFUSALS if kind in kinds),
        "",
    )
    if not lead:
        return said or "GitHub rejected the request."
    return f"{lead} GitHub said: {said}" if said else lead


def request_graphql(token: str, query: str, variables: dict[str, object]) -> dict[str, Any]:
    if not token.strip():
        raise GitHubProjectsError("Sign in to GitHub to view or update Projects.")
    try:
        # request_json: the host's rate-limit pacing, the response cap, Dry Run
        # and the redirect refusal, shared with every other GitHub request.
        reply = request_json(
            token, "POST", "/graphql", body={"query": query, "variables": variables}
        )
    except GitHubRestError as exc:
        raise GitHubProjectsError(_failure_words(exc)) from exc
    payload = reply.data
    if not isinstance(payload, dict):
        raise GitHubProjectsError("GitHub returned an invalid Projects response.")
    errors = payload.get("errors")
    if errors:
        raise GitHubProjectsError(refusal_words(errors))
    data = payload.get("data")
    if not isinstance(data, dict):
        raise GitHubProjectsError("GitHub returned no Projects data.")
    return data


__all__ = ["refusal_words", "request_graphql"]


def _failure_words(exc: GitHubRestError) -> str:
    """A failed Projects request in words; a rate limit is said as one, not as a refusal."""
    said = str(exc.args[0]) if exc.args else ""
    if is_wait_message(said):
        return said
    if exc.status in _REDIRECTS:
        return "GitHub redirected the Projects request; credentials were not forwarded."
    if exc.status in (401, 403, 429):
        return (
            github_exception_hint(exc)
            or "GitHub denied the Projects request. Check token and organization access."
        )
    if exc.status == 404:
        return _NOT_FOUND
    if exc.status is None:
        return f"GitHub Projects request failed: {said}"
    detail = str(exc.data.get("message", "")) if isinstance(exc.data, dict) else ""
    return f"GitHub returned HTTP {exc.status} for Projects." + (
        f" GitHub said: {detail}" if detail else ""
    )
