"""What the in-app update window shows, offers and says (``quill.core.updater.update_watch``).

The helper's status words and the setup's progress file are written here the
way ``apply_script`` and ``installer/progress-report.isi`` write them; the real
helper writing them is ``test_update_helper_runs.py``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.updater import update_watch as uw
from quill.core.updater.update_window_start import WINDOW_MODULE, update_files, window_command


class _Update:
    def __init__(self, tmp: Path, **kwargs: object) -> None:
        self.status = tmp / "update-1.status"
        self.progress = tmp / "update-1.progress"
        self.log = tmp / "setup.txt"
        self.now = 100.0
        self.watch = uw.UpdateWatch(
            self.status,
            self.progress,
            self.log,
            "Quill Radio",
            "4.0.2",
            clock=lambda: self.now,
            **kwargs,  # type: ignore[arg-type]
        )

    def says(self, *words: str) -> uw.UpdateView:
        with self.status.open("a", encoding="utf-8") as handle:
            for word in words:
                handle.write(word + " \r\n")  # cmd's echo leaves a space before the redirect
        return self.watch.poll()

    def setup(self, stage: str, percent: int, cancel: bool) -> uw.UpdateView:
        self.progress.write_text(
            f"stage={stage}\r\npercent={percent}\r\ncancel={'yes' if cancel else 'no'}\r\n",
            encoding="utf-8",
        )
        return self.watch.poll()


@pytest.fixture
def update(tmp_path: Path) -> _Update:
    return _Update(tmp_path)


def test_cancel_is_offered_until_files_are_replaced_and_then_says_why(update: _Update) -> None:
    view = update.watch.poll()  # the helper has not written a word yet
    assert (view.line, view.can_cancel) == ("Waiting for Quill Radio to close", True)
    assert update.says("waiting", "exited").line == "Getting ready to update"
    view = update.says("installing")
    assert view.can_cancel  # the setup has a moment to write its first line
    view = update.setup("preparing", -1, True)
    assert (view.line, view.can_cancel, view.cancel_gone) == ("Preparing to install", True, "")
    view = update.setup("installing", 10, False)
    assert view.line == "Installing Quill Radio: 10 percent"
    assert not view.can_cancel
    assert view.cancel_gone == uw.NOT_SAFE_NOW  # said once
    assert update.setup("installing", 40, False).cancel_gone == ""


def test_a_setup_that_cannot_report_loses_cancel_after_the_grace(update: _Update) -> None:
    update.says("waiting", "exited", "installing")
    assert update.watch.poll().can_cancel
    update.now += uw.START_GRACE + 1
    view = update.watch.poll()
    assert not view.can_cancel and view.cancel_gone == uw.NOT_SAFE_NOW
    assert view.line == "Preparing to install"


def test_cancel_writes_the_file_the_helper_and_the_setup_look_for(update: _Update) -> None:
    update.says("waiting")
    assert update.watch.request_cancel()
    assert uw.cancel_path(update.progress).read_text(encoding="ascii") == "cancel\n"
    assert update.watch.poll().line == "Cancelling the update"
    view = update.says("exited", "cancelled", "done")
    assert view.finished and not view.ok
    assert view.line == "Update cancelled. Nothing was changed. Quill Radio is opening again."


def test_a_cancel_too_late_says_the_update_will_finish(update: _Update) -> None:
    update.says("waiting", "exited", "installing")
    update.setup("preparing", -1, True)
    assert update.watch.request_cancel()
    update.setup("installing", 30, False)  # it had passed the point already
    view = update.watch.poll()
    assert view.line.startswith("It was too late to cancel")
    assert "Installing Quill Radio: 30 percent" in view.line
    assert not update.watch.request_cancel()  # and Cancel is not offered again


def test_a_good_update_ends_once_the_new_version_said_it_started(update: _Update) -> None:
    update.says("waiting", "exited", "installing", "installed 0")
    view = update.says("relaunched")
    assert view.line == "Starting Quill Radio 4.0.2" and not view.finished
    view = update.says("healthy", "done")
    assert view.finished and view.ok and view.app_says
    assert view.line == "Quill Radio 4.0.2 is installed. Quill Radio is open."


def test_without_a_health_check_the_relaunch_is_the_end(tmp_path: Path) -> None:
    update = _Update(tmp_path, health_checked=False)
    view = update.says("waiting", "exited", "installing", "installed 0", "relaunched", "done")
    assert view.finished and view.ok


def test_a_failed_setup_names_the_cause_and_the_log(update: _Update) -> None:
    update.says("waiting", "exited", "installing")
    update.log.write_text(
        "2026-12-29 10:00:01.200   The existing file appears to be in use (32). Retrying.\r\n",
        encoding="utf-8",
    )
    update.watch.poll()
    view = update.says("installed 5", "install_failed", "done")
    assert view.finished and not view.ok and view.app_says
    assert view.line == (
        "Quill Radio 4.0.2 could not be installed: a file it needed to replace was in use. "
        f"Close Quill Radio and try again. The setup's log is {update.log}. The version you "
        "had is unchanged, and Quill Radio is opening again."
    )


@pytest.mark.parametrize(
    ("word", "start", "app_says"),
    [
        ("rolled_back", "Quill Radio 4.0.2 did not start, so the update was undone", True),
        ("cannot_undo", "Quill Radio 4.0.2 did not start, and the update could not be", False),
        ("still_open", "Quill Radio was still open five minutes later", False),
    ],
)
def test_every_other_ending(update: _Update, word: str, start: str, app_says: bool) -> None:
    view = update.says("waiting", word, "done")
    assert view.finished and view.line.startswith(start)
    assert view.app_says is app_says  # False: nothing else will say it, so the window does


def test_the_full_wizard_asks_its_own_questions(tmp_path: Path) -> None:
    update = _Update(tmp_path, wizard=True)
    view = update.says("waiting", "exited", "installing")
    assert view.line == (
        "The Quill Radio setup is open in its own window. Answer its questions there."
    )
    assert not view.can_cancel  # the wizard has its own Cancel


def test_the_window_is_started_with_what_it_reads(tmp_path: Path) -> None:
    files = update_files(tmp_path, setup_log=tmp_path / "setup-4.0.2.log", quiet=False)
    argv = window_command(
        Path(r"C:\QuillVille\Runtime\3.14\QuillVilleRuntime.exe"),
        files,
        name="Quill Radio",
        version="4.0.2",
        health_checked=True,
    )
    assert argv[1:3] == ["-m", WINDOW_MODULE]
    assert argv[argv.index("--status") + 1] == str(files.status)
    assert argv[argv.index("--progress") + 1] == str(files.progress)
    assert "--wizard" in argv and "--no-health" not in argv
    from quill.apps.quillville_update_window import parse_arguments

    watch = parse_arguments(argv[3:])
    assert (watch.app_name, watch.version, watch.wizard) == ("Quill Radio", "4.0.2", True)
    assert watch.setup_log == tmp_path / "setup-4.0.2.log"


def test_old_files_from_an_earlier_update_are_cleared(tmp_path: Path) -> None:
    (tmp_path / "update-old.status").write_text("done\n", encoding="utf-8")
    (tmp_path / "update-old.progress.cancel").write_text("cancel\n", encoding="utf-8")
    files = update_files(tmp_path, setup_log=None, quiet=True)
    assert sorted(p.name for p in tmp_path.iterdir()) == []
    assert files.cancel == files.progress.with_name(files.progress.name + ".cancel")


def test_no_window_for_a_frozen_exe_or_off_windows(tmp_path: Path, monkeypatch) -> None:
    from quill.core.updater import update_window_start as start

    started: list[list[str]] = []
    monkeypatch.setattr(start, "_launch", lambda argv, _cwd: started.append(argv) or True)
    files = update_files(tmp_path, setup_log=None, quiet=True)
    assert not start.start_update_window(
        Path(r"C:\Program Files\QUILL\quill.exe"), files, app_key="quill", version="1.0.0"
    )
    assert started == []
    if __import__("os").name == "nt":
        assert start.start_update_window(
            Path(r"C:\R\QuillVilleRuntime.exe"), files, app_key="radio", version="4.0.2"
        )
        assert started and "Quill Radio" in started[0]
