"""Stream a call: hear it once, and capture the call without a cable."""

from __future__ import annotations

import io
import wave

from quill.core import stream_call as sc
from quill.core.streaming import StreamSettings, StreamSource, preflight

BUILD_OK = 22631


def _rows(**on):
    return (
        StreamSource("microphone", "Microphone", on=True),
        StreamSource("system", "System sound", on=on.get("system", False)),
        StreamSource("app-zoom.exe", "Zoom sound", on=on.get("zoom", False)),
        StreamSource("app-clubdeck.exe", "ClubDeck sound", on=on.get("club", False)),
        StreamSource("app-tgdropdeck.exe", "TGDropDeck sound"),
        StreamSource("app-chrome.exe", "chrome sound", on=on.get("chrome", False)),
        StreamSource("screen_reader", "Screen reader speech", is_screen_reader=True),
    )


def test_roles_are_guessed_from_the_program_name() -> None:
    assert sc.guess_role("app-zoom.exe") == sc.ROLE_CALL
    assert sc.guess_role("app-clubdeck.exe") == sc.ROLE_CALL
    assert sc.guess_role("app-TG Drop Deck.exe") == sc.ROLE_SOUNDS
    assert sc.guess_role("app-chrome.exe") == sc.ROLE_OUT


def test_a_saved_role_beats_the_guess_and_missing_calls_are_named() -> None:
    plan = sc.plan_from_sources(_rows(), build=BUILD_OK, roles={"app-chrome.exe": sc.ROLE_SOUNDS})
    chrome = next(p for p in plan.programs if p.source_id == "app-chrome.exe")
    assert chrome.role == sc.ROLE_SOUNDS
    # Zoom and ClubDeck are listed whether or not they are running.
    bare = sc.plan_from_sources(_rows()[:2], build=BUILD_OK)
    by_id = {p.source_id: p for p in bare.programs}
    assert not by_id["app-zoom.exe"].running and not by_id["app-clubdeck.exe"].running


def test_applying_a_plan_puts_programs_in_and_system_sound_out() -> None:
    plan = sc.plan_from_sources(_rows(system=True, chrome=True), build=BUILD_OK)
    out = {s.source_id: s.on for s in sc.apply_plan(_rows(system=True, chrome=True), plan)}
    assert out["app-zoom.exe"] and out["app-clubdeck.exe"] and out["app-tgdropdeck.exe"]
    assert not out["app-chrome.exe"]  # left out
    assert not out["system"]  # the doubling road is closed
    assert out["microphone"]
    assert not out["screen_reader"]  # never put in by this guide


def test_system_sound_stays_when_no_program_is_chosen() -> None:
    rows = (StreamSource("system", "System sound", on=True),)
    plan = sc.plan_from_sources(rows, build=BUILD_OK)
    assert sc.apply_plan(rows, plan)[0].on


def test_system_sound_with_a_program_is_a_double_road() -> None:
    plan = sc.plan_from_sources(_rows(system=True, zoom=True), build=BUILD_OK)
    found = sc.warnings(plan)
    assert any("twice" in line and "Zoom" in line for line in found)


def test_listen_to_cable_is_named_as_the_usual_second_road() -> None:
    plan = sc.plan_from_sources(_rows(), build=BUILD_OK, listen_to_cable=True)
    assert any("Listen to this device" in line for line in sc.warnings(plan))


def test_an_old_windows_says_why_and_what_to_do() -> None:
    plan = sc.plan_from_sources(_rows(), build=19000)
    assert not plan.process_capture
    assert any("version 2004" in line for line in sc.warnings(plan))
    assert sc.process_capture_supported(19041)


def test_the_report_says_every_sound_is_heard_once_when_it_is_true() -> None:
    plan = sc.plan_from_sources(_rows()[:2], build=BUILD_OK)
    report = sc.routing_report(plan)
    # Zoom and ClubDeck start "not running" here, so the report must say to fix that first.
    assert "not running" in report
    running = sc.CallPlan(
        programs=(
            sc.PlanProgram("app-zoom.exe", "Zoom", sc.ROLE_CALL),
            sc.PlanProgram("app-clubdeck.exe", "ClubDeck", sc.ROLE_CALL),
            sc.PlanProgram("app-tgdropdeck.exe", "TG Drop Deck", sc.ROLE_SOUNDS),
        )
    )
    report = sc.routing_report(running)
    assert "Zoom and ClubDeck are in the stream" in report
    assert "No virtual cable is needed" in report
    assert "TG Drop Deck is in the stream once" in report
    assert "You hear it once" in report
    assert "callers cannot hear themselves" in report
    assert "every sound is heard once" in report
    assert "To fix before going live" not in report


def test_the_steps_add_one_cable_only_when_callers_must_hear_the_sounds() -> None:
    plan = sc.plan_from_sources(_rows(), build=BUILD_OK)
    plain = sc.setup_steps(plan)
    assert "VB-CABLE" not in plain and plain.startswith("1. ")
    from dataclasses import replace

    with_cable = sc.setup_steps(replace(plan, callers_hear_sounds=True))
    assert "VB-CABLE" in with_cable and "Listen to this device off" in with_cable
    assert "A second cable is not needed" in with_cable


def test_preflight_warns_about_system_sound_plus_a_program() -> None:
    both = StreamSettings(host="h", sources=_rows(system=True, zoom=True))
    texts = [f.text for f in preflight(both, password="x")]
    assert any("twice" in t and "Zoom" in t for t in texts)
    clean = StreamSettings(host="h", sources=_rows(zoom=True))
    assert not any("twice" in f.text for f in preflight(clean, password="x"))


def test_the_test_tone_is_a_short_valid_wav() -> None:
    with wave.open(io.BytesIO(sc.tone_wav())) as wav:
        assert wav.getnchannels() == 1
        assert 0.3 < wav.getnframes() / wav.getframerate() < 0.6
