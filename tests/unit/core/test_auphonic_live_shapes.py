"""#2200: what a live Auphonic account really sent, held offline.

``fixtures/auphonic_live_2026_12_22.json`` is the shape Auphonic returned to
QUILL's own client on the owner's free-tier account on 2026-12-22 (productions
named in the PR; no token, username or email kept). Each test here failed
before the fix it guards, or pins a table QUILL offers against Auphonic's own
catalogue so a drift is caught without a network. No socket is opened: the
client runs against the shared fake (``auphonic_fake``) or a stubbed urlopen.
"""

from __future__ import annotations

import io
import json
import urllib.error
import urllib.request
from email.message import Message
from pathlib import Path
from typing import Any

import pytest

from quill.core.publish import auphonic, auphonic_fields, auphonic_options, auphonic_outputs
from quill.core.publish import auphonic_tracks as tracks
from quill.core.publish.auphonic_account import parse_account
from quill.core.publish.auphonic_credit import MINIMUM_SECONDS, billed_seconds
from quill.core.publish.auphonic_fields import SET, FieldChoice, FieldPlan
from quill.core.publish.auphonic_plan import (
    MULTITRACK,
    QUICK_CLEANUP,
    AuphonicChoices,
    production_body,
)
from quill.core.publish.auphonic_report import parse_report
from quill.core.publish.auphonic_run import FAILED, Runner
from quill.core.publish.auphonic_sync import parse_sync
from tests.unit.core.auphonic_fake import FakeAuphonic, Production, _Reply

LIVE: dict[str, Any] = json.loads(
    (Path(__file__).parent / "fixtures" / "auphonic_live_2026_12_22.json").read_text("utf-8")
)


#: Where a live production's results were downloaded from.
_RESULT = "https://auphonic.com/api/download/audio-result/"


def _wav(folder: Path, name: str = "a.wav") -> Path:
    path = folder / name
    path.write_bytes(b"RIFF" + b"\0" * 64)
    return path


# -- the production report ----------------------------------------------------------


def test_a_live_single_track_report_reads_its_measurements_and_credit() -> None:
    lines = parse_report(LIVE["single_detail"]).lines()
    assert "Measured loudness: before -30.45 LUFS, after -16 LUFS." in lines
    assert "Measured loudness range: before 1.4 LU, after 3.88 LU." in lines
    assert "Measured highest true peak: after -1 dBTP." in lines
    assert "Processing time used: 3 minutes 0 seconds." in lines
    assert not any("gave no measurements" in line for line in lines)


def test_a_live_multitrack_report_reads_the_mix_measurements() -> None:
    lines = parse_report(LIVE["multitrack_detail"]).lines()
    assert "Measured loudness: after -16 LUFS." in lines
    assert "Measured highest true peak: after -1 dBTP." in lines
    assert "Processing time used: 3 minutes 0 seconds." in lines


def test_a_failed_production_does_not_claim_a_length_of_nothing() -> None:
    detail = {
        "status": 2,
        "status_string": "Error",
        "length": 0,
        "used_credits": None,
        "error_message": "Error while reading input file bogus.wav: Please check that the "
        "fileformat is supported by Auphonic and that the file is available!",
    }
    lines = parse_report(detail).lines()
    assert lines[0] == "Status: failed (Auphonic said: Error)."
    assert lines[1].startswith("Error: Error while reading input file bogus.wav")
    assert not any(line.startswith("Length") for line in lines)
    assert not any(line.startswith("Processing time used") for line in lines)


# -- the account ---------------------------------------------------------------------


def test_a_free_account_is_not_called_one_time_credits_only() -> None:
    details = parse_account(LIVE["user"])
    assert details.credits == pytest.approx(1.95)
    assert details.plan() == "Auphonic's free plan: free recurring credits, renewed each month."
    assert "Plan: No recurring plan: one-time credits only." not in details.lines()


