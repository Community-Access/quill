"""The release-channel workflows, checked without running them.

``dev-builds.yml`` and ``promote-release.yml`` had never run (2026-10-15), and
the first real run should not be how a typo or a missing secret is found. CI's
``workflow-lint`` job runs actionlint over them; this pins what actionlint
cannot know:

* they name only the secrets and the Environment the owner sets up
  (docs/release/RELEASE.md);
* no ``${{ }}`` value is pasted into a script -- inputs, versions and SHAs
  reach the shell through ``env:``;
* every Dev build job builds and labels the one commit ``decide`` chose, so
  "has main changed since the last Dev build?" compares like with like;
* Stable promotion waits for the ``stable-promotion`` Environment's approval;
* neither runs in a fork.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

REPO = Path(__file__).resolve().parents[3]
WORKFLOWS = REPO / ".github" / "workflows"


def test_pausing_update_offers_uses_only_the_protected_signing_job() -> None:
    workflow = _load("release-feeds.yml")
    assert workflow["env"]["PAUSE_APP"] == "${{ inputs.pause_app }}"
    assert "environment" not in workflow["jobs"]["preflight"]
    signing = workflow["jobs"]["sign"]
    assert signing["environment"] == "release-feed-signing"
    step = next(
        s for s in signing["steps"] if s.get("name", "").startswith("Withdraw update offers")
    )
    assert step["if"] == "${{ inputs.pause_app != '' }}"
    assert step["env"]["QUILL_FEED_SIGNING_KEY"] == "${{ secrets.QUILL_FEED_SIGNING_KEY }}"
    assert 'os.environ["PAUSE_APP"]' in step["run"]
    assert "revoke(feed, release.version" in step["run"]
    assert "${{" not in step["run"]
    assert "QUILL_FEED_SIGNING_KEY" not in str(workflow["jobs"]["preflight"])


#: The secrets these workflows may name: Cast's Podcast Index and Radio's
#: last.fm credentials, plus
#: the feed seed in protected signing jobs. No personal token: Dev builds are
#: published to this repository with the workflow's own token.
ALLOWED_SECRETS = {
    "QUILL_FEED_SIGNING_KEY",
    "QUILL_LASTFM_API_KEY",
    "QUILL_LASTFM_SHARED_SECRET",
    "QUILL_PODCAST_INDEX_KEY",
    "QUILL_PODCAST_INDEX_SECRET",
}


def _load(name: str) -> dict:
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


def _steps(workflow: dict):
    for job_name, job in workflow["jobs"].items():
        for step in job.get("steps", []):
            yield job_name, step


@pytest.mark.parametrize(
    "name",
    [
        "dev-builds.yml",
        "promote-release.yml",
        "release-feeds.yml",
        "release-feed-batch.yml",
        "github-pages.yml",
    ],
)
def test_only_the_expected_secrets_are_named(name: str) -> None:
    text = (WORKFLOWS / name).read_text(encoding="utf-8")
    named = set(re.findall(r"secrets\.([A-Z0-9_]+)", text))
    assert named <= ALLOWED_SECRETS, named - ALLOWED_SECRETS
    assert "AZURE" not in text


@pytest.mark.parametrize(
    "name",
    [
        "dev-builds.yml",
        "promote-release.yml",
        "release-feeds.yml",
        "release-feed-batch.yml",
        "github-pages.yml",
    ],
)
def test_no_expression_is_pasted_into_a_script(name: str) -> None:
    for job_name, step in _steps(_load(name)):
        script = step.get("run", "")
        assert "${{" not in script, f"{name} {job_name}: {step.get('name', '')}"


@pytest.mark.parametrize(
    "name",
    ["dev-builds.yml", "promote-release.yml", "release-feeds.yml", "release-feed-batch.yml"],
)
def test_it_never_runs_in_a_fork(name: str) -> None:
    workflow = _load(name)
    first = next(iter(workflow["jobs"].values()))
    assert "github.repository == 'Community-Access/quill'" in first.get("if", "")


def test_every_feed_signing_job_waits_for_owner_approval() -> None:
    expected = {
        "release-feeds.yml": {("sign", "release-feed-signing")},
        "promote-release.yml": {
            ("promote-beta", "release-feed-signing"),
            ("promote-stable", "stable-promotion"),
        },
        "release-feed-batch.yml": {("promote", "release-feed-signing")},
        "windows-release.yml": {("release", "release-feed-signing")},
        "github-pages.yml": {("sign-catalogue", "release-feed-signing")},
        "picks-build.yml": {("sign", "release-feed-signing")},
    }
    found: dict[str, set[tuple[str, str]]] = {}
    for name, jobs in expected.items():
        workflow = _load(name)
        for job_name, environment in jobs:
            job = workflow["jobs"][job_name]
            assert job.get("environment") == environment
            uses_secret = any(
                "QUILL_FEED_SIGNING_KEY" in str(step.get("env", {}))
                for step in job.get("steps", [])
            )
            assert uses_secret, f"{name} {job_name} does not use its protected seed"
            found.setdefault(name, set()).add((job_name, environment))
    assert found == expected


def test_no_other_workflow_can_receive_the_feed_seed() -> None:
    allowed = {
        "release-feeds.yml",
        "release-feed-batch.yml",
        "promote-release.yml",
        "windows-release.yml",
        "github-pages.yml",
        "picks-build.yml",
    }
    named = {
        path.name
        for path in WORKFLOWS.glob("*.yml")
        if "secrets.QUILL_FEED_SIGNING_KEY" in path.read_text(encoding="utf-8")
    }
    assert named == allowed


def test_dev_builds_build_the_commit_decide_chose_and_record_it() -> None:
    workflow = _load("dev-builds.yml")
    jobs = workflow["jobs"]
    assert jobs["decide"]["outputs"]["sha"] == "${{ steps.head.outputs.sha }}"
    checkout = next(s for s in jobs["build"]["steps"] if "checkout" in s.get("uses", ""))
    assert checkout["with"]["ref"] == "${{ needs.decide.outputs.sha }}"
    # The commit each build came from is written into the release notes, once, by
    # the job that runs after every upload.
    finalize = jobs["finalize"]
    record = next(s for s in finalize["steps"] if s.get("name", "").startswith("Record"))
    assert record["env"]["SHA"] == "${{ needs.decide.outputs.sha }}"
    assert "scripts/dev_release_finalize.py" in record["run"] and '"$SHA"' in record["run"]
    assert set(finalize["needs"]) == {"decide", "publish"}
    assert "always()" in finalize["if"] and "needs.decide.outputs.build" in finalize["if"]


def test_dev_builds_are_files_in_one_rolling_release_of_this_repository() -> None:
    """One release, so one place on the page installed Radio 3.0.4 and Lite 1.1.2 read."""
    workflow = _load("dev-builds.yml")
    text = str(workflow)
    assert "quillville-dev-builds" not in text and "DEV_BUILDS_TOKEN" not in text
    assert "DEV_REPO" not in text
    upload = next(
        s for s in workflow["jobs"]["publish"]["steps"] if s.get("name", "").startswith("Upload")
    )
    assert "gh release upload dev-builds" in upload["run"]
    assert '"$GITHUB_REPOSITORY"' in upload["run"] and "--clobber" in upload["run"]
    # No build is a release of its own: that is the thing that would push the
    # Stable releases off the first page.
    assert "gh release create" not in upload["run"]
    assert upload["env"]["GH_TOKEN"] == "${{ github.token }}"


def test_dev_builds_use_only_the_workflows_own_token_and_write_only_where_needed() -> None:
    workflow = _load("dev-builds.yml")
    assert workflow["permissions"] == {"contents": "read"}
    jobs = workflow["jobs"]
    assert "permissions" not in jobs["build"]  # compiling needs no write access
    for name in ("decide", "publish", "finalize"):
        assert jobs[name]["permissions"] == {"contents": "write"}, name
    for name, job in jobs.items():
        for step in job["steps"]:
            token = str(step.get("env", {}).get("GH_TOKEN", ""))
            assert token in ("", "${{ github.token }}"), (name, step.get("name"))
    ensure = next(s for s in jobs["decide"]["steps"] if "exists" in s.get("name", ""))
    assert "--ensure" in ensure["run"]  # made once, before eleven uploads race to make it
    names = [s.get("name", "") for s in jobs["decide"]["steps"]]
    assert names.index(ensure["name"]) < names.index("Decide whether today's Dev build runs")


def test_only_radio_is_asked_to_skip_its_catalog() -> None:
    """-SkipCatalog is a switch only Quill Radio's build_release.ps1 declares."""
    build = next(
        s
        for s in _load("dev-builds.yml")["jobs"]["build"]["steps"]
        if s.get("name", "").startswith("Build a sibling")
    )
    assert "$env:APP -eq 'radio'" in build["run"]
    call = next(line for line in build["run"].splitlines() if "build_release.ps1" in line)
    assert "-SkipCatalog" not in call and "@extra" in call
    for app in ("quilllite", "cast"):
        script = (REPO / "standalone" / app / "scripts" / "build_release.ps1").read_text("utf-8")
        assert "$DevVersion" in script and "$SkipPublishedCheck" in script


