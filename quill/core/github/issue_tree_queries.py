"""GitHub issue plan reads. Fixed GraphQL documents and bounded aliases."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

from quill.core.github.github_graphql import graphql_data, split_repo
from quill.core.github.issue_housekeeping import GitHubIssueHousekeeping
from quill.core.github.issue_tree import IssueNode, Page
from quill.core.github.items_errors import GitHubItemsError
from quill.core.github.items_provider import GitHubItem

FIELDS = """id databaseId number title state stateReason url locked
repository { nameWithOwner isArchived viewerPermission }
parent { id number } subIssuesSummary { total completed }
issueType { name } blockedBy(first:1) { totalCount }
closedByPullRequestsReferences(first:1) { totalCount }
viewerCanClose viewerCanReopen"""


def parse(raw: dict[str, Any], base: GitHubItem | None = None) -> IssueNode:
    repo = raw["repository"]
    parent = raw.get("parent") or {}
    summary = raw.get("subIssuesSummary") or {}
    return IssueNode(
        int(raw["number"]),
        raw["title"],
        raw["state"].lower(),
        raw["url"],
        False,
        node_id=raw["id"],
        database_id=int(raw.get("databaseId") or 0),
        repo=repo["nameWithOwner"],
        parent_id=parent.get("id", ""),
        parent_number=parent.get("number", 0),
        total=summary.get("total", 0),
        done=summary.get("completed", 0),
        permission=(repo.get("viewerPermission") or "").lower(),
        archived=bool(repo.get("isArchived")),
        locked=bool(raw.get("locked")),
        state_reason=raw.get("stateReason") or "",
        can_close=bool(raw.get("viewerCanClose")),
        can_reopen=bool(raw.get("viewerCanReopen")),
        issue_type=(raw.get("issueType") or {}).get("name", ""),
        blocked=bool((raw.get("blockedBy") or {}).get("totalCount")),
        linked=int((raw.get("closedByPullRequestsReferences") or {}).get("totalCount", 0)),
        author=base.author if base else "",
        body=base.body if base else "",
        labels=base.labels if base else (),
        assignees=base.assignees if base else (),
        comments=base.comments if base else 0,
        created_at=base.created_at if base else "",
        updated_at=base.updated_at if base else "",
        issue_fields=base.issue_fields if base else None,
    )


def local_node(item: GitHubItem, repo: str, *, anonymous: bool = False) -> IssueNode:
    return IssueNode(
        item.number,
        item.title,
        item.state,
        item.url,
        item.is_pr,
        author=item.author,
        labels=item.labels,
        assignees=item.assignees,
        body=item.body,
        comments=item.comments,
        created_at=item.created_at,
        updated_at=item.updated_at,
        issue_type=item.issue_type,
        repo=repo,
        node_id=f"{repo}#{item.number}",
        anonymous=anonymous and not item.is_pr,
    )


def enrich(token: str | None, repo: str, items: list[GitHubItem]) -> list[IssueNode]:
    if not token:
        return [local_node(item, repo, anonymous=True) for item in items]
    owner, name = split_repo(repo)
    result = []
    for start in range(0, len(items), 100):
        batch = items[start : start + 100]
        fields = " ".join(
            f"i{i}: issue(number:{int(row.number)}) {{ {FIELDS} }}"
            for i, row in enumerate(batch)
            if not row.is_pr
        )
        data = {}
        if fields:
            data = graphql_data(
                token,
                "query($owner:String!,$name:String!){repository(owner:$owner,name:$name){"
                + fields
                + "}}",
                {"owner": owner, "name": name},
                action="read issue parents",
            )["repository"]
        for i, row in enumerate(batch):
            raw = data.get(f"i{i}")
            result.append(parse(raw, row) if raw else local_node(row, repo))
    return result


def levels(token: str, parents: list[IssueNode], cursor: str = "") -> dict[str, Page]:
    result = {}
    for start in range(0, len(parents), 10):
        batch = parents[start : start + 10]
        args = ",".join(f"$id{i}:ID!" for i in range(len(batch)))
        fields = " ".join(
            f"p{i}:node(id:$id{i}){{... on Issue{{subIssues(first:100,after:$cursor){{"
            f"pageInfo{{hasNextPage endCursor}} nodes{{{FIELDS}}}}}}}}}"
            for i in range(len(batch))
        )
        values: dict[str, object] = {f"id{i}": row.node_id for i, row in enumerate(batch)}
        values["cursor"] = cursor or None
        data = graphql_data(
            token,
            "query(" + args + ",$cursor:String){rateLimit {remaining resetAt} " + fields + "}",
            values,
            action="read sub-issues",
        )
        rate = data.get("rateLimit") or {}
        for i, parent in enumerate(batch):
            source = data.get(f"p{i}")
            if not source:
                continue
            children = source["subIssues"]
            info = children["pageInfo"]
            rows = []
            for j, raw in enumerate(children["nodes"]):
                rows.append(
                    parse(raw)
                    if raw
                    else IssueNode(
                        0,
                        "Private issue",
                        "",
                        "",
                        False,
                        node_id=f"private-{parent.node_id}-{cursor}-{j}",
                        leaf_reason="Private issue",
                    )
                )
            next_cursor = info.get("endCursor") if info["hasNextPage"] else ""
            if info["hasNextPage"] and (not next_cursor or next_cursor == cursor):
                raise GitHubItemsError("The page did not advance. Refresh this issue.")
            result[parent.node_id] = Page(
                tuple(rows), next_cursor or "", rate.get("remaining"), rate.get("resetAt", "")
            )
        if rate.get("remaining", 100) >= 50:
            continue
        break
    return result


def children(token: str | None, parent: IssueNode, cursor: str = "") -> Page:
    if token:
        page = levels(token, [parent], cursor).get(parent.node_id)
        if page is None:
            raise GitHubItemsError("Check access to the parent and try again.")
        return page
    rows = []
    for child in GitHubIssueHousekeeping(None).sub_issues(parent.repo, parent.number):
        repo = "/".join(urlsplit(child.url).path.strip("/").split("/")[:2]) or parent.repo
        rows.append(
            local_node(
                GitHubItem(child.number, child.title, child.state, child.url, False),
                repo,
                anonymous=True,
            )
        )
    return Page(tuple(rows))
