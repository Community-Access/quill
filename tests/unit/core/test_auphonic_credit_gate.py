"""#2180: the credit gate, the queue stop on a credit error, and the shared fake.

Every test drives :class:`Runner` (the Converter's real entry point) through the
real client against :mod:`tests.unit.core.auphonic_fake`; no network, no token.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.publish.auphonic_credit import (
    MINIMUM_SECONDS,
    billed_seconds,
    check_credit,
    estimate_seconds,
    seconds_for,
)
from quill.core.publish.auphonic_plan import MULTITRACK, AuphonicChoices
from quill.core.publish.auphonic_run import FAILED, NOT_SENT, SAVED, Runner
from tests.unit.core.auphonic_fake import FakeAuphonic


def _files(folder: Path, *names: str) -> list[Path]:
    out = []
    for name in names:
        path = folder / name
        path.write_bytes(b"x" * 8)
        out.append(path)
    return out


def _runner(tmp_path: Path, lengths: dict[str, float], **kwargs: object) -> Runner:
    return Runner(
        "tok",
        tmp_path / "pending.json",
        sleep=lambda _s: None,
        poll_seconds=1.0,
        check_credits=True,
        measure=lambda path: lengths.get(path.name),
        **kwargs,  # type: ignore[arg-type]
    )


# -- pure ------------------------------------------------------------------------


def test_multitrack_estimate_is_the_longest_track_and_separate_is_the_sum() -> None:
    assert estimate_seconds([600, 1800, 900], multitrack=True) == 1800
    assert estimate_seconds([600, 900], multitrack=False) == 1500
    assert estimate_seconds([None, 0, -5], multitrack=True) is None
    assert estimate_seconds([None, 120], multitrack=True) == 120


def test_a_production_is_billed_at_least_three_minutes() -> None:
    assert billed_seconds(30) == MINIMUM_SECONDS
    assert billed_seconds(None) == MINIMUM_SECONDS
    assert billed_seconds(3600) == 3600


def test_an_unknown_balance_is_never_zero_and_never_blocks() -> None:
    verdict = check_credit(None, 3600, name="Talk")
    assert verdict.enough and "did not say" in verdict.message
    assert not check_credit(0.0, 3600, name="Talk").enough


def test_a_short_balance_says_how_much_is_needed_and_that_nothing_was_used() -> None:
    verdict = check_credit(0.5, 7200, name="Talk")
    assert not verdict.enough
    assert "120 minutes" in verdict.message and "30 minutes" in verdict.message
    assert "Nothing was uploaded" in verdict.message
    assert check_credit(2.0, 7200).enough  # exactly enough passes


def test_an_unreadable_file_costs_the_minimum_not_nothing(tmp_path: Path) -> None:
    (path,) = _files(tmp_path, "a.wav")
    assert seconds_for([path], multitrack=False, measure=lambda _p: None) is None
    assert not check_credit(0.01, None).enough  # 36 s < 3 minutes


# -- the run, against the fake -----------------------------------------------------


def test_a_covered_file_is_sent_after_one_balance_read(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    auphonic_fake.credits = 5.0
    files = _files(tmp_path, "a.wav")
    result = _runner(tmp_path, {"a.wav": 600}).send(AuphonicChoices(), files, tmp_path / "out")
    assert [o.state for o in result.outcomes] == [SAVED]
    assert [r.path for r in auphonic_fake.requests][:2] == ["/user.json", "/productions.json"]
    assert all(r.auth == "Bearer tok" for r in auphonic_fake.requests)


def test_a_short_balance_uploads_nothing(tmp_path: Path, auphonic_fake: FakeAuphonic) -> None:
    auphonic_fake.credits = 0.1  # six minutes
    files = _files(tmp_path, "long.wav")
    result = _runner(tmp_path, {"long.wav": 3600}).send(AuphonicChoices(), files, tmp_path / "out")
    (outcome,) = result.outcomes
    assert outcome.state == NOT_SENT and "Nothing was uploaded" in outcome.message
    assert auphonic_fake.posts() == []  # zero POSTs: no create, no upload, no start
    assert auphonic_fake.productions == {}


def test_a_missing_balance_does_not_block(tmp_path: Path, auphonic_fake: FakeAuphonic) -> None:
    auphonic_fake.credits = None  # user.json leaves the field out
    files = _files(tmp_path, "a.wav")
    result = _runner(tmp_path, {"a.wav": 600}).send(AuphonicChoices(), files, tmp_path / "out")
    assert result.outcomes[0].state == SAVED


def test_an_unreachable_balance_does_not_block(tmp_path: Path, auphonic_fake: FakeAuphonic) -> None:
    auphonic_fake.fail("GET", r"/user\.json", 500, "Server error")
    files = _files(tmp_path, "a.wav")
    result = _runner(tmp_path, {"a.wav": 600}).send(AuphonicChoices(), files, tmp_path / "out")
    assert result.outcomes[0].state == SAVED


def test_the_gate_stops_the_batch_at_the_first_shortfall(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    auphonic_fake.credits = 1.0
    files = _files(tmp_path, "a.wav", "big.wav", "c.wav")
    lengths = {"a.wav": 600, "big.wav": 4 * 3600, "c.wav": 600}
    result = _runner(tmp_path, lengths).send(AuphonicChoices(), files, tmp_path / "out")
    assert [o.state for o in result.outcomes] == [SAVED, NOT_SENT, NOT_SENT]
    assert "no credits left" in result.outcomes[2].message
    assert len(auphonic_fake.productions) == 1  # only a.wav was ever created


def test_a_credit_refusal_mid_queue_stops_the_rest(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    auphonic_fake.credits = 9.0
    auphonic_fake.fail("POST", r"/start\.json", 402, "Not enough credits.")
    files = _files(tmp_path, "a.wav", "b.wav", "c.wav")
    runner = _runner(tmp_path, {})  # no lengths: the gate passes, the service refuses
    result = runner.send(AuphonicChoices(), files, tmp_path / "out")
    assert [o.state for o in result.outcomes] == [FAILED, NOT_SENT, NOT_SENT]
    first = result.outcomes[0]
    assert first.out_of_credit and "never started" in first.message
    assert "not being sent" in first.message
    assert len(auphonic_fake.productions) == 1
    assert result.summary() == "Auphonic: 0 of 3 saved, 1 failed, 2 not sent."


def test_a_credit_wording_in_any_error_counts_as_a_credit_error(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    auphonic_fake.fail("POST", r"/productions\.json", 400, "You have no credits left")
    files = _files(tmp_path, "a.wav", "b.wav")
    result = Runner("tok", tmp_path / "p.json", sleep=lambda _s: None, poll_seconds=1.0).send(
        AuphonicChoices(), files, tmp_path / "out"
    )
    assert [o.state for o in result.outcomes] == [FAILED, NOT_SENT]
    assert auphonic_fake.posts("/upload.json") == []


def test_other_failures_do_not_stop_the_queue(tmp_path: Path, auphonic_fake: FakeAuphonic) -> None:
    auphonic_fake.fail("POST", r"/productions\.json", 500, "Server hiccup")
    files = _files(tmp_path, "a.wav", "b.wav")
    result = Runner("tok", tmp_path / "p.json", sleep=lambda _s: None, poll_seconds=1.0).send(
        AuphonicChoices(), files, tmp_path / "out"
    )
    assert [o.state for o in result.outcomes] == [FAILED, SAVED]


def test_multitrack_is_gated_on_the_longest_track(
    tmp_path: Path, auphonic_fake: FakeAuphonic
) -> None:
    files = _files(tmp_path, "host.wav", "guest.wav")
    lengths = {"host.wav": 3600, "guest.wav": 1800}
    choices = AuphonicChoices(mode=MULTITRACK, title="Panel")
    auphonic_fake.credits = 0.9  # covers the 1 hour longest track? no: 0.9 h < 1 h
    blocked = _runner(tmp_path, lengths).send(choices, files, tmp_path / "out")
    assert blocked.outcomes[0].state == NOT_SENT
    assert "60 minutes" in blocked.outcomes[0].message  # not 90, the sum
    assert auphonic_fake.posts() == []
    auphonic_fake.credits = 1.2  # covers the longest (1 h) but not the sum (1.5 h)
    sent = _runner(tmp_path, lengths).send(choices, files, tmp_path / "out2")
    assert sent.outcomes[0].state == SAVED
    (production,) = auphonic_fake.productions.values()
    assert production.uploads == ["host", "guest"]


def test_resuming_never_runs_the_gate(tmp_path: Path, auphonic_fake: FakeAuphonic) -> None:
    auphonic_fake.credits = 0.0  # a started production is already paid for
    runner = _runner(tmp_path, {})
    assert runner.resume([]).outcomes == []
    assert auphonic_fake.requests == []


def test_the_gate_is_off_unless_asked(tmp_path: Path, auphonic_fake: FakeAuphonic) -> None:
    auphonic_fake.credits = 9.0
    files = _files(tmp_path, "a.wav")
    Runner("tok", tmp_path / "p.json", sleep=lambda _s: None, poll_seconds=1.0).send(
        AuphonicChoices(), files, tmp_path / "out"
    )
    assert "/user.json" not in [r.path for r in auphonic_fake.requests]


def test_the_fake_refuses_plain_http_like_the_real_client() -> None:
    from quill.core.publish import auphonic

    with pytest.raises(auphonic.AuphonicError):
        auphonic._request("http://auphonic.com/api/user.json", "tok")


def test_credit_balance_tells_missing_from_zero(auphonic_fake: FakeAuphonic) -> None:
    from quill.core.publish import auphonic
    from quill.core.publish.auphonic_account import credit_balance

    auphonic_fake.credits = 0.0
    assert credit_balance("tok") == 0.0
    auphonic_fake.credits = None
    assert credit_balance("tok") is None
    auphonic_fake.malformed.add(r"/user\.json")
    with pytest.raises(auphonic.AuphonicError):
        credit_balance("tok")


@pytest.mark.parametrize("duration", [float("inf"), float("-inf"), float("nan")])
def test_invalid_media_duration_is_unknown(duration) -> None:
    assert estimate_seconds([duration], multitrack=True) is None
    assert billed_seconds(duration) == MINIMUM_SECONDS
    assert check_credit(0.0, duration).enough is False


@pytest.mark.parametrize("balance", [float("inf"), float("-inf"), float("nan")])
def test_nonfinite_balance_is_unknown(balance) -> None:
    result = check_credit(balance, 300.0)
    assert result.enough and result.balance_hours is None
    assert "did not say" in result.message