def test_stable_promotion_waits_for_the_owners_approval() -> None:
    jobs = _load("promote-release.yml")["jobs"]
    assert jobs["promote-stable"]["environment"] == "stable-promotion"
    assert "environment" not in jobs["checks"]
    for job in jobs.values():
        checkout = next(step for step in job["steps"] if "checkout" in step.get("uses", ""))
        assert checkout["with"]["ref"] == "main"
    for job in ("promote-beta", "promote-stable"):
        assert jobs[job]["needs"] == "checks"
        run = "\n".join(s.get("run", "") for s in jobs[job]["steps"])
        assert "--no-sign" not in run
        assert "scripts/feed_tool.py verify" in run
        assert "docs/release/promotions.log" in run


def test_existing_release_listing_is_public_checked_and_protected() -> None:
    workflow = _load("release-feeds.yml")
    assert workflow["env"]["LIST_APP"] == "${{ inputs.list_app }}"
    assert workflow["env"]["LIST_VERSION"] == "${{ inputs.list_version }}"
    jobs = workflow["jobs"]
    assert "environment" not in jobs["preflight"]
    assert jobs["sign"]["needs"] == "preflight"
    assert jobs["sign"]["environment"] == "release-feed-signing"
    for job_name in ("preflight", "sign"):
        step = next(
            step
            for step in jobs[job_name]["steps"]
            if "scripts/publish_release.py" in step.get("run", "")
        )
        assert step["if"] == "${{ inputs.list_version != '' }}"
        run = step["run"]
        assert run.index("grep -qx false") < run.index("scripts/publish_release.py")
        assert '--app "$LIST_APP" --version "$LIST_VERSION"' in run
        assert "--existing" in run and "--channel beta" in run
        assert "--keep-superseded" in run and "--no-sign" not in run
        assert ("--dry-run" in run) == (job_name == "preflight")
    assert "QUILL_FEED_SIGNING_KEY" not in str(jobs["preflight"])


