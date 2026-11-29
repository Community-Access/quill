"""Stream a call: hear it once, and capture the call without a virtual cable.

A broadcaster who streams a Zoom meeting and a ClubDeck room to one Icecast
server, and plays disclaimers from a soundboard such as TG Drop Deck, used to
need two virtual cables, and still heard every disclaimer twice (feedback from
ACB Media, 2026-11). Both halves are about *where a sound is taken from*.

* **No cable to capture a program.** Windows 10 version 2004 and later can
  capture one program's own sound (process loopback, Studio PRD MX-112). Studio
  already offered a per-program source for each program that was making sound;
  this module is the plain-words setup around it: which program is *a call*,
  which is *your soundboard*, which is left out.
* **Hear it once.** Studio never plays the stream back into your headphones,
  and its own sounds are never a source. A sound is heard twice when it reaches
  the stream or the headphones by two roads at once: all system sound *and* a
  program that is part of it (MX-125), or a cable that Windows' "Listen to this
  device" also plays into the headphones. :func:`warnings` names each, and
  :func:`routing_report` says where every sound goes in one paragraph, so the
  answer to "will I hear it once?" is a sentence, not a diagram.

What this module does **not** do is send the stream's mix back into a call.
That mix-minus send (MX-129) needs a virtual device for Zoom to listen to;
:func:`cable_steps` explains the one cable that takes, and why a second is not
needed.

wx-free, strict-typed.
"""

from __future__ import annotations

import io
import math
import struct
import wave
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace

from quill.core.streaming import StreamSource

__all__ = [
    "APP_PREFIX",
    "KNOWN_CALLS",
    "MIN_PROCESS_CAPTURE_BUILD",
    "ROLE_CALL",
    "ROLE_LABELS",
    "ROLE_OUT",
    "ROLE_SOUNDS",
    "CallPlan",
    "PlanProgram",
    "apply_plan",
    "cable_steps",
    "guess_role",
    "plan_from_sources",
    "process_capture_supported",
    "routing_report",
    "setup_steps",
    "tone_wav",
    "warnings",
]

#: Source ids of per-program sources start with this (``app-zoom.exe``).
APP_PREFIX = "app-"
#: Windows 10 version 2004: the first build with process loopback capture.
MIN_PROCESS_CAPTURE_BUILD = 19041

ROLE_CALL = "call"
ROLE_SOUNDS = "sounds"
ROLE_OUT = "out"
ROLE_LABELS = {
    ROLE_CALL: "A call program, such as Zoom or ClubDeck",
    ROLE_SOUNDS: "My soundboard or player",
    ROLE_OUT: "Left out of the stream",
}

#: Executable-name fragments (lower case, no spaces or punctuation) per role.
_CALL_NAMES = ("zoom", "clubdeck", "teams", "discord", "skype", "webex", "meet")
_SOUND_NAMES = ("dropdeck", "soundpad", "soundboard", "jingle", "cartwall")
#: Call programs the guide always names, running or not: (label, executable).
KNOWN_CALLS = (("Zoom", "zoom.exe"), ("ClubDeck", "clubdeck.exe"))


@dataclass(frozen=True)
class PlanProgram:
    """One program in the setup: its stream source id, its name and its role."""

    source_id: str
    label: str
    role: str = ROLE_OUT
    running: bool = True


@dataclass(frozen=True)
class CallPlan:
    """Everything the report needs: what is chosen, and what Windows can do."""

    programs: tuple[PlanProgram, ...] = ()
    microphone: bool = True
    system_sound: bool = False
    #: Callers and guests must hear the soundboard too (needs one cable).
    callers_hear_sounds: bool = False
    #: Windows' "Listen to this device" is switched on for a cable.
    listen_to_cable: bool = False
    #: Windows 10 version 2004 or later: one program's sound can be captured.
    process_capture: bool = True

    def with_role(self, source_id: str, role: str) -> CallPlan:
        return replace(
            self,
            programs=tuple(
                replace(p, role=role) if p.source_id == source_id else p for p in self.programs
            ),
        )

    def by_role(self, role: str) -> tuple[PlanProgram, ...]:
        return tuple(p for p in self.programs if p.role == role)


def process_capture_supported(build: int) -> bool:
    """True when this Windows build can capture one program's sound by itself."""
    return build >= MIN_PROCESS_CAPTURE_BUILD


def _flatten(name: str) -> str:
    kept = "".join(ch for ch in name.lower() if ch.isalnum())
    return kept.removesuffix("exe")


