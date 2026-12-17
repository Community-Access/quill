"""The camera's guiding tone: what each view sounds like, and that it never clicks.

Jeff's design (C:/QS/sound.md and the listening demo, 2026-12-08): the side the
page or face is on, pitch for up and down, loudness for distance (quiet too
far, loud too close), one smooth tone.
"""

from __future__ import annotations

import numpy as np
import pytest

from quill.io.scanning import guide_tone as gt

pytest.importorskip("cv2")  # camera_frames, for the views

from quill.io.scanning import camera_frames as cf  # noqa: E402


def face(x=0.5, y=gt.FACE_Y, size=0.35, count=1, cut=()):
    return cf.FaceView(count=count, x=x, y=y, size=size, cut=cut)


def page(cx=0.5, cy=0.5, half=0.4, cut=()):
    corners = (
        (cx - half, cy - half),
        (cx + half, cy - half),
        (cx + half, cy + half),
        (cx - half, cy + half),
    )
    return cf.PageView(True, cut=cut, corners=() if cut else corners)


# -- what each view sounds like ---------------------------------------------------------


def test_a_centred_level_face_at_the_right_distance_is_the_middle_of_everything():
    assert gt.target_for(face()) == gt.Target(0.0, 0.0, 0.0)


def test_a_face_on_the_pictures_left_is_on_your_right():
    # The camera faces you: "Move the camera to your right", and the tone agrees.
    assert gt.target_for(face(x=0.2)).pan > 0.5
    assert gt.target_for(face(x=0.8)).pan < -0.5


def test_a_face_too_high_is_higher_and_too_low_is_lower():
    assert gt.target_for(face(y=0.2)).height > 0.5
    assert gt.target_for(face(y=0.7)).height < -0.5


def test_too_far_is_quiet_and_too_close_is_loud():
    assert gt.target_for(face(size=0.1)).distance < -0.5
    assert gt.target_for(face(size=0.7)).distance > 0.5
    assert gt.target_for(face(size=0.7, cut=("left",))).distance > 0.5


def test_no_face_or_two_faces_is_silence():
    assert gt.target_for(face(count=0)) is None
    assert gt.target_for(face(count=2)) is None


def test_a_page_follows_the_spoken_guidance():
    # "Move the page left" is said for a page on the picture's right.
    assert gt.target_for(page(cx=0.75, half=0.2)).pan > 0.5
    assert gt.target_for(page(cy=0.25, half=0.2)).height > 0.5


def test_a_small_page_is_far_and_a_page_off_two_edges_is_too_close():
    assert gt.target_for(page(half=0.25)).distance < 0  # covers a quarter of the picture
    assert gt.target_for(page(half=0.42)).distance == 0  # about 70 percent: right
    assert gt.target_for(page(cut=("left", "top"))).distance == 1.0


def test_a_page_cut_off_on_one_side_pulls_towards_that_side():
    assert gt.target_for(page(cut=("left",))).pan < 0
    assert gt.target_for(page(cut=("bottom",))).height < 0


def test_no_page_is_silence():
    assert gt.target_for(cf.PageView()) is None


# -- the sound itself --------------------------------------------------------------------


def run(synth, seconds, block=1024):
    blocks = []
    for _ in range(int(gt.RATE * seconds / block)):
        blocks.append(synth.render(block))
    return np.concatenate(blocks)


def test_it_starts_silent_and_stays_silent_with_nothing_to_aim_at():
    assert np.abs(run(gt.GuideSynth(), 0.3)).max() == 0


def test_it_glides_between_targets_without_a_click():
    synth = gt.GuideSynth()
    synth.aim(gt.Target(-1, 1, -1))
    first = run(synth, 0.5)
    synth.aim(gt.Target(1, -1, 1))  # the far opposite, at once
    second = run(synth, 0.5)
    sound = np.concatenate([first, second])
    # A click is a jump between neighbouring samples far beyond the tone's own slope.
    assert np.abs(np.diff(sound, axis=0)).max() < 0.06


def test_the_side_is_heard_in_that_ear():
    synth = gt.GuideSynth()
    synth.aim(gt.Target(pan=-1))
    sound = run(synth, 1.0)[-gt.RATE // 4 :]
    assert np.abs(sound[:, 0]).mean() > 20 * np.abs(sound[:, 1]).mean()


def test_too_close_is_louder_than_right_which_is_louder_than_too_far():
    def loudness(distance):
        synth = gt.GuideSynth()
        synth.aim(gt.Target(distance=distance))
        return np.abs(run(synth, 1.0)[-gt.RATE // 4 :]).max()

    assert loudness(-1) < loudness(0) < loudness(1)


def test_never_louder_than_the_chosen_sound_volume_allows():
    synth = gt.GuideSynth(volume=0.5)
    synth.aim(gt.Target(pan=-1, distance=1))
    assert np.abs(run(synth, 1.0)).max() <= gt.PEAK * 0.5 + 1e-6


def test_it_steps_back_while_guidance_is_spoken():
    synth = gt.GuideSynth()
    synth.aim(gt.Target())
    steady = np.abs(run(synth, 1.0)[-gt.RATE // 4 :]).max()
    synth.duck(1.0)
    ducked = np.abs(run(synth, 0.5)[-gt.RATE // 8 :]).max()
    assert ducked < steady / 2
    after = np.abs(run(synth, 1.5)[-gt.RATE // 4 :]).max()
    assert after == pytest.approx(steady, rel=0.05)


def test_pitch_stays_within_an_octave_of_the_middle_note():
    for height in (-1, 0, 1):
        synth = gt.GuideSynth()
        synth.aim(gt.Target(height=height))
        tail = run(synth, 1.0)[-gt.RATE // 2 :, 0]
        crossings = np.count_nonzero(np.diff(np.signbit(tail)))
        hz = crossings / 2 / 0.5
        assert gt.MIDDLE_HZ / 1.5 < hz < gt.MIDDLE_HZ * 1.5