def test_feed_bootstrap_is_main_only_and_verifies_before_opening_a_pr() -> None:
    workflow = _load("release-feeds.yml")
    preflight = workflow["jobs"]["preflight"]
    assert "github.ref == 'refs/heads/main'" in preflight["if"]
    checkout = next(s for s in preflight["steps"] if "checkout" in s.get("uses", ""))
    assert checkout["with"]["ref"] == "main"
    sign = workflow["jobs"]["sign"]
    names = [step.get("name", "") for step in sign["steps"]]
    assert names.index("Verify every feed and the signed index") < names.index(
        "Open the signed feed pull request"
    )
    assert "bootstrap_release_feeds.py" in "\n".join(step.get("run", "") for step in sign["steps"])
    pr_step = next(
        step for step in sign["steps"] if step.get("name") == "Open the signed feed pull request"
    )
    assert "git status --porcelain -- docs/site/updates/v2" in pr_step["run"]


def test_feed_signing_signs_and_verifies_the_community_libraries() -> None:
    # Inkwell refuses a community library its .sig does not verify, so the
    # libraries are signed before the verify step, verified there, and carried
    # into the signed pull request (scripts/sign_community_libraries.py).
    workflow = _load("release-feeds.yml")
    assert workflow[True]["workflow_dispatch"]["inputs"]["sign_libraries"]["type"] == "boolean"
    steps = workflow["jobs"]["sign"]["steps"]
    names = [step.get("name", "") for step in steps]
    sign_at = next(i for i, n in enumerate(names) if n.startswith("Sign Inkwell's community"))
    verify_at = names.index("Verify every feed and the signed index")
    pr_at = names.index("Open the signed feed pull request")
    assert sign_at < verify_at < pr_at
    sign_step = steps[sign_at]
    assert sign_step["env"]["QUILL_FEED_SIGNING_KEY"] == "${{ secrets.QUILL_FEED_SIGNING_KEY }}"
    assert sign_step["env"]["SIGN_LIBRARIES"] == "${{ inputs.sign_libraries }}"
    assert "python scripts/sign_community_libraries.py" in sign_step["run"]
    assert "sign_community_libraries.py --verify --require" in steps[verify_at]["run"]
    assert "QUILL_FEED_SIGNING_KEY" not in str(steps[verify_at])
    assert "docs/site/libraries" in steps[pr_at]["run"]
    assert "git add docs/site/libraries" in steps[pr_at]["run"]


