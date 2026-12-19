"""Which commits in a sync folder this device may trust (review #4392).

Anyone who can write to the sync folder could swap or replay manifest entries:
they could not read anything, but an older or different blob could stand in
for the right one, and a tombstone could be slipped into a commit. Every
commit this build writes carries a MAC over its whole manifest -- entity ids,
blob hashes, wrapped keys, tombstones, parent and time -- under a key derived
from the vault key, so only a device that knows the recovery phrase can write
one that verifies.

Folders written before the MAC existed must still sync, so an unsigned commit
is accepted until the folder is *upgraded*: once this device has written or
verified a signed commit (remembered locally, so deleting files in the folder
cannot undo it), or a signed commit is in the folder, an unsigned commit is
accepted only when a verified commit vouches for it as an ancestor -- that is,
it is history from before the upgrade. Anything else is refused and said.
"""

from __future__ import annotations

from pathlib import Path

from quill.core.storage import write_bytes_atomic
from quill.core.sync import crypto
from quill.core.sync.protocol import Commit
from quill.core.sync.transports import Transport

_MARKER = "authenticated"


def sign(vault: crypto.VaultKey, commit: Commit) -> None:
    """Set *commit*'s MAC over everything else in it."""
    commit.mac = crypto.manifest_mac(vault, commit.signed_payload())


def verifies(vault: crypto.VaultKey, commit: Commit, commit_id: str) -> bool:
    """True when *commit* is signed by this vault and is the commit it is filed as.

    The id check stops a genuine commit copied under a new name from being
    applied twice.
    """
    return (
        bool(commit.mac)
        and commit.commit_id == commit_id
        and crypto.verify_manifest_mac(vault, commit.signed_payload(), commit.mac)
    )


def vouched_ancestors(transport: Transport, verified: set[str], new_ids: set[str]) -> set[str]:
    """New commits that a verified commit names as an ancestor."""
    out: set[str] = set()
    stack: list[str] = []
    for cid in verified:
        commit = transport.read_commit(cid)
        if commit is not None and commit.parent:
            stack.append(commit.parent)
    while stack:
        cid = stack.pop()
        if cid in out or cid not in new_ids or cid in verified:
            continue
        out.add(cid)
        commit = transport.read_commit(cid)
        if commit is not None and commit.parent:
            stack.append(commit.parent)
    return out


def is_upgraded(data_dir: Path) -> bool:
    return (data_dir / "sync" / _MARKER).exists()


def mark_upgraded(data_dir: Path) -> None:
    path = data_dir / "sync" / _MARKER
    if not path.exists():
        write_bytes_atomic(path, b"manifest-mac v1\n")


def refused_sentence(count: int) -> str:
    """What to say when commits were refused; spoken and brailled by the caller."""
    changes = "1 change" if count == 1 else f"{count} changes"
    return (
        f"{changes} in the sync folder could not be verified and "
        f"{'was' if count == 1 else 'were'} not applied. If another device runs an "
        "older version, update it; otherwise the folder may have been altered."
    )