def test_the_three_minute_minimum_matches_what_was_charged() -> None:
    used = LIVE["single_detail"]["used_credits"]["combined"]
    assert used * 3600 == pytest.approx(MINIMUM_SECONDS)
    assert billed_seconds(LIVE["single_detail"]["length"]) == MINIMUM_SECONDS


# -- errors ----------------------------------------------------------------------------


def test_a_wrong_key_is_an_auth_error_in_plain_words(auphonic_fake: FakeAuphonic) -> None:
    auphonic_fake.fail("GET", r"/user\.json", 403, LIVE["bad_token"]["body"]["error_message"])
    with pytest.raises(auphonic.AuphonicAuthError) as caught:
        auphonic.account_info("wrong")
    assert caught.value.code == "QUILL-PUBLISH-AUPHONIC-AUTH"
    words = str(caught.value)
    assert "did not accept your API key" in words and "Token doesn't exist" in words


def test_a_forbidden_answer_about_something_else_keeps_auphonics_words(
    auphonic_fake: FakeAuphonic,
) -> None:
    auphonic_fake.fail("GET", r"/user\.json", 403, "Not allowed for this production.")
    with pytest.raises(auphonic.AuphonicError) as caught:
        auphonic.account_info("tok")
    assert not isinstance(caught.value, auphonic.AuphonicAuthError)
    assert "Not allowed for this production." in str(caught.value)


def test_an_unknown_production_says_so(auphonic_fake: FakeAuphonic) -> None:
    auphonic_fake.fail("GET", r"/production/\w+\.json", 404, LIVE["unknown_production_message"])
    with pytest.raises(auphonic.AuphonicError, match="not found"):
        auphonic.production_status("tok", "aaaaaaaaaaaaaaaaaaaaaa")


def test_a_failed_production_says_why_not_just_error(
    auphonic_fake: FakeAuphonic, tmp_path: Path
) -> None:
    reason = "Error while reading input file a.wav: Please check the file format!"
    auphonic_fake.detail_extra = {"status": 2, "status_string": "Error", "error_message": reason}
    runner = Runner("tok", tmp_path / "p.json", sleep=lambda _s: None, poll_seconds=1.0)
    result = runner.send(AuphonicChoices(), [_wav(tmp_path)], tmp_path / "out")
    (outcome,) = result.outcomes
    assert outcome.state == FAILED
    assert outcome.message == (
        "Auphonic could not process a.wav: Error while reading input file a.wav: "
        "Please check the file format."
    )


# -- the download redirect ---------------------------------------------------------------


