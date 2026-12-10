"""Perspective Connect REST client, against a fake transport (no network)."""

from __future__ import annotations

import logging
from pathlib import Path

import pytest

from quill.core.connect import QUILL_SCAN
from quill.core.connect.client import CONTENT_ROUTE_LIMIT, ConnectClient
from quill.core.connect.errors import (
    ConnectAlreadyClaimedError,
    ConnectBusyError,
    ConnectCancelled,
    ConnectConflictError,
    ConnectFileError,
    ConnectForbiddenError,
    ConnectInsecureError,
    ConnectNotFoundError,
    ConnectOfflineError,
    ConnectPlanError,
    ConnectSignInError,
    ConnectUnavailableError,
)
from quill.core.connect.model import JobFile

from .fakes import FakeResponse, FakeTokens, FakeTransport, Sent, json_response

API = "https://perspectiveconnect.com"
ORG = "org-1"
STORAGE = "https://storage.example.net/bucket/in1?sig=SIGNED-SECRET"


def _job(**extra: object) -> dict[str, object]:
    job: dict[str, object] = {
        "id": "job-1",
        "title": "Chapter 3 pages",
        "instructions": "Read these pages",
        "state": "waiting",
        "app": {"clientId": "QUILL Scan", "name": "QUILL Scan"},
        "requester": {"id": "u2", "name": "Taylor", "isAgent": False},
        "inputs": [
            {
                "id": "in1",
                "fileName": "page1.jpg",
                "contentType": "image/jpeg",
                "byteSize": 5,
                "downloadUrl": STORAGE,
            }
        ],
        "results": [],
    }
    job.update(extra)
    return job


def _client(route, tokens: FakeTokens | None = None) -> tuple[ConnectClient, FakeTransport]:
    transport = FakeTransport(route)
    return ConnectClient(tokens or FakeTokens(), transport=transport, app=QUILL_SCAN), transport


def test_whoami_lists_the_workspaces() -> None:
    client, transport = _client(
        lambda sent: json_response(
            200,
            {
                "userId": "u1",
                "isAgent": False,
                "organizationId": None,
                "organizations": [
                    {"id": "org-1", "name": "Home", "role": "owner", "extra": 1},
                    {"name": "no id, skipped"},
                    "not an object",
                ],
                "somethingNew": True,
            },
        )
    )
    me = client.whoami()
    assert me.user_id == "u1" and me.is_agent is False and me.organization_id == ""
    assert [(w.id, w.name, w.role) for w in me.workspaces] == [("org-1", "Home", "owner")]
    sent = transport.sent[0]
    assert sent.url == f"{API}/api/connect/whoami"
    assert sent.header("Authorization") == "Bearer tok-1"
    assert sent.header("User-Agent") == "QUILL Scan (Perspective Connect)"


def test_waiting_jobs_are_parsed_defensively() -> None:
    client, transport = _client(
        lambda sent: json_response(
            200,
            {
                "jobs": [
                    _job(unknownField={"nested": True}),
                    {"title": "no id"},
                    42,
                    {"id": "job-2", "state": "brand-new-state", "inputs": [{"no": "id"}, 7]},
                ]
            },
        )
    )
    jobs = client.waiting_jobs(ORG)
    assert [j.id for j in jobs] == ["job-1", "job-2"]
    first, second = jobs
    assert first.title == "Chapter 3 pages" and first.requester_name == "Taylor"
    assert first.app_client_id == "QUILL Scan"
    assert first.inputs[0].file_name == "page1.jpg" and first.inputs[0].byte_size == 5
    assert second.state == "unknown" and second.inputs == () and second.title == "Untitled job"
    assert transport.sent[0].url == f"{API}/api/organizations/org-1/jobs?box=received&state=waiting"


def test_a_401_refreshes_once_and_retries() -> None:
    answers = iter([FakeResponse(401), json_response(200, {"job": _job()})])
    tokens = FakeTokens()
    client, transport = _client(lambda sent: next(answers), tokens)
    assert client.job(ORG, "job-1").id == "job-1"
    assert tokens.refreshes == 1
    assert [s.header("Authorization") for s in transport.sent] == ["Bearer tok-1", "Bearer tok-2"]


