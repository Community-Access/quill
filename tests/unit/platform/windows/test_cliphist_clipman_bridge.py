"""The Clipman bridge, against a stand-in that behaves like Clipman's command line.

Nothing here writes into a Clipman history file: the stand-in records what
it was asked, and answers ``--export`` the way Clipman does (refusing a file
that exists, writing a ``.clipdb``).
"""

from __future__ import annotations

import gzip
import json
import subprocess
from collections.abc import Sequence
from pathlib import Path

import pytest

from quill.core.clipboard_history.clipman import ClipmanPasswordRequiredError
from quill.platform.windows.clipman_bridge import ClipmanBridge, describe_status

HISTORY = {
    "Version": 1,
    "Entries": [
        {"Id": "1", "Text": "pinned and named", "Name": "Sign-off", "Pinned": True},
        {"Id": "2", "Text": "ordinary history"},
    ],
}


class FakeClipman:
    """Answers argv lists the way clipman.exe does; remembers what it saw."""

    def __init__(self, *, snapshot: bytes | None = None) -> None:
        self.calls: list[list[str]] = []
        self.files_seen: dict[str, str] = {}
        self.snapshot = (
            snapshot
            if snapshot is not None
            else b"CLIPDB1" + gzip.compress(json.dumps(HISTORY).encode())
        )
        self.fail = False

    def __call__(self, argv: Sequence[str], timeout: float) -> int:
        self.calls.append(list(argv))
        if self.fail:
            raise subprocess.TimeoutExpired(list(argv), timeout)
        if len(argv) == 3 and argv[1] == "--export":
            target = Path(argv[2])
            if not target.exists():  # Clipman refuses to overwrite
                target.write_bytes(self.snapshot)
        elif len(argv) == 3 and argv[1] == "--import":
            self.files_seen["import"] = Path(argv[2]).read_text(encoding="utf-8")
        elif len(argv) == 2 and not argv[1].startswith("--"):
            self.files_seen["file"] = Path(argv[1]).read_text(encoding="utf-8")
        return 0


def _install(tmp_path: Path, *, running: bool) -> tuple[Path, Path]:
    exe = tmp_path / "Clipman" / "clipman.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"MZ")
    appdata = tmp_path / "appdata"
    (appdata / "Clipman").mkdir(parents=True)
    (appdata / "Clipman" / "running-instance.json").write_text(
        json.dumps({"ExecutablePath": str(exe), "ProcessId": 4242, "Schema": 1}),
        encoding="utf-8",
    )
    del running
    return exe, appdata


def _bridge(tmp_path: Path, fake: FakeClipman, *, running: bool = True, **kw: object):
    exe, appdata = _install(tmp_path, running=running)
    bridge = ClipmanBridge(
        local_appdata=appdata,
        runner=fake,
        process_image=lambda pid: str(exe) if running and pid == 4242 else "",
        run_entry=lambda: "",
        temp_root=tmp_path / "scratch",
        **kw,  # type: ignore[arg-type]
    )
    return bridge, exe


def test_detects_a_running_clipman_from_its_discovery_file(tmp_path: Path) -> None:
    bridge, exe = _bridge(tmp_path, FakeClipman())
    status = bridge.locate()
    assert status.running and status.installed and status.executable == exe
    assert describe_status(status) == "Clipman is running."


def test_a_stale_discovery_file_is_installed_but_not_running(tmp_path: Path) -> None:
    bridge, _exe = _bridge(tmp_path, FakeClipman(), running=False)
    status = bridge.locate()
    assert status.installed and not status.running
    assert describe_status(status) == "Clipman is installed but not running."


def test_finds_clipman_from_its_run_entry_or_a_chosen_path(tmp_path: Path) -> None:
    exe = tmp_path / "portable" / "clipman.exe"
    exe.parent.mkdir()
    exe.write_bytes(b"MZ")
    from_run = ClipmanBridge(
        local_appdata=tmp_path / "none", run_entry=lambda: f'"{exe}"', process_image=lambda _p: ""
    )
    assert from_run.locate().executable == exe
    chosen = ClipmanBridge(
        configured_path=str(exe), local_appdata=tmp_path / "none", run_entry=lambda: ""
    )
    assert chosen.locate().executable == exe
    nothing = ClipmanBridge(local_appdata=tmp_path / "none", run_entry=lambda: "")
    assert not nothing.locate().installed
    assert describe_status(nothing.locate()) == "Clipman was not found on this computer."
    # Only clipman.exe is ever taken, whatever a setting says.
    other = tmp_path / "evil.exe"
    other.write_bytes(b"MZ")
    refused = ClipmanBridge(
        configured_path=str(other), local_appdata=tmp_path / "none", run_entry=lambda: ""
    )
    assert not refused.locate().installed


