"""#3154. Exercise the real command and queue with an isolated profile."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import quill.__main__ as entry
from quill.core import ipc


def test_explorer_open_forwards_without_profile_work_or_ui(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    profile = tmp_path / "profile"
    doc = tmp_path / "test document.txt"
    doc.write_text("example", encoding="utf-8")
    monkeypatch.setattr(ipc, "app_data_dir", lambda: profile)
    assert ipc.try_claim_primary_instance()
    try:
        code = """
import sys
from pathlib import Path
from quill.core.paths import confine_app_data_dir
profile = Path(sys.argv.pop(1))
confine_app_data_dir(lambda: profile)
import quill.__main__ as entry
def fail():
    raise AssertionError("the forwarding process tried to run profile maintenance")
entry.apply_pending_legacy_import = fail
entry._prepare_profile = fail
import quill.core.handoff_feedback as handoff
import quill.core.native_notice as notice
handoff.HANDOFF_WAIT_SECONDS = 0.2  # nobody drains in this test
told = []
notice.tell_user = told.append
assert entry.main() == 0
assert "quill.ui.main_frame" not in sys.modules
assert "quill.stability.logging_config" not in sys.modules
assert "quill.core.ai.key_migration" not in sys.modules
assert told and "Your file is queued" in told[0], told
"""
        result = subprocess.run(
            [sys.executable, "-c", code, str(profile), str(doc), "--line", "7", "--column", "3"],
            capture_output=True,
            timeout=30,
        )
        assert result.returncode == 0, result.stderr
        assert ipc.drain_open_requests() == [ipc.OpenRequest(doc.resolve(), 7, 3), None]
        assert (profile / "ipc" / "instance.lock").exists()
        assert {p.name for p in profile.iterdir()} == {"ipc"}
    finally:
        ipc.release_primary_instance()


def test_scribe_forward_brings_dialog_forward_and_waits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    doc = tmp_path / "notes.txt"
    doc.touch()
    calls = []
    monkeypatch.setattr(sys, "argv", ["quill", "--action", "scribe", "--wait", str(doc)])
    monkeypatch.setattr(ipc, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(ipc, "probe_primary_instance", lambda: True)
    monkeypatch.setattr(ipc, "try_claim_primary_instance", lambda: False)
    monkeypatch.setattr(entry, "_prepare_profile", lambda: pytest.fail("profile"))
    monkeypatch.setattr(entry, "_propagate_portable_environment", lambda: None)
    monkeypatch.setattr(entry, "_allow_foreground_for_handover", lambda: calls.append("focus"))
    monkeypatch.setattr(
        entry,
        "_wait_for_primary_instance_shutdown",
        lambda: calls.append(ipc.drain_open_requests()),
    )
    assert entry.main() == 0
    assert calls == ["focus", [ipc.OpenRequest(doc.resolve(), action="scribe"), None]]


@pytest.fixture
def launch(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[str]:
    from quill.core import publishing_bundled
    from quill.stability import diagnostics, logging_config

    events = []
    monkeypatch.setattr(sys, "argv", ["quill"])
    monkeypatch.setattr(ipc, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(entry, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(entry, "_propagate_portable_environment", lambda: None)
    monkeypatch.setattr(ipc, "probe_primary_instance", lambda: events.append("probe") or False)
    monkeypatch.setattr(ipc, "try_claim_primary_instance", lambda: events.append("claim") or True)
    monkeypatch.setattr(ipc, "release_primary_instance", lambda: events.append("release"))
    monkeypatch.setattr(entry, "_prepare_profile", lambda: events.append("profile"))
    monkeypatch.setattr(
        logging_config,
        "configure_logging",
        lambda path: events.append("log") or SimpleNamespace(stop=lambda: events.append("stop")),
    )
    monkeypatch.setattr(diagnostics, "setup_fault_handler", lambda: events.append("fault"))
    monkeypatch.setattr(entry, "_install_excepthook", lambda: events.append("hook"))
    monkeypatch.setattr(
        publishing_bundled,
        "bootstrap_bundled_publishing_providers",
        lambda: events.append("providers"),
    )
    monkeypatch.setitem(
        sys.modules,
        "quill.ui.main_frame",
        SimpleNamespace(run_app=lambda *a, **kw: events.append("run")),
    )
    return events


def test_owner_stops_logging_then_releases_lock(launch):
    assert entry.main() == 0
    assert launch == [
        "probe",
        "claim",
        "profile",
        "log",
        "fault",
        "hook",
        "providers",
        "run",
        "stop",
        "release",
    ]


def test_probe_runs_before_any_profile_write(launch):
    assert entry.main() == 0
    assert launch.index("probe") < launch.index("profile")


def test_forced_window_never_releases_another_process_lock(launch):
    sys.argv.append("--new-window")
    assert entry.main() == 0
    assert "run" in launch and "stop" in launch
    assert "claim" not in launch and "release" not in launch
    assert launch[0] == "probe"


def test_startup_failure_releases_claim(launch, monkeypatch):
    monkeypatch.setattr(entry, "_prepare_profile", Mock(side_effect=OSError("busy")))
    with pytest.raises(OSError):
        entry.main()
    assert launch == ["probe", "claim", "release"]


def test_fault_setup_failure_stops_logging_and_releases_claim(launch, monkeypatch):
    monkeypatch.setattr(
        "quill.stability.diagnostics.setup_fault_handler", Mock(side_effect=OSError("busy"))
    )
    with pytest.raises(OSError):
        entry.main()
    assert launch[-3:] == ["log", "stop", "release"]


def test_dump_stacks_uses_logging_without_claiming_or_opening_an_editor(launch, monkeypatch):
    sys.argv.append("--dump-stacks")
    monkeypatch.setattr(
        "quill.stability.diagnostics.dump_all_thread_stacks", lambda _: launch.append("dump")
    )
    assert entry.main() == 0
    assert launch == ["probe", "profile", "log", "fault", "hook", "dump", "stop"]


# -- review #2436: a hand-off nobody takes is said, one that is taken is not ---


def _second_launch(monkeypatch, tmp_path: Path, argv: list[str]) -> list[str]:
    from quill.core import handoff_feedback, native_notice

    told: list[str] = []
    monkeypatch.setattr(sys, "argv", ["quill", *argv])
    monkeypatch.setattr(ipc, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(ipc, "probe_primary_instance", lambda: True)
    monkeypatch.setattr(ipc, "try_claim_primary_instance", lambda: False)
    monkeypatch.setattr(entry, "_prepare_profile", lambda: pytest.fail("profile"))
    monkeypatch.setattr(entry, "_propagate_portable_environment", lambda: None)
    monkeypatch.setattr(handoff_feedback, "HANDOFF_WAIT_SECONDS", 0.2)
    monkeypatch.setattr(native_notice, "tell_user", told.append)
    return told


def test_a_hand_off_the_running_quill_never_takes_is_said_and_stays_queued(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    doc = tmp_path / "notes.txt"
    doc.touch()
    told = _second_launch(monkeypatch, tmp_path, [str(doc)])
    assert entry.main() == 0
    assert len(told) == 1 and "Your file is queued" in told[0]
    # Eventual opening is preserved: the request is still there for QUILL.
    assert ipc.drain_open_requests() == [ipc.OpenRequest(doc.resolve()), None]


def test_a_bare_second_launch_that_is_not_taken_is_said(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    told = _second_launch(monkeypatch, tmp_path, [])
    assert entry.main() == 0
    assert len(told) == 1 and "come to the front" in told[0]


def test_a_hand_off_that_is_taken_says_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import threading

    doc = tmp_path / "notes.txt"
    doc.touch()
    told = _second_launch(monkeypatch, tmp_path, [str(doc)])
    from quill.core import handoff_feedback

    monkeypatch.setattr(handoff_feedback, "HANDOFF_WAIT_SECONDS", 5.0)
    taken: list[object] = []

    def running_quill() -> None:  # the primary's 0.8 s poll, once
        import time

        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and None not in taken:
            taken.extend(ipc.drain_open_requests())
            time.sleep(0.05)

    poll = threading.Thread(target=running_quill)
    poll.start()
    try:
        assert entry.main() == 0
    finally:
        poll.join(10)
    assert told == []
    assert taken == [ipc.OpenRequest(doc.resolve()), None]
