"""Scan recovery checkpoints: atomic, bounded, private, and safe to read back.

Synthetic pages only. The process-termination tests start a real child process
and kill it, because that is the event the feature exists for.
"""

import os
import subprocess
import sys
import textwrap
import time
import zipfile
from pathlib import Path

import pytest
from PIL import Image

from quill.io.scanning import checkpoint
from quill.io.scanning.checkpoint import (
    Checkpoint,
    CheckpointError,
    CheckpointTooLargeError,
    clean,
    discard,
    orphans,
    restore,
)
from quill.io.scanning.document import ScanPage


def pages(folder: Path, count: int = 2) -> list[ScanPage]:
    made = []
    for index in range(count):
        image = folder / f"fictional-{index}.png"
        Image.new("RGB", (4 + index, 3), "white").save(image)
        made.append(ScanPage(image, original=f"ocr {index}", corrected=f"edit {index}"))
    return made


def abandon(owner: Checkpoint) -> Path:
    """Leave *owner*'s checkpoint behind the way a killed process does."""
    os.close(owner._handle)
    return owner.path


def test_a_checkpoint_keeps_originals_edits_and_page_order(tmp_path):
    root = tmp_path / "recovery"
    made = pages(tmp_path, 3)
    made[1].edited = True
    owner = Checkpoint(root)
    owner.write([made[2], made[0], made[1]], 1)
    path = abandon(owner)
    [orphan] = orphans(root)
    assert orphan.path == path and orphan.size == path.stat().st_size
    (tmp_path / "out").mkdir()
    restored, current = restore(orphan.path, tmp_path / "out")
    assert current == 1
    assert [page.corrected for page in restored] == ["edit 2", "edit 0", "edit 1"]
    assert [page.original for page in restored] == ["ocr 2", "ocr 0", "ocr 1"]
    assert [page.page_id for page in restored] == [made[i].page_id for i in (2, 0, 1)]
    assert restored[0].image.read_bytes() == made[2].image.read_bytes()


def test_a_running_instance_is_never_offered_as_interrupted(tmp_path):
    root = tmp_path / "recovery"
    first, second = Checkpoint(root), Checkpoint(root)
    first.write(pages(tmp_path), 0)
    second.write(pages(tmp_path), 0)
    assert orphans(root) == []
    clean(root, now=first.path.stat().st_mtime + 10 * checkpoint.MAX_AGE_SECONDS)
    assert first.path.is_file() and second.path.is_file()
    abandoned = abandon(first)
    assert [orphan.path for orphan in orphans(root)] == [abandoned]
    second.close()
    assert not second.path.exists() and not second.path.with_suffix(".lock").exists()


def test_a_normal_close_leaves_nothing_and_ignores_a_late_write(tmp_path):
    root = tmp_path / "recovery"
    owner = Checkpoint(root)
    owner.write(pages(tmp_path), 0)
    owner.close()
    owner.write(pages(tmp_path), 0)
    owner.close()
    assert list(root.iterdir()) == []


def test_a_failed_write_keeps_the_previous_checkpoint_whole(tmp_path, monkeypatch):
    root = tmp_path / "recovery"
    owner = Checkpoint(root)
    made = pages(tmp_path)
    owner.write(made, 0)
    before = owner.path.read_bytes()
    made[0].corrected = "newer edit"

    def disk_full(source, target):
        Path(source).unlink()
        raise OSError(28, "No space left on device")

    monkeypatch.setattr("quill.core.atomic_io.os.replace", disk_full)
    with pytest.raises(CheckpointError, match="could not be saved"):
        owner.write(made, 0)
    assert owner.path.read_bytes() == before
    assert sorted(entry.suffix for entry in root.iterdir()) == [".lock", ".qscan"]
    owner.close()


def test_a_session_over_the_bound_is_refused_before_anything_is_written(tmp_path, monkeypatch):
    monkeypatch.setattr(checkpoint, "MAX_CHECKPOINT", 10)
    owner = Checkpoint(tmp_path / "recovery")
    with pytest.raises(CheckpointTooLargeError):
        owner.write(pages(tmp_path), 0)
    assert not owner.path.exists()
    owner.close()


