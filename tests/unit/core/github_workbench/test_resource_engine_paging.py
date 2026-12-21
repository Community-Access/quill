"""Resource lists page past 100 rows or say they are partial (#4708 row 17)."""

from __future__ import annotations

from typing import Any

from quill.core.github import resource_engine as engine
from quill.core.github.resource_specs import spec_for
from quill.core.github.rest_transport import RestResponse


class _Pages:
    """Serves ``pages`` for any GET, linking each to the next at *link_host*."""

    host = "github.com"

    def __init__(self, pages: list[Any], link_host: str = "api.github.com") -> None:
        self.pages = pages
        self.link_host = link_host
        self.asked: list[tuple[str, dict[str, str]]] = []

    def rest(self, method: str, path: str, *, body: Any = None, query: Any = None) -> RestResponse:
        query = dict(query or {})
        self.asked.append((path, query))
        page = int(query.get("page", "1"))
        headers = {}
        if page < len(self.pages):
            headers["link"] = (
                f'<https://{self.link_host}{path}?per_page=100&page={page + 1}>; rel="next"'
            )
        return RestResponse(200, headers, self.pages[page - 1])


def _spec(key: str) -> engine.ResourceSpec:
    found = spec_for(key)
    assert found is not None, key
    return found


def test_a_plain_list_is_read_past_its_first_hundred() -> None:
    spec = _spec("my_followers")
    api = _Pages([[{"login": "a"}], [{"login": "b"}]])
    warnings: list[str] = []

    rows = engine.fetch(api, spec, "acme", warnings)  # type: ignore[arg-type]

    assert [r.key for r in rows] == ["my_followers:a", "my_followers:b"]
    assert not any("Incomplete" in w for w in warnings)


def test_a_wrapped_list_is_read_past_its_first_hundred() -> None:
    spec = _spec("org_actions_secrets")
    assert spec.items_key == "secrets"
    api = _Pages([{"secrets": [{"name": "A"}]}, {"secrets": [{"name": "B"}]}])

    rows = engine.fetch(api, spec, "acme", [])  # type: ignore[arg-type]

    assert len(rows) == 2


def test_a_page_link_to_somewhere_else_is_an_explicit_partial_result() -> None:
    spec = _spec("my_followers")
    api = _Pages([[{"login": "a"}], [{"login": "b"}]], link_host="evil.example.com")
    warnings: list[str] = []

    rows = engine.fetch(api, spec, "acme", warnings)  # type: ignore[arg-type]

    assert [r.key for r in rows] == ["my_followers:a"]
    assert any(w.startswith("Incomplete list of") for w in warnings), warnings
