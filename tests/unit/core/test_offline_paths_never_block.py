"""Startup recovery, Recent and session restore never wait on an offline share.

#2996: startup recovery compared every snapshot with its saved file (exists,
stat, read) on the launch path, and every Open resolve()d each Recent entry, so
one dead UNC or mapped-drive path stalled the window for the SMB timeout.
#3091: session restore is_file()d every remembered path at launch, and every
session save resolve()d every recent session. A test here fails if any of those
paths is asked about at all, which is what "does not block" means without a
real network to time out on.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core import recent, recovery_naming, session_restore, sessions

OFFLINE = r"\\offline-server\share\Reports\draft.md"


@pytest.fixture
def no_disk_questions(monkeypatch: pytest.MonkeyPatch) -> None:
    """Asking the file system about any path fails the test."""

    def _refuse(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("a remembered path was probed")

    for name in ("resolve", "exists", "is_file", "stat", "read_bytes"):
        monkeypatch.setattr(Path, name, _refuse)


def test_unc_and_unknown_drives_are_not_safe_to_probe(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(recent.sys, "platform", "win32")
    assert recent.safe_to_probe(OFFLINE) is False
    assert recent.safe_to_probe("//offline-server/share/x.md") is False
    monkeypatch.setattr(recent, "_is_fixed_drive", lambda _path: False)
    assert recent.safe_to_probe(r"Z:\mapped\x.md") is False
    monkeypatch.setattr(recent, "_is_fixed_drive", lambda _path: True)
    assert recent.safe_to_probe(r"C:\Users\me\x.md") is True


def test_add_recent_file_never_resolves_and_still_dedupes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    store: list[list[str]] = [[OFFLINE, str(tmp_path / "Other.md")]]
    monkeypatch.setattr(recent, "load_recent_files", lambda: [Path(p) for p in store[-1]])
    monkeypatch.setattr(
        recent, "save_recent_files", lambda paths: store.append([str(p) for p in paths])
    )
    monkeypatch.setattr(Path, "resolve", lambda *_a, **_k: pytest.fail("resolve() was called"))

    updated = recent.add_recent_file(tmp_path / "sub" / ".." / "other.md", limit=10)

    assert len(updated) == 2  # case and ".." folded: the same file, not a second row
    assert str(updated[0]) == str(tmp_path / "other.md")
    assert str(updated[1]) == OFFLINE  # the offline entry is kept, untouched


def test_add_recent_session_never_resolves(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(sessions, "load_recent_sessions", lambda: [Path(OFFLINE)])
    written: list[object] = []
    monkeypatch.setattr(sessions, "write_json_atomic", lambda _path, data: written.append(data))
    monkeypatch.setattr(sessions, "recent_sessions_path", lambda: tmp_path / "recent.json")
    monkeypatch.setattr(Path, "resolve", lambda *_a, **_k: pytest.fail("resolve() was called"))

    updated = sessions.add_recent_session(tmp_path / "work.quill-session", limit=5)

    assert [str(p) for p in updated] == [str(tmp_path / "work.quill-session"), OFFLINE]
    assert written == [[str(p) for p in updated]]


def test_session_entries_on_a_share_are_kept_without_being_probed(
    monkeypatch: pytest.MonkeyPatch, no_disk_questions: None
) -> None:
    monkeypatch.setattr(recent, "safe_to_probe", lambda _path: False)

    entries = session_restore.read_entries([OFFLINE])

    assert [(e.path, e.exists) for e in entries] == [(OFFLINE, True)]
    assert session_restore.openable(entries) == entries


def test_session_entries_on_a_local_drive_are_still_checked(tmp_path: Path) -> None:
    here = tmp_path / "here.md"
    here.write_text("x", encoding="utf-8")
    gone = tmp_path / "gone.md"
    entries = session_restore.read_entries([str(here), str(gone)])
    if not recent.safe_to_probe(tmp_path):
        pytest.skip("the test folder is not on a local fixed drive")
    assert [e.exists for e in entries] == [True, False]


def test_recovery_says_nothing_rather_than_wait_on_a_share(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    snapshot = tmp_path / "doc.snap"
    snapshot.write_text("recovered words", encoding="utf-8")
    monkeypatch.setattr(recent, "safe_to_probe", lambda _path: False)
    real_exists = Path.exists

    def _guarded_exists(self: Path, *args: object, **kwargs: object) -> bool:
        if str(self) == OFFLINE:
            raise AssertionError("the offline original was probed")
        return real_exists(self, *args, **kwargs)

    monkeypatch.setattr(Path, "exists", _guarded_exists)
    monkeypatch.setattr(
        Path, "stat", lambda *_a, **_k: pytest.fail("stat() on the original was called")
    )

    # None: "cannot say", so the snapshot is offered as it was before comparing.
    assert recovery_naming.worth_offering(snapshot, OFFLINE) is None
    assert recovery_naming.compare_with_saved("recovered words", OFFLINE, None) == ""


def test_recovery_still_compares_a_local_saved_file(tmp_path: Path) -> None:
    saved = tmp_path / "doc.md"
    saved.write_text("same words", encoding="utf-8")
    snapshot = tmp_path / "doc.snap"
    snapshot.write_text("same words", encoding="utf-8")
    if not recent.safe_to_probe(saved):
        pytest.skip("the test folder is not on a local fixed drive")
    assert recovery_naming.worth_offering(snapshot, str(saved)) is False