def test_export_snapshot_reads_and_deletes_the_copy(tmp_path: Path) -> None:
    fake = FakeClipman()
    bridge, exe = _bridge(tmp_path, fake)
    entries = bridge.export_snapshot()
    assert [(e.text, e.name, e.pinned) for e in entries] == [
        ("pinned and named", "Sign-off", True),
        ("ordinary history", "", False),
    ]
    (argv,) = fake.calls
    assert argv[0] == str(exe) and argv[1] == "--export" and argv[2].endswith(".clipdb")
    assert not Path(argv[2]).exists()
    assert list((tmp_path / "scratch").iterdir()) == []


def test_an_encrypted_snapshot_asks_for_the_password(tmp_path: Path) -> None:
    fake = FakeClipman(snapshot=b"CLIPDB2\x01" + b"\x00" * 96)
    bridge, _exe = _bridge(tmp_path, fake)
    with pytest.raises(ClipmanPasswordRequiredError):
        bridge.export_snapshot()
    assert list((tmp_path / "scratch").iterdir()) == []


def test_send_through_the_clipboard_is_an_ordinary_copy(tmp_path: Path) -> None:
    fake = FakeClipman()
    bridge, _exe = _bridge(tmp_path, fake)
    written: list[str] = []
    sentence = bridge.send_text(
        "for Clipman", write_clipboard=lambda text: written.append(text) or 5
    )
    assert sentence == "Sent to Clipman." and written == ["for Clipman"] and fake.calls == []


def test_send_as_a_file_writes_then_deletes_a_text_file(tmp_path: Path) -> None:
    fake = FakeClipman()
    bridge, exe = _bridge(tmp_path, fake)
    assert bridge.send_text("a long passage", via="file") == "Sent to Clipman."
    (argv,) = fake.calls
    assert argv[0] == str(exe) and argv[1].endswith(".txt")
    assert fake.files_seen["file"] == "a long passage"
    assert not Path(argv[1]).exists()


def test_send_with_add_and_its_length_limit(tmp_path: Path) -> None:
    fake = FakeClipman()
    bridge, exe = _bridge(tmp_path, fake)
    bridge.send_text("short", via="add")
    bridge.send_text("x" * 9000, via="add")  # too long for a command line: goes as a file
    assert fake.calls[0] == [str(exe), "--add", "short"]
    assert fake.calls[1][1].endswith(".txt")


def test_send_many_entries_through_import(tmp_path: Path) -> None:
    fake = FakeClipman()
    bridge, _exe = _bridge(tmp_path, fake)
    assert bridge.send_entries([("one", "First"), ("two", "")], group="Inkwell") == (
        "Sent 2 entries to Clipman."
    )
    document = json.loads(fake.files_seen["import"])
    assert [(r["Text"], r["Name"], r["Group"]) for r in document["Entries"]] == [
        ("one", "First", "Inkwell"),
        ("two", "", "Inkwell"),
    ]
    assert list((tmp_path / "scratch").iterdir()) == []


def test_signals_need_a_running_clipman(tmp_path: Path) -> None:
    fake = FakeClipman()
    bridge, exe = _bridge(tmp_path, fake)
    assert bridge.signal("--pause") == "Clipman paused."
    assert fake.calls == [[str(exe), "--pause"]]
    stopped, _exe = _bridge(tmp_path / "b", FakeClipman(), running=False)
    assert stopped.signal("--show") == "Clipman is not running. Start Clipman first."


def test_a_clipman_that_does_not_answer_changes_nothing(tmp_path: Path) -> None:
    fake = FakeClipman()
    fake.fail = True
    bridge, _exe = _bridge(tmp_path, fake)
    assert "QUILL-PLATFORM-CLIPMAN-UNAVAILABLE" in bridge.send_text("x", via="file")
    assert list((tmp_path / "scratch").iterdir()) == []
