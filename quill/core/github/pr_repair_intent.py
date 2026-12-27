"""Read-only readiness for a separate, supervised repair of a watched PR.

The live Workbench owns selection and consent. It passes a fresh exact failure
observation; this adapter never reads GitHub, fetches, writes, creates a
worktree, invokes an agent, or makes an approval. It returns a reviewed local
intention to revalidate before any later explicit worktree action.
"""

from __future__ import annotations

import os
import re
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core.error_codes import CodedError
from quill.core.git_worktree import list_worktrees
from quill.core.github.local_repo import named_github_remotes, parse_github_remote_url
from quill.core.github.merge_readiness import Readiness
from quill.core.github.pull_request_watch import (
    FailureOffer,
    PullWatchTarget,
    repair_offer_is_current,
)
from quill.core.local_git import list_local_branches
from quill.core.vault.sync import Runner

_HEAD = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
_REMOTE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\Z")
_MAX_ENTRIES = 20_000
_MAX_LIST_BYTES = 4 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class LocalRepairIntent:
    """Exact review data, not a worktree or a permit to create one."""

    target: PullWatchTarget
    head: str
    failed_ids: tuple[str, ...]
    root: Path
    common_dir: Path
    source_head: str
    root_identity: tuple[int, int]
    common_identity: tuple[int, int]
    parent_identity: tuple[int, int]
    remotes: tuple[str, ...]
    destination: Path
    branch: str

    @property
    def can_execute(self) -> bool:
        return False


def _offline(runner: Runner) -> Runner:
    # Do not let inherited GIT_DIR, config overrides, credential helpers,
    # replace refs, lazy fetch or optional index locks redirect an inspection.
    # The empty protocol allowlist defeats even repository-local overrides.
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
    env.update(
        GIT_ALLOW_PROTOCOL="",
        GIT_NO_LAZY_FETCH="1",
        GIT_NO_REPLACE_OBJECTS="1",
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_OPTIONAL_LOCKS="0",
        GIT_TERMINAL_PROMPT="0",
    )

    def run(args: Sequence[str], **kwargs: Any) -> object:
        return runner(
            ["git", "-c", "protocol.allow=never", *args[1:]],
            **kwargs,
            env=env.copy(),
        )

    return run


def _read(runner: Runner, root: Path, *args: str, data: str | None = None) -> str:
    try:
        result = runner(["git", *args], cwd=str(root), timeout_seconds=30.0, input=data)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        raise ValueError("Local Git inspection could not finish.") from exc
    if getattr(result, "returncode", 1) != 0:
        raise ValueError("Local Git could not verify the requested object or repository.")
    output = getattr(result, "stdout", None)
    if not isinstance(output, str) or len(output.encode("utf-8")) > _MAX_LIST_BYTES:
        raise ValueError("Local Git inspection output is missing or too large.")
    return output


def _identity(folder: Path) -> tuple[int, int]:
    info = folder.stat()
    if not folder.is_dir() or not info.st_ino or folder.resolve(strict=True) != folder:
        raise ValueError("Choose an exact local repository folder, not a link.")
    return info.st_dev, info.st_ino


def _matching_remotes(runner: Runner, root: Path, target: PullWatchTarget) -> tuple[str, ...]:
    matches = []
    for name, repository in named_github_remotes(root):
        if repository.casefold() != target.repository.casefold() or not _REMOTE.fullmatch(name):
            continue
        # get-url applies local aliases. Do not trust a configured github.com
        # string if a URL rewrite actually points to another repository.
        urls = _read(runner, root, "remote", "get-url", "--all", name).splitlines()
        if urls and all(
            parse_github_remote_url(url).casefold() == target.repository.casefold() for url in urls
        ):
            matches.append(name)
    if not matches:
        raise ValueError("This local checkout does not match the watched repository.")
    return tuple(sorted(set(matches)))


def _verify_local_tree(runner: Runner, root: Path, head: str) -> None:
    # A missing hex-looking ref, a replacement, or a tag dereference is not
    # the accepted full commit. Every tree/blob needed for a nonrecursive
    # checkout must also exist locally; no lazy fetch is permitted.
    if (
        _read(runner, root, "rev-parse", "--verify", "--end-of-options", head).strip() != head
        or _read(runner, root, "cat-file", "-t", head).strip() != "commit"
    ):
        raise ValueError("The exact watched commit is not a local commit object.")
    tree = _read(
        runner, root, "rev-parse", "--verify", "--end-of-options", head + "^{tree}"
    ).strip()
    if not _HEAD.fullmatch(tree):
        raise ValueError("The watched commit has no verified root tree.")
    entries = _read(runner, root, "ls-tree", "-r", "-t", "--full-tree", "-z", head).split("\0")
    if len(entries) > _MAX_ENTRIES + 1:
        raise ValueError("This tree is too large for local repair readiness.")
    expected = {tree: "tree"}
    for row in entries:
        if not row:
            continue
        meta, sep, _path = row.partition("\t")
        fields = meta.split()
        if not sep or len(fields) != 3:
            raise ValueError("Local Git returned a malformed tree inventory.")
        mode, kind, oid = fields
        if mode == "160000":
            raise ValueError("A submodule requires separate review before preparing a repair.")
        if kind not in ("tree", "blob") or not _HEAD.fullmatch(oid):
            raise ValueError("Local Git returned an unsupported tree entry.")
        expected[oid] = kind
    actual = _read(
        runner,
        root,
        "cat-file",
        "--batch-check=%(objectname) %(objecttype)",
        data="".join(f"{oid}\n" for oid in expected),
    ).splitlines()
    if actual != [f"{oid} {kind}" for oid, kind in expected.items()]:
        raise ValueError("Some required tree or file objects are not available locally.")