def test_a_second_401_means_sign_in_again() -> None:
    client, transport = _client(lambda sent: FakeResponse(401))
    with pytest.raises(ConnectSignInError):
        client.whoami()
    assert len(transport.sent) == 2


@pytest.mark.parametrize(
    ("status", "error"),
    [
        (402, ConnectPlanError),
        (403, ConnectForbiddenError),
        (404, ConnectNotFoundError),
        (409, ConnectConflictError),
        (429, ConnectBusyError),
        (503, ConnectUnavailableError),
    ],
)
def test_statuses_become_plain_coded_errors(status: int, error: type[Exception]) -> None:
    client, _ = _client(lambda sent: json_response(status, {"error": "server words"}))
    with pytest.raises(error) as raised:
        client.waiting_jobs(ORG)
    assert raised.value.detail == "server words"  # type: ignore[attr-defined]
    assert "QUILL-" not in raised.value.message  # type: ignore[attr-defined]


def test_402_says_the_workspace_needs_a_plan() -> None:
    client, _ = _client(lambda sent: json_response(402, {"error": "Payment required"}))
    with pytest.raises(ConnectPlanError) as raised:
        client.job(ORG, "job-1")
    assert "needs a Perspective Connect plan" in raised.value.message


def test_plan_is_read() -> None:
    client, transport = _client(
        lambda sent: json_response(
            200,
            {"requiresSubscription": True, "paid": "unpaid", "usable": False, "pricingUrl": "u"},
        )
    )
    plan = client.plan(ORG)
    assert (plan.requires_subscription, plan.paid, plan.usable) == (True, "unpaid", False)
    assert transport.sent[0].url == f"{API}/api/organizations/org-1/plan"


def test_claim_sends_the_device_and_409_is_already_claimed() -> None:
    client, transport = _client(lambda sent: json_response(200, {"job": _job(state="working")}))
    job = client.claim(ORG, "job-1", "dev-1", "QUILL Scan on PC")
    assert job.state == "working"
    sent = transport.sent[0]
    assert sent.method == "POST"
    assert sent.url == f"{API}/api/organizations/org-1/jobs/job-1/claim"
    assert sent.json == {"deviceId": "dev-1", "deviceName": "QUILL Scan on PC"}
    assert sent.header("Content-Type") == "application/json"

    client, _ = _client(lambda sent: json_response(409, {"error": "Already claimed"}))
    with pytest.raises(ConnectAlreadyClaimedError) as raised:
        client.claim(ORG, "job-1", "dev-1")
    assert raised.value.message == "Another device already took that job, so it was skipped."


def test_complete_fail_and_release_bodies() -> None:
    client, transport = _client(lambda sent: json_response(200, {"job": _job(state="completed")}))
    client.complete(ORG, "job-1", "dev-1", ["att-1"], "Done")
    client.fail(ORG, "job-1", "dev-1", "The pictures could not be read.")
    client.release(ORG, "job-1")
    complete, fail, release = transport.sent
    assert complete.url.endswith("/jobs/job-1/complete")
    assert complete.json == {"deviceId": "dev-1", "attachmentIds": ["att-1"], "note": "Done"}
    assert fail.url.endswith("/jobs/job-1/fail")
    assert fail.json == {"deviceId": "dev-1", "reason": "The pictures could not be read."}
    assert release.url.endswith("/jobs/job-1/release") and release.json == {}


def test_ids_are_escaped_in_paths() -> None:
    client, transport = _client(lambda sent: json_response(200, {"job": _job()}))
    client.job("org/../x", "job?1")
    assert transport.sent[0].url == f"{API}/api/organizations/org%2F..%2Fx/jobs/job%3F1"


def test_download_sends_no_token_and_saves_the_file(tmp_path: Path) -> None:
    def route(sent: Sent) -> FakeResponse:
        assert sent.url == STORAGE
        return FakeResponse(200, b"hello", {"Content-Length": "5"})

    client, transport = _client(route)
    job_input = JobFile.from_mapping(_job()["inputs"][0])  # type: ignore[index]
    assert job_input is not None
    progress: list[tuple[int, int | None]] = []
    saved = client.download_input(
        ORG,
        "job-1",
        job_input,
        tmp_path / "page1.jpg",
        on_progress=lambda a, b: progress.append((a, b)),
    )
    assert saved.read_bytes() == b"hello"
    assert transport.sent[0].header("Authorization") is None
    assert progress[-1] == (5, 5)
    assert not (tmp_path / "page1.jpg.part").exists()


