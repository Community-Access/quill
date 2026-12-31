"""Bounded, source-aware fetches for the GitHub personal attention queue."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from quill.core.github.attention_queue import QUEUE_CATEGORIES
from quill.core.github.attention_queue_summaries import summarize_queue_rows
from quill.core.github.explore_models import (
    ExploreRow,
    GitHubExploreError,
    _issue_row,
    _rows,
    _text,
)
from quill.core.github.fetch_results import GitHubFetchResult
from quill.core.github.review_requests import (
    TEAM_SOURCE,
    as_team_request,
    is_direct_request,
    review_request_searches,
)

if TYPE_CHECKING:
    from quill.core.github.items_provider import GitHubItemsProvider


_REPOS_PER_SEARCH = 5
"""Repositories named in one search; GitHub joins several ``repo:`` qualifiers with OR."""

_SEARCH_BUDGET = 20
"""Searches one refresh may make; GitHub allows 30 a minute for search."""


def _rate_limited(text: str) -> bool:
    lowered = text.casefold()
    return "rate limit" in lowered or "429" in lowered


def _merge(found: dict[str, ExploreRow], raw: object, label: str) -> None:
    """Add one search result to the queue, folding it into a row it repeats."""
    row = _issue_row(raw, label)
    key = (row.url or f"{row.repo}/{row.kind}/{row.key}").casefold()
    if label == TEAM_SOURCE:
        earlier = found[key].detail.splitlines()[0] if key in found else ""
        if is_direct_request(earlier):
            return  # asked of you by name, not only of your team
        row = as_team_request(row)
        if earlier:  # assigned or mentioned too: the row says the team
            rest = row.detail.split("\n", 1)[1]
            also = earlier.removeprefix("Also: ")
            found[key] = replace(row, detail=f"Also: {also}, {label}\n{rest}")
            return
    if key in found:
        previous = found[key]
        sources = list(dict.fromkeys((previous.detail.splitlines()[0], label)))
        updated = max(previous.updated_at, row.updated_at)
        found[key] = ExploreRow(
            previous.label,
            f"Also: {', '.join(sources)}\n{previous.label}\nUpdated: {updated}\n{row.url}",
            previous.url or row.url,
            previous.repo or row.repo,
            previous.kind or row.kind,
            previous.key or row.key,
            updated,
            previous.title or row.title,
        )
    else:
        found[key] = row


def account_login(provider: GitHubItemsProvider) -> str:
    """Return the signed-in login for account-scoped local queue state."""
    if not provider.is_authenticated:
        raise GitHubExploreError("Sign in to GitHub for this account view.")
    user = provider._gh.get_user()  # noqa: SLF001
    login = _text(getattr(user, "login", "")).strip()
    if not login:
        raise GitHubExploreError("Could not determine the signed-in GitHub user.")
    return login


def fetch_attention_queue(
    provider: GitHubItemsProvider,
    *,
    repositories: tuple[str, ...] | list[str] = (),
    categories: tuple[str, ...] | list[str] = (),
    limit: int = 50,
) -> GitHubFetchResult[ExploreRow]:
    """Combine assignments, requested reviews, mentions, and failed-check PRs.

    Each pull request row then carries its one-sentence summary, read for the
    whole queue in one request (:mod:`~quill.core.github.attention_queue_summaries`).
    """
    if not provider.is_authenticated:
        raise GitHubExploreError("Sign in to GitHub to load your attention queue.")
    limit = max(1, min(limit, 100))
    login = account_login(provider)
    selected_categories = [key for key, _label in QUEUE_CATEGORIES if key in categories]
    if not selected_categories:
        selected_categories = [key for key, _label in QUEUE_CATEGORIES]
    selected_repositories = list(
        dict.fromkeys(repo.strip() for repo in repositories if repo.strip())
    )
    if any("/" not in repository for repository in selected_repositories):
        raise GitHubExploreError("Queue repositories must use owner/repo format.")
    queries: dict[str, tuple[tuple[str, str], ...]] = {
        "assigned": (("Assigned", f"is:open assignee:{login}"),),
        # Yours by name, then those asked of a team you are on (GH-R-143).
        "review_requested": review_request_searches(login),
        "mentioned": (("Mentioned", f"is:open mentions:{login}"),),
        # Your own pull requests whose checks failed: not every failing PR you can see.
        "failed_checks": (("Failed checks", f"is:open is:pr status:failure author:{login}"),),
    }
    # Repositories share a search, a few at a time, instead of one search per
    # repository per category; a rate limit or the search budget stops the
    # whole queue and says so, instead of firing every remaining search into
    # the same refusal (#4689 row 21).
    scopes: list[tuple[str, ...]] = [
        tuple(selected_repositories[i : i + _REPOS_PER_SEARCH])
        for i in range(0, len(selected_repositories), _REPOS_PER_SEARCH)
    ] or [()]
    searches = [
        (chunk, label, query)
        for chunk in scopes
        for label, query in (pair for key in selected_categories for pair in queries[key])
    ]
    warnings: list[str] = []
    found: dict[str, ExploreRow] = {}
    for done, (chunk, label, query) in enumerate(searches):
        if done >= _SEARCH_BUDGET:
            left = len(searches) - done
            warnings.append(
                f"Attention queue: stopped after {done} searches; {left} more were not run, "
                "so it covers only part of what you chose. Choose fewer repositories."
            )
            break
        scope = f" in {', '.join(chunk)}" if chunk else " across repositories"
        source = f"{label}{scope}"
        scoped_query = " ".join([query, *(f"repo:{repository}" for repository in chunk)])
        before = len(warnings)
        try:
            matches = provider._gh.search_issues(scoped_query)  # noqa: SLF001
            raws = _rows(matches, limit, source=source, warnings=warnings)
        except Exception as exc:  # noqa: BLE001 - keep other queue sources available
            warnings.append(f"{source}: could not load results: {exc}")
            raws = []
        if any(_rate_limited(text) for text in warnings[before:]):
            warnings.append(
                "Attention queue: GitHub's search rate limit was reached, so the queue "
                "stopped early and covers only part of what you chose. Wait a minute and "
                "refresh."
            )
            for raw in raws:
                _merge(found, raw, label)
            break
        for raw in raws:
            _merge(found, raw, label)
    rows = sorted(
        found.values(),
        key=lambda row: (row.updated_at, row.repo.casefold(), row.key),
        reverse=True,
    )
    if len(rows) > limit:
        warnings.append(f"Attention queue: showing the first {limit} items; more may exist")
    # One batched GraphQL request says where each pull request stands. Its gaps
    # are said, but they do not make the queue itself incomplete.
    summarized, summary_note = summarize_queue_rows(
        rows[:limit], getattr(provider, "fetch_pull_summaries", None)
    )
    return GitHubFetchResult(
        summarized,
        complete=not warnings,
        warning="; ".join([*warnings, *([summary_note] if summary_note else [])]),
    )


__all__ = ["account_login", "fetch_attention_queue"]
