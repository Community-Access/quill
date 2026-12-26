"""Resolve one watched failed check to its verified Actions job, never by display name."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, TypeGuard
from urllib.parse import urlsplit

from quill.core.github.merge_readiness import load_readiness
from quill.core.github.pull_request_watch import FailureOffer, repair_offer_is_current
from quill.core.github.run_failure_digest import clean_log_line
from quill.core.github.workbench_api import GitHubApi
from quill.stability.redaction import redact_outbound_line, redact_text_for_bundle

_MAX_CHECKS = 100
_MAX_LOG_BYTES = 64_000
_MAX_REVIEW_CHARS = 12_000
_MAX_JOBS = 8
_FAILED = {"failure", "timed_out", "startup_failure"}


@dataclass(frozen=True, slots=True)
class WatchedJob:
    context_id: str
    check_id: int
    job_id: int
    run_id: int
    name: str


@dataclass(frozen=True, slots=True)
class WatchedEvidence:
    offer: FailureOffer
    job: WatchedJob
    text: str


def _positive(value: Any) -> TypeGuard[int]:
    return type(value) is int and 0 < value <= 2**63 - 1


def _current(api: GitHubApi, offer: FailureOffer, allowed: Callable[[], bool]) -> bool:
    if not allowed() or getattr(api, "local_key", None) != offer.target.account:
        return False
    ready = load_readiness(
        api,
        offer.target.repository,
        offer.target.number,
        complete_checks=True,
        checks_continue=allowed,
    )
    return allowed() and repair_offer_is_current(
        offer, offer.target, ready, explicitly_selected=True
    )


def _job_matches(data: Any, check_id: int, head: str, repo: str, api: GitHubApi) -> bool:
    if not isinstance(data, dict):
        return False
    raw = data.get("check_run_url")
    if not isinstance(raw, str):
        return False
    try:
        url = urlsplit(raw)
    except ValueError:
        return False
    # The response's identifier is evidence only. Never request an arbitrary URL.
    # Enterprise API paths use /api/v3; github.com uses api.github.com.
    host = str(getattr(api, "host", "")).casefold()
    api_host = "api.github.com" if host == "github.com" else host
    prefix = "" if host == "github.com" else "/api/v3"
    return (
        url.scheme == "https"
        and url.netloc.casefold() == api_host
        and url.path.casefold() == f"{prefix}/repos/{repo}/check-runs/{check_id}".casefold()
        and not url.query
        and not url.fragment
        and data.get("id") == check_id
        and data.get("head_sha") == head
        and data.get("status") == "completed"
        and data.get("conclusion") in _FAILED
        and _positive(data.get("run_id"))
    )


def resolve_watched_jobs(
    api: GitHubApi, offer: FailureOffer, *, allowed: Callable[[], bool]
) -> tuple[WatchedJob, ...]:
    """One bounded check page, then at most eight identity-verified job candidates.

    A check-run ID is only a candidate for the Actions job endpoint. Accept
    it only if the reply explicitly links that job to the same check and head.
    Missing, truncated or external checks remain unavailable, not guessed.
    """
    if not _current(api, offer, allowed):
        return ()
    repo = offer.target.repository
    response = api.rest(
        "GET",
        f"/repos/{repo}/commits/{offer.head}/check-runs",
        query={"per_page": str(_MAX_CHECKS)},
    )
    if not allowed() or response.status != 200 or not isinstance(response.data, dict):
        return ()
    rows = response.data.get("check_runs")
    if not isinstance(rows, list):
        return ()
    found: list[WatchedJob] = []
    ids: set[str] = set()
    for row in rows[:_MAX_CHECKS]:
        if not isinstance(row, dict):
            continue
        node_id = row.get("node_id")
        check_id = row.get("id")
        if (
            not isinstance(node_id, str)
            or node_id not in offer.failed_ids
            or node_id in ids
            or not _positive(check_id)
            or row.get("head_sha") != offer.head
            or row.get("status") != "completed"
            or row.get("conclusion") not in _FAILED
        ):
            continue
        ids.add(node_id)
        if len(ids) > _MAX_JOBS or not allowed():
            break
        try:
            job = api.rest("GET", f"/repos/{repo}/actions/jobs/{check_id}")
        except Exception:  # noqa: BLE001 - external checks need not be Actions jobs
            continue
        if not allowed():
            return ()
        if job.status != 200 or not _job_matches(job.data, check_id, offer.head, repo, api):
            continue
        found.append(
            WatchedJob(
                node_id,
                check_id,
                check_id,
                job.data["run_id"],
                redact_outbound_line(str(row.get("name") or "Unnamed check"))[:200],
            )
        )
    return tuple(found) if _current(api, offer, allowed) else ()


def _redacted_review(raw: str) -> str:
    # Refuse any suspected multiline private-key material wholesale; ordinary
    # bundle redaction runs before choosing a bounded tail so secrets cannot be
    # split or partially retained by truncation.
    if "PRIVATE KEY-----" in raw.upper():
        return "[Log omitted because it contains private-key material.]"
    cleaned = "\n".join(clean_log_line(line) for line in raw[:_MAX_LOG_BYTES].splitlines())
    safe = redact_text_for_bundle(cleaned)
    tail = safe.splitlines()[-40:]
    return "\n".join(tail)[-_MAX_REVIEW_CHARS:]


def inspect_watched_job(
    api: GitHubApi,
    offer: FailureOffer,
    job: WatchedJob,
    *,
    explicitly_selected: bool,
    allowed: Callable[[], bool],
    fetch_log: Callable[[str, int, int], str],
) -> WatchedEvidence | None:
    """Fetch only the selected verified job's bounded log after explicit approval."""
    if not explicitly_selected or job.context_id not in offer.failed_ids:
        return None
    # Re-resolve against the current PR; don't trust the previously displayed choice.
    if job not in resolve_watched_jobs(api, offer, allowed=allowed) or not allowed():
        return None
    raw = fetch_log(offer.target.repository, job.job_id, _MAX_LOG_BYTES)
    if not allowed() or not _current(api, offer, allowed):
        return None
    text = _redacted_review(raw)
    return WatchedEvidence(offer, job, text)
