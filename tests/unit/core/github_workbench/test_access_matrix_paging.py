"""Access matrix paging and failure wording (#4708 rows 14 and 15)."""

from __future__ import annotations

from typing import Any

from quill.core.github import access_matrix
from quill.core.github.rest_transport import GitHubRestError, RestResponse


class _PagedApi:
    """Answers by path; a list given as pages is served page by page with Link headers."""

    host = "github.com"

    def __init__(self, answers: dict[str, Any]) -> None:
        self.answers = answers
        self.calls: list[tuple[str, dict[str, str]]] = []

    def rest(self, method: str, path: str, *, body: Any = None, query: Any = None) -> RestResponse:
        query = dict(query or {})
        self.calls.append((path, query))
        answer = self.answers.get(path, [])
        if isinstance(answer, BaseException):
            raise answer
        if isinstance(answer, tuple):  # (pages, next_host)
            pages, host = answer
            page = int(query.get("page", "1"))
            headers = {}
            if page < len(pages):
                headers["link"] = f'<https://{host}{path}?per_page=100&page={page + 1}>; rel="next"'
            return RestResponse(200, headers, pages[page - 1])
        return RestResponse(200, {}, answer)


def _base(**more: Any) -> dict[str, Any]:
    return {"/orgs/acme": {"default_repository_permission": "read"}, **more}


def test_every_page_of_the_repositories_is_read() -> None:
    first = [{"full_name": f"acme/r{n}"} for n in range(100)]
    second = [{"full_name": "acme/last"}]
    api = _PagedApi(_base(**{"/orgs/acme/repos": ([first, second], "api.github.com")}))
    api.answers["/orgs/acme"] = {"default_repository_permission": "read"}

    found = access_matrix.read_access(api, "acme", teams_too=False)  # type: ignore[arg-type]

    assert len(found.repos) == 101
    assert found.repos[-1] == "acme/last"
    assert not any(note.startswith("Incomplete list") for note in found.notes)


def test_a_list_that_cannot_be_followed_is_marked_incomplete() -> None:
    first = [{"full_name": "acme/a"}]
    api = _PagedApi(_base(**{"/orgs/acme/repos": ([first, first], "evil.example.com")}))

    found = access_matrix.read_access(api, "acme", teams_too=False)  # type: ignore[arg-type]

    assert found.repos == ["acme/a"]
    assert any(note.startswith("Incomplete list: the repositories.") for note in found.notes), (
        found.notes
    )


def _direct_failure(status: int | None) -> list[str]:
    api = _PagedApi(
        _base(**{
            "/orgs/acme/repos": [{"full_name": "acme/site"}],
            "/repos/acme/site/collaborators": GitHubRestError("no", status=status),
        })
    )
    return access_matrix.read_access(api, "acme", teams_too=False).notes  # type: ignore[arg-type]


def test_a_refused_collaborator_list_is_named_by_its_real_category() -> None:
    forbidden = " ".join(_direct_failure(403))
    missing = " ".join(_direct_failure(404))
    broken = " ".join(_direct_failure(500))
    offline = " ".join(_direct_failure(None))

    assert "only to admins or owners" in forbidden
    assert "only to admins" not in missing and "does not show the list" in missing
    assert "only to admins" not in broken and "could not answer right now" in broken
    assert "only to admins" not in offline and "could not reach GitHub" in offline
