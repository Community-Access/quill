"""WordPress batch answers stay aligned with their requests (review #2233)."""

from __future__ import annotations

from typing import Any

import pytest

from quill.core.wordpress import site_library
from quill.core.wordpress.api import WordPressApi, WordPressApiError
from quill.core.wordpress.site import Term


class _Fake(WordPressApi):
    def __init__(self, payloads: list[dict[str, Any]]) -> None:  # noqa: D107
        self._payloads = payloads

    def post(self, route: str, body: Any = None, **kwargs: Any) -> Any:  # type: ignore[override]
        return self._payloads.pop(0)


def test_null_answers_keep_their_place() -> None:
    api = _Fake([{"responses": [None, {"status": 200}, None]}])
    answers = api.batch([{}, {}, {}])
    assert len(answers) == 3
    assert answers[0] == {} and answers[1] == {"status": 200} and answers[2] == {}


def test_a_short_answer_list_is_padded_so_later_chunks_line_up() -> None:
    requests = [{} for _ in range(26)]
    api = _Fake([{"responses": [{"status": 200}] * 20}, {"responses": [{"status": 201}]}])
    answers = api.batch(requests)
    assert len(answers) == 26
    assert answers[25] == {"status": 201}
    assert answers[24] == {}


def test_failed_count_treats_missing_and_non_2xx_as_failures() -> None:
    assert site_library._failed_count([{"status": 200}, {"status": 403}, {}], 4) == 3


def test_convert_term_keeps_the_old_term_when_a_post_did_not_move(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    deleted: list[int] = []
    term = Term(id=5, name="News", slug="news", taxonomy="category", count=2)
    new = Term(id=9, name="News", slug="news", taxonomy="post_tag", count=0)
    monkeypatch.setattr(site_library, "list_terms", lambda api, tax, search="": [new])
    monkeypatch.setattr(site_library, "delete_term", lambda api, tax, tid: deleted.append(tid))

    class Api:
        def iter_collection(self, route: str, params: dict[str, object]):
            yield {"id": 1, "categories": [5], "tags": []}
            yield {"id": 2, "categories": [5], "tags": []}

        def batch(self, requests: list[dict[str, Any]]) -> list[dict[str, Any]]:
            return [{"status": 200}, {"status": 403}]

    with pytest.raises(WordPressApiError, match="1 of 2 posts"):
        site_library.convert_term(Api(), term)  # type: ignore[arg-type]
    assert deleted == []
