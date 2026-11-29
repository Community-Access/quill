"""The Issue Fields page of an issue's Properties sheet, in the dialog itself (IF).

The core tests send and check the request; this drives the real sheet the way a
person does: the typed controls are on the page, an edit and Save sends Issue
Fields' own request, and an account without triage gets every field locked with
the reason, nothing sent.
"""

from __future__ import annotations

from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.github.issue_fields_rows import FIELD_PAGE, field_key  # noqa: E402
from quill.ui.github_workbench_window import GitHubWorkbenchProvider  # noqa: E402
from quill.ui.workbench_frame import NodeRef, WorkbenchFrame  # noqa: E402
from tests.unit.ui.test_github_workbench_properties import (  # noqa: E402
    REPO,
    _api,
    _inline,
    _Items,
    _pick,
    _script,
)

PRIORITY = field_key("1", "single_select")
DUE = field_key("2", "date")
NOTES = field_key("4", "text")


def _bench(monkeypatch, *, permission: str):
    said: list[str] = []
    provider = GitHubWorkbenchProvider(_Items(), REPO, announce=said.append)
    api = _api()
    values: dict[int, Any] = {1: "High"}
    api.answer(
        "GET",
        "/orgs/owner/issue-fields",
        [
            {
                "id": 1,
                "name": "Priority",
                "data_type": "single_select",
                "options": [{"name": "High"}, {"name": "Low"}],
            },
            {"id": 2, "name": "Due", "data_type": "date"},
            {"id": 4, "name": "Notes", "data_type": "text"},
        ],
    )
    api.answer(
        "GET",
        f"/repos/{REPO}/issues/1/issue-field-values",
        lambda: [{"issue_field_id": k, "value": v} for k, v in values.items()],
    )
    previous = api.on_write

    def on_write(method: str, path: str, body: Any) -> None:
        if "issue-field-values" in path and body:
            for entry in body["issue_field_values"]:
                values[entry["field_id"]] = entry["value"]
        elif previous is not None:
            previous(method, path, body)

    api.on_write = on_write
    api.graphql_answers.clear()
    api.answer_graphql(
        "issueOrPullRequest",
        {
            "repository": {
                "viewerPermission": permission,
                "issueOrPullRequest": {"id": "I_1"},
            }
        },
    )
    provider.api = api
    provider.batch_pace = 0
    monkeypatch.setattr(provider, "account_name", lambda: "me")
    frame = WorkbenchFrame(provider, announce=said.append, run_background=_inline)
    ref = NodeRef("repository", "issues_and_pulls", REPO)
    assert frame.select(ref)
    if frame.current != ref:
        frame._show_node(ref, remember=True)
    return frame, api


@pytest.fixture
def writer(wx_session_app, quill_data_dir, monkeypatch):
    frame, api = _bench(monkeypatch, permission="WRITE")
    yield frame, api
    frame.frame.Destroy()


@pytest.fixture
def reader(wx_session_app, quill_data_dir, monkeypatch):
    frame, api = _bench(monkeypatch, permission="READ")
    yield frame, api
    frame.frame.Destroy()


def test_the_page_has_one_typed_editable_control_per_field(writer, monkeypatch) -> None:
    frame, _api_ = writer
    seen = _script(monkeypatch, lambda sheet: None)
    _pick(frame, 1)
    frame.run("github.workbench.properties")
    (sheet,) = seen
    assert FIELD_PAGE in [page.key for page in sheet.sheet.pages]
    for key in (PRIORITY, DUE, NOTES):
        assert sheet.editable(sheet.sheet.field(key))
    assert isinstance(sheet.controls[PRIORITY], wx.Choice)
    assert sheet.value_of(sheet.sheet.field(PRIORITY)) == "High"
    # A field type QUILL does not edit yet stays read only.
    assert not any(
        sheet.editable(s) for s in sheet.sheet.fields() if s.key.endswith("multi_select")
    )


def test_editing_a_field_and_saving_sends_issue_fields_own_request(writer, monkeypatch) -> None:
    frame, api = writer

    def edit(sheet) -> None:
        sheet.controls[DUE].SetValue("2027-01-15")
        sheet.controls[PRIORITY].SetStringSelection("Low")
        sheet.apply(close=False)

    _script(monkeypatch, edit)
    _pick(frame, 1)
    frame.run("github.workbench.properties")

    sent = [w for w in api.writes() if "issue-field-values" in w[1]]
    assert sent
    entries = {
        e["field_id"]: e["value"] for _m, _p, body in sent for e in body["issue_field_values"]
    }
    assert entries == {1: "Low", 2: "2027-01-15"}
    assert all(
        m == "POST" and p == f"/repos/{REPO}/issues/1/issue-field-values" for m, p, _b in sent
    )


def test_without_triage_nothing_on_the_page_can_be_saved(reader, monkeypatch) -> None:
    frame, api = reader
    seen = _script(monkeypatch, lambda sheet: sheet.apply(close=False))
    _pick(frame, 1)
    frame.run("github.workbench.properties")
    (sheet,) = seen
    for key in (PRIORITY, DUE, NOTES):
        assert not sheet.editable(sheet.sheet.field(key))
    assert [w for w in api.writes() if "issue-field-values" in w[1]] == []
