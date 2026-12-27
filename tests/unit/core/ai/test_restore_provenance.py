"""Actual accepted ChangeSet receipt bytes; no new restore or execution path."""

from quill.core.ai.change_set import ChangeSet
from quill.core.ai.project import Project
from quill.core.ai.restore_provenance import FileReceipt, ReceiptChain, digest, matches_snapshot


def test_edit_create_delete_receipts_match_actual_bytes_and_chain(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    (root / "a.txt").write_bytes(b"old\r\n")
    (root / "remove.txt").write_bytes(b"remove")
    project = Project(root)
    changes = ChangeSet()
    changes.propose_edit("a.txt", "old\r\n", "new\n")
    changes.propose_create("made.txt", "made")
    changes.propose_delete("remove.txt", "remove")
    changes.accept_all()
    first = changes.apply(project.resolve, capture_provenance=True)
    assert first.ok and first.provenance is not None
    expected = {
        "a.txt": FileReceipt("a.txt", digest(b"old\r\n"), digest(b"new\r\n")),
        "made.txt": FileReceipt("made.txt", None, digest(b"made")),
        "remove.txt": FileReceipt("remove.txt", digest(b"remove"), None),
    }
    assert {r.path: r for r in first.provenance} == expected
    assert (root / "a.txt").read_bytes() == b"new\r\n"
    chain = ReceiptChain()
    chain.add(first.provenance)
    later = ChangeSet()
    later.propose_edit("a.txt", "new\r\n", "later\n")
    later.accept_all()
    second = later.apply(project.resolve, capture_provenance=True)
    chain.add(second.provenance)
    before = {"a.txt": digest(b"old\r\n"), "remove.txt": digest(b"remove")}
    after = {"a.txt": digest(b"later\r\n"), "made.txt": digest(b"made")}
    assert matches_snapshot(chain.receipts(), before, after)
    assert not matches_snapshot(chain.receipts(), before, {**after, "human.txt": digest(b"person")})
    assert not matches_snapshot(chain.receipts(), before, {**after, "a.txt": digest(b"changed")})


def test_failed_or_renamed_transaction_is_not_provenance(tmp_path, monkeypatch):
    from quill.core.ai import change_set

    root = tmp_path / "project"
    root.mkdir()
    path = root / "old.txt"
    path.write_bytes(b"old")
    project = Project(root)
    changes = ChangeSet()
    changes.propose_edit("old.txt", "old", "new")
    changes.accept_all()
    with monkeypatch.context() as m:

        def fail(*_args):
            raise OSError("synthetic replacement failure")

        m.setattr(change_set.os, "replace", fail)
        failed = changes.apply(project.resolve, capture_provenance=True)
    assert not failed.ok and failed.provenance is None and path.read_bytes() == b"old"
    rename = ChangeSet()
    rename.propose_rename("old.txt", "new.txt")
    rename.accept_all()
    applied = rename.apply(project.resolve, capture_provenance=True)
    assert applied.ok and applied.provenance is None and (root / "new.txt").read_bytes() == b"old"


def test_intervening_human_edit_breaks_actual_receipt_chain(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    path = root / "a.txt"
    path.write_bytes(b"old")
    project = Project(root)
    first = ChangeSet()
    first.propose_edit("a.txt", "old", "first")
    first.accept_all()
    chain = ReceiptChain()
    chain.add(first.apply(project.resolve, capture_provenance=True).provenance)
    path.write_bytes(b"human")
    second = ChangeSet()
    second.propose_edit("a.txt", "human", "second")
    second.accept_all()
    chain.add(second.apply(project.resolve, capture_provenance=True).provenance)
    assert chain.receipts() is None


def test_observation_error_leaves_successful_existing_transaction_unchanged(tmp_path, monkeypatch):
    from quill.core.ai import change_set

    root = tmp_path / "project"
    root.mkdir()
    path = root / "a.txt"
    path.write_bytes(b"before")
    changes = ChangeSet()
    changes.propose_edit("a.txt", "before", "after")
    changes.accept_all()

    def missing_receipt(_data):
        raise ValueError("synthetic receipt failure")

    monkeypatch.setattr(change_set, "digest", missing_receipt)
    report = changes.apply(Project(root).resolve, capture_provenance=True)
    assert report.ok and report.provenance is None
    assert path.read_bytes() == b"after" and not changes.pending
