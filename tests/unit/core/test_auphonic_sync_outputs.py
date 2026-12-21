"""#2200 PR 4: Sync Tracks' length warning, the sync report, and the tracks zip.

Everything runs against the shared fake (tests/unit/core/auphonic_fake.py): no
network, no account, no upload. The statistics shapes the fake serves are the
parser's guesses (UNVERIFIED against a live production, see auphonic_sync).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.error_codes import CodedError
from quill.core.publish import auphonic
from quill.core.publish import auphonic_options as opts
from quill.core.publish import auphonic_track_zip as track_zip
from quill.core.publish.auphonic_plan import (
    MULTITRACK,
    AuphonicChoices,
    confirmation_text,
    problem,
    production_body,
)
from quill.core.publish.auphonic_run import SAVED, Runner
from quill.core.publish.auphonic_sync import (
    SYNC_MIN_SECONDS,
    length_warning,
    measure_tracks,
    parse_sync,
    short_tracks,
    speaker_line,
)
from quill.core.publish.auphonic_tracks import (
    FIELD_STATUS,
    READ_FIELD_STATUS,
    MasterSettings,
    MultitrackPlan,
    TrackPlan,
)
from tests.unit.core.auphonic_fake import (  # noqa: F401
    FakeAuphonic,
    auphonic_fake,
    make_zip,
    sync_statistics,
)


def _files(folder: Path, *names: str) -> list[Path]:
    out = []
    for name in names:
        path = folder / name
        path.write_bytes(b"x" * 8)
        out.append(path)
    return out


def _choices(files: list[Path], **kwargs: object) -> AuphonicChoices:
    plan = MultitrackPlan(
        tuple(TrackPlan(p.stem) for p in files),
        MasterSettings(sync_tracks=kwargs.pop("sync", None)),  # type: ignore[arg-type]
    )
    return AuphonicChoices(
        mode=MULTITRACK,
        title="Panel",
        tracks=plan,
        track_files=tuple(files),
        **kwargs,  # type: ignore[arg-type]
    )


def _run(tmp_path: Path, choices: AuphonicChoices, files: list[Path]):
    runner = Runner("tok", tmp_path / "pending.json", sleep=lambda _s: None, poll_seconds=1.0)
    return runner.send(choices, files, tmp_path / "out")


# -- the warning before sending ------------------------------------------------------------


def test_a_short_track_is_named_with_its_length_when_sync_is_asked_for() -> None:
    text = length_warning(True, ["Host", "Guest"], [3600.0, 45.0])
    assert "Guest (45 seconds)" in text and "Host" not in text.split("shorter:")[1]
    assert "about 70 seconds" in text and "can still send" in text


def test_the_warning_is_silent_unless_sync_is_asked_for_and_a_length_is_known() -> None:
    assert length_warning(None, ["a", "b"], [10.0, 20.0]) == ""
    assert length_warning(False, ["a", "b"], [10.0, 20.0]) == ""
    assert length_warning(True, ["a", "b"], [None, 0.0]) == ""  # unknown is never "short"
    assert length_warning(True, ["a", "b"], [SYNC_MIN_SECONDS, 600.0]) == ""
    assert short_tracks(["a"], [SYNC_MIN_SECONDS - 0.1]) == [("a", SYNC_MIN_SECONDS - 0.1)]


def test_several_short_tracks_use_the_plural() -> None:
    text = length_warning(True, ["a", "b", "c"], [10.0, 90.0, 61.0])
    assert "tracks are shorter" in text and "a (10 seconds)" in text and "c (61 seconds)" in text


def test_measuring_survives_a_file_that_cannot_be_read() -> None:
    def measure(path: Path) -> float | None:
        if path.name == "bad.wav":
            raise OSError("gone")
        return 5.0

    assert measure_tracks([Path("ok.wav"), Path("bad.wav")], measure) == [5.0, None]


def test_the_confirmation_puts_the_warning_first_and_names_speakers_only_with_a_transcript(
    tmp_path: Path,
) -> None:
    files = _files(tmp_path, "Host.wav", "Guest.wav")
    plain = confirmation_text(_choices(files, sync=True), files, [], tmp_path)
    assert "Before you send" not in plain and "Transcript speakers" not in plain
    warning = length_warning(True, ["Host", "Guest"], [900.0, 30.0])
    text = confirmation_text(
        _choices(files, sync=True, output_format="mp3", transcript=True),
        files,
        [],
        tmp_path,
        warnings=[warning],
    )
    assert text.index("Before you send") < text.index("multitrack production")
    assert "Guest (30 seconds)" in text
    assert "Transcript speakers" in text and "Host, Guest" in text
    assert speaker_line(["only one"]) == ""


# -- reading the report -------------------------------------------------------------------


def test_the_report_names_who_moved_by_how_much_and_who_did_not() -> None:
    report = parse_sync(
        sync_statistics({
            "Host": ("reference", None),
            "Guest": ("synced", 1.5),
            "Music": ("too_short", None),
            "Cough": ("not_synced", None),
        })
    )
    words = report.words()
    assert "shifted Guest by 1.5 seconds" in words
    assert "Host was the reference and did not move" in words
    assert "could not line up Music: too short" in words
    assert "could not line up Cough: it found no sound in common" in words
    assert [t.track for t in report.not_aligned] == ["Music", "Cough"]


def test_a_suggestion_is_said_in_words_wherever_it_arrives() -> None:
    assert "suggests Sync Tracks" in parse_sync({"sync_tracks_suggestion": True}).words()
    assert parse_sync({}, [{"type": "sync_tracks_suggestion"}]).suggestion
    assert parse_sync({"warnings": ["Please see sync_tracks_suggestion"]}).suggestion
    assert parse_sync(None, "sync_tracks_suggestion: tracks look out of step").suggestion
    assert not parse_sync({"sync_tracks_suggestion": False}, ["unrelated"]).suggestion


@pytest.mark.parametrize(
    "statistics",
    [None, "garbage", [], {"tracks": "x"}, {"tracks": [1, None, "a"]}, {"tracks": [{}]},
     {"tracks": [{"id": "A"}]}, {"tracks": {"A": 5}}],
)  # fmt: skip
def test_malformed_statistics_are_an_empty_report_not_an_error(statistics: object) -> None:
    report = parse_sync(statistics, object())
    assert not report and report.words() == ""


def test_other_shapes_are_read_too_and_a_bad_offset_is_ignored() -> None:
    report = parse_sync({
        "tracks": {
            "A": {"sync_tracks": {"status": "Synced", "offset": 2}},
            "B": {"sync_tracks": "not synced"},
            "C": {"name": "Zed", "sync_tracks": "synced", "offset": float("nan")},
            "D": {"sync_tracks": "somethingnew"},
        }
    })
    states = {t.track: (t.status, t.shift_seconds) for t in report.tracks}
    assert states == {
        "A": ("synced", 2.0),
        "B": ("not_synced", None),
        "Zed": ("synced", None),
        "D": ("unknown", None),
    }
    assert "an amount Auphonic did not say" in report.words()
    assert "unfamiliar timing result for D" in report.words()


# -- the production status keeps statistics ------------------------------------------------


def test_production_status_keeps_statistics_and_warnings(
    auphonic_fake: FakeAuphonic,  # noqa: F811
) -> None:
    auphonic_fake.credits = 5
    auphonic_fake.statistics = sync_statistics({"A": ("synced", 1.0)}, suggestion=True)
    auphonic_fake.warnings = [{"type": "sync_tracks_suggestion"}]
    uuid = auphonic.create_production("tok", {"metadata": {"title": "t"}})
    auphonic.start_created("tok", uuid)
    status = auphonic.production_status("tok", uuid)
    assert status.statistics["tracks"] and status.warnings == [{"type": "sync_tracks_suggestion"}]
    kept, _left = auphonic.audio_results(status)
    assert kept.statistics is status.statistics and kept.warnings is status.warnings


# -- asking for the tracks zip -------------------------------------------------------------


def test_the_zip_is_a_requested_output_and_needs_a_format_and_a_multitrack() -> None:
    assert opts.outputs("mp3", "", False, tracks="flac.zip") == [
        {"format": "mp3"},
        {"format": "tracks", "ending": "flac.zip"},
    ]
    assert opts.outputs("mp3", "", False) == [{"format": "mp3"}]
    base = {
        "second_format": "", "transcript": False, "language": "en", "cover": "",
        "chapters_edited": False, "productions": 1,
    }  # fmt: skip
    assert "output format" in opts.extras_problem(output_format="", tracks="wav.zip", **base)
    assert "multitrack" in opts.extras_problem(
        output_format="mp3", tracks="wav.zip", multitrack=False, **base
    )
    assert "from the list" in opts.extras_problem(output_format="mp3", tracks="ogg.zip", **base)
    assert opts.extras_problem(output_format="mp3", tracks="wav.zip", **base) == ""


def test_only_a_multitrack_body_carries_the_zip(tmp_path: Path) -> None:
    files = _files(tmp_path, "a.wav", "b.wav")
    choices = _choices(files, output_format="mp3", tracks_zip="flac.zip")
    body = production_body(choices, title="Panel", tracks=["a", "b"])
    assert {"format": "tracks", "ending": "flac.zip"} in body["output_files"]  # type: ignore[operator]
    separate = production_body(choices, title="a")
    assert {"format": "tracks", "ending": "flac.zip"} not in separate["output_files"]  # type: ignore[operator]
    assert problem(choices, files) == ""
    from dataclasses import replace

    # Left over from a multitrack setup, it is ignored (not an error) in a separate run.
    leftover = replace(choices, mode="separate")
    assert problem(leftover, files) == ""
    assert "separate FLAC file" not in confirmation_text(leftover, files, [], tmp_path)
    assert "output format" in problem(replace(choices, output_format=""), files)
    assert "separate FLAC file" in confirmation_text(choices, files, [], tmp_path)


def test_every_name_the_zip_sends_or_reads_is_marked_unverified() -> None:
    assert "UNVERIFIED" in FIELD_STATUS["output_files[format=tracks]"]
    assert all(text.startswith("UNVERIFIED") for text in READ_FIELD_STATUS.values())
    assert {"sync_tracks_suggestion", "statistics.tracks[].sync_tracks"} <= set(READ_FIELD_STATUS)


# -- the whole run against the fake --------------------------------------------------------


def test_the_zip_is_not_asked_for_or_downloaded_by_default(
    tmp_path: Path,
    auphonic_fake: FakeAuphonic,  # noqa: F811
) -> None:
    files = _files(tmp_path, "Host.wav", "Guest.wav")
    result = _run(tmp_path, _choices(files, output_format="mp3"), files)
    (outcome,) = result.outcomes
    assert outcome.state == SAVED and len(outcome.files) == 1
    assert not any(r.url.endswith(".zip") for r in auphonic_fake.requests)
    (production,) = auphonic_fake.productions.values()
    assert not any(o.get("format") == "tracks" for o in production.body["output_files"])  # type: ignore[union-attr]


def test_a_requested_zip_downloads_unpacks_beside_the_mix_and_reports_timing(
    tmp_path: Path,
    auphonic_fake: FakeAuphonic,  # noqa: F811
) -> None:
    auphonic_fake.statistics = sync_statistics({
        "Host": ("reference", None),
        "Guest": ("synced", 2.5),
    })
    files = _files(tmp_path, "Host.wav", "Guest.wav")
    choices = _choices(files, sync=True, output_format="mp3", tracks_zip="flac.zip")
    (outcome,) = _run(tmp_path, choices, files).outcomes
    assert outcome.state == SAVED
    folder = tmp_path / "out" / "Panel"
    names = sorted(p.name for p in outcome.files)
    assert names == ["Fake1.mp3", "Guest.flac", "Host.flac"]
    assert (folder / "Fake1 tracks" / "Host.flac").read_bytes() == b"fake-track-Host"
    assert not list(folder.glob("*.zip")), "the zip is removed once every track is out"
    assert "2 processed tracks unpacked into" in outcome.message
    assert "shifted Guest by 2.5 seconds" in outcome.message
    assert "Host was the reference" in outcome.message
    assert not list(folder.glob("*.part"))


def test_an_existing_tracks_folder_is_never_written_into(
    tmp_path: Path,
    auphonic_fake: FakeAuphonic,  # noqa: F811
) -> None:
    folder = tmp_path / "out" / "Panel" / "Fake1 tracks"
    folder.mkdir(parents=True)
    (folder / "Host.flac").write_bytes(b"mine")
    files = _files(tmp_path, "Host.wav", "Guest.wav")
    (outcome,) = _run(
        tmp_path, _choices(files, output_format="mp3", tracks_zip="flac.zip"), files
    ).outcomes
    assert (folder / "Host.flac").read_bytes() == b"mine"
    assert (folder.parent / "Fake1 tracks (2)" / "Host.flac").is_file()
    assert outcome.state == SAVED


def test_a_zip_with_a_path_traversal_member_is_refused_and_kept_as_downloaded(
    tmp_path: Path,
    auphonic_fake: FakeAuphonic,  # noqa: F811
) -> None:
    auphonic_fake.tracks_zip = make_zip({"../evil.flac": b"x", "Host.flac": b"ok"})
    files = _files(tmp_path, "Host.wav", "Guest.wav")
    (outcome,) = _run(
        tmp_path, _choices(files, output_format="mp3", tracks_zip="wav.zip"), files
    ).outcomes
    assert outcome.state == SAVED  # the mix itself is saved
    assert "not safe to" in outcome.message and "saved as it came" in outcome.message
    assert not (tmp_path / "out" / "evil.flac").exists()
    assert not (tmp_path / "evil.flac").exists()
    folder = tmp_path / "out" / "Panel"
    assert not [p for p in folder.iterdir() if p.is_dir()], "no half-unpacked folder is left"
    assert any(p.suffix == ".zip" for p in outcome.files)


def test_a_damaged_zip_says_so_and_still_saves_the_mix(
    tmp_path: Path,
    auphonic_fake: FakeAuphonic,  # noqa: F811
) -> None:
    auphonic_fake.tracks_zip = b"this is not a zip"
    files = _files(tmp_path, "Host.wav", "Guest.wav")
    (outcome,) = _run(
        tmp_path, _choices(files, output_format="mp3", tracks_zip="flac.zip"), files
    ).outcomes
    assert outcome.state == SAVED and "could not be unpacked" in outcome.message


def test_malformed_statistics_never_fail_a_production(
    tmp_path: Path,
    auphonic_fake: FakeAuphonic,  # noqa: F811
) -> None:
    auphonic_fake.statistics = {"tracks": "not a list"}
    auphonic_fake.warnings = 42
    files = _files(tmp_path, "Host.wav", "Guest.wav")
    (outcome,) = _run(tmp_path, _choices(files, sync=True, output_format="mp3"), files).outcomes
    assert outcome.state == SAVED and "lined up" not in outcome.message


def test_a_suggestion_is_reported_when_sync_was_off(
    tmp_path: Path,
    auphonic_fake: FakeAuphonic,  # noqa: F811
) -> None:
    auphonic_fake.statistics = {"sync_tracks_suggestion": True}
    files = _files(tmp_path, "Host.wav", "Guest.wav")
    (outcome,) = _run(tmp_path, _choices(files, output_format="mp3"), files).outcomes
    assert "Auphonic suggests Sync Tracks" in outcome.message


def test_a_separate_production_never_reports_track_timing(
    tmp_path: Path,
    auphonic_fake: FakeAuphonic,  # noqa: F811
) -> None:
    auphonic_fake.statistics = sync_statistics({"A": ("synced", 1.0)}, suggestion=True)
    (path,) = _files(tmp_path, "solo.wav")
    runner = Runner("tok", tmp_path / "pending.json", sleep=lambda _s: None, poll_seconds=1.0)
    (outcome,) = runner.send(AuphonicChoices(), [path], tmp_path / "out").outcomes
    assert outcome.state == SAVED and "Sync" not in outcome.message


# -- the extractor on its own --------------------------------------------------------------


def _write_zip(path: Path, entries: dict[str, bytes]) -> Path:
    path.write_bytes(make_zip(entries))
    return path


def test_unpacking_bounds_the_entry_count_and_the_total_size(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    many = _write_zip(
        tmp_path / "many.flac.zip",
        {f"t{i}.flac": b"x" for i in range(track_zip.MAX_TRACK_FILES + 1)},
    )
    with pytest.raises(track_zip.AuphonicTrackZipError, match="not safe"):
        track_zip.unpack_tracks(many)
    assert many.exists() and not (tmp_path / "many tracks").exists()
    monkeypatch.setattr(track_zip, "MAX_TRACK_BYTES", 10)
    big = _write_zip(tmp_path / "big.wav.zip", {"a.wav": b"x" * 11})
    with pytest.raises(track_zip.AuphonicTrackZipError):
        track_zip.unpack_tracks(big)
    assert big.exists() and not (tmp_path / "big tracks").exists()


@pytest.mark.parametrize(
    "member", ["../x.flac", "/abs.flac", "C:/abs.flac", "a/../../x.flac", "CON.flac"]
)
def test_unsafe_member_names_are_refused_before_anything_is_written(
    tmp_path: Path, member: str
) -> None:
    archive = _write_zip(tmp_path / "t.flac.zip", {"ok.flac": b"fine", member: b"bad"})
    with pytest.raises(track_zip.AuphonicTrackZipError):
        track_zip.unpack_tracks(archive)
    assert archive.exists()
    assert not (tmp_path / "t tracks").exists() and not (tmp_path.parent / "x.flac").exists()


def test_an_empty_zip_and_the_error_code_and_the_folder_name(tmp_path: Path) -> None:
    empty = _write_zip(tmp_path / "e.flac.zip", {})
    with pytest.raises(track_zip.AuphonicTrackZipError, match="no files") as caught:
        track_zip.unpack_tracks(empty)
    assert isinstance(caught.value, CodedError)
    assert caught.value.code == "QUILL-PUBLISH-AUPHONIC-TRACKZIP"
    assert track_zip.tracks_folder_name(Path("Panel show.flac.zip")) == "Panel show tracks"
    assert track_zip.tracks_folder_name(Path(".zip")) == "Mix tracks"
    assert track_zip.is_tracks_zip(Path("x.ZIP")) and not track_zip.is_tracks_zip(Path("x.mp3"))


def test_a_good_zip_unpacks_and_is_removed(tmp_path: Path) -> None:
    archive = _write_zip(tmp_path / "Panel.flac.zip", {"Host.flac": b"1", "Guest.flac": b"2"})
    folder, files = track_zip.unpack_tracks(archive)
    assert folder == tmp_path / "Panel tracks"
    assert sorted(p.name for p in files) == ["Guest.flac", "Host.flac"]
    assert not archive.exists()
    # The same zip name again: a new folder, nothing overwritten.
    again = _write_zip(tmp_path / "Panel.flac.zip", {"Host.flac": b"3"})
    folder2, _files2 = track_zip.unpack_tracks(again)
    assert folder2 == tmp_path / "Panel tracks (2)"
    assert (folder / "Host.flac").read_bytes() == b"1"
