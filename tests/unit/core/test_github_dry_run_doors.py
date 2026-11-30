"""Dry Run stops the PyGithub and GraphQL writes that never reach request_json (#2368)."""

from __future__ import annotations

import pytest

from quill.core.github.dry_run import DRY_RUN, DryRunStop


@pytest.fixture
def dry():
    DRY_RUN.set(True)
    yield
    DRY_RUN.set(False)


def _bare(cls):
    """An instance with no network client: a guarded write must stop before using one."""
    return object.__new__(cls)


def test_repo_admin_writes_stop_before_touching_github(dry) -> None:
    from quill.core.github.repo_admin import GitHubRepoAdminProvider as P

    provider = _bare(P)
    calls = (
        lambda: provider.create_repository("n"),
        lambda: provider.fork_repository("o/r"),
        lambda: provider.rename_repository("o/r", "x"),
        lambda: provider.set_visibility("o/r", private=True),
        lambda: provider.set_default_branch("o/r", "main"),
        lambda: provider.remove_branch_protection("o/r", "main"),
        lambda: provider.delete_branch("o/r", "b"),
    )
    for call in calls:
        with pytest.raises(DryRunStop):
            call()


def test_batch_item_update_and_file_write_stop(dry) -> None:
    from quill.core.github.github_provider import GitHubRemoteProvider
    from quill.core.github.items_provider import GitHubItemsProvider

    items = _bare(GitHubItemsProvider)
    items._token = "t"
    with pytest.raises(DryRunStop):
        items.update_items("o/r", [1], state="closed")
    with pytest.raises(DryRunStop):
        _bare(GitHubRemoteProvider).write_file("o/r", "a.md", "main", b"x", "sha", "msg")


def test_projects_mutation_stops_but_a_read_goes_through(dry, monkeypatch) -> None:
    from quill.core.github import project_transport

    with pytest.raises(DryRunStop):
        project_transport.request_graphql(
            "t", "mutation { deleteProjectV2(input:{}) { clientMutationId } }", {}
        )
    # A read is not stopped by Dry Run; it reaches the (here absent) network.
    with pytest.raises(project_transport.GitHubProjectsError):
        project_transport.request_graphql("", "query { viewer { login } }", {})
