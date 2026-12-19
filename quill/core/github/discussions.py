"""Bounded, read-only GitHub Discussions views: the list, one discussion, and the spotlight.

Each discussion's details carry its poll as a table (option, votes,
percentage, your vote). Pinned (spotlight) lists the pinned discussions in
GitHub's order; pinning itself has no API, which :data:`PIN_NOT_IN_API` says.
"""

from __future__ import annotations

from typing import Any

from quill.core.github.discussion_actions import (
    POLL_FIELDS,
    parse_poll,
    poll_heading,
    poll_table,
)
from quill.core.github.explore_models import ExploreRow, GitHubExploreError, _text
from quill.core.github.rest_transport import GitHubRestError, request_json, rest_failure_message

_PAGE_SIZE = 50
_MAX_LIMIT = 100
_MAX_BODY_CHARS = 8_000

_DISCUSSIONS_QUERY = """
query($owner:String!, $repo:String!, $first:Int!, $after:String) {
  repository(owner:$owner, name:$repo) {
    discussions(first:$first, after:$after, orderBy:{field:UPDATED_AT,direction:DESC}) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        number title bodyText url createdAt updatedAt closed
        author { login }
        category { name emoji isAnswerable }
        answer { isAnswer bodyText url author { login } }
        POLL
      }
    }
  }
}
""".replace("POLL", POLL_FIELDS)
_DISCUSSION_QUERY = """
query($owner:String!, $repo:String!, $number:Int!) {
  repository(owner:$owner, name:$repo) {
    discussion(number:$number) {
      number title bodyText url createdAt updatedAt closed
      author { login }
      category { name emoji isAnswerable }
      answer { isAnswer bodyText url author { login } }
      POLL
    }
  }
}
""".replace("POLL", POLL_FIELDS)
# Repository > Discussions > Pinned (spotlight): the discussions pinned at the top
# of the repository's Discussions page, in the order GitHub shows them. GitHub's
# API reads them (Repository.pinnedDiscussions) but has no mutation to pin,
# unpin or reorder one, so this place is read only (api_coverage.json says so).
_PINNED_QUERY = """
query($owner:String!, $repo:String!) {
  repository(owner:$owner, name:$repo) {
    pinnedDiscussions(first:10) {
      totalCount
      nodes {
        pinnedBy { login }
        discussion {
          number title bodyText url createdAt updatedAt closed
          author { login }
          category { name emoji isAnswerable }
          answer { isAnswer bodyText url author { login } }
          POLL
        }
      }
    }
  }
}
""".replace("POLL", POLL_FIELDS)

#: Said wherever pinning would be offered: why the spotlight is read only.
PIN_NOT_IN_API = (
    "GitHub's API reads pinned discussions but cannot pin, unpin or reorder one; "
    "do that on the discussion's page on GitHub (Open on GitHub)."
)


_REDIRECTS = (301, 302, 303, 307, 308)


def _request(token: str, query: str, variables: dict[str, object]) -> dict[str, Any]:
    """One GraphQL read for the Discussions places; refusals said in words.

    It goes through :func:`request_json`, so it shares the host's rate-limit
    pacing and observation, the response cap and the redirect refusal; a rate
    limit or wait is said as such rather than as an access refusal.
    """
    try:
        reply = request_json(
            token, "POST", "/graphql", body={"query": query, "variables": variables}
        )
    except GitHubRestError as exc:
        if exc.status in _REDIRECTS:
            raise GitHubExploreError(
                "GitHub redirected the Discussions request; credentials were not forwarded."
            ) from exc
        raise GitHubExploreError(rest_failure_message("load GitHub Discussions", exc)) from exc
    payload = reply.data
    if not isinstance(payload, dict):
        raise GitHubExploreError("GitHub returned an invalid Discussions response.")
    errors = payload.get("errors")
    if errors:
        messages = [row.get("message", "error") for row in errors if isinstance(row, dict)]
        raise GitHubExploreError(
            "; ".join(str(message) for message in messages) or "GitHub rejected the request."
        )
    data = payload.get("data")
    if not isinstance(data, dict):
        raise GitHubExploreError("GitHub returned no Discussions data.")
    return data


