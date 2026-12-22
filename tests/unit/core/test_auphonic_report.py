"""#2183 / #2185: the production report, history paging and downloading one file.

The client and Runner run against the shared local fake; no network, no token.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.publish import auphonic, auphonic_account
from quill.core.publish.auphonic_history import (
    SAVED,
    HistoryEntry,
    load_history,
    merge_remote,
    save_history,
    save_report,
)
from quill.core.publish.auphonic_plan import AuphonicChoices, PendingProduction
from quill.core.publish.auphonic_report import (
    download_one,
    fetch_report,
    output_choices,
    parse_report,
    report_words,
)
from quill.core.publish.auphonic_run import FAILED, Runner
from tests.unit.core.auphonic_fake import FakeAuphonic

DETAIL = {
    "metadata": {"title": "Talk"},
    "status": 3,
    "status_string": "Done",
    "length": 754.2,
    "used_credits": 0.25,
    "warnings": ["Input is clipping.", {"message": "Low level."}],
    "statistics": {
        "levels": {
            "input": {"loudness": -23.5, "loudness_range": {"value": 9.0}},
            "output": {"loudness": -16.0, "max_truepeak": -1.0},
        }
    },
    "output_files": [{"filename": "talk.mp3"}],
}


def _files(folder: Path, *names: str) -> list[Path]:
    out = []
    for name in names:
        path = folder / name
        path.write_bytes(b"x" * 8)
        out.append(path)
    return out


# -- the words ---------------------------------------------------------------------


def test_a_finished_production_reads_in_plain_words() -> None:
    assert parse_report(DETAIL).lines() == [
        "Status: finished (Auphonic said: Done).",
        "Warnings: 2.",
        "  Input is clipping.",
        "  Low level.",
        "Length: 12 minutes 34 seconds.",
        "Measured loudness: before -23.5 LUFS, after -16 LUFS.",
        "Measured loudness range: before 9 LU.",
        "Measured highest true peak: after -1 dBTP.",
        "Processing time used: 15 minutes 0 seconds.",
        "Files: talk.mp3.",
    ]


def test_a_failed_production_leads_with_its_error() -> None:
    lines = parse_report({
        "status": 2,
        "status_string": "Error",
        "error_message": "Bad file.",
    }).lines()
    assert lines[:3] == [
        "Status: failed (Auphonic said: Error).",
        "Error: Bad file.",
        "Warnings: none.",
    ]


def test_missing_fields_are_left_out_not_guessed() -> None:
    lines = parse_report({"status": 3}).lines()
    assert lines == [
        "Status: finished.",
        "Warnings: none.",
        "Measured loudness: Auphonic gave no measurements.",
    ]
    assert parse_report({"status": 4}).lines()[0] == "Status: not finished yet."
    assert parse_report({}).status == -1  # a stranger's shape never raises


def test_garbage_levels_do_not_break_the_report() -> None:
    bad = {
        "status": 3,
        "statistics": {"levels": {"input": [None], "output": "loud"}},
        "length": "x",
    }
    assert "Length" not in " ".join(parse_report(bad).lines())


def test_a_report_that_cannot_be_read_is_no_report() -> None:
    def boom(_t: str, _u: str):
        raise auphonic.AuphonicError("down")

    assert report_words(boom, "tok", "U1") == []


# -- reading it from the fake --------------------------------------------------------


def test_fetch_report_reads_one_production(auphonic_fake: FakeAuphonic, tmp_path: Path) -> None:
    auphonic_fake.detail_extra = {"length": 60, "used_credits": 0.05}
    runner = Runner("tok", tmp_path / "p.json", sleep=lambda _s: None, poll_seconds=1.0)
    runner.send(AuphonicChoices(), _files(tmp_path, "a.wav"), tmp_path / "out")
    report = fetch_report("tok", "Fake1")
    assert report.status == 3 and report.length_seconds == 60


def test_the_runner_keeps_each_finished_production_report_in_history(
    auphonic_fake: FakeAuphonic, tmp_path: Path
) -> None:
    auphonic_fake.detail_extra = {"length": 90, "used_credits": 0.1, "warnings": ["Quiet."]}
    history = tmp_path / "history.json"
    runner = Runner(
        "tok",
        tmp_path / "p.json",
        sleep=lambda _s: None,
        poll_seconds=1.0,
        history=history,
        report_fetch=fetch_report,
    )
    runner.send(AuphonicChoices(), _files(tmp_path, "a.wav"), tmp_path / "out")
    (entry,) = load_history(history)
    assert entry.state == SAVED
    assert "Length: 1 minute 30 seconds." in entry.report and "  Quiet." in entry.report
    assert "Production report:" in entry.details()


def test_no_report_is_read_unless_asked_for(auphonic_fake: FakeAuphonic, tmp_path: Path) -> None:
    runner = Runner("tok", tmp_path / "p.json", sleep=lambda _s: None, poll_seconds=1.0)
    runner.send(AuphonicChoices(), _files(tmp_path, "a.wav"), tmp_path / "out")
    detail_gets = [
        r
        for r in auphonic_fake.requests
        if r.method == "GET" and r.path == "/production/Fake1.json"
    ]
    assert len(detail_gets) == 1  # the one status poll, nothing more


def test_a_failing_report_read_never_fails_the_production(
    auphonic_fake: FakeAuphonic, tmp_path: Path
) -> None:
    def boom(_t: str, _u: str):
        raise auphonic.AuphonicError("no report")

    runner = Runner(
        "tok",
        tmp_path / "p.json",
        sleep=lambda _s: None,
        poll_seconds=1.0,
        history=tmp_path / "h.json",
        report_fetch=boom,
    )
    result = runner.send(AuphonicChoices(), _files(tmp_path, "a.wav"), tmp_path / "out")
    assert result.outcomes[0].state == SAVED and result.outcomes[0].report == []


def test_a_failed_production_report_is_kept_too(tmp_path: Path) -> None:
    from quill.core.publish.auphonic_run import Outcome

    history = tmp_path / "h.json"
    save_history(history, [HistoryEntry("U1", "Talk")])
    runner = Runner(
        "tok",
        tmp_path / "p.json",
        history=history,
        report_fetch=lambda _t, _u: parse_report({"status": 2, "error_message": "Bad file."}),
    )
    from quill.core.publish.auphonic_run import RunResult

    runner._record(RunResult(), Outcome("Talk", FAILED, "no", uuid="U1"), 0, 1)
    assert load_history(history)[0].report[1] == "Error: Bad file."


def test_save_report_never_invents_an_entry(tmp_path: Path) -> None:
    path = tmp_path / "h.json"
    save_report(path, "ghost", ["x"])
    assert load_history(path) == []
    save_history(path, [HistoryEntry("U1", "Talk")])
    save_report(path, "U1", ["Status: finished."])
    assert load_history(path)[0].report == ["Status: finished."]


# -- paging ----------------------------------------------------------------------------


def _account(fake: FakeAuphonic, count: int) -> None:
    fake.account_productions = [(f"P{n:03d}", f"Show {n}", 3) for n in range(count)]


def test_the_first_page_is_100_and_older_pages_follow_by_offset(
    auphonic_fake: FakeAuphonic,
) -> None:
    _account(auphonic_fake, 250)
    first = auphonic_account.list_productions("tok")
    assert len(first) == 100 and first[0].uuid == "P000" and first[-1].uuid == "P099"
    second = auphonic_account.list_productions("tok", offset=100)
    third = auphonic_account.list_productions("tok", offset=200)
    assert (second[0].uuid, len(second), third[0].uuid, len(third)) == ("P100", 100, "P200", 50)
    assert auphonic_account.list_productions("tok", offset=250) == []
    urls = [r.url for r in auphonic_fake.requests if r.method == "GET"]
    assert urls[0].endswith("productions.json?limit=100&offset=0")
    assert urls[2].endswith("productions.json?limit=100&offset=200")


def test_a_negative_offset_is_clamped_and_the_limit_stays_at_most_100(
    auphonic_fake: FakeAuphonic,
) -> None:
    _account(auphonic_fake, 5)
    auphonic_account.list_productions("tok", limit=500, offset=-4)
    assert auphonic_fake.requests[-1].url.endswith("limit=100&offset=0")


def test_older_pages_merge_below_the_rest_without_duplicates(
    auphonic_fake: FakeAuphonic, tmp_path: Path
) -> None:
    _account(auphonic_fake, 150)
    entries: list[HistoryEntry] = []
    merge_remote(entries, list(auphonic_account.list_productions("tok")), tmp_path)
    updated, added = merge_remote(
        entries, list(auphonic_account.list_productions("tok", offset=100)), tmp_path
    )
    assert (updated, added, len(entries)) == (0, 50, 150)
    assert [e.uuid for e in entries[-2:]] == ["P148", "P149"]


def test_history_keeps_more_than_the_old_200(tmp_path: Path) -> None:
    path = tmp_path / "h.json"
    save_history(path, [HistoryEntry(f"U{n}", f"T{n}") for n in range(450)])
    assert len(load_history(path)) == 450


# -- one file --------------------------------------------------------------------------


OUTPUTS = [
    {
        "format": "mp3",
        "filename": "talk.mp3",
        "download_url": "https://auphonic.com/download/a.mp3",
        "size": 2_097_152,
    },
    {
        "format": "flac",
        "filename": "../evil/talk.flac",
        "download_url": "https://auphonic.com/download/b.flac",
    },
    {"format": "x", "filename": "no-url"},
]


def test_the_choices_list_downloadable_files_with_safe_names() -> None:
    choices = output_choices(OUTPUTS)
    assert [c.filename for c in choices] == ["talk.mp3", "talk.flac"]
    assert choices[0].label == "talk.mp3 (mp3, 2.0 MB)" and choices[1].label == "talk.flac (flac)"


def test_one_file_is_saved_where_asked_and_never_over_another(
    auphonic_fake: FakeAuphonic, tmp_path: Path
) -> None:
    choice = output_choices([
        {"filename": "talk.mp3", "download_url": "https://auphonic.com/download/a.mp3"}
    ])[0]
    target = tmp_path / "mine" / "episode.mp3"
    first = download_one("tok", choice, target)
    assert first == target and target.read_bytes() == b"fake-audio-bytes"
    target.write_bytes(b"precious")
    second = download_one("tok", choice, target)
    assert second.name == "episode (2).mp3" and target.read_bytes() == b"precious"
    assert not list(tmp_path.rglob("*.part"))


def test_a_failed_download_leaves_no_partial_file(
    auphonic_fake: FakeAuphonic, tmp_path: Path
) -> None:
    choice = output_choices([
        {"filename": "a.mp3", "download_url": "https://auphonic.com/download/a.mp3"}
    ])[0]
    auphonic_fake.fail("GET", r"/download/a\.mp3", 500, "boom")
    with pytest.raises(auphonic.AuphonicError):
        download_one("tok", choice, tmp_path / "a.mp3")
    assert list(tmp_path.iterdir()) == []


def test_an_old_history_file_without_a_report_loads(tmp_path: Path) -> None:
    from quill.core.publish.auphonic_history import record_sent

    path = tmp_path / "h.json"
    record_sent(path, PendingProduction("U1", "separate", "Talk", [], "", "x"))
    assert load_history(path)[0].report == []
