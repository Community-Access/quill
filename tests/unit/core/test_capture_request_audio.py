"""Request-level binding of consent, mute and pan for Capture Audio Sources."""

from dataclasses import replace

import pytest

from quill.core.capture_app_identity import waiting_app
from quill.core.demo_pan import PanSettings
from quill.core.demo_recording import SoundSource
from quill.core.quick_capture import QuickCaptureRequest, build_plan


def _file(folder, name):
    folder.mkdir(exist_ok=True)
    path = folder / name
    path.write_bytes(b"synthetic file identity only")
    return waiting_app(str(path))


def _live():
    return SoundSource(
        "application",
        "Player",
        "app-19",
        True,
        process_name="Player.exe",
        process_created=19.0,
        process_id=19,
    )


def test_two_waiting_apps_keep_independent_routes_and_approved_muted_track(tmp_path):
    player = replace(_file(tmp_path, "Player.exe"), track=2)
    game = replace(_file(tmp_path, "Game.exe"), track=3)
    request = QuickCaptureRequest(
        "audio",
        tmp_path,
        microphone=True,
        application_audio=(player, game),
        pan=PanSettings(sources={player.source_id: -70, game.source_id: 20}),
        muted_source_ids=frozenset({player.source_id}),
    )
    plan = build_plan(request, recorder_pid=17)
    assert [s.pan for s in plan.enabled_sources()] == [0, -70, 20]
    assert [s.kind for s in plan.sources] == ["microphone", "application", "application"]
    assert all(s.follow_restarts and not s.process_id for s in plan.sources[1:])
    track = replace(request, pan=PanSettings(by_track=True, tracks={1: 25, 2: 0, 3: -60}))
    assert [s.pan for s in build_plan(track, recorder_pid=17).sources] == [25, 0, -60]


@pytest.mark.parametrize("case", ["same", "similar", "before", "after", "source_id"])
def test_duplicate_file_or_ambiguous_process_route_is_refused(tmp_path, case):
    app = _file(tmp_path, "player.exe")
    live = _live()
    apps = {
        "same": (app, app),
        "similar": (app, _file(tmp_path / "other", "Player.exe")),
        "before": (live, app),
        "after": (app, live),
        "source_id": (app, replace(live, process_name="game.exe", source_id=app.source_id)),
    }
    with pytest.raises(ValueError, match="twice"):
        build_plan(
            QuickCaptureRequest("audio", tmp_path, application_audio=apps[case]), recorder_pid=17
        )


def test_waiting_route_requires_verified_shape_and_never_a_reader_or_a_live_pid(tmp_path):
    picked = _file(tmp_path, "player.exe")
    for bad in (
        replace(picked, process_id=19, process_created=3.5),
        replace(picked, process_path=""),
        replace(picked, source_id="fake"),
        replace(picked, process_file_id="changed"),
        replace(picked, enabled=False),
        replace(_live(), process_file_id=picked.process_file_id),
        replace(_live(), process_path=picked.process_path),
        replace(_live(), process_id=0),
    ):
        with pytest.raises(ValueError):
            build_plan(
                QuickCaptureRequest("audio", tmp_path, application_audio=(bad,)), recorder_pid=17
            )
    with pytest.raises(ValueError):
        build_plan(QuickCaptureRequest("audio", tmp_path, reader_audio=picked), recorder_pid=17)


def test_stale_mute_never_allows_an_unmuted_substitute(tmp_path):
    request = QuickCaptureRequest(
        "audio", tmp_path, application_audio=(_live(),), muted_source_ids=frozenset({"previous"})
    )
    with pytest.raises(ValueError, match="muted"):
        build_plan(request, recorder_pid=17)
