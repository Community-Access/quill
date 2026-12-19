"""ActivityLog persistence, bounding, redaction, and last-undoable lookup."""

from __future__ import annotations

from pathlib import Path

from quill.core.ai.activity_log import ActivityEntry, ActivityLog


def _log(tmp_path: Path) -> ActivityLog:
    return ActivityLog(tmp_path / "activity.json")


def test_append_and_read_roundtrip(tmp_path: Path) -> None:
    log = _log(tmp_path)
    log.append(
        ActivityEntry.now(
            kind="tool_call_completed",
            agent_id="writing-companion",
            harness="native",
            summary="Rewrote selection.",
            detail={"category": "modify_selection"},
        )
    )
    entries = log.all()
    assert len(entries) == 1
    assert entries[0].kind == "tool_call_completed"
    assert entries[0].detail["category"] == "modify_selection"


def test_missing_file_reads_empty(tmp_path: Path) -> None:
    assert _log(tmp_path).all() == []


def test_corrupt_file_reads_empty(tmp_path: Path) -> None:
    path = tmp_path / "activity.json"
    path.write_text("not json", encoding="utf-8")
    assert ActivityLog(path).all() == []


def test_bounding_trims_head(tmp_path: Path) -> None:
    log = ActivityLog(tmp_path / "activity.json", max_entries=3)
    for i in range(5):
        log.append(
            ActivityEntry.now(
                kind="tool_call_completed",
                agent_id=f"a{i}",
                harness="native",
                summary=f"step {i}",
            )
        )
    entries = log.all()
    assert len(entries) == 3
    assert [e.agent_id for e in entries] == ["a2", "a3", "a4"]


def test_summary_is_redacted(tmp_path: Path) -> None:
    log = _log(tmp_path)
    secret = "sk-ABCDEF0123456789ABCDEF0123456789ABCDEF01"
    log.append(
        ActivityEntry.now(
            kind="warning",
            agent_id="x",
            harness="native",
            summary=f"token {secret} used",
        )
    )
    stored = log.all()[0].summary
    assert secret not in stored


def test_undo_label_is_redacted(tmp_path: Path) -> None:
    # An MCP client chooses the label, and the log now outlives the session.
    log = _log(tmp_path)
    secret = "sk-ABCDEF0123456789ABCDEF0123456789ABCDEF01"
    log.append(
        ActivityEntry.now(
            kind="patch_applied", agent_id="x", harness="mcp", summary="s", undo_label=secret
        )
    )
    stored = log.all()[0].undo_label
    assert stored is not None and secret not in stored


def test_recent_returns_tail(tmp_path: Path) -> None:
    log = _log(tmp_path)
    for i in range(10):
        log.append(ActivityEntry.now(kind="x", agent_id=f"a{i}", harness="native", summary=str(i)))
    recent = log.recent(3)
    assert [e.agent_id for e in recent] == ["a7", "a8", "a9"]
    assert log.recent(0) == []


def test_last_undoable_finds_most_recent_change(tmp_path: Path) -> None:
    log = _log(tmp_path)
    log.append(
        ActivityEntry.now(
            kind="patch_applied",
            agent_id="a",
            harness="native",
            summary="applied",
            undo_label="Rewrite selection",
        )
    )
    log.append(
        ActivityEntry.now(
            kind="tool_call_completed", agent_id="b", harness="native", summary="read"
        )
    )
    last = log.last_undoable()
    assert last is not None
    assert last.undo_label == "Rewrite selection"


def test_last_undoable_none_when_no_changes(tmp_path: Path) -> None:
    log = _log(tmp_path)
    log.append(ActivityEntry.now(kind="warning", agent_id="a", harness="native", summary="hi"))
    assert log.last_undoable() is None


# --- #4694 row 16: concurrent appends and a damaged log -----------------------------


def _entry(name: str) -> ActivityEntry:
    return ActivityEntry.now(
        kind="tool_call_completed", agent_id=name, harness="native", summary=name
    )


def test_concurrent_appends_all_land(tmp_path: Path) -> None:
    import threading

    log = _log(tmp_path)
    threads = [
        threading.Thread(target=lambda n=n: [log.append(_entry(f"t{n}-{i}")) for i in range(5)])
        for n in range(4)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(log.all()) == 20


def test_append_to_a_damaged_log_keeps_the_damaged_file(tmp_path: Path) -> None:
    path = tmp_path / "activity.json"
    path.write_text('[{"kind": "patch_applied", "summary": "old"', encoding="utf-8")
    ActivityLog(path).append(_entry("new"))
    kept = path.with_name("activity.json.bad-1")
    assert kept.read_text(encoding="utf-8").startswith('[{"kind": "patch_applied"')
    assert [e.agent_id for e in ActivityLog(path).all()] == ["new"]


def test_append_to_a_log_that_cannot_be_read_writes_nothing(tmp_path: Path, monkeypatch) -> None:
    from quill.core.ai import activity_log
    from quill.core.storage import StoreUnreadableError

    path = tmp_path / "activity.json"
    path.write_text("[]", encoding="utf-8")

    def locked(*_a, **_k):  # noqa: ANN002, ANN003, ANN202
        raise StoreUnreadableError("activity.json is locked", damaged=False)

    monkeypatch.setattr(activity_log, "read_json_strict", locked)
    ActivityLog(path).append(_entry("new"))
    assert path.read_text(encoding="utf-8") == "[]"