def map_discussion(row: Any, repository: str) -> ExploreRow:
    """One discussion node as a Workbench row: its label, and details with any poll."""
    number = row.get("number") if isinstance(row, dict) else 0
    if isinstance(number, bool) or not isinstance(number, int) or number <= 0:
        raise GitHubExploreError("GitHub returned a Discussion without a valid number.")
    title = _text(row.get("title"))[:512]
    body = _text(row.get("bodyText"))[:_MAX_BODY_CHARS]
    url = _text(row.get("url"))[:2048]
    author_data = row.get("author")
    author = _text(author_data.get("login")) if isinstance(author_data, dict) else "unknown"
    category_data = row.get("category")
    category = _text(category_data.get("name")) if isinstance(category_data, dict) else ""
    emoji = _text(category_data.get("emoji")) if isinstance(category_data, dict) else ""
    updated_at = _text(row.get("updatedAt"))
    created_at = _text(row.get("createdAt"))
    closed = bool(row.get("closed", False))
    answer_data = row.get("answer")
    answer = answer_data if isinstance(answer_data, dict) else None
    answer_body = _text(answer.get("bodyText"))[:2_000] if answer else ""
    answer_author_data = answer.get("author") if answer else None
    answer_author = (
        _text(answer_author_data.get("login")) if isinstance(answer_author_data, dict) else ""
    )
    state = "closed" if closed else "open"
    answer_status = f"Answered by {answer_author}." if answer_author else "Unanswered."
    category_label = f"{emoji} {category}".strip()
    label = f"#{number} {title} ({category_label}; {answer_status[:-1]})"
    details = [
        f"{repository} Discussion #{number}: {title}",
        f"Category: {category_label or 'uncategorized'}",
        f"Author: {author}",
        f"State: {state}",
        f"Created: {created_at}",
        f"Updated: {updated_at}",
        answer_status,
    ]
    if body:
        details.extend(["", body])
    poll = parse_poll(row.get("poll"))
    if poll is not None:
        # The poll as a table: option, votes, percentage, your vote.
        details.extend(["", poll_heading(poll), "Option, votes, percent, your vote:"])
        details.extend(poll_table(poll))
    if answer_body:
        details.extend(["", "Chosen answer:", answer_body])
    if url:
        details.extend(["", url])
    return ExploreRow(
        label=label,
        detail="\n".join(details),
        url=url,
        repo=repository,
        kind="discussion",
        key=str(number),
        updated_at=updated_at,
        title=title,
    )


def list_discussions(
    token: str | None,
    repository: str,
    *,
    limit: int = 50,
) -> tuple[list[ExploreRow], bool, str]:
    """Fetch an ordered, bounded page; incomplete pagination is never hidden."""
    if not token:
        raise GitHubExploreError("Sign in to GitHub to view repository Discussions.")
    parts = repository.split("/", 1)
    if len(parts) != 2 or not all(part.strip() for part in parts):
        raise GitHubExploreError("Enter a repository as owner/repo to view Discussions.")
    requested = max(1, min(limit, _MAX_LIMIT))
    page_size = min(_PAGE_SIZE, requested)
    after: str | None = None
    rows: list[ExploreRow] = []
    skipped = 0
    while len(rows) < requested:
        data = _request(
            token,
            _DISCUSSIONS_QUERY,
            {
                "owner": parts[0],
                "repo": parts[1],
                "first": min(page_size, requested - len(rows)),
                "after": after,
            },
        )
        try:
            connection = data["repository"]["discussions"]
            nodes = connection["nodes"]
            page_info = connection["pageInfo"]
            total_count = connection["totalCount"]
        except (KeyError, TypeError) as exc:
            raise GitHubExploreError("GitHub returned incomplete Discussions data.") from exc
        if not isinstance(nodes, list) or not isinstance(page_info, dict):
            raise GitHubExploreError("GitHub returned malformed Discussions pagination data.")
        for row in nodes:
            try:
                rows.append(map_discussion(row, repository))
            except GitHubExploreError:
                skipped += 1
        has_next = page_info.get("hasNextPage")
        if not isinstance(has_next, bool):
            raise GitHubExploreError("GitHub returned invalid Discussions page status.")
        if not has_next:
            return rows, True, _skipped_note(skipped)
        cursor = page_info.get("endCursor")
        if not isinstance(cursor, str) or not cursor or cursor == after:
            raise GitHubExploreError("GitHub returned an invalid Discussions page cursor.")
        after = cursor
        if len(rows) >= requested:
            warning = (
                f"Showing {len(rows)} of {total_count} discussions; more results are available."
                if isinstance(total_count, int) and total_count > len(rows)
                else "More Discussions may exist beyond this page."
            )
            return (
                rows[:requested],
                False,
                " ".join(filter(None, (warning, _skipped_note(skipped)))),
            )
    return rows[:requested], True, _skipped_note(skipped)


