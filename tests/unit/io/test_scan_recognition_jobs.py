from quill.io.scanning.recognition_jobs import MAX_ATTEMPTS, RecognitionJobQueue


def test_recognition_job_is_durable_and_claimed_once(tmp_path):
    queue = RecognitionJobQueue(tmp_path / "jobs.sqlite3")
    assert queue.add("document", "page", {"engine": "windows-ocr"}, priority=2)
    assert not queue.add("document", "page", {"engine": "windows-ocr"}, priority=2)
    job = queue.claim()
    assert job is not None
    assert job.document_id == "document"
    assert job.page_id == "page"
    assert job.attempts == 1
    assert queue.waiting() == 1
    queue.finish(job.id)
    assert queue.waiting() == 0
    queue.close()


def test_recognition_job_retries_then_reports_failure(tmp_path):
    queue = RecognitionJobQueue(tmp_path / "jobs.sqlite3")
    queue.add("document", "page", {})
    job = queue.claim()
    assert job is not None
    for attempt in range(MAX_ATTEMPTS):
        retry = queue.fail(job.id, "temporary error")
        if attempt + 1 < MAX_ATTEMPTS:
            assert retry
            job = queue.claim()
            assert job is not None
        else:
            assert not retry
    assert queue.failed_jobs()
    queue.close()


def test_running_job_is_released_for_restart(tmp_path):
    database = tmp_path / "jobs.sqlite3"
    queue = RecognitionJobQueue(database)
    queue.add("document", "page", {})
    first = queue.claim()
    assert first is not None
    queue.close()

    reopened = RecognitionJobQueue(database)
    try:
        recovered = reopened.claim()
        assert recovered is not None
        assert recovered.id == first.id
        assert recovered.attempts == 2
    finally:
        reopened.close()