def guess_role(name: str) -> str:
    """The likeliest role for a program by name; anything unknown is left out."""
    flat = _flatten(name.removeprefix(APP_PREFIX))
    if any(token in flat for token in _SOUND_NAMES):
        return ROLE_SOUNDS
    if any(token in flat for token in _CALL_NAMES):
        return ROLE_CALL
    return ROLE_OUT


def plan_from_sources(
    sources: Iterable[StreamSource],
    *,
    build: int,
    roles: Mapping[str, str] | None = None,
    callers_hear_sounds: bool = False,
    listen_to_cable: bool = False,
) -> CallPlan:
    """A plan from the stream's current source rows; saved roles beat guesses."""
    saved = dict(roles or {})
    rows = list(sources)
    listed = [
        PlanProgram(
            row.source_id,
            row.label.removesuffix(" sound"),
            saved.get(row.source_id) or guess_role(row.source_id),
        )
        for row in rows
        if row.source_id.startswith(APP_PREFIX)
    ]
    # Zoom and ClubDeck are always named: "not running" is the useful answer.
    present = {p.source_id for p in listed}
    listed += [
        PlanProgram(
            f"{APP_PREFIX}{exe}", label, saved.get(f"{APP_PREFIX}{exe}") or ROLE_CALL, False
        )
        for label, exe in KNOWN_CALLS
        if f"{APP_PREFIX}{exe}" not in present
    ]
    programs = tuple(listed)
    return CallPlan(
        programs=programs,
        microphone=any(r.source_id == "microphone" and r.on for r in rows)
        or not any(r.source_id == "microphone" for r in rows),
        system_sound=any(r.source_id == "system" and r.on for r in rows),
        callers_hear_sounds=callers_hear_sounds,
        listen_to_cable=listen_to_cable,
        process_capture=process_capture_supported(build),
    )


def apply_plan(sources: Iterable[StreamSource], plan: CallPlan) -> tuple[StreamSource, ...]:
    """The stream's source rows with the plan applied.

    Calls and the soundboard go in; every other program goes out; the
    microphone follows the plan; all system sound goes out whenever a program
    is in, so nothing reaches listeners by two roads (MX-125). The screen
    reader is never touched: putting it in asks first, in the Go Live window.
    """
    roles = {p.source_id: p.role for p in plan.programs}
    any_program = any(p.role in (ROLE_CALL, ROLE_SOUNDS) and p.running for p in plan.programs)
    changed: list[StreamSource] = []
    for row in sources:
        if row.source_id in roles:
            row = replace(row, on=roles[row.source_id] in (ROLE_CALL, ROLE_SOUNDS))
        elif row.source_id == "microphone":
            row = replace(row, on=plan.microphone)
        elif row.source_id == "system" and any_program:
            row = replace(row, on=False)
        changed.append(row)
    return tuple(changed)


def warnings(plan: CallPlan) -> list[str]:
    """What would make a sound reach someone twice, or a call program not be heard."""
    found: list[str] = []
    chosen = plan.by_role(ROLE_CALL) + plan.by_role(ROLE_SOUNDS)
    live = [p for p in chosen if p.running]
    if plan.system_sound and live:
        found.append(
            "All system sound is in the stream as well as "
            + _join([p.label for p in live])
            + ". Listeners would hear those twice. Studio turns system sound off when you use "
            "these settings."
        )
    if plan.listen_to_cable:
        found.append(
            "Windows' Listen to this device is on for a cable. That plays the cable into your "
            "headphones a second time, which is the usual reason a sound is heard twice. Turn "
            "it off in Windows Sound settings, on the cable's Recording tab."
        )
    if not plan.process_capture and chosen:
        found.append(
            "This version of Windows cannot capture one program by itself. It needs Windows 10 "
            "version 2004 or later. Studio can take all system sound instead, or you can send "
            "each program to a cable."
        )
    for program in chosen:
        if not program.running:
            found.append(
                f"{program.label} is not running, so there is nothing to capture yet. Start it, "
                "make it play a sound once, then choose Refresh."
            )
    if not chosen:
        found.append(
            "No call program or soundboard is chosen, so listeners would hear only your microphone."
        )
    return found


def _join(names: list[str]) -> str:
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