def test_an_expired_link_is_fetched_again_from_the_job(tmp_path: Path) -> None:
    fresh = "https://storage.example.net/bucket/in1?sig=FRESH"

    def route(sent: Sent) -> FakeResponse:
        if sent.url == STORAGE:
            return FakeResponse(403, b"expired")
        if sent.url.endswith("/jobs/job-1"):
            inputs = [{"id": "in1", "fileName": "page1.jpg", "byteSize": 5, "downloadUrl": fresh}]
            return json_response(200, {"job": _job(inputs=inputs)})
        assert sent.url == fresh
        return FakeResponse(200, b"hello")

    client, transport = _client(route)
    job_input = JobFile.from_mapping(_job()["inputs"][0])  # type: ignore[index]
    assert job_input is not None
    client.download_input(ORG, "job-1", job_input, tmp_path / "p.jpg")
    storage_calls = [s for s in transport.sent if "storage.example.net" in s.url]
    assert all(s.header("Authorization") is None for s in storage_calls)
    assert [s.header("Authorization") for s in transport.sent if "/api/" in s.url] == [
        "Bearer tok-1"
    ]


def test_a_download_redirect_is_followed_without_a_token(tmp_path: Path) -> None:
    def route(sent: Sent) -> FakeResponse:
        if sent.url == STORAGE:
            return FakeResponse(302, b"", {"Location": "https://cdn.example.net/x"})
        return FakeResponse(200, b"hello")

    client, transport = _client(route)
    job_input = JobFile(id="in1", file_name="a.jpg", download_url=STORAGE)
    client.download_input(ORG, "job-1", job_input, tmp_path / "a.jpg")
    assert [s.url for s in transport.sent] == [STORAGE, "https://cdn.example.net/x"]
    assert all(s.header("Authorization") is None for s in transport.sent)


def test_a_non_https_download_link_is_refused(tmp_path: Path) -> None:
    client, transport = _client(lambda sent: FakeResponse(200, b"x"))
    job_input = JobFile(id="in1", file_name="a.jpg", download_url="http://storage.example.net/a")
    with pytest.raises(ConnectInsecureError):
        client.download_input(ORG, "job-1", job_input, tmp_path / "a.jpg")
    assert transport.sent == []


def test_the_download_size_cap(tmp_path: Path) -> None:
    client, transport = _client(lambda sent: FakeResponse(200, b"x" * 100))
    declared = JobFile(id="in1", file_name="big.pdf", byte_size=1000, download_url=STORAGE)
    with pytest.raises(ConnectFileError):
        client.download_input(ORG, "job-1", declared, tmp_path / "big.pdf", max_bytes=50)
    assert transport.sent == []  # refused from the declared size, nothing fetched
    undeclared = JobFile(id="in1", file_name="big.pdf", download_url=STORAGE)
    with pytest.raises(ConnectFileError) as raised:
        client.download_input(ORG, "job-1", undeclared, tmp_path / "big.pdf", max_bytes=50)
    assert "larger than" in raised.value.message
    assert list(tmp_path.iterdir()) == []


def test_a_download_can_be_cancelled(tmp_path: Path) -> None:
    client, _ = _client(lambda sent: FakeResponse(200, b"hello"))
    job_input = JobFile(id="in1", file_name="a.jpg", download_url=STORAGE)
    with pytest.raises(ConnectCancelled):
        client.download_input(
            ORG, "job-1", job_input, tmp_path / "a.jpg", cancel_requested=lambda: True
        )
    assert list(tmp_path.iterdir()) == []


def test_a_short_download_is_an_interruption(tmp_path: Path) -> None:
    client, _ = _client(lambda sent: FakeResponse(200, b"hel"))
    job_input = JobFile(id="in1", file_name="a.jpg", byte_size=5, download_url=STORAGE)
    with pytest.raises(ConnectOfflineError):
        client.download_input(ORG, "job-1", job_input, tmp_path / "a.jpg")