def test_the_token_never_follows_a_redirect_to_the_storage_host(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Live: a result URL answers 302 to ``*.r2.cloudflarestorage.com``, which
    refuses a request still carrying the Bearer header. urllib's own redirect
    handler builds the follow-up request, so this drives that handler with the
    request QUILL built and asserts the token is not on the new one."""
    built: list[urllib.request.Request] = []

    def urlopen(request: urllib.request.Request, **_kwargs: Any) -> Any:
        built.append(request)
        return io.BytesIO(b"{}")

    monkeypatch.setattr(auphonic.urllib.request, "urlopen", urlopen)
    auphonic._request("https://auphonic.com/api/download/audio-result/X1/a.mp3", "secret")
    (first,) = built
    assert first.get_header("Authorization") == "Bearer secret"  # still sent to Auphonic
    follow = urllib.request.HTTPRedirectHandler().redirect_request(
        first,
        io.BytesIO(),
        302,
        "Found",
        Message(),
        "https://abc.r2.cloudflarestorage.com/a.mp3?X-Amz-Signature=x",
    )
    assert follow is not None
    assert follow.get_header("Authorization") is None
    assert "secret" not in json.dumps({**follow.headers, **follow.unredirected_hdrs})


# -- what QUILL sends ------------------------------------------------------------------------


def test_a_multitrack_mix_is_named_after_the_production_not_its_first_track() -> None:
    body = production_body(
        AuphonicChoices(mode=MULTITRACK, processing=QUICK_CLEANUP, title='Ep 7: "Live"'),
        title='Ep 7: "Live"',
        tracks=["host", "guest"],
    )
    assert body["output_basename"] == "Ep 7 Live"
    single = production_body(AuphonicChoices(processing=QUICK_CLEANUP), title="talk")
    assert "output_basename" not in single
    # What Auphonic did without it, live: the mix took the first track's name.
    assert LIVE["multitrack_detail"]["output_basename"] == "host"


def test_settings_echoed_under_speech_names_are_read_back_from_a_preset() -> None:
    plan = FieldPlan()
    for key, value in (("leveler_strength", 120), ("compressor", "hard")):
        plan = plan.with_choice(key, FieldChoice(SET, value))
    sent, _tracks = plan.algorithms(multitrack=False)
    assert {"levelerstrength": 120, "compressor": "hard"}.items() <= sent.items()
    echoed = LIVE["single_fields_echoed"]
    assert "levelerstrength" not in echoed and echoed["levelerstrength_speech"] == 120
    assert echoed["compressor_speech"] == "hard"
    assert auphonic_fields.definition("leveler_strength").read(echoed) == "120 percent"
    assert auphonic_fields.definition("compressor").read(echoed) == "hard"


def test_every_other_field_quill_sent_was_echoed_unchanged() -> None:
    sent, echoed = LIVE["single_fields_sent"], LIVE["single_fields_echoed"]
    for key, value in sent.items():
        assert echoed.get(key, echoed.get(f"{key}_speech")) == value, key


def test_the_live_sync_report_is_read_per_track() -> None:
    report = parse_sync({"tracks": LIVE["sync_statistics_tracks"]})
    assert [(t.track, t.status, t.shift_seconds) for t in report.tracks] == [
        ("host", "reference", 0.0),
        ("guest", "not_synced", 0.0),
    ]
    moved = {
        "tracks": [{"identifier": "guest", "sync_tracks": {"status": "synced", "shift_s": 0.4}}]
    }
    assert parse_sync(moved).tracks[0].shift_seconds == 0.4


def test_the_transcript_asks_for_an_ending_auphonic_offers() -> None:
    files = auphonic_options.outputs("mp3", "", True)
    for entry in files[1:]:
        assert entry["ending"] in LIVE["output_formats"][entry["format"]]["endings"], entry
    assert {"format": "transcript", "ending": "html"} in files


@pytest.mark.parametrize(
    "refusal", ["transcript_refusal_free_plan", "transcript_refusal_txt_ending"]
)
def test_a_refused_production_body_says_which_field_and_why(
    auphonic_fake: FakeAuphonic, monkeypatch: pytest.MonkeyPatch, refusal: str
) -> None:
    """Auphonic puts a 400's reason only in form_errors, with error_message empty;
    QUILL used to say just "Auphonic said 400: Bad Request"."""
    errors = LIVE[refusal]["form_errors"]
    original = auphonic_fake._urlopen

    def urlopen(request: Any, **kwargs: Any) -> Any:
        if request.full_url.endswith("/productions.json") and request.get_method() == "POST":
            body = json.dumps({"status_code": 400, "error_message": "", "form_errors": errors})
            raise urllib.error.HTTPError(
                request.full_url, 400, "Bad Request", Message(), io.BytesIO(body.encode())
            )
        return original(request, **kwargs)

    monkeypatch.setattr(auphonic.urllib.request, "urlopen", urlopen)
    with pytest.raises(auphonic.AuphonicError) as caught:
        auphonic.create_production("tok", {"metadata": {"title": "t"}})
    ((field_name, reasons),) = errors.items()
    assert f"{field_name}: {reasons[0]}" in str(caught.value)
    assert "Bad Request" not in str(caught.value)


def test_a_result_name_with_spaces_downloads(
    auphonic_fake: FakeAuphonic, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Live: ``download_url`` ends ``.../QUILL pan test.mp3``, spaces as they are;
    http.client refused it and the exception escaped the Runner's worker."""
    status = auphonic.ProductionStatus(
        "Fake1",
        3,
        "Done",
        [
            {
                "filename": "QUILL pan test.mp3",
                "download_url": _RESULT + "Fake1/QUILL pan test.mp3",
            }
        ],
    )
    asked: list[str] = []
    original = auphonic_fake._urlopen

    def urlopen(request: Any, **kwargs: Any) -> Any:
        asked.append(request.full_url)
        if "/download/" in request.full_url:
            assert " " not in request.full_url
            return _Reply(b"mp3")
        return original(request, **kwargs)

    monkeypatch.setattr(auphonic.urllib.request, "urlopen", urlopen)
    (saved,) = auphonic.download_results("tok", status, tmp_path)
    assert saved.name == "QUILL pan test.mp3" and saved.read_bytes() == b"mp3"
    assert asked == ["https://auphonic.com/api/download/audio-result/Fake1/QUILL%20pan%20test.mp3"]


def test_an_address_http_client_refuses_is_an_auphonic_error_not_a_crash(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import http.client

    def urlopen(_request: Any, **_kwargs: Any) -> Any:
        raise http.client.InvalidURL("URL can't contain control characters.")

    monkeypatch.setattr(auphonic.urllib.request, "urlopen", urlopen)
    with pytest.raises(auphonic.AuphonicError, match="could not use"):
        auphonic._request("https://auphonic.com/api/user.json", "tok")


# -- drift against Auphonic's catalogues (info/algorithms.json, info/output_files.json) -----


def _offered(key: str) -> set[object]:
    return set(LIVE["algorithms"][key])


@pytest.mark.parametrize(
    ("key", "values"),
    [
        ("backforeground", [k for k, _w in tracks.ROLES]),
        ("compressor", [k for k, _w in tracks.COMPRESSORS]),
        ("msclassifier", [k for k, _w in tracks.CLASSIFIERS]),
        ("filtermethod", [k for k, _w in tracks.FILTER_METHODS]),
        ("denoisemethod", list(tracks.DENOISE_METHODS)),
        ("denoiseamount", list(tracks.DENOISE_AMOUNTS)),
        ("debreathamount", list(tracks.BREATH_AMOUNTS)),
        ("dehum", list(tracks.HUM_FREQUENCIES)),
        ("dehumamount", list(tracks.HUM_AMOUNTS)),
        ("levelerstrength", list(tracks.LEVELER_STRENGTHS)),
        ("pan", list(tracks.PANS)),
        ("gain", list(tracks.GAINS)),
        ("backgroundgain", list(tracks.BACKGROUND_GAINS)),
        ("ducking_fadetime", list(tracks.DUCKING_FADES_MS)),
        ("loudnessmethod", [k for k, _w in tracks.LOUDNESS_METHODS]),
        ("loudnesstarget", list(tracks.LOUDNESS_TARGET_VALUES)),
        ("maxpeak", list(tracks.MAX_PEAKS)),
        ("loudnesstarget", [v for v, _w in auphonic_options.LOUDNESS_TARGETS]),
        ("maxpeak", [v for v, _w in auphonic_options.PEAK_LIMITS]),
        ("denoiseamount", [v for v, _w in auphonic_options.NOISE_AMOUNTS]),
        ("debreathamount", [v for v, _w in auphonic_options.BREATH_AMOUNTS]),
        ("denoisemethod", [v for v, _w in auphonic_options.NOISE_METHODS if v]),
    ],
)
def test_every_value_quill_offers_is_one_auphonic_lists(key: str, values: list[object]) -> None:
    assert set(values) <= _offered(key), f"{key}: {sorted(map(str, set(values) - _offered(key)))}"


def test_every_output_format_bitrate_and_ending_quill_offers_is_listed() -> None:
    catalogue = LIVE["output_formats"]
    for key in auphonic_outputs.OUTPUT_CHOICES:
        wire = auphonic_outputs.entry(key)
        listed = catalogue[wire["format"]]
        if "ending" in wire:
            assert wire["ending"] in listed["endings"], key
        for rate in auphonic_outputs.BITRATES.get(key, ()):
            assert rate in listed["bitrates"], (key, rate)
    assert {ending for ending, _w in auphonic_options.TRACK_FILES if ending} <= set(
        catalogue[auphonic_options.TRACKS_FORMAT]["endings"]
    )


def test_done_and_error_are_the_codes_auphonic_lists() -> None:
    assert LIVE["production_status"][str(auphonic.DONE_STATUS)] == "Done"
    assert LIVE["production_status"][str(auphonic.ERROR_STATUS)] == "Error"


# -- the simple API (Audio Studio's publish route) --------------------------------------


def test_the_simple_api_uploads_and_starts_in_one_request(
    auphonic_fake: FakeAuphonic, tmp_path: Path
) -> None:
    sent: list[tuple[int, int]] = []
    uuid = auphonic.start_production(
        "tok",
        _wav(tmp_path, "episode.wav"),
        title="Episode 7",
        preset_uuid="Preset1",
        on_bytes=lambda done, total: sent.append((done, total)),
    )
    production = auphonic_fake.productions[uuid]
    assert production.started and production.uploads == ["input_file"]
    assert production.filenames == ["episode.wav"]
    assert production.body == {"action": "start", "title": "Episode 7", "preset": "Preset1"}
    (request,) = auphonic_fake.posts("/simple/productions.json")
    assert request.auth == "Bearer tok"
    assert sent and sent[-1][0] == sent[-1][1]  # progress reached the whole body


def test_the_simple_api_polls_through_to_the_reason_it_failed(
    auphonic_fake: FakeAuphonic, tmp_path: Path
) -> None:
    """Live: an undecodable upload started through the simple API ended status 2
    with its reason in error_message, and used no credit."""
    reason = "Error while reading input file bogus.wav: Please check the file format!"
    auphonic_fake.detail_extra = {"status": 2, "status_string": "Error", "error_message": reason}
    uuid = auphonic.start_production("tok", _wav(tmp_path, "bogus.wav"))
    status = auphonic.production_status("tok", uuid)
    assert status.failed and status.error_message == reason


def test_the_simple_api_refusing_the_upload_is_an_error(
    auphonic_fake: FakeAuphonic, tmp_path: Path
) -> None:
    auphonic_fake.fail("POST", r"/simple/productions\.json", 403, "Token doesn't exist")
    with pytest.raises(auphonic.AuphonicAuthError):
        auphonic.start_production("wrong", _wav(tmp_path))


# -- the settings matrix: every value QUILL sent came back as sent ------------------------

MATRIX: dict[str, Any] = LIVE["matrix"]
#: A multitrack production always normalises its mix; Auphonic echoes no
#: ``normloudness`` key for one (the loudness target is honoured: see below).
_NOT_ECHOED_ON_A_MIX = {"normloudness"}


def _echo(echoed: dict[str, Any], key: str) -> Any:
    return echoed.get(key, echoed.get(f"{key}_speech", "<absent>"))


@pytest.mark.parametrize("name", sorted(MATRIX))
def test_every_setting_sent_was_echoed_exactly(name: str) -> None:
    run = MATRIX[name]
    multitrack = bool(run["sent_tracks"])
    for key, value in run["sent_algorithms"].items():
        if multitrack and key in _NOT_ECHOED_ON_A_MIX:
            assert key not in run["echoed_algorithms"]
            continue
        assert _echo(run["echoed_algorithms"], key) == value, (name, key)
    echoed_tracks = {t["id"]: t["algorithms"] for t in run["echoed_tracks"]}
    for track in run["sent_tracks"]:
        for key, value in track["algorithms"].items():
            assert echoed_tracks[track["id"]][key] == value, (name, track["id"], key)


@pytest.mark.parametrize(
    "name", [n for n in sorted(MATRIX) if "loudnesstarget" in MATRIX[n]["sent_algorithms"]]
)
def test_the_loudness_target_and_peak_were_met(name: str) -> None:
    run = MATRIX[name]
    levels = run["output_levels"]
    assert levels["loudness"][0] == pytest.approx(run["sent_algorithms"]["loudnesstarget"], abs=0.1)
    ceiling = run["sent_algorithms"].get("maxpeak")
    if ceiling is not None and ceiling != 99.0:
        assert levels["peak"][0] <= ceiling + 0.05


def test_hum_reduction_ran_at_the_frequency_quill_sent() -> None:
    for name, hertz in (("classic-dehum50-autoeq", 50), ("dehum60-bwe-hardcomp", 60)):
        (block,) = MATRIX[name]["noise_hum_reduction"]
        assert block["dehum"] == hertz == MATRIX[name]["sent_algorithms"]["dehum"]


def test_the_multitrack_payloads_quill_builds_are_the_ones_that_worked() -> None:
    pan = tracks.MultitrackPlan(
        (
            tracks.TrackPlan("host", tracks.TrackSettings(pan="L100")),
            tracks.TrackPlan("guest", tracks.TrackSettings(pan="R100")),
        ),
        tracks.MasterSettings(leveler=True, normalize=True, loudness_target=-16, max_peak=-1.0),
    )
    choices = AuphonicChoices(mode=MULTITRACK, title="QUILL pan test", output_format="mp3")
    body = production_body(choices, title="QUILL pan test", tracks=pan.ids, track_plan=pan)
    run = MATRIX["multitrack-pan"]
    assert body["algorithms"] == run["sent_algorithms"]
    assert [
        {"id": e["id"], "algorithms": e["algorithms"]} for e in body["multi_input_files"]
    ] == run["sent_tracks"]
    assert body["output_basename"] == run["output_basename"] == "QUILL pan test"
    ducking = {t["id"]: t["algorithms"] for t in MATRIX["multitrack-ducking-sync"]["echoed_tracks"]}
    assert ducking["guest"]["backforeground"] == "ducking"
    assert (ducking["guest"]["backgroundgain"], ducking["guest"]["ducking_fadetime"]) == (-12, 250)
    assert MATRIX["multitrack-ducking-sync"]["echoed_algorithms"]["sync_tracks"] is True


def test_saved_chapter_times_match_the_finished_file_after_the_jingle() -> None:
    """Live: a free account's jingle at the start moved every chapter 4.85 s later in
    the output; the chapters file QUILL saved beside it still gave the input times."""
    chapters = MATRIX["denoise-static-deverb"]["chapters"]
    assert chapters[1]["start"] == "00:00:04.500" and chapters[1]["start_output_sec"] > 9
    text = auphonic_options.shownotes_text("dirty.wav", {}, chapters)
    assert "00:00:09.352 Middle" in text and "00:00:04.500 Middle" not in text
    # Without an output time the input's is all there is.
    assert "00:00:04.500 Middle" in auphonic_options.shownotes_text(
        "a", {}, [{"start": "00:00:04.500", "title": "Middle"}]
    )


def test_a_free_account_asking_for_a_transcript_is_told_why_and_nothing_is_sent(
    auphonic_fake: FakeAuphonic, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    errors = LIVE["transcript_refusal_free_plan"]["form_errors"]
    original = auphonic_fake._urlopen

    def urlopen(request: Any, **kwargs: Any) -> Any:
        if request.full_url.endswith("/api/productions.json") and request.get_method() == "POST":
            body = json.dumps({"status_code": 400, "error_message": "", "form_errors": errors})
            raise urllib.error.HTTPError(
                request.full_url, 400, "Bad Request", Message(), io.BytesIO(body.encode())
            )
        return original(request, **kwargs)

    monkeypatch.setattr(auphonic.urllib.request, "urlopen", urlopen)
    runner = Runner("tok", tmp_path / "p.json", sleep=lambda _s: None, poll_seconds=1.0)
    choices = AuphonicChoices(processing=QUICK_CLEANUP, output_format="mp3", transcript=True)
    (outcome,) = runner.send(choices, [_wav(tmp_path)], tmp_path / "out").outcomes
    assert outcome.state == FAILED
    assert "speech recognition is only available for paying users" in outcome.message
    assert "Nothing was uploaded." in outcome.message
    assert not any(r.path.endswith("/upload.json") for r in auphonic_fake.requests)


# -- paths no live job exercised ---------------------------------------------------------------


def test_an_upload_that_times_out_never_starts_and_says_no_credit_was_used(
    auphonic_fake: FakeAuphonic, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    original = auphonic_fake._urlopen

    def urlopen(request: Any, **kwargs: Any) -> Any:
        if request.full_url.endswith("/upload.json"):
            raise TimeoutError("timed out")
        return original(request, **kwargs)

    monkeypatch.setattr(auphonic.urllib.request, "urlopen", urlopen)
    runner = Runner("tok", tmp_path / "p.json", sleep=lambda _s: None, poll_seconds=1.0)
    (outcome,) = runner.send(AuphonicChoices(), [_wav(tmp_path)], tmp_path / "out").outcomes
    assert outcome.state == FAILED and "used no credits" in outcome.message
    assert not any(r.path.endswith("/start.json") for r in auphonic_fake.requests)


def test_a_connection_that_drops_twice_while_polling_still_saves_the_result(
    auphonic_fake: FakeAuphonic, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    original = auphonic_fake._urlopen
    drops = {"left": 2}

    def urlopen(request: Any, **kwargs: Any) -> Any:
        if request.full_url.endswith("/production/Fake1.json") and drops["left"]:
            drops["left"] -= 1
            raise urllib.error.URLError("network is unreachable")
        return original(request, **kwargs)

    monkeypatch.setattr(auphonic.urllib.request, "urlopen", urlopen)
    runner = Runner("tok", tmp_path / "p.json", sleep=lambda _s: None, poll_seconds=1.0)
    (outcome,) = runner.send(AuphonicChoices(), [_wav(tmp_path)], tmp_path / "out").outcomes
    assert outcome.state == "saved" and drops["left"] == 0


def test_a_resumed_multitrack_result_with_spaces_in_its_name_is_saved(
    auphonic_fake: FakeAuphonic, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Live: the pan production's download failed on its spaced name, was left
    pending, and Work Waiting's resume then saved it once the address was encoded."""
    from quill.core.publish.auphonic_plan import PendingProduction, add_pending, load_pending

    store = tmp_path / "p.json"
    auphonic_fake.productions["Mix1"] = Production("Mix1", {}, started=True)
    original = auphonic_fake._urlopen
    asked: list[str] = []

    def urlopen(request: Any, **kwargs: Any) -> Any:
        if request.full_url.endswith("/production/Mix1.json"):
            data = {
                "status": 3,
                "status_string": "Done",
                "output_files": [
                    {
                        "format": "mp3",
                        "filename": "QUILL pan test.mp3",
                        "download_url": _RESULT + "Mix1/QUILL pan test.mp3",
                    }
                ],
            }
            return _Reply(json.dumps({"data": data}).encode())
        if "/download/" in request.full_url:
            asked.append(request.full_url)
            return _Reply(b"mix")
        return original(request, **kwargs)

    monkeypatch.setattr(auphonic.urllib.request, "urlopen", urlopen)
    folder = tmp_path / "out" / "QUILL pan test"
    add_pending(
        store,
        PendingProduction(
            "Mix1", MULTITRACK, "QUILL pan test", ["host.wav", "guest.wav"], "", str(folder)
        ),
    )
    runner = Runner("tok", store, sleep=lambda _s: None, poll_seconds=1.0)
    (outcome,) = runner.resume(load_pending(store)).outcomes
    assert outcome.state == "saved"
    assert (folder / "QUILL pan test.mp3").read_bytes() == b"mix"
    assert asked == ["https://auphonic.com/api/download/audio-result/Mix1/QUILL%20pan%20test.mp3"]
    assert load_pending(store) == []