def prepare_local_repair(
    offer: FailureOffer,
    target: PullWatchTarget,
    ready: Readiness,
    runner: Runner,
    *,
    root: Path,
    destination: Path,
    explicitly_selected: bool,
    authorized: bool,
) -> LocalRepairIntent:
    """Inspect the exact reviewed PR head and proposed new sibling; create nothing."""
    if (
        not authorized
        or target.account == "anonymous"
        or not repair_offer_is_current(
            offer, target, ready, explicitly_selected=explicitly_selected
        )
        or not _HEAD.fullmatch(offer.head)
        or len(set(offer.failed_ids)) != len(offer.failed_ids)
        or ready.check_rollup_state not in ("FAILURE", "ERROR")
        or any(check.state not in ("passed", "failed") for check in ready.checks)
    ):
        raise ValueError("Refresh and explicitly select the exact watched failed pull request.")
    if not root.is_absolute() or not destination.is_absolute():
        raise ValueError("Choose absolute local folders.")
    root_id = _identity(root)
    parent = root.parent
    parent_id = _identity(parent)
    if destination.parent != parent or destination == root or destination.resolve() != destination:
        raise ValueError("Choose a new sibling folder outside the original checkout.")
    try:
        destination.lstat()
    except FileNotFoundError:
        pass
    else:
        raise ValueError("Choose a new folder that does not exist, even if it is empty.")
    local = _offline(runner)
    if Path(_read(local, root, "rev-parse", "--show-toplevel").strip()).resolve() != root:
        raise ValueError("Choose the root of the original checkout.")
    common = Path(
        _read(local, root, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    )
    common_id = _identity(common)
    remotes = _matching_remotes(local, root, target)
    source_head = _read(local, root, "rev-parse", "--verify", "HEAD").strip()
    if not _HEAD.fullmatch(source_head):
        raise ValueError("The source checkout has no verified current commit.")
    _verify_local_tree(local, root, offer.head)
    branch = f"quill-repair-pr-{target.number}-{offer.head[:12]}"
    try:
        branches = list_local_branches(str(root), runner=local)
        worktrees = list_worktrees(local, str(root))
    except (CodedError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
        raise ValueError("Could not verify local branches and worktrees.") from exc
    if not worktrees.ok or not worktrees.worktrees:
        raise ValueError("Could not verify the existing worktrees.")
    if any(item.name.casefold() == branch.casefold() for item in branches):
        raise ValueError("The proposed repair branch already exists.")
    for item in worktrees.worktrees:
        location = Path(item.path)
        if not location.is_absolute():
            raise ValueError("An existing worktree path could not be verified.")
        if destination.is_relative_to(location.resolve()) or location.resolve().is_relative_to(
            destination
        ):
            raise ValueError("The proposed folder overlaps an existing worktree.")
    # Refuse a checkout or destination redirected during this inspection.
    if (
        _identity(root) != root_id
        or _identity(common) != common_id
        or _identity(parent) != parent_id
        or _read(local, root, "rev-parse", "--verify", "HEAD").strip() != source_head
        or _matching_remotes(local, root, target) != remotes
        or destination.resolve() != destination
        or os.path.lexists(destination)
    ):
        raise ValueError("The local repair context changed during inspection.")
    return LocalRepairIntent(
        target,
        offer.head,
        offer.failed_ids,
        root,
        common,
        source_head,
        root_id,
        common_id,
        parent_id,
        remotes,
        destination,
        branch,
    )


def repair_intent_is_current(
    intent: LocalRepairIntent,
    offer: FailureOffer,
    target: PullWatchTarget,
    ready: Readiness,
    runner: Runner,
    *,
    explicitly_selected: bool,
    authorized: bool,
) -> bool:
    """Fresh local and PR evidence must match every part of the reviewed intention."""
    try:
        return intent == prepare_local_repair(
            offer,
            target,
            ready,
            runner,
            root=intent.root,
            destination=intent.destination,
            explicitly_selected=explicitly_selected,
            authorized=authorized,
        )
    except (CodedError, OSError, ValueError, RuntimeError):
        return False
