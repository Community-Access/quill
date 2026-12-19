"""Delete OCR Temporary Files plans first and reports honestly (#4699 D130)."""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from quill.core import ocr_temp_cleanup as oc


def _age(path: Path, seconds: float) -> None:
    when = time.time() - seconds
    targets = [path, *path.rglob("*")] if path.is_dir() else [path]
    for target in targets:
        os.utime(target, (when, when))


def test_recent_jobs_are_kept_and_old_leftovers_are_deletable(tmp_path: Path) -> None:
    old = tmp_path / "job-old"
    old.mkdir()
    (old / "page.png").write_bytes(b"x")
    _age(old, oc.ACTIVE_WINDOW_SECONDS + 60)
    active = tmp_path / "job-running"
    active.mkdir()
    (active / "page.png").write_bytes(b"x")
    _age(active, oc.ACTIVE_WINDOW_SECONDS + 60)
    (active / "page-2.png").write_bytes(b"being written now")
    plan = oc.plan_cleanup(tmp_path)
    assert plan.deletable == [old]
    assert plan.kept_active == [active]
    result = oc.delete_planned(plan)
    assert result.removed == 1 and result.failed == []
    assert not old.exists() and active.exists()


def test_failures_are_reported_not_counted_as_deleted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("a", "b"):
        (tmp_path / name).write_bytes(b"x")
        _age(tmp_path / name, oc.ACTIVE_WINDOW_SECONDS + 60)
    plan = oc.plan_cleanup(tmp_path)
    real_unlink = Path.unlink

    def _locked(self: Path, missing_ok: bool = False) -> None:
        if self.name == "b":
            raise PermissionError(32, "in use by another process")
        real_unlink(self, missing_ok=missing_ok)

    monkeypatch.setattr(Path, "unlink", _locked)
    result = oc.delete_planned(plan)
    assert result.removed == 1
    assert result.failed == ["b"]


def test_a_missing_folder_plans_nothing(tmp_path: Path) -> None:
    plan = oc.plan_cleanup(tmp_path / "absent")
    assert plan.deletable == [] and plan.kept_active == []