@pytest.mark.parametrize(
    "damage",
    [
        lambda path: path.write_bytes(b""),
        lambda path: path.write_bytes(b"not a session " * 40),
        lambda path: path.write_bytes(path.read_bytes()[: path.stat().st_size // 2]),
    ],
)
def test_a_damaged_checkpoint_is_refused_and_can_be_discarded(tmp_path, damage):
    root = tmp_path / "recovery"
    owner = Checkpoint(root)
    owner.write(pages(tmp_path), 0)
    path = abandon(owner)
    damage(path)
    target = tmp_path / "out"
    target.mkdir()
    with pytest.raises(CheckpointError, match="damaged"):
        restore(path, target)
    discard(path)
    assert list(root.iterdir()) == []


def test_a_hostile_archive_cannot_write_outside_the_destination(tmp_path):
    root = tmp_path / "recovery"
    root.mkdir()
    hostile = root / ("a" * 32 + ".qscan")
    with zipfile.ZipFile(hostile, "w") as archive:
        archive.writestr("document.json", '{"version": 1, "current": 0, "pages": [{}]}')
        archive.writestr("../escaped.png", b"\x89PNG\r\n\x1a\n")
    target = tmp_path / "out"
    target.mkdir()
    with pytest.raises(CheckpointError):
        restore(hostile, target)
    assert not (tmp_path / "escaped.png").exists() and list(target.iterdir()) == []


def test_only_checkpoint_names_in_this_folder_are_considered(tmp_path):
    root = tmp_path / "recovery"
    root.mkdir()
    (root / "notes.qscan").write_bytes(b"x")
    (root / ("b" * 32 + ".txt")).write_bytes(b"x")
    (root / ("c" * 32 + ".qscan")).mkdir()
    other = tmp_path / "another-user" / "recovery"
    abandon_other = Checkpoint(other)
    abandon_other.write(pages(tmp_path), 0)
    abandon(abandon_other)
    assert orphans(root) == [] and orphans(tmp_path / "missing") == []
    assert len(orphans(other)) == 1


def test_the_folder_is_under_the_signed_in_persons_own_profile(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "first" / "AppData" / "Local"))
    first = checkpoint.checkpoint_root()
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "second" / "AppData" / "Local"))
    second = checkpoint.checkpoint_root()
    assert first != second
    assert first.is_relative_to(tmp_path / "first") and second.is_relative_to(tmp_path / "second")
    monkeypatch.delenv("LOCALAPPDATA")
    assert checkpoint.checkpoint_root().is_relative_to(Path.home())


def test_retention_drops_old_and_surplus_orphans_stale_locks_and_partials(tmp_path):
    root = tmp_path / "recovery"
    kept = []
    for age in range(checkpoint.MAX_KEPT + 2):
        owner = Checkpoint(root)
        owner.write(pages(tmp_path, 1), 0)
        path = abandon(owner)
        os.utime(path, (1_000_000 - age * 60, 1_000_000 - age * 60))
        kept.append(path)
    stale_lock = root / ("d" * 32 + ".lock")
    stale_lock.write_bytes(b"\0")
    partial = root / f".{'e' * 32}.{'f' * 12}.part.qscan"
    partial.write_bytes(b"half a write")
    clean(root, now=1_000_000)
    assert [orphan.path for orphan in orphans(root)] == kept[: checkpoint.MAX_KEPT]
    assert not stale_lock.exists() and not partial.exists()
    clean(root, now=1_000_000 + checkpoint.MAX_AGE_SECONDS + 1)
    assert orphans(root) == []
    assert list(root.iterdir()) == []


CHILD = textwrap.dedent(
    """
    import sys, time
    from pathlib import Path
    from PIL import Image
    from quill.io.scanning import session
    from quill.io.scanning.checkpoint import Checkpoint
    from quill.io.scanning.document import ScanPage

    work, root, mode, ready = (
        Path(sys.argv[1]),
        Path(sys.argv[2]),
        sys.argv[3],
        Path(sys.argv[4]),
    )
    image = work / "fictional-child.png"
    Image.new("RGB", (5, 4), "white").save(image)
    page = ScanPage(image, original="child ocr", corrected="first edit")
    owner = Checkpoint(root)
    owner.write([page], 0)
    if mode == "autosave":
        # Stop in the middle of the next write: the temp file exists, the
        # checkpoint has not been replaced.
        real = session.ZipFile.write
        def stall(self, *args, **kwargs):
            real(self, *args, **kwargs)
            ready.write_text("ready", encoding="utf-8")
            time.sleep(60)
        session.ZipFile.write = stall
        page.corrected = "second edit"
        owner.write([page], 0)
    ready.write_text("ready", encoding="utf-8")
    time.sleep(60)
    """
)


@pytest.mark.parametrize("mode", ["acquisition", "autosave"])
def test_a_killed_process_leaves_the_last_whole_checkpoint(tmp_path, mode):
    root = tmp_path / "recovery"
    environment = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[3])}
    ready = tmp_path / "child-ready"
    child = subprocess.Popen(  # noqa: S603 - this interpreter, a script from this file
        [sys.executable, "-c", CHILD, str(tmp_path), str(root), mode, str(ready)],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=environment,
    )
    try:
        deadline = time.monotonic() + 20
        while not ready.exists() and child.poll() is None and time.monotonic() < deadline:
            time.sleep(0.05)
        assert ready.exists(), f"checkpoint child exited with {child.poll()}"
        assert orphans(root) == [], "a running instance must not be offered"
    finally:
        child.kill()
        child.wait()
    [orphan] = orphans(root)
    (tmp_path / "out").mkdir()
    restored, current = restore(orphan.path, tmp_path / "out")
    assert current == 0 and [page.corrected for page in restored] == ["first edit"]
    assert restored[0].original == "child ocr"
    clean(root)
    assert sorted(entry.suffix for entry in root.iterdir()) == [".lock", ".qscan"]
    discard(orphan.path)
    assert list(root.iterdir()) == []