def routing_report(plan: CallPlan) -> str:
    """Where every sound goes, in words, for a screen reader to read straight through."""
    calls = [p.label for p in plan.by_role(ROLE_CALL) if p.running]
    sounds = [p.label for p in plan.by_role(ROLE_SOUNDS) if p.running]
    lines: list[str] = []
    if calls:
        lines.append(
            f"{_join(calls)} {'is' if len(calls) == 1 else 'are'} in the stream, taken from "
            f"{'the program' if len(calls) == 1 else 'each program'} itself. No virtual cable is "
            "needed for that, and the other people's voices reach you exactly as they do now."
        )
    if sounds:
        lines.append(
            f"{_join(sounds)} {'is' if len(sounds) == 1 else 'are'} in the stream once, also "
            "taken from the program. You hear "
            f"{'it' if len(sounds) == 1 else 'them'} once, on the sound card the program plays "
            "on. Studio does not play the stream back to you, so it adds nothing to your "
            "headphones."
        )
    lines.append(
        "Your microphone is in the stream."
        if plan.microphone
        else "Your microphone is not in the stream."
    )
    lines.append(
        "Studio sends nothing back into the call, so callers cannot hear themselves from Studio."
        if not plan.callers_hear_sounds
        else "Callers hear your sounds through one cable, described in the steps. Studio itself "
        "sends nothing into the call."
    )
    if plan.system_sound and not (calls or sounds):
        lines.append("All system sound is in the stream; your screen reader is left out of it.")
    lines.append("Studio's own test sound is heard by you only. It never reaches listeners.")
    problems = warnings(plan)
    if problems:
        lines.append("To fix before going live:")
        lines.extend(f"- {p}" for p in problems)
    else:
        lines.append(
            "Nothing reaches listeners or your headphones by two roads: every sound is heard once."
        )
    return "\n".join(lines)


def setup_steps(plan: CallPlan) -> str:
    """Numbered steps for this plan, the no-cable layout first."""
    calls = _join([p.label for p in plan.by_role(ROLE_CALL)]) or "your call programs"
    sounds = _join([p.label for p in plan.by_role(ROLE_SOUNDS)]) or "your soundboard"
    steps = [
        f"Start {calls} and {sounds}, and make each play a sound once. Windows lists a program "
        "only after it has made sound. Then choose Refresh here.",
        f"In {sounds}, play on the sound card you listen on, your headphones. Do not point it "
        "at a cable just so Studio can hear it: Studio takes its sound from the program.",
        f"Give each program its role in the list: {calls} are call programs, {sounds} is your "
        "soundboard, everything else is left out.",
        "Leave your microphone in the stream, and leave your screen reader out.",
        "Choose Play a test sound. You should hear one short tone, once, and nobody on the "
        "stream hears it.",
        "Choose Use these settings, then Check in Broadcast live, and go live. The stream's "
        "level meter in Studio Mixer shows each program's sound arriving.",
    ]
    if plan.callers_hear_sounds:
        steps += cable_steps()
    return "\n".join(f"{n}. {text}" for n, text in enumerate(steps, 1))


def cable_steps() -> list[str]:
    """The one cable that lets callers hear a soundboard, and no second one."""
    return [
        "Callers hear your sounds only if the call program is given them, and that takes one "
        "virtual cable. Install a cable such as VB-CABLE yourself; Studio never installs a "
        "driver.",
        "In your soundboard, play to two places once each: your headphones, and CABLE Input. "
        "If it can play to only one place, use Windows' Volume mixer to choose CABLE Input for "
        "it, and read the last step.",
        "In Zoom or ClubDeck, choose CABLE Output as the microphone, and set the program to "
        "use your voice as well if it offers a mixing choice. A second cable is not needed for "
        "the stream: Studio takes the stream's sound from the programs.",
        "Do not listen to the cable: leave Windows' Listen to this device off for CABLE Output. "
        "That setting is a second road into your headphones, and the usual reason a sound is "
        "heard twice.",
    ]


def tone_wav(*, seconds: float = 0.4, hertz: float = 660.0, rate: int = 22_050) -> bytes:
    """A short, plain tone as WAV bytes: the one sound Studio plays to check your ears."""
    frames = int(seconds * rate)
    fade = max(1, int(0.02 * rate))
    out = io.BytesIO()
    with wave.open(out, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        data = bytearray()
        for n in range(frames):
            edge = min(1.0, n / fade, (frames - n) / fade)
            sample = int(9000 * edge * math.sin(2 * math.pi * hertz * n / rate))
            data += struct.pack("<h", sample)
        wav.writeframes(bytes(data))
    return out.getvalue()
