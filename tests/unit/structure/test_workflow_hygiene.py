"""Static guards over the workflow YAML (family #3850).

A hung job burns the six hour default and blocks a ``cancel-in-progress: false``
queue behind it; a workflow without ``permissions`` runs with a write-by-default
token it does not need; and a job that reads the feed signing key must sit
behind the environment whose reviewer approval is meant to gate it.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
import yaml

REPO = Path(__file__).resolve().parents[3]
WORKFLOWS = REPO / ".github" / "workflows"
FILES = sorted(WORKFLOWS.glob("*.yml"))


def _load(path: Path) -> dict[Any, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _jobs() -> list[tuple[Path, str, dict[str, Any]]]:
    return [(p, n, j) for p in FILES for n, j in _load(p)["jobs"].items()]


JOBS = _jobs()


@pytest.mark.parametrize(("path", "name", "job"), JOBS, ids=[f"{p.name}:{n}" for p, n, _ in JOBS])
def test_every_job_has_a_timeout(path: Path, name: str, job: dict[str, Any]) -> None:
    if "uses" in job:  # a reusable-workflow call cannot set one
        return
    assert "timeout-minutes" in job, f"{path.name}:{name} has no timeout-minutes"


@pytest.mark.parametrize("path", FILES, ids=[p.name for p in FILES])
def test_every_workflow_declares_permissions(path: Path) -> None:
    workflow = _load(path)
    if "permissions" in workflow:
        return
    missing = [n for n, j in workflow["jobs"].items() if "permissions" not in j]
    assert not missing, f"{path.name}: no workflow permissions and jobs {missing} set none"


def test_jobs_reading_the_feed_signing_key_declare_the_environment() -> None:
    """Environment jobs can read repository secrets too, so this works whether
    the owner has moved QUILL_FEED_SIGNING_KEY into the environment yet or not;
    once they do, the approval gates it (#2508)."""
    seen = 0
    for path, name, job in JOBS:
        if "QUILL_FEED_SIGNING_KEY" in yaml.safe_dump(job):
            seen += 1
            environment = job.get("environment")
            if isinstance(environment, dict):
                environment = environment.get("name")
            assert environment in {"release-feed-signing", "stable-promotion"}, (
                f"{path.name}:{name} reads QUILL_FEED_SIGNING_KEY outside a protected environment"
            )
    assert seen >= 5


@pytest.mark.parametrize(
    "action",
    [
        "softprops/action-gh-release",
        "crazy-max/ghaction-github-labeler",
        "gitleaks/gitleaks-action",
    ],
)
def test_third_party_actions_are_pinned_to_a_commit(action: str) -> None:
    found = 0
    for path in FILES:
        text = path.read_text(encoding="utf-8")
        for ref in re.findall(rf"uses:\s*{re.escape(action)}@(\S+)", text):
            found += 1
            assert re.fullmatch(r"[0-9a-f]{40}", ref), f"{path.name}: {action}@{ref}"
    assert found


def test_nothing_drafts_a_quill_release_on_every_push() -> None:
    """It made an empty ``vX.Y.Z`` draft that old copies of QUILL would take for an update."""
    assert not (WORKFLOWS / "release-drafter.yml").exists()
    assert "release-drafter/release-drafter" not in "".join(
        path.read_text(encoding="utf-8") for path in FILES
    )


def test_the_dead_coverage_workflow_is_gone() -> None:
    assert not (WORKFLOWS / "family-coverage-measure.yml").exists()


def test_windows_release_never_pushes_the_feed_from_a_detached_head() -> None:
    text = (WORKFLOWS / "windows-release.yml").read_text(encoding="utf-8")
    assert "HEAD:main" not in text
    assert "gh pr create" in text


def test_release_workflows_share_a_group_and_macos_only_attaches() -> None:
    for name in ("windows-release.yml", "macos-release.yml"):
        job = _load(WORKFLOWS / name)["jobs"]["release"]
        assert job["concurrency"]["group"] == "release-${{ github.ref }}"
    mac = _load(WORKFLOWS / "macos-release.yml")["jobs"]["release"]
    step = next(s for s in mac["steps"] if "action-gh-release" in s.get("uses", ""))
    assert "name" not in step["with"]
    assert "body_path" not in step["with"]
    assert step["with"]["prerelease"] != "true"


def test_picks_build_reacts_to_unlabel_and_ignores_edits() -> None:
    workflow = _load(WORKFLOWS / "picks-build.yml")
    triggers = workflow.get("on", workflow.get(True))
    assert "edited" not in triggers["issues"]["types"]
    assert "startsWith(github.event.label.name, 'pick:')" in workflow["jobs"]["build"]["if"]
