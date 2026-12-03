"""The opt-in Auphonic area of the Converter end-to-end harness."""

from __future__ import annotations

import getpass
from datetime import datetime
from pathlib import Path

from quill.core.publish import auphonic
from quill.core.publish.auphonic_options import CustomProcessing
from quill.core.publish.auphonic_plan import CUSTOM, AuphonicChoices, check_inputs, problem
from quill.core.publish.auphonic_run import SAVED, Runner
from scripts.converter_e2e import Check, Run, probe, verify

AREA = "17-auphonic-live"
SOURCES = {
    "preset": "auphonic-clean",
    "custom": "auphonic-noisy",
    "transcript": "auphonic-clean",
    "metadata": "auphonic-tagged",
}


def list_presets() -> int:
    print("This contacts Auphonic to list your saved presets. It does not upload or process audio.")
    if input("Type CHECK to contact Auphonic: ").strip() != "CHECK":
        print("Cancelled. Auphonic was not contacted.")
        return 1
    token = getpass.getpass("Auphonic API token (not displayed or saved): ").strip()
    if not token:
        print("No API token; Auphonic was not contacted.")
        return 1
    presets = auphonic.list_presets(token)
    if not presets:
        print("The account returned no saved presets.")
    for preset in presets:
        print(f"{preset.name}: {preset.uuid}")
    return 0


def choices_for(case: str, corpus: dict[str, Path], preset_id: str) -> AuphonicChoices:
    if case == "preset":
        if not preset_id.strip():
            raise ValueError("The preset case needs the ID of a saved Auphonic preset.")
        return AuphonicChoices(preset_uuid=preset_id, preset_label="selected test preset")
    if case == "custom":
        return AuphonicChoices(
            processing=CUSTOM,
            custom=CustomProcessing(noise=12, noise_method="static"),
            output_format="mp3",
        )
    if case == "transcript":
        return AuphonicChoices(output_format="mp3", transcript=True, language="en")
    if case == "metadata":
        return AuphonicChoices(
            output_format="mp3",
            artist="QUILL Test",
            album="Release Test",
            cover=str(corpus["auphonic-cover"]),
            chapters=((0.0, "Introduction"), (20.0, "Interview")),
        )
    raise ValueError(f"Unknown Auphonic case: {case}")


def check_outputs(run: Run, case: str, source: Path, outputs: list[Path]) -> None:
    audio = [
        path
        for path in outputs
        if path.suffix.lower() in {".mp3", ".m4a", ".wav", ".flac", ".opus", ".ogg"}
    ]
    if not audio:
        run.record(
            Check(AREA, "audio returned", source.name, "", False, "No audio output returned")
        )
        return
    result = audio[0]
    ok, detail = verify(run, result, expect_s=40.0)
    if ok:
        info = probe(run, result)["info"]
        if not info.audio or not info.duration_s or abs(info.duration_s - 40.0) > 1.5:
            ok = False
            detail = f"Expected an audio stream of about 40 seconds, got {info.duration_s:.1f}"
    run.record(Check(AREA, "playable audio and duration", source.name, str(result), ok, detail))
    if case == "transcript":
        for name, extensions in (
            ("transcript", {".txt"}),
            ("captions", {".srt", ".vtt"}),
        ):
            matches = [p for p in outputs if p.suffix.lower() in extensions and p.stat().st_size]
            run.record(
                Check(
                    AREA,
                    f"{name} returned",
                    source.name,
                    str(matches[0]) if matches else "",
                    bool(matches),
                    f"{len(matches)} nonempty {name} file(s)",
                )
            )
    if case == "metadata":
        raw = probe(run, result)["raw"]
        tags = {key.lower(): value for key, value in raw.get("format", {}).get("tags", {}).items()}
        chapter_titles = [
            chapter.get("tags", {}).get("title", "") for chapter in raw.get("chapters", [])
        ]
        checks = (
            ("artist", tags.get("artist") == "QUILL Test", str(tags.get("artist", ""))),
            ("album", tags.get("album") == "Release Test", str(tags.get("album", ""))),
            ("chapters", chapter_titles == ["Introduction", "Interview"], str(chapter_titles)),
            (
                "cover art",
                any(
                    s.get("disposition", {}).get("attached_pic") == 1
                    for s in raw.get("streams", [])
                ),
                "Inspect the returned MP3 for attached cover art",
            ),
        )
        for name, passed, detail in checks:
            run.record(Check(AREA, name, source.name, str(result), passed, detail))


def area_auphonic(run: Run, corpus: dict[str, Path], case: str, preset_id: str) -> None:
    source = corpus[SOURCES[case]]
    choices = choices_for(case, corpus, preset_id)
    eligible, skipped = check_inputs([source])
    reason = problem(choices, eligible)
    if reason or skipped:
        raise ValueError(reason or skipped[0].reason)
    print(f"\nAuphonic case: {case}\nFile to upload: {source}\nService: https://auphonic.com")
    if choices.cover:
        print(f"Cover image to upload: {choices.cover}")
    print("This starts one production. It can consume credits and incur charges.")
    print("Transcription may cost extra. Check your Auphonic plan before continuing.")
    if input("Type SEND to confirm this upload and processing: ").strip() != "SEND":
        run.record(Check(AREA, case, source.name, "", False, "Cancelled; nothing was sent"))
        return
    token = getpass.getpass("Auphonic API token (not displayed or saved): ").strip()
    if not token:
        run.record(Check(AREA, case, source.name, "", False, "No API token; nothing was sent"))
        return
    folder = run.out / "auphonic-runs" / f"{case}-{datetime.now():%Y%m%d-%H%M%S-%f}"
    folder.mkdir(parents=True, exist_ok=False)
    print(f"Isolated history and recovery files: {folder}", flush=True)
    runner = Runner(
        token,
        folder / "pending.json",
        history=folder / "history.json",
        timeout_seconds=900,
        on_progress=lambda text, _fraction: print(text, flush=True),
    )
    result = runner.send(choices, eligible, folder / "outputs")
    outcome = result.outcomes[0]
    run.record(
        Check(
            AREA,
            f"{case} production",
            source.name,
            str(folder),
            outcome.state == SAVED,
            outcome.message,
        )
    )
    if outcome.state == SAVED:
        check_outputs(run, case, source, outcome.files)
