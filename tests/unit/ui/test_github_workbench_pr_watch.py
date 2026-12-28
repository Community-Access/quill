"""Actual Workbench command routing and owner lifecycle, no network or display."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.core.github.item_actions import GITHUB_ACTIONS
from quill.core.github.items_provider import GitHubItem
from quill.core.github.navigation_state import account_key_for_token
from quill.ui import github_workbench_pr_watch as ui
from quill.ui.github_workbench_actions import GitHubWorkbenchActionsMixin

PREFIX = "github.workbench."
PULL = GitHubItem(42, "Test", "open", "https://github.com/owner/repo/pull/42", True)
REF = SimpleNamespace(instance="wrong/repo")
HEAD = "a" * 40


class Api:
    host = "github.com"
    local_key = account_key_for_token("fake-token")

    def __init__(self):
        self.reads = []
        self.head = HEAD

    def graphql(self, _query, variables):
        self.reads.append(dict(variables))
        return {
            "repository": {
                "pullRequest": {
                    "state": "OPEN",
                    "headRefOid": self.head,
                    "commits": {
                        "nodes": [
                            {
                                "commit": {
                                    "oid": self.head,
                                    "statusCheckRollup": {
                                        "state": "FAILURE",
                                        "contexts": {
                                            "nodes": [
                                                {
                                                    "__typename": "CheckRun",
                                                    "id": "test",
                                                    "name": "lint",
                                                    "status": "COMPLETED",
                                                    "conclusion": "FAILURE",
                                                }
                                            ],
                                            "totalCount": 1,
                                            "pageInfo": {"hasNextPage": False},
                                        },
                                    },
                                }
                            }
                        ]
                    },
                }
            }
        }

    def rest(self, *_args, **_kwargs):
        raise AssertionError("No log or write request")


class Window(GitHubWorkbenchActionsMixin):
    signed_in = True

    def __init__(self):
        self.items = SimpleNamespace(token="fake-token")
        self.api = Api()
        self.jobs = []
        self.said = []
        self.shown = []
        self.accept = True
        self.blocked = ""
        self.row = PULL
        self.frame = SimpleNamespace(
            selected_row=lambda: self.row,
            _run_background=lambda name, work, done, failed: self.jobs.append((work, done)),
        )

    def github_api(self):
        return self.api

    def watch_round_blocked(self):
        return self.blocked

    def _confirm(self, _title, _question):
        return self.accept

    def _say(self, text):
        self.said.append(text)

    def _show_text(self, title, text):
        self.shown.append((title, text))

    def finish(self):
        work, done = self.jobs.pop(0)
        done(work())


def test_registered_command_uses_exact_selected_row_and_opt_in(monkeypatch):
    monkeypatch.setattr(ui, "should_enable_safe_mode", lambda *_: False)
    window = Window()
    verbs = {row.command_id for row in GITHUB_ACTIONS.rows_for("pull_request")}
    for verb in ("watch_pull_request", "unwatch_pull_request", "review_watched_failures"):
        assert PREFIX + verb in verbs
    assert window.supports(PREFIX + "watch_pull_request")
    window.accept = False
    assert window.run_action(PREFIX + "watch_pull_request", REF, PULL)
    assert not window.jobs and not window.api.reads
    window.accept = True
    window.run_action(PREFIX + "watch_pull_request", REF, PULL)
    assert len(window.jobs) == 1
    window.run_pr_watch_round()
    assert len(window.jobs) == 1
    assert window.supports(PREFIX + "unwatch_pull_request")
    window.finish()
    assert window.api.reads == [{"o": "owner", "n": "repo", "i": 42}]
    assert "Checks finished; watch stopped" in window.said[-1]
    assert not window.supports(PREFIX + "unwatch_pull_request")
    assert window.supports(PREFIX + "review_watched_failures")
    assert not window.shown
    window.run_action(PREFIX + "review_watched_failures", REF, PULL)
    window.finish()
    assert "lint" in window.shown[-1][1] and HEAD in window.shown[-1][1]
    assert len(window.api.reads) == 2


def test_unwatch_and_close_invalidate_worker_before_network(monkeypatch):
    monkeypatch.setattr(ui, "should_enable_safe_mode", lambda *_: False)
    window = Window()
    window.run_action(PREFIX + "watch_pull_request", REF, PULL)
    window.run_action(PREFIX + "unwatch_pull_request", REF, PULL)
    window.finish()
    assert not window.api.reads
    assert window.said[-1].startswith("Stopped watching")
    window.run_action(PREFIX + "watch_pull_request", REF, PULL)
    window.stop_watch_timer()
    window.finish()
    assert not window.api.reads and not window._pr_watches()


def test_consent_account_and_head_change(monkeypatch):
    monkeypatch.setattr(ui, "should_enable_safe_mode", lambda *_: False)
    window = Window()
    window.run_action(PREFIX + "watch_pull_request", REF, PULL)
    window.blocked = "Consent revoked"
    window.finish()
    assert not window.api.reads and not window._pr_watches()
    window.blocked = ""
    window.run_action(PREFIX + "watch_pull_request", REF, PULL)
    window.items.token = "other-account"
    window.finish()
    assert not window.api.reads and not window._pr_watches()
    window.items.token = "fake-token"
    window.run_action(PREFIX + "watch_pull_request", REF, PULL)
    window.finish()
    window.api.head = "b" * 40
    window.run_action(PREFIX + "review_watched_failures", REF, PULL)
    window.finish()
    assert not window.shown and not window._pr_failure_offers()
    assert "evidence changed" in window.said[-1]


def test_explicit_selected_log_read_and_no_automatic_agent(monkeypatch):
    from quill.core.github import workflow_job_logs
    from quill.core.github.rest_transport import RestResponse

    monkeypatch.setattr(ui, "should_enable_safe_mode", lambda *_: False)
    window = Window()
    requests = []
    logs = []

    def rest(method, path, **kwargs):
        requests.append((method, path))
        assert method == "GET"
        if path.endswith("/check-runs"):
            assert kwargs == {"query": {"per_page": "100"}}
            return RestResponse(
                200,
                data={
                    "check_runs": [
                        {
                            "id": 9,
                            "node_id": "test",
                            "name": "lint",
                            "head_sha": HEAD,
                            "status": "completed",
                            "conclusion": "failure",
                        },
                        {
                            "id": 10,
                            "node_id": "other",
                            "name": "lint",
                            "head_sha": HEAD,
                            "status": "completed",
                            "conclusion": "failure",
                        },
                    ]
                },
            )
        assert path == "/repos/owner/repo/actions/jobs/9"
        return RestResponse(
            200,
            data={
                "id": 9,
                "run_id": 27,
                "head_sha": HEAD,
                "status": "completed",
                "conclusion": "failure",
                "check_run_url": "https://api.github.com/repos/owner/repo/check-runs/9",
            },
        )

    def log(token, repo, job, *, max_bytes):
        logs.append((token, repo, job, max_bytes))
        return "ghp_abcdefghijklmnopqrstuvwxyz1234567890\nTest failed: missing fixture"

    monkeypatch.setattr(window.api, "rest", rest)
    monkeypatch.setattr(workflow_job_logs, "fetch_job_log", log)
    window._choose = lambda *_: 0
    window.run_action(PREFIX + "watch_pull_request", REF, PULL)
    window.finish()
    assert not requests and not logs
    window.accept = False
    window.run_action(PREFIX + "inspect_watched_failure_log", REF, PULL)
    window.finish()
    assert not logs and not window.jobs
    window.accept = True
    window.run_action(PREFIX + "inspect_watched_failure_log", REF, PULL)
    window.finish()
    assert not logs and len(window.jobs) == 1
    window.finish()
    assert logs == [("fake-token", "owner/repo", 9, 64000)]
    assert "missing fixture" in window.shown[-1][1]
    assert "ghp_" not in window.shown[-1][1]
    assert "No agent started" in window.shown[-1][1]
    assert all("/actions/jobs/10" not in p for _m, p in requests)


def test_inspection_refuses_wrong_job_link_and_head_drift(monkeypatch):
    from quill.core.github import workflow_job_logs
    from quill.core.github.rest_transport import RestResponse

    monkeypatch.setattr(ui, "should_enable_safe_mode", lambda *_: False)
    window = Window()
    url = ["https://unrelated.example/repos/owner/repo/check-runs/9"]
    log_calls = []
    monkeypatch.setattr(workflow_job_logs, "fetch_job_log", lambda *a, **k: log_calls.append(a))

    def rest(_method, path, **_kwargs):
        if path.endswith("/check-runs"):
            return RestResponse(
                200,
                data={
                    "check_runs": [
                        {
                            "id": 9,
                            "node_id": "test",
                            "name": "lint",
                            "head_sha": HEAD,
                            "status": "completed",
                            "conclusion": "failure",
                        },
                    ]
                },
            )
        return RestResponse(
            200,
            data={
                "id": 9,
                "run_id": 27,
                "head_sha": HEAD,
                "status": "completed",
                "conclusion": "failure",
                "check_run_url": url[0],
            },
        )

    monkeypatch.setattr(window.api, "rest", rest)
    window._choose = lambda *_: 0
    window.run_action(PREFIX + "watch_pull_request", REF, PULL)
    window.finish()
    window.run_action(PREFIX + "inspect_watched_failure_log", REF, PULL)
    window.finish()
    assert not window.jobs and not log_calls
    assert "No failed Actions job" in window.said[-1]
    url[0] = "https://api.github.com/repos/owner/repo/check-runs/9"
    window.run_action(PREFIX + "inspect_watched_failure_log", REF, PULL)
    window.finish()
    assert window.jobs
    window.api.head = "b" * 40
    window.finish()
    assert not log_calls and not window.shown


@pytest.mark.parametrize("late_import", [False, True])
def test_local_repair_review_actual_selected_command(
    monkeypatch, tmp_path, late_import, preview_agent_features
):
    import shutil
    import subprocess
    from pathlib import Path

    from quill.ui import github_workbench_repair_setup as setup

    if late_import:
        # Another Workbench test can temporarily patch the core dependency
        # before the repair module is imported. Do not retain that fake.
        from importlib.util import module_from_spec, spec_from_file_location

        from quill.core.github import merge_readiness as mr
        from quill.ui import pr_repair_review

        spec = spec_from_file_location("_pr_repair_review_late_import", pr_repair_review.__file__)
        assert spec is not None and spec.loader is not None
        isolated = module_from_spec(spec)
        with monkeypatch.context() as temporary:
            temporary.setattr(mr, "load_readiness", lambda _api, repo, number: None)
            spec.loader.exec_module(isolated)
        monkeypatch.setattr(setup, "LocalRepairReview", isolated.LocalRepairReview)

    git = shutil.which("git")
    if not git:
        pytest.skip("Git unavailable")
    root = tmp_path / "original"
    root.mkdir()

    def run(*args):
        return subprocess.run(
            [git, *args], cwd=root, text=True, capture_output=True, check=True
        ).stdout.strip()

    run("init")
    run("config", "user.email", "fixture@example.invalid")
    run("config", "user.name", "Fixture")
    (root / "a.txt").write_text("original", encoding="utf-8")
    run("add", "a.txt")
    run("commit", "-m", "fixture")
    run("remote", "add", "origin", "https://github.com/owner/repo.git")
    head = run("rev-parse", "HEAD")
    before = run("worktree", "list", "--porcelain")
    destination = tmp_path / "repair"
    monkeypatch.setattr(ui, "should_enable_safe_mode", lambda *_: False)
    monkeypatch.setattr(setup, "should_enable_safe_mode", lambda *_: False)
    monkeypatch.setattr(setup, "resolve_git", lambda: Path(git))
    monkeypatch.setattr(setup, "choose_repair_folders", lambda *_: (root, destination))
    window = Window()
    window.api.head = head
    window.start_worktree = lambda *_: (_ for _ in ()).throw(AssertionError("No creation"))
    window.frame.frame = SimpleNamespace()
    window.frame.current = REF
    window.frame._generation = 1
    window.frame.selected_indices = lambda: [0]
    shown = []
    monkeypatch.setattr(
        setup, "show_local_repair_review", lambda _parent, intent: shown.append(intent) or True
    )
    command = PREFIX + "review_local_repair_setup"
    assert command not in {row.command_id for row in GITHUB_ACTIONS.rows_for("pull_request")}
    assert not window.supports(command)
    window.run_action(PREFIX + "watch_pull_request", REF, PULL)
    window.finish()
    assert window.supports(command)
    window.accept = False
    window.run_action(command, REF, PULL)
    assert not window.jobs and len(window.api.reads) == 1
    window.accept = True
    window.run_action(command, REF, PULL)
    assert len(window.jobs) == 1
    window.finish()
    assert shown[0].head == head and not shown[0].can_execute
    window.finish()
    assert len(window.api.reads) == 3
    assert window._local_repair_review is None
    assert "Supervised Start is unavailable" in window.said[-1]
    assert not destination.exists()
    assert run("worktree", "list", "--porcelain") == before
    assert run("rev-parse", "HEAD") == head
    assert run("status", "--porcelain") == ""

    # Selection loss is permanent even if the original row is reselected.
    window.run_action(command, REF, PULL)
    window.row = None
    window.review_local_repair_selection_changed()
    window.row = PULL
    window.finish()
    assert len(window.api.reads) == 3 and len(shown) == 1
    assert window._local_repair_review is None
    # Stale head after the affirmative local review is not accepted.
    window.run_action(command, REF, PULL)
    window.finish()
    assert len(shown) == 2
    window.api.head = "b" * 40
    window.finish()
    assert "Could not verify" in window.said[-1]
    assert not destination.exists()
    assert window._local_repair_review is None
    window.api.head = head
    reads = len(window.api.reads)
    window.run_action(command, REF, PULL)
    window.blocked = "Consent revoked"
    window.finish()
    assert len(window.api.reads) == reads
    assert window._local_repair_review is None
    window.blocked = ""
    window.run_action(command, REF, PULL)
    window.stop_pr_watches()
    window.finish()
    assert len(window.api.reads) == reads and len(shown) == 2
    assert window._local_repair_review is None