def _skipped_note(skipped: int) -> str:
    """Said when GitHub listed discussions it would not describe (deleted or hidden)."""
    if not skipped:
        return ""
    noun = "discussion" if skipped == 1 else "discussions"
    return f"{skipped} {noun} could not be shown: GitHub returned them without their details."


def fetch_discussion(token: str | None, repository: str, number: int) -> ExploreRow:
    """Fetch one discussion by its exact repository number."""
    if not token:
        raise GitHubExploreError("Sign in to GitHub to view repository Discussions.")
    parts = repository.split("/", 1)
    if len(parts) != 2 or not all(part.strip() for part in parts):
        raise GitHubExploreError("Enter a repository as owner/repo to view Discussions.")
    if number <= 0:
        raise GitHubExploreError("Discussion numbers must be positive.")
    data = _request(
        token,
        _DISCUSSION_QUERY,
        {"owner": parts[0], "repo": parts[1], "number": number},
    )
    try:
        discussion = data["repository"]["discussion"]
    except (KeyError, TypeError) as exc:
        raise GitHubExploreError("GitHub returned incomplete Discussion data.") from exc
    if not isinstance(discussion, dict):
        raise GitHubExploreError(f"Discussion #{number} was not found in {repository}.")
    return map_discussion(discussion, repository)


def list_pinned_discussions(token: str | None, repository: str) -> list[ExploreRow]:
    """The spotlight: pinned discussions first to last, as GitHub orders them (read only)."""
    if not token:
        raise GitHubExploreError("Sign in to GitHub to view repository Discussions.")
    owner, _sep, name = repository.partition("/")
    if not owner.strip() or not name.strip():
        raise GitHubExploreError("Enter a repository as owner/repo to view Discussions.")
    data = _request(token, _PINNED_QUERY, {"owner": owner, "repo": name})
    repo = data.get("repository")
    connection = repo.get("pinnedDiscussions") if isinstance(repo, dict) else None
    nodes = connection.get("nodes") if isinstance(connection, dict) else None
    if not isinstance(nodes, list):
        raise GitHubExploreError("GitHub returned incomplete pinned Discussions data.")
    # A pin whose discussion is gone or hidden comes back null; the rest still show.
    pins = [n for n in nodes if isinstance(n, dict) and isinstance(n.get("discussion"), dict)]
    rows: list[ExploreRow] = []
    for place, pin in enumerate(pins, start=1):
        try:
            found = map_discussion(pin.get("discussion"), repository)
        except GitHubExploreError:
            continue
        by = pin.get("pinnedBy")
        who = _text(by.get("login")) if isinstance(by, dict) else ""
        pinned = f"Pinned {place} of {len(pins)}" + (f", by {who}." if who else ".")
        rows.append(
            ExploreRow(
                label=f"{place}. {found.label}",
                detail=f"{pinned}\n{found.detail}\n\n{PIN_NOT_IN_API}",
                url=found.url,
                repo=found.repo,
                kind=found.kind,
                key=found.key,
                updated_at=found.updated_at,
                title=found.title,
            )
        )
    return rows


__all__ = [
    "PIN_NOT_IN_API",
    "fetch_discussion",
    "list_discussions",
    "list_pinned_discussions",
    "map_discussion",
]
