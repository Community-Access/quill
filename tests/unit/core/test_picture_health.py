"""Live picture health (VIDEO-003, drop.md G6): black or frozen, said once each way."""

from __future__ import annotations

from quill.core.demo_recording import DemoPlan
from quill.core.demo_recording_ffmpeg import camera_capture_command, screen_capture_command
from quill.core.picture_health import (
    HEALTH_FRAME_BYTES,
    PATIENCE_S,
    PictureHealth,
    health_output,
    is_black,
)

BLACK = bytes([16]) * HEALTH_FRAME_BYTES  # limited-range video black
PICTURE = bytes(range(256)) * (HEALTH_FRAME_BYTES // 256)


def _other(n: int) -> bytes:
    """A picture different from the last one, as a live camera always is."""
    return bytes((value + n) % 256 for value in PICTURE)


class _Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def _watch(**kw):
    said: list[tuple[str, bool]] = []
    clock = _Clock()
    health = PictureHealth("camera", lambda s, f: said.append((s, f)), clock=clock, **kw)
    return health, clock, said


def _run(health, clock, frames, seconds, step=0.5):
    end = clock.now + seconds
    n = 0
    while clock.now < end:
        health.feed(frames(n) if callable(frames) else frames)
        clock.now += step
        n += 1


def test_black_is_said_once_after_the_patience_and_recovery_once():
    health, clock, said = _watch()
    _run(health, clock, _other, 2)
    _run(health, clock, BLACK, PATIENCE_S - 0.6)
    assert said == []  # not yet: a dark moment is not a fault
    _run(health, clock, BLACK, 10)
    assert said == [("The camera picture has gone black.", True)]  # never repeated
    _run(health, clock, _other, 2)
    assert said[1:] == [("The camera picture is showing again.", False)]
    _run(health, clock, _other, 10)
    assert len(said) == 2


def test_a_camera_stuck_on_one_frame_is_frozen_and_moving_again_after():
    health, clock, said = _watch()
    _run(health, clock, _other, 2)
    _run(health, clock, PICTURE, 10)
    assert said == [("The camera picture has frozen.", True)]
    _run(health, clock, _other, 2)
    assert said[-1] == ("The camera picture is moving again.", False)


def test_a_still_screen_with_no_pointer_motion_is_never_frozen():
    health, clock, said = _watch(expect_motion=lambda: False)
    _run(health, clock, PICTURE, 60)
    assert said == []


def test_a_screen_that_ignores_the_moving_pointer_is_frozen():
    moving = {"now": False}
    health, clock, said = _watch(expect_motion=lambda: moving["now"])
    _run(health, clock, PICTURE, 5)
    assert said == []
    moving["now"] = True
    _run(health, clock, PICTURE, PATIENCE_S + 1)
    assert said == [("The camera picture has frozen.", True)]


def test_a_freeze_is_not_said_once_the_pointer_has_stopped():
    moving = {"now": True}
    health, clock, said = _watch(expect_motion=lambda: moving["now"])
    _run(health, clock, PICTURE, 1)
    moving["now"] = False
    _run(health, clock, PICTURE, 10)
    assert said == []


def test_black_wins_over_frozen_and_a_dark_room_with_highlights_is_not_black():
    health, clock, said = _watch()
    _run(health, clock, BLACK, 10)
    assert said == [("The camera picture has gone black.", True)]
    dark = bytearray([20]) * HEALTH_FRAME_BYTES
    dark[100] = 200  # a lamp in the corner
    assert not is_black(bytes(dark))


def test_a_new_segment_keeps_what_was_said_so_the_return_is_announced():
    health, clock, said = _watch()
    _run(health, clock, BLACK, 10)
    health.restart()  # paused and resumed
    _run(health, clock, _other, 2)
    assert said[-1] == ("The camera picture is showing again.", False)


def _plan(**kw) -> DemoPlan:
    values = dict(
        target_kind="desktop",
        target_label="Desktop",
        folder=".",
        bounds=(0, 0, 1920, 1080),
        screen=True,
    )
    values.update(kw)
    return DemoPlan(**values)


def test_the_screen_command_splits_a_grey_copy_of_every_frame_after_the_picture():
    command = screen_capture_command(
        "ffmpeg",
        _plan(),
        __import__("pathlib").Path("v.mkv"),
        backend="gdigrab",
        encoder="libx264",
        health_frames=True,
    )
    graph = command[command.index("-filter_complex") + 1]
    assert ",split=2[rec][health];[health]scale=64:36" in graph and "fps=" not in graph
    assert command[command.index("-map") + 1] == "[rec]"
    assert command[-len(health_output()) :] == health_output()
    plain = screen_capture_command(
        "ffmpeg",
        _plan(),
        __import__("pathlib").Path("v.mkv"),
        backend="gdigrab",
        encoder="libx264",
    )
    assert "-filter_complex" not in plain and "pipe:1" not in plain


def test_the_camera_reads_its_face_frames_for_health_rather_than_a_second_copy():
    from pathlib import Path

    split = camera_capture_command(
        "ffmpeg",
        "Cam",
        Path("c.mkv"),
        fps=30,
        encoder="libx264",
        face_frames=False,
        health_frames=True,
    )
    assert "-filter_complex" in split and split[-1] == "pipe:1"
    faces = camera_capture_command(
        "ffmpeg",
        "Cam",
        Path("c.mkv"),
        fps=30,
        encoder="libx264",
        face_frames=True,
        health_frames=True,
    )
    assert "-filter_complex" not in faces and faces.count("pipe:1") == 1