def _upload_route(sent: Sent) -> FakeResponse:
    if sent.url == f"{API}/api/attachments":
        return json_response(
            201,
            {
                "attachmentId": "att-1",
                "uploadUrl": "https://upload.example.net/put?sig=UPLOAD-SECRET",
                "uploadHeaders": {"Content-Type": "text/plain", "Authorization": "never"},
                "uploadExpiresAt": "2026-12-09T12:00:00Z",
            },
        )
    if sent.url.endswith("/content"):
        return json_response(200, {"uploaded": True})
    if sent.url.startswith("https://upload.example.net"):
        return FakeResponse(200)
    return json_response(200, {"attachment": {"id": "att-1"}})


def test_upload_reserves_sends_exact_bytes_then_completes(tmp_path: Path) -> None:
    result = tmp_path / "pages.txt"
    result.write_bytes(b"The text of the pages.")
    client, transport = _client(_upload_route)
    attachment_id = client.upload_result(
        "job-1",
        path=result,
        file_name="pages.txt",
        content_type="text/plain",
        description="The text of the pages",
    )
    assert attachment_id == "att-1"
    reserve, content, complete = transport.sent
    assert reserve.json == {
        "entityType": "job",
        "entityId": "job-1",
        "fileName": "pages.txt",
        "contentType": "text/plain",
        "byteSize": 22,
        "accessibleDescription": "The text of the pages",
    }
    assert content.url == f"{API}/api/attachments/att-1/content"
    assert content.body == b"The text of the pages."
    assert content.header("Content-Type") == "text/plain"
    assert content.header("Content-Length") == "22"
    assert content.header("Authorization") == "Bearer tok-1"
    assert complete.url == f"{API}/api/attachments/att-1/complete"
    assert complete.json == {"attachmentId": "att-1"}


def test_a_large_upload_goes_to_the_signed_url_without_the_token() -> None:
    payload = b"x" * (CONTENT_ROUTE_LIMIT + 1)
    client, transport = _client(_upload_route)
    client.upload_result("job-1", data=payload, file_name="big.docx", content_type="text/plain")
    reserve, put, complete = transport.sent
    assert reserve.json["byteSize"] == len(payload)
    assert put.method == "PUT" and put.url.startswith("https://upload.example.net/put")
    assert put.header("Authorization") is None  # even though uploadHeaders named one
    assert put.header("Content-Type") == "text/plain"
    assert put.body == payload
    assert complete.url.endswith("/att-1/complete")


def test_an_http_base_url_is_refused() -> None:
    with pytest.raises(ConnectInsecureError):
        ConnectClient(FakeTokens(), base_url="http://perspectiveconnect.com")
    ConnectClient(FakeTokens(), base_url="http://127.0.0.1:8123")  # this computer: tests


def test_a_network_failure_is_offline() -> None:
    def route(sent: Sent) -> FakeResponse:
        raise OSError("unreachable")

    client, _ = _client(route)
    with pytest.raises(ConnectOfflineError):
        client.whoami()


def test_no_token_signed_link_or_content_reaches_the_log(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)

    class SecretTokens(FakeTokens):
        def access_token(self) -> str:
            return "SECRET-BEARER"

    def route(sent: Sent) -> FakeResponse:
        if sent.url.startswith("https://storage.example.net"):
            return FakeResponse(200, b"PRIVATE-FILE-CONTENTS")
        if "/jobs" in sent.url:
            return json_response(200, {"jobs": [_job()]})
        return _upload_route(sent)

    client, _ = _client(route, SecretTokens())
    job = client.waiting_jobs(ORG)[0]
    client.download_input(ORG, job.id, job.inputs[0], tmp_path / "in.jpg")
    client.upload_result(
        "job-1", data=b"PRIVATE-RESULT", file_name="r.txt", content_type="text/plain"
    )
    text = "\n".join(r.getMessage() for r in caplog.records)
    for secret in (
        "SECRET-BEARER",
        "SIGNED-SECRET",
        "UPLOAD-SECRET",
        "PRIVATE-FILE-CONTENTS",
        "PRIVATE-RESULT",
        "Read these pages",
    ):
        assert secret not in text
    assert "-> 200" in text


def test_names_and_titles_are_said_with_single_spaces() -> None:
    from quill.core.connect.model import Job

    job = Job.from_mapping({
        "id": "j",
        "title": " Chapter	 3 ",
        "requester": {"name": "Taylor's  Claude Duette"},
    })
    assert job.title == "Chapter 3"
    assert job.requester_name == "Taylor's Claude Duette"
