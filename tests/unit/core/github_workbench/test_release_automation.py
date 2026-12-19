"""Workbench automation with stubbed tools and local drafts only."""

import json
from types import SimpleNamespace as NS

import pytest


@pytest.mark.parametrize(
    ("code", "message", "prefix"),
    [
        (0, "good", "Verified"),
        (0, "wrong", "Verification failed"),
        (0, "[]", "Not verified"),
        (0, "{}", "Not verified"),
        (1, "No attestations found", "Not verified"),
        (1, "unknown command", "Not verified"),
        (1, "network unavailable", "Not verified"),
        (1, "artifact digest mismatch", "Verification failed"),
        (1, "invalid signature", "Verification failed"),
        (2, "cancelled", "Not verified"),
    ],
)
def test_verify_explicit_file_against_selected_repository(tmp_path, code, message, prefix):
    from quill.core.github.gh_bridge import verify_download

    path = tmp_path / "app.zip"
    path.write_bytes(b"fixture")

    def run(args, **kwargs):
        assert args[:4] == ["gh", "attestation", "verify", str(path)]
        assert args[args.index("--repo") + 1] == "org/repo"
        assert kwargs["env"]["GH_PROMPT_DISABLED"] == "1"
        result = message
        if message in ("good", "wrong"):
            repo = "org/repo" if message == "good" else "other/repo"
            cert = {"sourceRepositoryURI": "https://github.com/" + repo}
            statement = {
                "predicateType": "https://slsa.dev/provenance/v1",
                "subject": [{"name": "app.zip"}],
            }
            result = json.dumps([
                {"verificationResult": {"signature": {"certificate": cert}, "statement": statement}}
            ])
        return NS(returncode=code, stdout=result, stderr=message if code else "")

    assert verify_download(path, "org/repo", gh_path="gh", runner=run).startswith(prefix)


def test_verify_command_runs_off_ui_and_returns_focus_once(tmp_path, monkeypatch):
    from quill.core.github import gh_bridge
    from quill.core.github.item_actions import GITHUB_ACTIONS
    from quill.ui.github_workbench_evidence import GitHubWorkbenchEvidenceMixin

    assert any(
        a.command_id == "github.workbench.verify_download" and a.help
        for a in GITHUB_ACTIONS.rows_for("release")
    )
    host = GitHubWorkbenchEvidenceMixin()
    events = []
    host._release_ident = lambda *a: {"repo": "org/repo"}
    host._pick_verification_file = lambda: tmp_path / "fixture.zip"
    host.frame = NS(list=NS(SetFocus=lambda: events.append("focus")))
    host._say = events.append
    host._background = lambda name, work, done: (events.append("worker"), done(work()))
    monkeypatch.setattr(gh_bridge, "verify_local_file", lambda path, repo: "Verified " + repo)
    host._do_verify_download(None, None)
    assert events == ["worker", "focus", "Verified org/repo"]


def test_guidance_before_immutable_publication():
    from quill.core.github.release_evidence import IMMUTABLE_GUIDANCE, VERIFY_NOTE

    assert "draft" in IMMUTABLE_GUIDANCE and "Verify Downloaded File" in VERIFY_NOTE


def test_workflow_comment_survives_without_copying_shell_lines():
    from quill.core.github.workflow_authoring import dump_workflow, load_workflow

    draft = load_workflow(
        "name: CI # owner note\non: push\njobs:\n  build:\n    runs-on: ubuntu-latest\n"
        "    steps:\n      - run: |\n"
        "          # command comment\n          echo ok\n"
    )
    draft.data["name"] = "Check"
    result = dump_workflow(draft)
    assert "# owner note" in result and result.count("# command comment") == 1


def test_dependabot_advanced_fields_roundtrip_preserves_unknown():
    from quill.ui.github_config_sheets_dialog import entry_fields, entry_from

    entry = {
        "package-ecosystem": "pip",
        "directory": "/",
        "schedule": {"interval": "daily"},
        "future": True,
    }
    fields = entry_fields(entry)
    values = {
        "package-ecosystem": "pip",
        "interval": "daily",
        "reviewers": "alice, bob",
        "registries": "private",
        "groups": '{"docs":{"patterns":["docs*"]}}',
        "ignore": '[{"dependency-name":"example"}]',
        "cooldown": '{"default-days":4}',
    }
    assert {"groups", "ignore", "cooldown", "registries", "reviewers"} <= {f.key for f in fields}
    updated = entry_from(values, entry)
    assert updated["future"] and updated["reviewers"] == ["alice", "bob"]
    assert updated["registries"] == ["private"] and updated["groups"]["docs"]["patterns"] == [
        "docs*"
    ]
    assert (
        updated["cooldown"]["default-days"] == 4
        and updated["ignore"][0]["dependency-name"] == "example"
    )


def test_add_action_to_job_from_catalog_and_pin():
    from quill.core.github.workflow_authoring import new_workflow
    from quill.ui.github_workflow_editor_dialog import WorkflowEditorDialog

    host = object.__new__(WorkflowEditorDialog)
    host.draft = new_workflow("CI")
    host._selected_job = lambda: "build"
    host.job_rows = NS(selection=lambda: 0)
    host.refresh = lambda **kwargs: None
    host.choose = lambda title, prompt, choices: next(
        i for i, c in enumerate(choices) if "setup-python" in c
    )

    def answer(title, fields):
        if fields[0].key == "query":
            return {"query": "python"}
        assert "python-version" in {f.key for f in fields}
        return {"python-version": "3.13", "pin": True}

    host.ask = answer
    results = []
    host._announce = results.append
    host.add_action()
    assert results == ["Added actions/setup-python to build."]
    step = host.draft.data["jobs"]["build"]["steps"][-1]
    assert step["uses"] == "actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0"
    assert step["with"] == {"python-version": "3.13"}


def test_local_starter_preserves_name_and_uses_read_only_permissions():
    from quill.core.github.workflow_catalog import starter

    result = starter("Docs", 1)
    assert result.data["name"] == "Docs"
    assert result.data["permissions"] == {"contents": "read"}
    assert result.data["jobs"]["build"]["steps"][1]["uses"].startswith("actions/setup-python@")