def test_batch_promotion_has_one_unprotected_preflight_and_one_signed_pr() -> None:
    workflow = _load("release-feed-batch.yml")
    preflight = workflow["jobs"]["preflight"]
    promote = workflow["jobs"]["promote"]
    assert "environment" not in preflight
    assert "QUILL_FEED_SIGNING_KEY" not in str(preflight)
    assert preflight["env"]["SOURCE_SHA"] == "${{ inputs.sha }}"
    assert preflight["env"]["SKIP_SOAK"] == "${{ inputs.skip_soak }}"
    assert "--dry-run" in "\n".join(step.get("run", "") for step in preflight["steps"])
    assert promote["environment"] == "release-feed-signing"
    assert promote["needs"] == "preflight"
    batch_step = next(
        step
        for step in promote["steps"]
        if step.get("name") == "List and promote every Dev app, sequentially"
    )
    assert batch_step["env"]["GH_TOKEN"] == "${{ github.token }}"
    runs = [step.get("run", "") for step in promote["steps"]]
    assert all("QUILL_FEED_SIGNING_KEY" not in run for run in runs)
    assert "--key-file" not in "\n".join(runs)
    assert "QUILL_FEED_KEY_FILE" not in str(workflow)
    assert sum("gh pr create" in run for run in runs) == 1
    names = [step.get("name", "") for step in promote["steps"]]
    assert names.index("Verify every signed feed and the signed index") < names.index(
        "Open one signed batch-feed pull request"
    )
    pr_run = runs[names.index("Open one signed batch-feed pull request")]
    assert "docs/site/updates/v2 docs/release/promotions.log" in pr_run
    assert "git add" in pr_run
    artifacts = [
        step
        for step in workflow["jobs"].values()
        for step in step["steps"]
        if "upload-artifact" in step.get("uses", "")
    ]
    assert len(artifacts) == 2
    assert {artifact["with"]["name"] for artifact in artifacts} == {"release-feed-batch-audit"}
    assert any("inputs.dry_run" in str(step.get("if")) for step in preflight["steps"])


