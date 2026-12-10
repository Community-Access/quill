"""Perspective Connect shapes, the device ID, and the coded errors."""

from __future__ import annotations

import inspect
import uuid
from pathlib import Path

from quill.core.connect import errors
from quill.core.connect.device import DEVICE_FILE, device_id, device_name
from quill.core.connect.model import Job, WorkspacePlan, parse_jobs, safe_file_name


def test_the_device_id_is_made_once_and_kept(tmp_path: Path) -> None:
    first = device_id(tmp_path)
    assert uuid.UUID(first)
    assert (tmp_path / DEVICE_FILE).exists()
    assert device_id(tmp_path) == first


def test_a_damaged_device_file_is_replaced(tmp_path: Path) -> None:
    (tmp_path / DEVICE_FILE).write_text("{not json", encoding="utf-8")
    fresh = device_id(tmp_path)
    assert uuid.UUID(fresh)
    assert device_id(tmp_path) == fresh


def test_the_device_name_says_the_app_and_computer() -> None:
    assert device_name("QUILL Scan", computer="JEFF-PC") == "QUILL Scan on JEFF-PC"
    assert device_name("QUILL Scan", computer="") == "QUILL Scan"
    assert device_name("QUILL Scan").startswith("QUILL Scan")


def test_file_names_from_a_job_are_made_safe() -> None:
    assert safe_file_name(r"..\..\Windows\evil.exe") == "evil.exe"
    assert safe_file_name("../../etc/passwd") == "passwd"
    assert safe_file_name('a<b>:c"d|e?f*.jpg') == "abcdef.jpg"
    assert safe_file_name("CON.txt") == "_CON.txt"
    assert safe_file_name("...", fallback="job-file") == "job-file"
    assert len(safe_file_name("x" * 400 + ".pdf")) <= 180
    assert safe_file_name("x" * 400 + ".pdf").endswith(".pdf")


def test_a_job_tolerates_nulls_and_odd_types() -> None:
    job = Job.from_mapping({
        "id": "j",
        "title": None,
        "requester": None,
        "claimedBy": {"deviceId": "d", "deviceName": None},
        "inputs": [{"id": "i", "byteSize": "12"}, {"id": "k", "byteSize": True}],
        "conversationId": None,
    })
    assert job is not None
    assert job.title == "Untitled job" and job.requester_name == ""
    assert job.claimed_by_device_id == "d" and job.claimed_by_device_name == ""
    assert [f.byte_size for f in job.inputs] == [12, 0]
    assert job.input("k") is not None and job.input("zz") is None
    assert parse_jobs(None) == [] and parse_jobs({"jobs": "nope"}) == []


def test_a_plan_with_missing_fields_is_usable_and_unknown() -> None:
    plan = WorkspacePlan.from_mapping({})
    assert plan.usable is True and plan.paid == "unknown"


def test_every_error_has_its_own_connect_code_and_plain_words() -> None:
    classes = [
        obj
        for _name, obj in inspect.getmembers(errors, inspect.isclass)
        if issubclass(obj, errors.ConnectError)
    ]
    codes = [cls.code for cls in classes]
    assert len(codes) == len(set(codes))
    assert all(code.startswith("QUILL-CONNECT-") for code in codes)
    for status in (401, 402, 403, 404, 409, 429, 503, 500):
        error = errors.error_for_status(status, "raw server text")
        assert "QUILL-" not in error.message and "raw server text" not in error.message
        assert error.message.endswith(".")
