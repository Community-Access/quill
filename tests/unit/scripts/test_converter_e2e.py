from __future__ import annotations

import builtins
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.publish.auphonic_plan import CUSTOM
from scripts import converter_auphonic_e2e as live
from scripts.converter_e2e import Run, area_mono_regressions, mean_volume


def _corpus(tmp_path: Path) -> dict[str, Path]:
    corpus = {
        "auphonic-clean": tmp_path / "clean.mp3",
        "auphonic-noisy": tmp_path / "noisy.mp3",
        "auphonic-tagged": tmp_path / "tagged.mp3",
        "auphonic-cover": tmp_path / "cover.png",
    }
    for path in corpus.values():
        path.write_bytes(b"fixture")
    return corpus


def test_auphonic_cases_select_distinct_inputs_and_settings(tmp_path: Path) -> None:
    corpus = _corpus(tmp_path)
    assert live.choices_for("preset", corpus, "preset123").preset_uuid == "preset123"
    with pytest.raises(ValueError, match="preset"):
        live.choices_for("preset", corpus, "")
    custom = live.choices_for("custom", corpus, "")
    assert custom.processing == CUSTOM and custom.custom.noise == 12
    assert live.choices_for("transcript", corpus, "").transcript
    metadata = live.choices_for("metadata", corpus, "")
    assert metadata.cover == str(corpus["auphonic-cover"]) and len(metadata.chapters or ()) == 2


def test_auphonic_cancellation_never_constructs_runner(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    corpus = _corpus(tmp_path)
    run = Run(tmp_path, "ffmpeg", "ffprobe")
    monkeypatch.setattr(builtins, "input", lambda _prompt: "no")

    def forbidden(*_args: object, **_kwargs: object) -> None:
        pytest.fail("A cancelled case must not create a network runner")

    monkeypatch.setattr(live, "Runner", forbidden)
    live.area_auphonic(run, corpus, "custom", "")
    assert len(run.checks) == 1 and not run.checks[0].ok
    assert "nothing was sent" in run.checks[0].detail


def test_missing_transcript_and_captions_fail_even_with_audio(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run = Run(tmp_path, "ffmpeg", "ffprobe")
    source = tmp_path / "source.mp3"
    result = tmp_path / "result.mp3"
    result.write_bytes(b"audio")
    monkeypatch.setattr(live, "verify", lambda *_args, **_kwargs: (True, "audio"))
    monkeypatch.setattr(
        live, "probe", lambda *_args: {"info": SimpleNamespace(audio=[1], duration_s=40.0)}
    )
    live.check_outputs(run, "transcript", source, [result])
    assert [check.ok for check in run.checks] == [True, False, False]


def test_confirmed_auphonic_case_uses_converter_runner(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    corpus = _corpus(tmp_path)
    run = Run(tmp_path, "ffmpeg", "ffprobe")
    sent = []

    class FakeRunner:
        def __init__(self, token: str, store: Path, **_kwargs: object) -> None:
            assert token == "private-test-token"
            assert store.name == "pending.json"

        def send(self, choices: object, eligible: list[Path], dest: Path) -> object:
            sent.append((choices, eligible, dest))
            return SimpleNamespace(
                outcomes=[SimpleNamespace(state="saved", message="saved", files=[])]
            )

    monkeypatch.setattr(builtins, "input", lambda _prompt: "SEND")
    monkeypatch.setattr(live.getpass, "getpass", lambda _prompt: "private-test-token")
    monkeypatch.setattr(live, "Runner", FakeRunner)
    monkeypatch.setattr(live, "check_outputs", lambda *_args: None)
    live.area_auphonic(run, corpus, "custom", "")
    assert len(sent) == 1
    assert sent[0][1] == [corpus["auphonic-noisy"]]
    assert run.checks[0].ok
    assert "private-test-token" not in capsys.readouterr().out


def test_live_area_requires_a_case_and_respects_safe_mode() -> None:
    script = Path(__file__).resolve().parents[3] / "scripts" / "converter_e2e.py"
    no_case = subprocess.run(
        [sys.executable, str(script), "--only", "17"], capture_output=True, text=True
    )
    assert no_case.returncode != 0 and "requires" in no_case.stderr
    safe = subprocess.run(
        [sys.executable, str(script), "--list-auphonic-presets"],
        capture_output=True,
        text=True,
        env={**os.environ, "QUILL_SAFE_MODE": "1"},
    )
    assert safe.returncode != 0 and "Safe Mode" in safe.stderr


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not installed")
def test_mono_regression_checks_measure_real_conversion(tmp_path: Path) -> None:
    ffmpeg = shutil.which("ffmpeg")
    assert ffmpeg is not None
    source = tmp_path / "mono.mp3"
    subprocess.run(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=1",
            "-ac",
            "1",
            str(source),
        ],
        check=True,
    )
    run = Run(tmp_path, ffmpeg, shutil.which("ffprobe") or "")
    area_mono_regressions(run, {"auphonic-clean": source})
    assert len(run.checks) == 2
    assert all("mean level" in check.detail for check in run.checks)
    assert all(Path(check.output).is_file() for check in run.checks)
    assert all(
        "before=None" not in check.detail and "after=None" not in check.detail
        for check in run.checks
    )
    before = mean_volume(run, source)
    assert before is not None
    for check in run.checks:
        after = mean_volume(run, Path(check.output))
        assert after is not None
        assert check.ok == (abs(before - after) <= 1.5)