def test_the_promotion_log_path_is_the_one_the_script_writes() -> None:
    source = (REPO / "quill" / "tools" / "release_feed.py").read_text(encoding="utf-8")
    assert 'root / "docs" / "release" / "promotions.log"' in source


def test_the_site_deploy_publishes_only_a_signed_quillville_catalogue() -> None:
    """Owner decision Q12 (2026-12-23): sign the catalogue on every site deploy.

    The unprotected job checks that the committed catalogue says what the signs
    say and whether it is signed; only the protected job, on main in this
    repository, receives the seed, and only to sign; the deploy refuses a
    catalogue that does not verify against the key every QuillVille carries.
    """
    jobs = _load("github-pages.yml")["jobs"]
    check, sign, deploy = jobs["catalogue"], jobs["sign-catalogue"], jobs["deploy"]
    assert "environment" not in check
    assert "QUILL_FEED_SIGNING_KEY" not in str(check) + str(deploy)
    check_runs = " ".join(step.get("run", "") for step in check["steps"])
    assert "build_quillville_catalog.py --check" in check_runs
    assert "build_quillville_catalog.py --verify" in check_runs
    assert sign["environment"] == "release-feed-signing"
    assert sign["needs"] == "catalogue"
    assert "needs.catalogue.outputs.signed != 'true'" in sign["if"]
    assert "github.repository == 'Community-Access/quill'" in sign["if"]
    assert "github.ref == 'refs/heads/main'" in sign["if"]
    assert sign["permissions"] == {"contents": "read"}
    keyed = [s for s in sign["steps"] if "QUILL_FEED_SIGNING_KEY" in str(s.get("env", {}))]
    assert len(keyed) == 1
    assert keyed[0]["env"]["QUILL_FEED_SIGNING_KEY"] == "${{ secrets.QUILL_FEED_SIGNING_KEY }}"
    names = [step.get("name", "") for step in sign["steps"]]
    assert names.index("Sign the QuillVille catalogue") < names.index(
        "Verify it against the public key QuillVille carries"
    )
    assert set(deploy["needs"]) == {"catalogue", "sign-catalogue"}
    deploy_runs = [step.get("run", "") for step in deploy["steps"]]
    publish = next(i for i, run in enumerate(deploy_runs) if "--require-signed" in run)
    uses = [step.get("uses", "") for step in deploy["steps"]]
    upload = next(i for i, action in enumerate(uses) if "upload-pages-artifact" in action)
    assert publish < upload
    assert "site-root/updates/quillville-catalog-v1.json" in deploy_runs[publish]


@pytest.mark.parametrize(
    ("name", "job"),
    [
        ("release-feeds.yml", "sign"),
        ("promote-release.yml", "promote-beta"),
        ("promote-release.yml", "promote-stable"),
        ("release-feed-batch.yml", "promote"),
    ],
)
def test_every_feed_pull_request_relights_and_signs_the_catalogue(name: str, job: str) -> None:
    """A feed change can light or darken a house, so the PR carries the new signs."""
    steps = _load(name)["jobs"][job]["steps"]
    names = [step.get("name", "") for step in steps]
    relight = names.index("Relight QuillVille from the signed feeds and sign its catalogue")
    pull_request = next(i for i, step in enumerate(steps) if "gh pr create" in step.get("run", ""))
    assert relight < pull_request
    assert "--require-signed" in steps[relight]["run"]
    assert "QUILL_FEED_SIGNING_KEY" in str(steps[relight].get("env", {}))
    for path in (
        "docs/site/updates/quillville-catalog-v1.json",
        "quill/core/quillville/signs.json",
    ):
        assert path in steps[pull_request]["run"]
