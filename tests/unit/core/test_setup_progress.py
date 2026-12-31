"""A quiet setup's stages, percentage and ending, in words (``quill.core.updater.setup_progress``).

The four logs under ``fixtures/inno_logs`` are real Inno Setup 7.1 logs from
Quill Weather 3.2.0's launch day (2026-12-24), trimmed to a few file entries
each and with the profile folder renamed: one that replaced the shared runtime
(Restart Manager closed QuillVille first), one that installed only the app, the
launch-day bug itself (the log stops while closing programs) and one stopped
while preparing. The failure lines further down are built the way Inno writes
them for an error box nobody was shown, since no log on hand has one.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.updater import setup_progress as sp

LOGS = Path(__file__).parent / "fixtures" / "inno_logs"


def _stages(name: str) -> list[str]:
    lines = (LOGS / name).read_text(encoding="utf-8-sig").splitlines()
    out: list[str] = []
    for line in lines:
        stage = sp.stage_for_line(line)
        if stage and (not out or out[-1] != stage):
            out.append(stage)
    return out


def test_a_setup_that_replaced_the_runtime_goes_through_every_stage() -> None:
    assert _stages("weather-3.2.0-runtime-replaced.txt") == [
        sp.PREPARING,
        sp.CLOSING,
        sp.APP,
        sp.RUNTIME,
        sp.APP,  # the version file, written after the runtime
        sp.FINISHING,
        sp.DONE,
    ]


def test_a_setup_that_only_installed_the_app() -> None:
    stages = _stages("weather-3.2.0-app-only.txt")
    assert stages[0] == sp.PREPARING and stages[-2:] == [sp.FINISHING, sp.DONE]
    assert sp.CLOSING not in stages


def test_the_launch_day_log_stops_while_closing_programs() -> None:
    assert _stages("weather-3.2.0-killed-while-closing.txt") == [sp.PREPARING, sp.CLOSING]


def test_a_setup_stopped_while_preparing() -> None:
    assert _stages("weather-3.2.0-stopped-while-preparing.txt") == [sp.PREPARING]


def test_the_watch_reads_a_log_as_it_grows(tmp_path: Path) -> None:
    source = (LOGS / "weather-3.2.0-runtime-replaced.txt").read_bytes()
    log = tmp_path / "setup.txt"
    watch = sp.SetupWatch(log)
    assert watch.poll().stage == sp.PREPARING  # no log yet
    seen: list[str] = []
    # Written in uneven pieces, a line often cut in the middle.
    for start in range(0, len(source), 977):
        with log.open("ab") as handle:
            handle.write(source[start : start + 977])
        stage = watch.poll().stage
        if not seen or seen[-1] != stage:
            seen.append(stage)
    assert seen[0] == sp.PREPARING and seen[-1] == sp.DONE
    assert sp.RUNTIME in seen and sp.CLOSING in seen
    assert any("Installation process succeeded" in line for line in watch.log_lines())


def test_the_progress_file_wins_and_the_log_says_which_part(tmp_path: Path) -> None:
    log = tmp_path / "setup.txt"
    progress = tmp_path / "setup.progress"
    watch = sp.SetupWatch(log, progress)
    progress.write_text("stage=preparing\r\npercent=-1\r\ncancel=yes\r\n", encoding="utf-8")
    state = watch.poll()
    assert (state.stage, state.reported, state.cancellable) == (sp.PREPARING, True, True)
    progress.write_text("stage=installing\r\npercent=60\r\ncancel=no\r\n", encoding="utf-8")
    assert watch.poll().line("Quill Radio") == "Installing Quill Radio: 60 percent"
    log.write_text(
        "2026-12-24 15:50:35.411   Dest filename: \\\\?\\C:\\Users\\Someone\\AppData\\Local\\"
        "QuillVille\\Runtime\\3.14\\QuillVilleRuntime.exe\r\n",
        encoding="utf-8",
    )
    assert watch.poll().line("Quill Radio") == "Installing the shared runtime: 60 percent"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("stage=done\npercent=100\ncancel=no\n", sp.ProgressReport("done", 100, False)),
        ("\ufeffstage=installing\r\npercent=7\r\n", sp.ProgressReport("installing", 7, False)),
        ("stage=preparing\npercent=-1\ncancel=yes\n", sp.ProgressReport("preparing", -1, True)),
        ("stage=installing\npercent=250\n", sp.ProgressReport("installing", -1, False)),
        ("stage=installing\npercent=lots\n", sp.ProgressReport("installing", -1, False)),
        ("stage=dancing\npercent=1\n", None),
        ("", None),
    ],
)
def test_progress_file_parsing(text: str, expected: sp.ProgressReport | None) -> None:
    assert sp.parse_progress_file(text) == expected


def test_a_progress_file_half_way_through_being_replaced_is_not_a_crash(tmp_path: Path) -> None:
    watch = sp.SetupWatch(tmp_path / "none.txt", tmp_path / "missing.progress")
    assert watch.poll() == sp.SetupState(sp.PREPARING)


@pytest.mark.parametrize(
    ("stage", "percent", "line"),
    [
        (sp.PREPARING, -1, "Preparing to install"),
        (sp.CLOSING, -1, "Closing programs that use the files being replaced"),
        (sp.RUNTIME, -1, "Installing the shared runtime"),
        (sp.APP, 60, "Installing Quill Radio: 60 percent"),
        (sp.FINISHING, 100, "Finishing"),
    ],
)
def test_stage_lines(stage: str, percent: int, line: str) -> None:
    assert sp.stage_line(stage, "Quill Radio", percent) == line


# -- the ending -----------------------------------------------------------------------

_T = "2026-12-29 10:00:0"
_CAST = "C:\\Users\\Someone\\AppData\\Local\\Programs\\QUILL Cast\\QuillCast.exe"
_BOX = "Defaulting to Abort for suppressed message box (Abort/Retry/Ignore):"
_IN_USE = [
    "2026-12-29 10:00:01.100   -- File entry --",
    f"{_T}1.100   Dest filename: {_CAST}",
    "2026-12-29 10:00:01.100   Dest file exists.",
    "2026-12-29 10:00:01.100   Installing the file.",
    "2026-12-29 10:00:01.200   The existing file appears to be in use (5). Retrying.",
    f"{_T}5.300   {_BOX}",
    f"                          {_CAST}",
    "                          An error occurred while trying to replace the existing file:",
    "                          DeleteFile failed; code 5.",
    "                          Access is denied.",
    "2026-12-29 10:00:05.300   User chose Abort.",
    "2026-12-29 10:00:05.300   Rolling back changes.",
    "2026-12-29 10:00:06.000   Log closed.",
]


def test_a_file_in_use_is_named_with_what_to_do_and_where_the_log_is(tmp_path: Path) -> None:
    log = tmp_path / "Quill-Cast-Setup-2.0.1.txt"
    assert sp.exit_sentence(
        "QUILL Cast", "2.0.1", 5, log_lines=_IN_USE, log_path=log, close_hint="QUILL Cast"
    ) == (
        "QUILL Cast 2.0.1 could not be installed: a file it needed to replace was in use. "
        f"Close QUILL Cast and try again. The setup's log is {log}."
    )


def test_a_full_disk_is_named() -> None:
    lines = [
        f"{_T}5.300   {_BOX}",
        "                          There is not enough space on the disk.",
    ]
    assert sp.cause_from_log(lines) == "there is not enough space on the disk"


@pytest.mark.parametrize(
    ("code", "kwargs", "sentence"),
    [
        (0, {}, "Quill Radio 4.0.2 is installed."),
        (0, {"verb": "updated"}, "Quill Radio 4.0.2 is updated."),
        (
            7,
            {"cancelled": True},
            "Quill Radio 4.0.2 was not installed: you cancelled it before anything was changed.",
        ),
        (5, {"quiet": False}, "The Quill Radio installer was cancelled."),
        (
            5,
            {},
            "Quill Radio 4.0.2 could not be installed: its setup stopped at an error and put "
            "things back as they were.",
        ),
        (
            8,
            {},
            "Quill Radio 4.0.2 could not be installed: Windows needs to restart before it can "
            "be installed. Restart Windows and try again.",
        ),
        (
            None,
            {},
            "Quill Radio 4.0.2 could not be installed: its setup could not be started.",
        ),
        (
            7,
            {"log_lines": [f"{_T}0.000   PrepareToInstall failed: A newer copy is here."]},
            "Quill Radio 4.0.2 could not be installed: its setup said: A newer copy is here.",
        ),
        (99, {}, "Quill Radio 4.0.2 could not be installed: its setup stopped with code 99."),
    ],
)
def test_exit_code_sentences(code: int | None, kwargs: dict, sentence: str) -> None:
    assert sp.exit_sentence("Quill Radio", "4.0.2", code, **kwargs) == sentence


# -- speech -----------------------------------------------------------------------------


def test_a_stage_change_is_said_at_most_every_thirty_seconds() -> None:
    now = [100.0]
    speech = sp.StageSpeech("Quill Radio 4.0.2", clock=lambda: now[0])
    assert speech.hear("Preparing to install") == "Quill Radio 4.0.2: Preparing to install."
    now[0] += 5
    assert speech.hear("Installing the shared runtime") == ""  # too soon
    now[0] += 30
    assert speech.hear("Installing the shared runtime: 40 percent") == (
        "Quill Radio 4.0.2: Installing the shared runtime: 40 percent."
    )
    now[0] += 40
    # A new percentage in the same stage is not a stage change.
    assert speech.hear("Installing the shared runtime: 80 percent") == ""
    speech.said_elsewhere()
    now[0] += 10
    assert speech.hear("Finishing") == ""
