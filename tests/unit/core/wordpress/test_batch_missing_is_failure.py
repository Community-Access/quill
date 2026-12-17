"""A missing or rejected batch answer is a failure, never a success (#3864, #3144).

Fake transports only: ``WordPressApi.post`` is replaced, so ``api.batch`` runs
its real chunking and null-placeholder code against canned ``batch/v1`` replies.
"""

from __future__ import annotations

from typing import Any

import pytest

from quill.core.wordpress import media_edit, site_fixes, site_library, workbench_edit
from quill.core.wordpress.api import WordPressApi
from quill.core.wordpress.batch_results import answer_body, answer_ok, answers_ok, failed_count
from quill.core.wordpress.workbench_rows import WbRow


class _Fake(WordPressApi):
    """A WordPressApi whose every POST answers with the next canned payload."""

    def __init__(self, payloads: list[Any]) -> None:  # noqa: D107
        self._payloads = payloads
        self.posted: list[str] = []

    def post(self, route: str, body: Any = None, **kwargs: Any) -> Any:  # type: ignore[override]
        self.posted.append(route)
        return self._payloads.pop(0)


@pytest.mark.parametrize(
    ("answer", "ok"),
    [
        ({"status": 200}, True),
        ({"status": "201"}, True),
        ({"status": 299}, True),
        ({}, False),  # WordPress's null, as api.batch keeps it
        (None, False),
        ({"status": 0}, False),
        ({"status": 403}, False),
        ({"status": "not a number"}, False),
        ({"body": {"id": 3}}, False),  # a body with no status proves nothing
        ("200", False),
    ],
)
def test_answer_ok_needs_an_explicit_2xx(answer: object, ok: bool) -> None:
    assert answer_ok(answer) is ok


def test_missing_answers_count_as_failed() -> None:
    assert answers_ok([{"status": 200}, {}], 3) == [True, False, False]
    assert failed_count([{"status": 200}, {"status": "x"}], 3) == 2
    assert answer_body({"status": 200, "body": {"id": 1}}) == {"id": 1}
    assert answer_body({"status": 500, "body": {"id": 1}}) == {}


def test_alt_text_in_a_nulled_chunk_is_not_reported_saved() -> None:
    # require-all-validate rejected the chunk: every answer is null.
    api = _Fake([{"responses": [None, None]}])
    assert media_edit.save_alt_texts(api, {3: "a", 1: "b"}, can_batch=True) == []
    assert api.posted == ["batch/v1"]  # no silent single-post retry


def test_alt_text_saved_ids_follow_their_own_answers() -> None:
    api = _Fake([{"responses": [{"status": 200}, None, {"status": 400}, {}]}])
    saved = media_edit.save_alt_texts(api, {1: "a", 2: "b", 3: "c", 4: "d"}, can_batch=True)
    assert saved == [1]


def test_alt_text_across_chunks_keeps_a_rejected_first_chunk_unsaved() -> None:
    texts = {i: f"alt {i}" for i in range(1, 28)}
    api = _Fake([{"responses": [None] * 25}, {"responses": [{"status": 200}, {"status": 200}]}])
    assert media_edit.save_alt_texts(api, texts, can_batch=True) == [26, 27]


def test_site_fix_outcomes_survive_a_non_numeric_status() -> None:
    answers = [{"status": "oops", "body": {"modified_gmt": "S"}}, {}]
    assert site_fixes.batch_outcomes(answers, 2) == ["", ""]


def test_term_failures_use_the_shared_reader() -> None:
    assert site_library._failed_count([{"status": "x"}, {"status": 200}], 2) == 1


def test_workbench_batch_save_does_not_call_a_nulled_answer_saved() -> None:
    row = WbRow(
        kind="item",
        site="Site",
        key="1",
        cells={"title": "Hello"},
        detail="",
        route="wp/v2/posts/1",
    )
    api = _Fake([{"responses": [None]}])
    [result] = workbench_edit.run_batch(api, [row], [{"title": "New"}])
    assert result.ok is False
    assert result.sentence == "Hello: the site did not confirm this change"
